"""Read the official websites of known places and keep facts, not page copies.

    python -m scripts.enrichment.official_sites TARGETS.jsonl OUTPUT.jsonl

Each target needs key, name and url. Kept per site: schema.org business data and short
sentences around dietary, worship and accessibility words. Requests go through the
application's private-network protection; robots.txt is obeyed, including rules that
address AI crawlers. Finished hosts are skipped when the command is repeated.
"""

import argparse
import html
import json
import re
import threading
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urljoin, urlsplit
from urllib.robotparser import RobotFileParser

import httpx

from app.services.official_site import _default_resolver, _request_page
from scripts.recovery.normalize import security_findings

AGENTS = ("TorinoTourismData", "ClaudeBot", "anthropic-ai")
EXTRA_PAGES, PLACES_PER_HOST = 3, 4
LINK_WORDS = re.compile(r"halal|menu|allerg|glutin|gluten|vegan|chi-siamo|chisiamo|about|faq|orari|opening|contatti|contact|accessib|visita|visit|info", re.I)
SKIP_LINK = re.compile(r"\.(pdf|jpe?g|png|webp|zip|docx?)(\?|$)|/(login|cart|carrello|privacy|cookie)", re.I)
TOPICS = {
    "halal": r"\bhala+l\b|\bḥalāl\b|حلال",
    "kosher": r"\bk(?:osher|asher|asherut)\b",
    "gluten_free": r"senza glutine|gluten[- ]?free|celiac[hio]|\bAIC\b",
    "vegan": r"\bvegan[aoie]?\b",
    "vegetarian": r"\bvegetarian[aoie]?\b",
    "alcohol": r"(?:non serviamo|senza|niente|no) alcol(?:ici)?|alcohol[- ]free|no alcohol",
    "wheelchair": r"sedia a rotelle|carrozzin\w+|wheelchair|accessibile ai disabili|barriere architettoniche",
    "prayer": r"orari? (?:delle )?(?:s\. ?|sante )?messe|preghiera del venerd[iì]|jumu['’]?ah|friday prayer",
}
TOPICS = {name: re.compile(pattern, re.I) for name, pattern in TOPICS.items()}
BUSINESS_FIELDS = ("@type", "name", "address", "geo", "openingHours", "openingHoursSpecification", "servesCuisine", "priceRange", "suitableForDiet", "isAccessibleForFree")


def plain_text(page: str) -> str:
    page = re.sub(r"(?is)<(script|style|noscript|svg|template)\b.*?</\1>", " ", page)
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"(?s)<[^>]+>", " ", page))).strip()


def business_data(page: str) -> list[dict]:
    """schema.org objects that describe a physical place, reduced to factual fields."""

    found: list[dict] = []

    def walk(node: object) -> None:
        if isinstance(node, list):
            for item in node:
                walk(item)
        elif isinstance(node, dict):
            if "address" in node and ("openingHours" in node or "openingHoursSpecification" in node or "geo" in node):
                found.append({field: node[field] for field in BUSINESS_FIELDS if field in node})
            for value in node.values():
                if isinstance(value, (dict, list)):
                    walk(value)

    for block in re.findall(r"""(?is)<script[^>]+type=["']application/ld\+json["'][^>]*>(.*?)</script>""", page):
        try:
            walk(json.loads(block.strip(), strict=False))
        except json.JSONDecodeError:
            continue
    return found[:10]


def statements(text: str, url: str) -> list[dict]:
    result = []
    for topic, pattern in TOPICS.items():
        for match in list(pattern.finditer(text))[:4]:
            excerpt = text[max(0, match.start() - 110): match.end() + 110].strip()
            if not security_findings(excerpt):
                result.append({"topic": topic, "excerpt": excerpt, "url": url})
    return result


class Site:
    def __init__(self, host: str, client: httpx.Client) -> None:
        self.host, self.client, self.robots = host, client, RobotFileParser()

    def get(self, url: str) -> tuple[str, str]:
        final, page, _ = _request_page(self.client, url, official_host=self.host, resolver=_default_resolver)
        return final, page

    def read_robots(self, scheme: str) -> None:
        try:
            response = self.client.get(f"{scheme}://{self.host}/robots.txt", follow_redirects=False)
            self.robots.parse(response.text.splitlines() if response.status_code == 200 else [])
        except httpx.HTTPError:
            self.robots.parse([])

    def allowed(self, url: str) -> bool:
        return all(self.robots.can_fetch(agent, url) for agent in AGENTS)


def read_site(site: Site, target: dict) -> dict:
    url = target["url"]
    record = {"key": target["key"], "name": target["name"], "url": url, "checked_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "pages": [], "business": [], "statements": []}
    if not site.allowed(url):
        return {**record, "status": "disallowed_by_robots"}
    try:
        final, page = site.get(url)
    except ValueError as error:
        return {**record, "status": "failed", "reason": str(error)[:120]}
    queue, title = [], re.search(r"(?is)<title[^>]*>(.*?)</title>", page)
    for link in re.findall(r"""(?i)<a[^>]+href=["']([^"'#]+)""", page):
        absolute = urljoin(final, html.unescape(link))
        if urlsplit(absolute).hostname == urlsplit(final).hostname and LINK_WORDS.search(absolute) and not SKIP_LINK.search(absolute) and absolute not in queue and absolute != final:
            queue.append(absolute)
    queue.sort(key=lambda link: 0 if re.search(r"halal|allerg|glutin|gluten", link, re.I) else 1)
    pages = [(final, page)]
    for link in queue[:EXTRA_PAGES]:
        if site.allowed(link):
            try:
                pages.append(site.get(link))
            except ValueError:
                continue
    for address, content in pages:
        record["pages"].append(address)
        record["business"] += [item for item in business_data(content) if item not in record["business"]]
        record["statements"] += statements(plain_text(content), address)
    seen: set[tuple] = set()
    record["statements"] = [s for s in record["statements"] if (s["topic"], s["excerpt"][:120]) not in seen and not seen.add((s["topic"], s["excerpt"][:120]))]
    return {**record, "status": "read", "title": html.unescape(title.group(1)).strip()[:200] if title else None}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("targets", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--workers", type=int, default=16)
    arguments = parser.parse_args()
    done = set()
    if arguments.output.exists():
        done = {json.loads(line)["key"] for line in arguments.output.open(encoding="utf-8")}
    hosts: dict[str, list[dict]] = defaultdict(list)
    for line in arguments.targets.open(encoding="utf-8"):
        target = json.loads(line)
        host = urlsplit(target["url"]).hostname
        if host and target["key"] not in done:
            hosts[host].append(target)
    lock = threading.Lock()

    def work(item: tuple[str, list[dict]]) -> int:
        host, targets = item
        with httpx.Client(timeout=httpx.Timeout(8), headers={"User-Agent": "TorinoTourismData/1.0 (open tourism research)"}) as client:
            site = Site(host, client)
            rows = []
            try:
                site.read_robots(urlsplit(targets[0]["url"]).scheme)
                rows = [read_site(site, target) for target in targets[:PLACES_PER_HOST]]  # one host, one request at a time
            except Exception as error:  # one broken site must not stop the batch
                rows += [{"key": t["key"], "name": t["name"], "url": t["url"], "status": "failed", "reason": type(error).__name__} for t in targets[len(rows):PLACES_PER_HOST]]
        with lock, arguments.output.open("a", encoding="utf-8") as handle:
            handle.writelines(json.dumps(row, ensure_ascii=False) + "\n" for row in rows)
        return len(rows)

    arguments.output.parent.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(arguments.workers) as pool:
        print("sites read:", len(hosts), "places:", sum(pool.map(work, hosts.items())))


if __name__ == "__main__":
    main()

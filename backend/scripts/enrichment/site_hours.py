"""Check official websites and collect their sentences about opening hours, for a person to read.

    python -m scripts.enrichment.site_hours TARGETS.jsonl OUTPUT.jsonl

Same protections as official_sites: private networks are blocked and robots.txt is obeyed.
"""

import html
import json
import re
import sys
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urljoin, urlsplit

import httpx

from scripts.enrichment.photos import name_words, words
from scripts.enrichment.official_sites import SKIP_LINK, Site, business_data, plain_text
from scripts.recovery.normalize import security_findings

PARKED = re.compile(r"domain (?:is )?for sale|dominio (?:è )?in vendita|buy this domain|parked|sito in costruzione|under construction|account suspended|slot gacor|casin[oò] online", re.I)
HOURS_LINK = re.compile(r"orari|opening|visit|info|contatt|apertur|biglietti|ticket|messe", re.I)
HOURS_TEXT = re.compile(r"(orari[oe]? (?:di )?(?:apertura|visit|al pubblico)|apert[oaie]\b|opening hours|open (?:from|daily|every)|chius[oaie] (?:il|tutti|lun)|(?:luned|marted|mercoled|gioved|venerd)[iì])", re.I)


def excerpts(text: str) -> list[str]:
    """Only passages that hold a clock time."""

    found, end = [], 0
    for match in HOURS_TEXT.finditer(text):
        if match.start() < end:
            continue
        part = text[max(0, match.start() - 60): match.start() + 260]
        if re.search(r"\b\d{1,2}[.:]\d\d\b|\b(?:ore|h) ?\d{1,2}\b", part) and not security_findings(part):
            found.append(part)
            end = match.start() + 260
    return found[:4]


def identity(text: str, target: dict) -> dict:
    """Does the site speak about this very place? Its distinctive name words, and its street with number."""

    own, seen = name_words(target["name"]), words(text)
    street = re.search(r"([^\W\d]{4,})\s+(\d+)\D*$", target.get("address") or "")
    near = street and re.search(rf"{re.escape(street.group(1))}\W{{0,12}}(?:n\W{{0,3}})?{street.group(2)}\b", text, re.I)
    return {"name_seen": bool(own) and own <= seen, "address_seen": bool(near), "parked": bool(PARKED.search(text[:3000])) or len(text) < 80}


def read(target: dict, site: Site) -> dict:
    row = {**target, "status": "robots", "hours": [], "business": []}
    if not site.allowed(target["url"]):
        return row
    try:
        final, page = site.get(target["url"])
    except ValueError as error:
        return {**row, "status": f"failed: {error}"[:90]}
    title = re.search(r"(?is)<title[^>]*>(.*?)</title>", page)
    links = []
    for link, label in re.findall(r"""(?is)<a[^>]+href=["']([^"'#]+)[^>]*>(.*?)</a>""", page):
        address = urljoin(final, html.unescape(link))
        if urlsplit(address).hostname == urlsplit(final).hostname and HOURS_LINK.search(address + " " + re.sub(r"<[^>]+>", "", label)) and not SKIP_LINK.search(address) and address not in links and address != final:
            links.append(address)
    links.sort(key=lambda a: 0 if re.search(r"orari|opening|visit", a, re.I) else 1)
    pages = [(final, page)]
    for link in links[:3]:
        if site.allowed(link):
            try:
                pages.append(site.get(link))
            except ValueError:
                continue
    return {**row, "status": "read", "final": final, **identity(" ".join([final, title.group(1) if title else "", *(plain_text(content) for _, content in pages)]), target), "title": html.unescape(title.group(1)).strip()[:110] if title else None,
            "hours": [{"url": url, "text": part} for url, content in pages for part in excerpts(plain_text(content))][:7],
            "business": [b for _, content in pages for b in business_data(content) if "openingHours" in b or "openingHoursSpecification" in b][:3]}


def work(item: tuple[str, list[dict]]) -> list[dict]:
    host, targets = item
    with httpx.Client(timeout=httpx.Timeout(8), headers={"User-Agent": "TorinoTourismData/1.0 (open tourism research)"}) as client:
        site, rows = Site(host, client), []
        try:
            site.read_robots(urlsplit(targets[0]["url"]).scheme)
            rows = [read(target, site) for target in targets]
        except Exception as error:  # one broken site must not stop the batch
            rows += [{**t, "status": type(error).__name__, "hours": [], "business": []} for t in targets[len(rows):]]
    return rows


def main() -> None:
    hosts = defaultdict(list)
    for line in Path(sys.argv[1]).open(encoding="utf-8"):
        target = json.loads(line)
        hosts[urlsplit(target["url"]).hostname].append(target)
    output = Path(sys.argv[2])
    done = {json.loads(line)["key"] for line in output.open(encoding="utf-8")} if output.exists() else set()
    waiting = [(host, left) for host, targets in hosts.items() if (left := [t for t in targets if t["key"] not in done])]
    with ThreadPoolExecutor(32) as pool, output.open("a", encoding="utf-8") as file:
        for rows in pool.map(work, waiting):  # finished sites are saved, so a repeated run continues
            file.writelines(json.dumps(row, ensure_ascii=False) + "\n" for row in rows)
            file.flush()


if __name__ == "__main__":
    main()

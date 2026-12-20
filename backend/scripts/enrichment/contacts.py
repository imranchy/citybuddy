"""Read the public phone number and the social media links that a place shows on its own website.

    python -m scripts.enrichment.contacts TARGETS.jsonl OUTPUT.jsonl

Only the place's own start page and contact page are opened. Facebook and Instagram themselves are never read: both forbid automated
collection without permission. The links are kept so that a visitor can open them.
Same protections as official_sites: private networks are blocked and robots.txt is obeyed.
"""

import html
import json
import re
import sys
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import unquote, urljoin, urlsplit

import httpx

from scripts.enrichment.official_sites import Site, business_data

SOCIAL = {"facebook": re.compile(r"^(?:www\.|m\.|it-it\.|web\.)?(?:facebook|fb)\.com$"), "instagram": re.compile(r"^(?:www\.)?instagram\.com$")}
NOT_A_PROFILE = {"sharer", "sharer.php", "share", "share.php", "dialog", "plugins", "tr", "p", "reel", "reels", "explore", "accounts", "login", "hashtag", "events", "groups",
                 "photo", "photo.php", "watch", "pg", "policies", "privacy", "help", "home.php", "legal", "about", "stories", "wordpresscom", "wix", "shopify", "facebook", "instagram", "permalink.php", "story.php"}


def phone(text: str | None) -> str | None:
    """An Italian number as +39 and digits, or None when it is not clearly one."""

    digits = re.sub(r"[^\d+]", "", unquote(text or ""))
    digits = re.sub(r"^(?:\+39|0039)", "", digits)
    if digits.startswith("39") and len(digits) > 10:
        digits = digits[2:]
    if not (re.fullmatch(r"0\d{7,10}", digits) or re.fullmatch(r"3\d{9}", digits) or re.fullmatch(r"8(?:00|40|48)\d{5,7}", digits)):
        return None
    return None if re.fullmatch(r"(\d)\1+", digits[1:]) or "1234567" in digits else f"+39{digits}"


def profile(text: str | None, network: str) -> str | None:
    """The address of a page, also from a bare name such as "@caffe_torino"."""

    text = html.unescape((text or "").strip())
    if re.fullmatch(r"@?[\w.-]{3,60}", text) and not text.lower().startswith("www."):
        text = f"https://www.{network}.com/{text.lstrip('@')}"
    parts = urlsplit(text if "://" in text else f"https://{text}")
    path = [p for p in parts.path.split("/") if p]
    if not SOCIAL[network].match((parts.hostname or "").lower()) or not path:
        return None
    if path[0] == "profile.php":
        number = re.search(r"\bid=(\d+)", parts.query)
        return f"https://www.facebook.com/profile.php?id={number.group(1)}" if number else None
    if path[0].lower() in NOT_A_PROFILE or not all(re.fullmatch(r"[\w.%-]+", p) for p in path):
        return None
    if path[0] in {"pages", "people"}:
        return f"https://www.facebook.com/{'/'.join(path[:3])}" if network == "facebook" and len(path) >= 3 and path[2].isdigit() else None
    return f"https://www.{network}.com/{path[0]}"


def found_on(page: str) -> dict[str, list[str]]:
    links = [html.unescape(x) for x in re.findall(r"""(?i)href=["']([^"']+)""", page)]
    result = {
        "phone": [p for x in links if x.lower().startswith("tel:") and (p := phone(x[4:]))]
        + [p for b in business_data(page) if isinstance(b.get("telephone"), str) and (p := phone(b["telephone"]))],
        **{network: [p for x in links if "." in x and "//" in x and (p := profile(x, network))] for network in SOCIAL},
    }
    return {kind: list(dict.fromkeys(values)) for kind, values in result.items()}


def read(target: dict, site: Site) -> dict:
    if not site.allowed(target["url"]):
        return {**target, "status": "robots"}
    try:
        final, page = site.get(target["url"])
    except ValueError as error:
        return {**target, "status": f"failed: {error}"[:90]}
    row = {**target, "status": "read", "final": final, "found": found_on(page), "pages": [final]}
    if not row["found"]["phone"]:
        for link in re.findall(r"""(?i)<a[^>]+href=["']([^"'#]+)""", page):
            address = urljoin(final, html.unescape(link))
            if re.search(r"contatt|contact", address, re.I) and urlsplit(address).hostname == urlsplit(final).hostname and site.allowed(address):
                try:
                    address, more = site.get(address)
                except ValueError:
                    break
                row["found"] = {kind: list(dict.fromkeys(values + found_on(more)[kind])) for kind, values in row["found"].items()}
                row["pages"].append(address)
                break
    return row


def work(item: tuple[str, list[dict]]) -> list[dict]:
    host, targets = item
    with httpx.Client(timeout=httpx.Timeout(8), headers={"User-Agent": "TorinoTourismData/1.0 (open tourism research)"}) as client:
        site, rows = Site(host, client), []
        try:
            site.read_robots(urlsplit(targets[0]["url"]).scheme)
            for target in targets:
                rows.append(read(target, site))
        except Exception as error:  # one broken site must not stop the batch
            rows += [{**t, "status": type(error).__name__} for t in targets[len(rows):]]
    return rows


def main() -> None:
    hosts, output = defaultdict(list), Path(sys.argv[2])
    done = {json.loads(line)["key"] for line in output.open(encoding="utf-8")} if output.exists() else set()
    for line in Path(sys.argv[1]).open(encoding="utf-8"):
        target = json.loads(line)
        if target["key"] not in done:
            hosts[urlsplit(target["url"]).hostname].append(target)
    with ThreadPoolExecutor(32) as pool, output.open("a", encoding="utf-8") as file:
        for rows in pool.map(work, hosts.items()):
            file.writelines(json.dumps(row, ensure_ascii=False) + "\n" for row in rows)
            file.flush()


if __name__ == "__main__":
    main()

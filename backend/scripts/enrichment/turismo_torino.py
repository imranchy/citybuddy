"""Collect facts from the official tourism board: events, tourist offices, luggage storage.

    python -m scripts.enrichment.turismo_torino OUTPUT.jsonl

Only titles, dates, places, hours and prices are kept. Descriptions are not copied.
"""

import argparse
import html
import json
import re
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urljoin

import httpx

from scripts.enrichment.official_sites import Site, plain_text

HOST = "turismotorino.org"
ROOT = f"https://{HOST}/en/visit/"
SECTIONS = {
    "event": ("events", "events/agenda", "events/december"),
    "tourist_office": ("plan-your-trip/tourist-offices",),
    "luggage_storage": ("plan-your-trip/getting-around/luggage-storage",),
    "getting_here": ("plan-your-trip/getting-here",),
}
CHILD = {"event": "/visit/events/", "tourist_office": "/tourist-offices/", "luggage_storage": "/luggage-storage/", "getting_here": "/getting-here/"}
TYPES = {"Event", "LocalBusiness", "TouristInformationCenter", "Place", "ExhibitionEvent", "MusicEvent", "Festival"}
FIELDS = ("@type", "name", "startDate", "endDate", "eventStatus", "location", "address", "geo", "openingHoursSpecification")


def objects(page: str) -> list[dict]:
    result = []
    for block in re.findall(r"(?is)<script[^>]+ld\+json[^>]*>(.*?)</script>", page):
        try:
            data = json.loads(block, strict=False)
        except json.JSONDecodeError:
            continue
        for node in data.get("@graph", [data]) if isinstance(data, dict) else data:
            kinds = node.get("@type") if isinstance(node, dict) else None
            if set([kinds] if isinstance(kinds, str) else kinds or []) & TYPES:
                result.append({field: node[field] for field in FIELDS if field in node})
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("output", type=Path)
    output = parser.parse_args().output
    with httpx.Client(timeout=15, headers={"User-Agent": "TorinoTourismData/1.0 (open tourism research)"}) as client:
        site = Site(HOST, client)
        site.read_robots("https")

        def get(url: str) -> str | None:
            try:
                return site.get(url)[1] if site.allowed(url) else None
            except ValueError:
                return None

        jobs = []
        for kind, sections in SECTIONS.items():
            links = set()
            for section in sections:
                links |= {urljoin(ROOT, link) for link in re.findall(r'href="([^"#?]+)"', get(ROOT + section) or "") if CHILD[kind] in link}
            jobs += [(kind, link) for link in sorted(links - {ROOT + s for s in sections})]

        def read(job: tuple[str, str]) -> dict:
            kind, url = job
            page = get(url)
            row = {"kind": kind, "url": url, "collected_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "status": "read" if page else "failed"}
            if page:
                title = re.search(r"(?is)<title[^>]*>(.*?)</title>", page)
                row |= {"title": html.unescape(title.group(1)).split(" | ")[0].strip() if title else None, "objects": objects(page)}
                row["prices"] = sorted(set(re.findall(r"€ ?\d+[.,]\d{2}", plain_text(page))))[:12]
            return row

        with ThreadPoolExecutor(4) as pool:
            rows = list(pool.map(read, jobs))
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
    print({kind: sum(row["kind"] == kind and row["status"] == "read" for row in rows) for kind in SECTIONS})


if __name__ == "__main__":
    main()

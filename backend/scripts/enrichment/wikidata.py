"""Facts about places from Wikidata (CC0): year, architect, style, sculptor, person honoured, metro line, official website.

    python -m scripts.enrichment.wikidata 2026.12.5 --raw ../data/raw/details_20261220

Only items that OpenStreetMap links to a place are read. Answers are saved, so a repeated run asks nothing twice.
"""

import argparse
import json
import re
import time
from collections import Counter
from pathlib import Path

import httpx

from app.core.overpass import USER_AGENT  # Wikimedia requires a contact address; the owner approved this one
from scripts.enrichment.photos import osm_tags
from scripts.enrichment.quality import load

API = "https://www.wikidata.org/w/api.php"
LANGUAGES = ("en", "it", "es", "de", "fr")
PEOPLE = {"architect": "P84", "sculptor": "P170", "honours": "P547"}
LINKS = {**PEOPLE, "style": "P149", "line": "P81", "type": "P31"}


def read_items(ids: list[str], file: Path, props: str) -> dict[str, dict]:
    known = json.loads(file.read_text(encoding="utf-8")) if file.exists() else {}
    missing = sorted(set(ids) - set(known))
    with httpx.Client(headers={"User-Agent": USER_AGENT}, timeout=30) as client:
        for start in range(0, len(missing), 50):
            for attempt in range(6):
                response = client.get(API, params={"action": "wbgetentities", "ids": "|".join(missing[start:start + 50]), "props": props,
                                                   "languages": "|".join(LANGUAGES), "format": "json", "maxlag": 5})
                data = response.json() if response.status_code == 200 else {}
                if response.status_code in {429, 503} or data.get("error", {}).get("code") == "maxlag":
                    time.sleep(min(30, int(response.headers.get("retry-after", 5 * (attempt + 1)))))
                    continue
                response.raise_for_status()
                break
            else:
                raise RuntimeError("Wikidata asked us to wait for too long.")
            if "error" in data:
                raise RuntimeError(data["error"].get("info"))
            known.update(data["entities"])
            file.write_text(json.dumps(known, ensure_ascii=False), encoding="utf-8")
            time.sleep(0.5)
    return known


def values(item: dict, prop: str) -> list:
    """Current values: preferred ones if marked, never deprecated ones, never values that ended."""

    claims = [c for c in item.get("claims", {}).get(prop, []) if c["rank"] != "deprecated" and "P582" not in c.get("qualifiers", {}) and "datavalue" in c["mainsnak"]]
    best = [c for c in claims if c["rank"] == "preferred"] or claims
    return [c["mainsnak"]["datavalue"]["value"] for c in best]


def year(item: dict, prop: str) -> int | None:
    """A year only when every stated date agrees and is at least exact to the year."""

    found = {int(v["time"][1:5]) for v in values(item, prop) if v["precision"] >= 9 and v["time"].startswith("+")}
    return found.pop() if len(found) == 1 else None


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("version")
    parser.add_argument("--raw", type=Path, required=True)
    options = parser.parse_args()
    options.raw.mkdir(parents=True, exist_ok=True)
    places, tags = load(options.version)[0], osm_tags()
    ids = {p["key"]: tag for p in places if re.fullmatch(r"Q\d+", tag := tags.get(p["key"], {}).get("wikidata", ""))}
    items = read_items(list(ids.values()), options.raw / "items.json", "claims|labels|descriptions|sitelinks")
    linked = {v["id"] for q in ids.values() for prop in LINKS.values() for v in values(items[q], prop)}
    labels = read_items(list(linked), options.raw / "labels.json", "labels")
    rows, count = [], Counter()
    for key, q in ids.items():
        item = items[q]
        row = {"key": key, "item": q, "label": {k: v["value"] for k, v in item.get("labels", {}).items()}, "built": year(item, "P571"), "opened": year(item, "P1619"),
               "website": values(item, "P856"), "about": {k: v["value"] for k, v in item.get("descriptions", {}).items()}, "wikipedia": sorted(k for k in item.get("sitelinks", {}) if k in {f"{x}wiki" for x in LANGUAGES})}
        for name, prop in LINKS.items():
            row[name] = [{k: v["value"] for k, v in labels[value["id"]].get("labels", {}).items()} for value in values(item, prop)]
        count.update(k for k, v in row.items() if v)
        rows.append(row)
    (options.raw / "wikidata.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    print(dict(count))


if __name__ == "__main__":
    main()

"""Fill empty descriptions, opening hours and websites from recorded facts. Nothing is written by a language model.

    python -m scripts.enrichment.details 2026.12.5 --raw ../data/raw/details_20261220 [--new-version V --approved-by NAME]

Descriptions are short fixed sentences ("Opened in 2011. Architect: Renzo Piano.") so the page can show them in every language.
Each fact is also stored as a claim with its source. reviewed.json holds what a person accepted or refused after reading the sources.
"""

import argparse
import json
import re
from collections import Counter
from pathlib import Path

from scripts.enrichment.build_release import DATA, publish, read_jsonl
from scripts.enrichment.photos import osm_tags
from scripts.enrichment.quality import load
from scripts.recovery.normalize import check_opening_hours, security_findings

STYLES = {
    "baroque architecture": "baroque", "Baroque": "baroque", "baroque revival": "neo-baroque", "Neoclassical architecture": "neoclassical",
    "Neoclassicism": "neoclassical", "Gothic Revival": "neo-Gothic", "Gothic architecture": "Gothic", "Romanesque Revival architecture": "neo-Romanesque",
    "Romanesque architecture": "Romanesque", "Rococo architecture": "rococo", "Renaissance architecture": "Renaissance", "eclecticism in art": "eclectic",
    "eclecticism": "eclectic", "eclectic architecture": "eclectic", "ancient Roman architecture": "ancient Roman", "rationalism": "rationalist",
    "brutalist architecture": "brutalist", "modern architecture": "modern",
}
DENOMINATIONS = {"catholic": "Catholic", "roman_catholic": "Catholic", "orthodox": "Orthodox", "evangelical": "Evangelical", "sunni": "Sunni"}
NOT_A_DESCRIPTION = re.compile(r"^(Per aperture e chiusure|Per l'orario delle visite|Si dice Messa$)")
SAME_NAME = {"Rubino Edoardo": "Edoardo Rubino"}
SOURCES_DISAGREE, SHORT_BUILD = 40, 3


def names(entries: list[dict]) -> list[str]:
    return [entry.get("it") or entry.get("en") or "" for entry in entries]


def osm_year(tags: dict) -> int | None:
    match = re.fullmatch(r"(\d{4})(-\d\d){0,2}", tags.get("start_date", ""))
    return int(match.group(1)) if match else None


def facts(place: dict, item: dict, tags: dict, refused: list[str]) -> dict[str, tuple[object, str]]:
    """fact -> (value, source). Wikidata first, OpenStreetMap where Wikidata is silent, nothing where they contradict each other."""

    if "all" in refused:
        item = {}
    found: dict[str, tuple[object, str]] = {}
    built, opened, mapped = item.get("built"), item.get("opened"), osm_year(tags)
    if place["category"] in {"monument", "historic_site"}:
        built, opened = built or opened, None
    if built and opened and 0 <= opened - built <= SHORT_BUILD:
        built = None
    if mapped and built and abs(mapped - built) > SOURCES_DISAGREE:
        built = None
    elif mapped and not built and not opened:
        found["built_year"] = (mapped, "osm")
    if built:
        found["built_year"] = (built, "wikidata")
    if opened:
        found["opened_year"] = (opened, "wikidata")
    for fact, tag, field in (("architect", "architect", "architect"), ("artist", "artist_name", "sculptor")):
        if item.get(field):
            found[fact] = (names(item[field]), "wikidata")
        elif tags.get(tag):
            found[fact] = ([SAME_NAME.get(name.strip(), name.strip()) for name in tags[tag].split(";")], "osm")
    styles = list(dict.fromkeys(STYLES[s["en"]] for s in item.get("style", []) if s.get("en") in STYLES))
    if styles:
        found["style"] = (styles, "wikidata")
    if place["category"] == "metro_station" and any(line.get("en") == "Turin Metro Line 1" for line in item.get("line", [])):
        found["metro_line"] = (1, "wikidata")
    return {fact: value for fact, value in found.items() if fact not in refused}


def sentences(found: dict[str, tuple[object, str]], denomination: str | None) -> str | None:
    value = {fact: ", ".join(v) if isinstance(v, list) else v for fact, (v, _) in found.items()}

    def many(fact: str) -> str:
        return "s" if len(found[fact][0]) > 1 else ""

    parts = [
        f"Metro line {value['metro_line']}." if "metro_line" in value else "",
        f"Denomination: {DENOMINATIONS[denomination]}." if denomination in DENOMINATIONS else "",
        f"Dates from {value['built_year']}." if "built_year" in value else "",
        f"Opened in {value['opened_year']}." if "opened_year" in value else "",
        f"Architect{many('architect')}: {value['architect']}." if "architect" in value else "",
        f"Artist{many('artist')}: {value['artist']}." if "artist" in value else "",
        f"Style: {value['style']}." if "style" in value else "",
    ]
    return " ".join(filter(None, parts)) or None


def claim(kind: str, value: str, source: str, reference: str, url: str, excerpt: str, observed: str) -> dict:
    return {"claim_type": kind, "claim_value": value[:200], "status": "business_confirmed" if source == "official_website" else "third_party_reported",
            "source": source, "source_ref": reference, "source_url": url, "evidence_excerpt": excerpt[:300], "observed_at": observed}


def fill(places: list[dict], items: dict[str, dict], tags: dict[str, dict], reviewed: dict) -> Counter:
    count, checked = Counter(), reviewed["checked_at"]
    for place in places:
        key, item = place["key"], items.get(place["key"], {})
        found = facts(place, item, tags.get(key, {}), reviewed["refused"].get(item.get("item", key), []))
        for fact, (value, source) in found.items():
            text = ", ".join(value) if isinstance(value, list) else str(value)
            reference = item["item"] if source == "wikidata" else place["source_id"]
            url = f"https://www.wikidata.org/wiki/{reference}" if source == "wikidata" else f"https://www.openstreetmap.org/{reference}"
            place["claims"].append(claim(fact, text, source, reference, url, f"{fact}={text}", checked))
        if not place["description"] or NOT_A_DESCRIPTION.match(place["description"]):
            denomination = next((c["claim_value"] for c in place["claims"] if c["claim_type"] == "denomination"), None)
            text = sentences(found, denomination)
            if text and not security_findings(text):
                place["description"] = text
                count["description"] += 1
        for field in ("website", "opening_hours"):
            new = reviewed[field].get(key)
            if not new or place[field]:
                continue
            if field == "opening_hours" and check_opening_hours(new["value"]) != "ok":
                raise SystemExit(f"Opening hours not understood: {place['name']}")
            place[field] = new["value"]
            place["claims"].append(claim(field, new["value"], "official_website", new["url"], new["url"], new["evidence"], checked))
            count[field] += 1
    return count


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("version")
    parser.add_argument("--raw", type=Path, required=True)
    parser.add_argument("--new-version")
    parser.add_argument("--approved-by")
    options = parser.parse_args()
    places, information = load(options.version)
    items = {row["key"]: row for row in read_jsonl(options.raw / "wikidata.jsonl")}
    before = {p["key"]: p["description"] for p in places}
    print(dict(fill(places, items, osm_tags(), json.loads((options.raw / "reviewed.json").read_text(encoding="utf-8")))))
    print({field: sum(bool(p[field]) for p in places) for field in ("description", "opening_hours", "website")}, "of", len(places))
    if options.new_version and options.approved_by:
        data = {"places": places, "visitor_information": information, "rejected": read_jsonl(DATA / "validated" / options.version / "rejected.jsonl")}
        print(json.dumps(publish(data, options.new_version, options.version, options.approved_by)["counts"]))
    else:
        for place in places:
            if place["description"] != before[place["key"]]:
                print(place["name"], "|", place["category"], "|", place["description"])


if __name__ == "__main__":
    main()

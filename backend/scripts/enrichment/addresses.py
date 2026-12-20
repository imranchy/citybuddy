"""Addresses for places that have none, from OpenStreetMap's address service (Nominatim).

    python -m scripts.enrichment.addresses 2026.12.3 --raw ../data/raw/addresses_20261220
    python -m scripts.enrichment.addresses 2026.12.3 --raw ../data/raw/addresses_20261220 --new-version 2026.12.4 --approved-by NAME

The lookup asks about the exact OpenStreetMap object of a place, never about a name.
Answers are saved, so a repeated run asks nothing twice. Data © OpenStreetMap contributors, ODbL.
"""

import argparse
import json
import math
import re
import time
from collections import Counter
from pathlib import Path

import httpx

from scripts.enrichment.build_release import publish
from scripts.enrichment.quality import load
from scripts.enrichment.photos import words
from scripts.recovery.build import DATA, read_jsonl
from scripts.recovery.duplicates import distance_metres

LOOKUP = "https://nominatim.openstreetmap.org/lookup"
STREETS = ("road", "pedestrian", "square", "footway", "path", "cycleway")


def street_address(found: dict) -> str | None:
    """Street and number as OpenStreetMap states them, or nothing. A district alone is not an address."""

    address = found.get("address", {})
    street = next((address[key] for key in STREETS if address.get(key)), None)
    if not street or re.match(r"(autostrada|tangenziale|raccordo|sovrappasso|sottopasso|svincolo)\b", street, re.I):
        return None
    return f"{street} {address['house_number']}" if address.get("house_number") else street


def nearby_address(found: dict, place: dict, places: list[dict]) -> str | None:
    """For parks and squares: the street beside it, the street of a listed neighbour within 100 metres, or the district."""

    street = street_address({"address": {k: v for k, v in found.get("address", {}).items() if k != "house_number"}})
    if street and not words(street) <= words(place["name"]) | {"ignazio"}:
        return street
    neighbours = [(distance_metres(place, other), re.sub(r"\s+\d.*$", "", other["address"])) for other in places
                  if other["address"] and other["city"] == place["city"] and not words(other["address"]) <= words(place["name"])]
    distance, address = min(neighbours, default=(math.inf, None))
    suburb = found.get("address", {}).get("suburb")
    return address if distance <= 100 else suburb if suburb and not suburb.startswith("Circoscrizione") else None


def look_up(keys: list[str], raw: Path) -> dict[str, dict]:
    raw.mkdir(parents=True, exist_ok=True)
    file = raw / "lookup.json"
    known = json.loads(file.read_text(encoding="utf-8")) if file.exists() else {}
    missing = [key for key in keys if key not in known]
    with httpx.Client(headers={"User-Agent": "city-guide-address-lookup/1.0"}, timeout=30) as client:
        for start in range(0, len(missing), 50):  # the service allows 50 objects and one request per second
            part = missing[start:start + 50]
            codes = {key.split(":")[1].split("/")[0][0].upper() + key.split("/")[1]: key for key in part}
            response = client.get(LOOKUP, params={"osm_ids": ",".join(codes), "format": "json", "addressdetails": 1, "accept-language": "it"})
            response.raise_for_status()
            known.update({key: {} for key in part})
            for item in response.json():
                known[codes[item["osm_type"][0].upper() + str(item["osm_id"])]] = item
            file.write_text(json.dumps(known, ensure_ascii=False, indent=1), encoding="utf-8")
            time.sleep(1.5)
    return known


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("version")
    parser.add_argument("--raw", type=Path, required=True)
    parser.add_argument("--new-version")
    parser.add_argument("--approved-by")
    options = parser.parse_args()
    places, information = load(options.version)
    without = [p for p in places if not p["address"] and p["source"] == "osm"]
    # Answers of Nominatim's reverse search, one saved request per place that has no street of its own.
    near_file, located = options.raw / "nearest_street.json", [p for p in places if p["address"]]
    near = json.loads(near_file.read_text(encoding="utf-8")) if near_file.exists() else {}
    found, result = look_up([p["key"] for p in without], options.raw), Counter()
    for place in without:
        place["address"] = street_address(found.get(place["key"], {})) or nearby_address(near.get(place["key"], {}), place, located)
        result["street and number" if place["address"] and place["address"][-1].isdigit() else "street" if place["address"] else "none"] += 1
        if not options.new_version:
            print(place["name"], "|", place["address"], "|", place["city"])
    print(dict(result))
    if options.new_version and options.approved_by:
        data = {"places": places, "visitor_information": information, "rejected": read_jsonl(DATA / "validated" / options.version / "rejected.jsonl")}
        print(json.dumps(publish(data, options.new_version, options.version, options.approved_by)["counts"]))


if __name__ == "__main__":
    main()

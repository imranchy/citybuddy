"""Bring well-documented places back into the app release, also when no free photo of them exists.

    python -m scripts.enrichment.expand 2026.12.6 2026.12.2 --raw ../data/raw/expansion_20261220 [--new-version V --approved-by NAME]

A place enters with a street address AND one of: a checked photo; an official website that was opened and names the place;
opening hours that OpenStreetMap contributors edited or confirmed in the last two years, or that the official website states.
Only the city of Turin is extended, because the map shows only the city. Places reported closed or replaced stay out. Every website that could not be confirmed is left empty.
"""

import argparse
import csv
import json
import re
from collections import Counter
from pathlib import Path

from scripts.enrichment.addresses import street_address
from scripts.enrichment.build_release import DATA, publish, read_jsonl
from scripts.enrichment.details import claim, fill
from scripts.enrichment.photos import osm_tags, plain
from scripts.enrichment.quality import load
from scripts.recovery.normalize import check_opening_hours, match_key, normalize_website

FRESH = "2024-12-20"
# Domains that expired and now show betting or domain-trading pages.
TAKEN_OVER = re.compile(r"casin[oò]|\bbet\b|\w+bet\b|scommess|slot\b|bonus|domain|dominio|manutenzione|non disponibile|coming soon|en construction|default page|welcome to nginx|maintenance", re.I)
NOT_OWN_SITE = re.compile(r"facebook|instagram|tripadvisor|linktr|tiendeo|webinvest|playfun|heyzine|beerguide|orarimesse|paginegialle|comune\.torino\.it/circ", re.I)


def confirmed_website(site: dict | None) -> str | None:
    """The address that answered, when the page speaks about this place and was not taken over by someone else."""

    if not site or site["status"] != "read" or site.get("parked") or TAKEN_OVER.search(site.get("title") or "") or NOT_OWN_SITE.search(site["final"]):
        return None
    joined = match_key(site["name"]).replace(" ", "")
    in_address = len(joined) >= 6 and joined in match_key(site["final"]).replace(" ", "")
    if not (site["name_seen"] or site["address_seen"] or in_address):
        return None
    return normalize_website(site["final"])[0]


def last_confirmed(place: dict, tags: dict) -> str:
    return max([s.get("source_timestamp") or "" for s in place["sources"]] + [v for k, v in tags.items() if k.startswith("check_date")], default="")


def photo(row: dict) -> dict:
    info, about = row["info"], {k: plain(v.get("value")) for k, v in row["info"]["extmetadata"].items()}
    return {"source": "wikimedia_commons", "source_image_id": row["title"], "image_url": info["url"].split("?")[0], "thumbnail_url": info["thumburl"].split("?")[0],
            "source_page_url": info["descriptionurl"], "attribution": about["Artist"][:300], "license": about["LicenseShortName"],
            "license_url": about.get("LicenseUrl") or None, "is_primary": True}


def tidy_address(address: str | None) -> str | None:
    """OpenStreetMap writes two house numbers as "88;90" and sometimes starts the street with a small letter."""

    if not address:
        return address
    address = re.sub(r"\s*;\s*", "/", address.strip())
    return address[0].upper() + address[1:]


def prepare(place: dict, tags: dict, found: dict, sites: dict[str, dict], stops: dict[str, dict], photos: dict[str, dict], reviewed: dict) -> str | None:
    """Fill the place and say why it may enter, or None."""

    key, checked, reasons = place["key"], reviewed["checked_at"], []
    looked_up = street_address(found.get(key, {}))
    if looked_up and (not place["address"] or (re.search(r"\d", looked_up) and not re.search(r"\d", place["address"]))):
        place["address"] = looked_up
    place["address"] = tidy_address(place["address"])
    place["claims"] = [c for c in place["claims"] if c["claim_type"] not in reviewed["claims_removed"].get(key, [])]
    if key in reviewed["description_removed"]:
        place["description"] = None  # a mapper's note, not a description
    stop, official, hours = stops.get(key), reviewed["website"].get(key), reviewed["opening_hours"].get(key)
    if address := reviewed["address"].get(key):
        place["address"] = address["value"]
        place["claims"].append(claim("address", address["value"], "official_website", address["url"], address["url"], address["evidence"], checked))
    if stop:
        place["website"], title = stop["url"], f"Fermata {stop['official']}"
    elif official:
        place["website"], title = official["url"], official["evidence"]
    else:
        place["website"] = None if key in reviewed["website_not_own"] else confirmed_website(sites.get(key))
        title = sites.get(key, {}).get("title") or place["name"]
    if place["website"]:
        place["claims"].append(claim("website", place["website"], "official_website", place["website"], place["website"], title, checked))
        reasons.append("website")
    if hours:
        place["opening_hours"] = hours["value"]
        place["claims"].append(claim("opening_hours", hours["value"], "official_website", hours["url"], hours["url"], hours["evidence"], checked))
        reasons.append("hours")
    elif check_opening_hours(place["opening_hours"]) == "ok" and last_confirmed(place, tags) >= FRESH:
        reasons.append("hours")
    elif place["opening_hours"]:
        place["opening_hours"] = None  # nobody confirmed them for two years
    if key in photos and not place["images"]:
        place["images"] = [photo(photos[key])]
    if place["images"]:
        reasons.append("photo")
    return "+".join(reasons) if reasons and place["address"] else None


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("version")
    parser.add_argument("collection", help="the release that still holds every collected place")
    parser.add_argument("--raw", type=Path, required=True)
    parser.add_argument("--new-version")
    parser.add_argument("--approved-by")
    options = parser.parse_args()
    (places, information), (everything, all_information), tags = load(options.version), load(options.collection), osm_tags()
    reviewed = json.loads((options.raw / "reviewed.json").read_text(encoding="utf-8"))
    sites = {row["key"]: row for name in ("sites", "moved_sites") for row in read_jsonl(options.raw / f"{name}.jsonl") if row["status"] == "read" or name == "sites"}
    stops = {row["key"]: row for row in read_jsonl(options.raw / "tram_stops.jsonl") if row.get("official")}
    photos = {row["key"]: row for row in read_jsonl(options.raw / "hand_photos.jsonl") if row["key"] in reviewed["photos"]}
    found = json.loads((options.raw / "lookup.json").read_text(encoding="utf-8"))
    with (DATA.parent / "reports" / "data_quality" / "unresolved_review_queue.csv").open(encoding="utf-8-sig") as file:
        queue = list(csv.DictReader(file))
    doubtful = {row["key"] for row in queue if row["priority"] == "P1"} | set(reviewed["excluded"])
    contradicted = {row["key"] for row in queue if row["issue"] == "opening_hours_differ_from_official_site"}
    present, added, why = {p["key"] for p in places}, [], Counter()
    for place in everything:
        if place["city"] == "Torino" and place["key"] not in present and place["key"] not in doubtful:
            if place["key"] in contradicted:
                place["opening_hours"] = None
            if reason := prepare(place, tags.get(place["key"], {}), found, sites, stops, photos, reviewed):
                added.append(place)
                why[reason] += 1
    wikidata = DATA / "raw" / "details_20261220" / "wikidata.jsonl"
    fill(added, {row["key"]: row for row in read_jsonl(wikidata)}, tags, {"checked_at": reviewed["checked_at"], "refused": {}, "website": {}, "opening_hours": {}})
    for place in places:
        if place["key"] in reviewed["website_removed"]:
            place["website"], place["cleared"] = None, ["website"]
        elif new := reviewed["website_moved"].get(place["key"]):
            place["website"] = new
            place["claims"].append(claim("website", new, "official_website", new, new, "current address of the official website", reviewed["checked_at"]))
    places = sorted([*places, *added], key=lambda p: p["key"])
    keys, linked = {p["key"] for p in places}, {i.get("key") or i.get("source_ref") or i.get("title"): i.get("place_key") for i in all_information}
    for item in information:
        wanted = linked.get(item.get("key") or item.get("source_ref") or item.get("title"))
        if not item.get("place_key") and wanted in keys:
            item["place_key"] = wanted
    total = Counter(p["category"] for p in places)
    print(len(added), dict(why))
    print(len(places), total.most_common())
    print({f: sum(bool(p[f]) for p in places) for f in ("address", "description", "opening_hours", "website", "images")})
    if options.new_version and options.approved_by:
        rejected = [r for r in read_jsonl(DATA / "validated" / options.version / "rejected.jsonl") if r["key"] not in keys]
        print(json.dumps(publish({"places": places, "visitor_information": information, "rejected": rejected}, options.new_version, options.version, options.approved_by)["counts"]))


if __name__ == "__main__":
    main()

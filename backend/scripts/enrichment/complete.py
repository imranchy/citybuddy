"""Add phone numbers, social media links, services and tram lines, and the places a person accepted one by one.

    python -m scripts.enrichment.complete 2026.12.8 2026.12.2 --raw ../data/raw/details2_20261220 [--new-version V --approved-by NAME]

Phone numbers, links and services are stored as claims with their source (claim types phone, facebook, instagram, outdoor_seating ...).
A phone number or link from a website is used only when it belongs to one single place, so that a chain's switchboard is never given as a branch.
Tram lines are used only where OpenStreetMap agrees with the operator's own timetable, which is compared privately and never stored.
"""

import argparse
import json
import re
from collections import Counter
from pathlib import Path
from urllib.parse import urlsplit

from scripts.enrichment.build_release import DATA, blank_place, publish, read_jsonl, to_opening_hours
from scripts.enrichment.contacts import SOCIAL, phone, profile
from scripts.enrichment.details import claim, sentences
from scripts.enrichment.photos import osm_tags
from scripts.enrichment.quality import load
from scripts.recovery.normalize import check_opening_hours

PHONE_TAGS = ("phone", "contact:phone", "phone:IT", "contact:mobile", "mobile", "phone:mobile")
YES = {"yes", "only", "designated"}
# claim type -> (tags, accepted values, word on the card)
SERVICES = {
    "outdoor_seating": (("outdoor_seating",), {"yes", "terrace", "sidewalk", "garden", "patio", "pedestrian_zone", "veranda"}, "outdoor seating"),
    "takeaway": (("takeaway",), YES, "takeaway"),
    "delivery": (("delivery",), YES, "delivery"),
    "card_payment": (("payment:credit_cards", "payment:cards", "payment:debit_cards"), YES, "card payment"),
    "wifi": (("internet_access",), {"wlan", "wifi", "yes"}, "Wi-Fi"),
    "air_conditioning": (("air_conditioning",), YES, "air conditioning"),
}


def services(tags: dict[str, str]) -> list[str]:
    return [kind for kind, (names, accepted, _) in SERVICES.items() if any(tags.get(name) in accepted for name in names)]


def services_sentence(kinds: list[str], claims: list[dict]) -> str | None:
    words = [SERVICES[kind][2] for kind in kinds]
    if any(c["claim_type"] == "wheelchair" and c["claim_value"] in YES for c in claims):
        words.append("wheelchair access")
    return f"Services: {', '.join(words)}." if words else None


def with_services(description: str | None, text: str | None) -> str | None:
    """Only the fixed sentences are extended. A text written by a person stays as it is."""

    if not text or (description and not re.fullmatch(r"Offers .+ cuisine\.", description)):
        return description
    return f"{description} {text}" if description else text


def from_tags(tags: dict[str, str]) -> dict[str, str]:
    numbers = [p for name in PHONE_TAGS for part in re.split(r"[;,/]", tags.get(name, "")) if (p := phone(part))]
    found = {"phone": numbers[0]} if numbers else {}
    for network in SOCIAL:
        if page := profile(tags.get(f"contact:{network}") or tags.get(network), network):
            found[network] = page
    return found


def from_websites(rows: list[dict]) -> dict[str, dict[str, str]]:
    """What only one place shows. Two numbers are fine when exactly one of them is a landline in the Turin area."""

    read = [row for row in rows if row["status"] == "read"]
    hosts = Counter(urlsplit(row["final"]).hostname for row in read)
    seen = Counter((kind, value) for row in read for kind, values in row["found"].items() for value in values)
    result: dict[str, dict[str, str]] = {}
    for row in read:
        own = {kind: [v for v in values if seen[kind, v] == 1] for kind, values in row["found"].items()}
        local = [v for v in own["phone"] if v.startswith("+39011")]
        picked = {}
        if len(row["found"]["phone"]) == 1 and own["phone"] and own["phone"][0].startswith(("+39011", "+393")):
            picked["phone"] = own["phone"][0]
        elif len(row["found"]["phone"]) == 2 and len(local) == 1:
            picked["phone"] = local[0]
        if hosts[urlsplit(row["final"]).hostname] == 1:
            picked |= {network: own[network][0] for network in SOCIAL if len(row["found"][network]) == 1 and own[network]}
        result[row["key"]] = picked
    return result


def add_contacts(place: dict, tags: dict, found: dict[str, str], page: str, checked: str) -> None:
    stored, mapped = {c["claim_type"] for c in place["claims"]}, from_tags(tags)
    for kind in ("phone", *SOCIAL):
        if kind in stored:
            continue
        if found.get(kind):  # the place's own website is the better source
            place["claims"].append(claim(kind, found[kind], "official_website", page, page, f"{kind} shown on the official website", checked))
        elif kind in mapped:
            place["claims"].append(claim(kind, mapped[kind], "osm", place["source_id"], f"https://www.openstreetmap.org/{place['source_id']}", f"{kind}={mapped[kind]}", checked))


def official(place: dict, kind: str, entry: dict, checked: str) -> None:
    place["claims"].append(claim(kind, entry["value"], "official_website", entry["url"], entry["url"], entry["evidence"], checked))


def new_place(item: dict, checked: str) -> dict:
    source = item.get("source", "official_website")
    place = blank_place(source, item["source_id"], item["url"], {"attribution": item.get("attribution", item["name"]), "license": "Facts only, no text copied"}, checked,
                        **{f: item[f] for f in ("name", "category", "description", "address", "latitude", "longitude", "opening_hours", "website")})
    place["categories"] = [item["category"]]
    place["sources"][0]["original_values"] = {"official_page_20261220": {f: item[f] for f in ("name", "address", "opening_hours")},
                                              "coordinates": "geocoded from the stated address with OpenStreetMap Nominatim (ODbL-1.0)"}
    for kind in ("address", "website", "phone", "religion", "denomination", "opening_hours"):
        if item.get(kind):
            place["claims"].append(claim(kind, item[kind], source, item["url"], item["url"], item["evidence"], checked))
    return place


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("version")
    parser.add_argument("collection")
    parser.add_argument("--raw", type=Path, required=True)
    parser.add_argument("--new-version")
    parser.add_argument("--approved-by")
    options = parser.parse_args()
    (places, information), (everything, _), tags = load(options.version), load(options.collection), osm_tags()
    reviewed = json.loads((options.raw / "reviewed.json").read_text(encoding="utf-8"))
    checked, returning = reviewed["checked_at"], reviewed["returning"]
    lines = json.loads((options.raw / "tram_lines.json").read_text(encoding="utf-8"))
    rows = read_jsonl(options.raw / "contacts.jsonl")
    websites, pages = from_websites(rows), {row["key"]: row["pages"][-1] for row in rows if row["status"] == "read"}
    page_data = {row["key"]: row for name in ("sites", "moved_sites") for row in read_jsonl(DATA / "raw" / "expansion_20261220" / f"{name}.jsonl") if row.get("business")}

    before = {p["key"]: {f: p[f] for f in ("address", "description", "opening_hours", "website")} for p in places}
    for place in everything:
        if entry := returning.get(place["key"]):
            place["address"], place["opening_hours"], place["website"] = entry["address"], None, entry.get("website")
            if place["category"] == "mosque":
                place["claims"] = [c for c in place["claims"] if (c["claim_type"], c["claim_value"]) != ("denomination", "muslim")]
                denomination = next((c["claim_value"] for c in place["claims"] if c["claim_type"] == "denomination"), None)
                place["description"] = place["description"] or sentences({}, denomination)
            if place["website"]:
                official(place, "website", {"value": place["website"], "url": place["website"], "evidence": entry["evidence"]}, checked)
            places.append(place)
    places += [new_place(item, checked) for item in reviewed["new_places"]]
    for key in reviewed["hours_from_page_data"]:
        row = page_data[key]
        data = row["business"][0]
        if hours := to_opening_hours(data.get("openingHoursSpecification") or data.get("openingHours")):
            reviewed["opening_hours"][key] = {"value": hours, "url": row["final"], "evidence": "opening hours stated in the page data"}
        else:
            print("not clear:", row["name"])

    for place in places:
        key, own = place["key"], tags.get(place["key"], {})
        for field in ("address", "website", "opening_hours", "description"):
            entry = reviewed[field].get(key)
            if entry and not (field == "opening_hours" and place[field]):
                value = entry.get("value") or entry["url"]
                if field == "opening_hours" and check_opening_hours(value) != "ok":
                    raise SystemExit(f"Opening hours not understood: {place['name']}")
                place[field] = value
                official(place, field, {**entry, "value": value}, checked)
        if entry := reviewed["phone"].get(key):
            official(place, "phone", entry, checked)
        add_contacts(place, own, websites.get(key, {}), pages.get(key, ""), checked)
        kinds = services(own)
        for kind in kinds:
            place["claims"].append(claim(kind, "yes", "osm", place["source_id"], f"https://www.openstreetmap.org/{place['source_id']}", f"{kind}=yes", checked))
        if re.fullmatch(r"[1-5]S?", own.get("stars", "")):
            place["claims"].append(claim("hotel_stars", own["stars"], "osm", place["source_id"], f"https://www.openstreetmap.org/{place['source_id']}", f"stars={own['stars']}", checked))
        if key in lines:
            text = ", ".join(lines[key])
            place["claims"].append(claim("tram_lines", text, "osm", place["source_id"], f"https://www.openstreetmap.org/{place['source_id']}", f"tram route relations: {text}", checked))
            place["description"] = place["description"] or f"Tram lines: {text}."
        place["description"] = with_services(place["description"], services_sentence(kinds, place["claims"]))

    for place in places:  # the importer replaces a value only when it knows that it came from an earlier release
        if changed := {f: v for f, v in before.get(place["key"], {}).items() if v is not None and v != place[f]}:
            own_source = next(s for s in place["sources"] if (s["source"], s["source_id"]) == (place["source"], place["source_id"]))
            own_source["original_values"][f"release_{options.version}"] = changed
    places.sort(key=lambda p: p["key"])
    keys = {p["key"] for p in places}
    assert len(keys) == len(places)
    count = Counter(c["claim_type"] for p in places for c in p["claims"])
    print(len(places), {k: count[k] for k in ("phone", *SOCIAL, *SERVICES, "hotel_stars", "tram_lines")})
    print({f: sum(bool(p[f]) for p in places) for f in ("address", "description", "opening_hours", "website", "images")})
    reach = [p for p in places if p["website"] or p["opening_hours"] or any(c["claim_type"] in {"phone", *SOCIAL} for c in p["claims"])]
    print("hours or a way to check:", len(reach), Counter(p["category"] for p in places if p not in reach).most_common(12))
    if options.new_version and options.approved_by:
        rejected = [r for r in read_jsonl(DATA / "validated" / options.version / "rejected.jsonl") if r["key"] not in keys]
        print(json.dumps(publish({"places": places, "visitor_information": information, "rejected": rejected}, options.new_version, options.version, options.approved_by)["counts"]))


if __name__ == "__main__":
    main()

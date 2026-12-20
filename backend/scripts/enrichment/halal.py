"""Add reviewed halal evidence to a release and write the halal reports.

    python -m scripts.enrichment.halal 2026.12.11 --collection 2026.12.2 [--new-version V --approved-by NAME]

A kebab shop without a statement is a candidate, never a halal place. Candidates live in the
reports and in halal_verification_queries.sql; they get no claim and no tag.
"""

import argparse
import csv
import re
from collections import Counter
from math import cos, hypot, radians

from scripts.enrichment.build_release import DATA, blank_place, publish, read_jsonl
from scripts.enrichment.halal_evidence import ASSESSED, CLAIMS, FROM_COLLECTION, HALAL_TAG, NEW_PLACES, OTHER_LEADS, READ_ON, SOURCES
from scripts.enrichment.quality import load

REPORTS = DATA.parent / "reports" / "halal"
FOOD = {"restaurant", "cafe", "bar", "pub", "fast_food", "bakery", "local_specialty_shop"}
# Also used, word for word, in halal_verification_queries.sql.
WORDS = re.compile(r"keba[bp]|d[oö]ner|shawarma|shoarma|shaorma|turkish|turk|turc|istanbul|anatolia|falafel|\barab\b|egyptian|lebanese|syrian|palestinian|iraqi", re.I)
CLASSES = ("certified_halal", "business_confirmed", "partial", "third_party_reported", "community_reported", "conflicting", "explicit_negative", "potential_candidate", "unknown")
AREAS = {"Porta Nuova": (45.0622, 7.6785), "Porta Susa": (45.0719, 7.6655), "San Salvario": (45.0555, 7.6815), "Centro": (45.0705, 7.6855), "Aurora": (45.0825, 7.6925), "Porta Palazzo": (45.0775, 7.6840)}


def classify(kinds: set[str], candidate: bool = False) -> str:
    """The strongest supported class. A yes and a no together are a conflict, and a limited offer is never a full one."""

    positive = kinds - {"negative", "none"}
    if positive and "negative" in kinds:
        return "conflicting"
    for kind, result in (("negative", "explicit_negative"), ("business_partial", "partial"), ("certificate", "certified_halal"), ("business", "business_confirmed"),
                         ("third_party_partial", "partial"), ("third_party", "third_party_reported"), ("community", "community_reported")):
        if kind in kinds:
            return result
    return "potential_candidate" if candidate else "unknown"


def matched_words(place: dict) -> list[str]:
    """Discovery only: says where to look, not that the food is halal."""

    cuisine = " ".join(c["claim_value"] for c in place["claims"] if c["claim_type"] == "cuisine")
    text = " ".join(filter(None, (place["name"], place["description"], cuisine)))
    return sorted({m.lower() for m in WORDS.findall(text)}) if place["category"] in FOOD else []


def area(latitude: float, longitude: float) -> str:
    distance = lambda point: hypot(point[0] - latitude, (point[1] - longitude) * cos(radians(45.07))) * 111_200  # noqa: E731
    name = min(AREAS, key=lambda key: distance(AREAS[key]))
    return name if distance(AREAS[name]) <= 900 else "other part of Turin"


def apply(places: list[dict], collection: dict[str, dict]) -> list[dict]:
    """Add new places and claims. Nothing that is already recorded changes or disappears."""

    by_key = {place["key"]: place for place in places}
    for key, values in FROM_COLLECTION.items():
        if key not in by_key:
            by_key[key] = {**collection[key], **values}
            by_key[key]["claims"].append({"claim_type": "website", "claim_value": values["website"], "status": "business_confirmed", "source": "official_website", "source_ref": values["website"],
                                          "source_url": values["website"], "evidence_excerpt": "menu of the restaurant, linked from OpenStreetMap", "observed_at": READ_ON})
    for source_id, page, licence, values, details in NEW_PLACES:
        key = f"official_website:{source_id}"
        if key in by_key:
            continue
        place = by_key[key] = blank_place("official_website", source_id, page, licence, READ_ON, category="fast_food", categories=["fast_food"], **values)
        place["sources"][0]["original_values"] = {"official_page_20261220": {k: values.get(k) for k in ("name", "address", "opening_hours")}}
        shown = {"website": values["website"], "address": values["address"], "opening_hours": values.get("opening_hours"), **details}
        place["claims"] = [{"claim_type": kind, "claim_value": value, "status": "business_confirmed", "source": "official_website", "source_ref": page, "source_url": page,
                            "evidence_excerpt": f"{kind.replace('_', ' ')} shown on the official website", "observed_at": READ_ON} for kind, value in shown.items() if value]
    for key, claims in CLAIMS.items():
        place = by_key[key]
        known = {(c["claim_type"], c["source"], c["source_ref"]) for c in place["claims"]}
        place["claims"] += [{"claim_type": kind, "claim_value": value, "status": status, "source": source, "source_ref": page, "source_url": page, "evidence_excerpt": evidence, "observed_at": READ_ON}
                            for kind, value, status, source, page, evidence in claims if (kind, source, page) not in known]
        if key in HALAL_TAG and "halal" not in place["dietary_options"]:
            place["dietary_options"] = sorted([*place["dietary_options"], "halal"])
    return sorted(by_key.values(), key=lambda place: place["key"])


def write_csv(name: str, rows: list[dict]) -> None:
    REPORTS.mkdir(parents=True, exist_ok=True)
    with (REPORTS / name).open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def coverage(places: list[dict]) -> dict[str, int]:
    claims = [(p, c) for p in places for c in p["claims"] if c["claim_type"] == "diet_halal"]
    status = Counter(c["status"] for _, c in claims)
    claimed = {p["key"] for p, _ in claims}
    return {
        "places in the release": len(places), "places with a halal claim": len(claimed), "halal claims": len(claims),
        **{f"halal claims: {name}": status[name] for name in ("certified", "business_confirmed", "partial", "third_party_reported", "conflicting", "explicitly_negative", "unverified")},
        "places shown by the halal filter": sum("halal" in p["dietary_options"] for p in places),
        "places with a halal menu scope": sum(any(c["claim_type"] == "halal_menu_scope" for c in p["claims"]) for p in places),
        "places with halal evidence and an alcohol statement": sum(p["key"] in claimed and any(c["claim_type"] == "alcohol" for c in p["claims"]) for p in places),
        "kebab, Turkish or similar places by name or cuisine": sum(bool(matched_words(p)) for p in places),
        "of those, without any halal evidence": sum(bool(matched_words(p)) and p["key"] not in claimed for p in places),
    }


def reports(before: list[dict], after: list[dict], collection: dict[str, dict], names: tuple[str, str]) -> dict:
    old, new = {p["key"]: p for p in before}, {p["key"]: p for p in after}
    everything = {**{k: p for k, p in collection.items() if p["city"] == "Torino"}, **new}
    keys = {k for k, p in everything.items() if matched_words(p)} | set(ASSESSED) | set(OTHER_LEADS)
    candidates, evidence, unresolved = [], [], []
    for key in sorted(keys):
        place = everything.get(key)
        name, address, findings = ASSESSED.get(key) or (*OTHER_LEADS.get(key, (place and place["name"], place and place["address"], None))[:2], [])
        words = matched_words(place) if place else []
        result = classify({f["kind"] for f in findings}, bool(words) or key in OTHER_LEADS)
        where = "already in the database" if key in old else "added now" if key in new else "in the full collection, not in the database" if key in collection else "new lead, not in the database"
        note = OTHER_LEADS[key][2] if key in OTHER_LEADS else None
        candidates.append({"key": key, "name": name, "address": address or (place or {}).get("address"), "category": place and place["category"], "nearest_priority_area": area(place["latitude"], place["longitude"]) if place else None,
                           "latitude": place and place["latitude"], "longitude": place and place["longitude"], "website": place and place["website"], "opening_hours": place and place["opening_hours"],
                           "matched_words": "; ".join(words), "where": where, "classification": result, "halal_filter": bool(key in new and "halal" in new[key]["dietary_options"]), "note": note})
        for f in findings:
            evidence.append({"key": key, "name": name, "address": address, "classification": result, "halal_statement_from": f["kind"], "menu_scope": f["scope"], "alcohol": f["alcohol"],
                             "certifier": "none named", "source": f["source"], "source_url": f["url"], "evidence": f["says"], "read_on": READ_ON[:10], "in_database": f["stored"] and key in new})
        if result in {"potential_candidate", "community_reported", "conflicting", "unknown"} or (result in {"third_party_reported", "partial"} and key not in new):
            unresolved.append({"key": key, "name": name, "address": address, "where": where, "classification": result,
                               "what_is_known": note or "; ".join(f["says"] for f in findings) or "Found by cuisine or name only; no source says anything about halal",
                               "what_is_missing": "A statement by the business or a certificate that names its certifier", "alcohol": "; ".join(sorted({f["alcohol"] for f in findings})) or "not stated"})
    for key in ("osm:way/294970304", "osm:node/7042172941"):
        unresolved.append({"key": key, "name": ASSESSED[key][0], "address": ASSESSED[key][1], "where": "in the database", "classification": "alcohol: conflicting",
                           "what_is_known": "The restaurant's own menu lists no alcoholic drink; a directory says that alcohol is served", "what_is_missing": "A direct statement about alcohol", "alcohol": "conflicting"})
    write_csv("halal_discovery_candidates.csv", sorted(candidates, key=lambda r: (CLASSES.index(r["classification"]), r["name"])))
    write_csv("halal_verification_report.csv", sorted(evidence, key=lambda r: (CLASSES.index(r["classification"]), r["name"], r["key"])))
    write_csv("unresolved_halal_candidates.csv", unresolved)
    write_csv("halal_sources.csv", [dict(zip(("source", "address", "type", "access_and_terms", "use"), row, strict=True)) for row in SOURCES])
    first, second = coverage(before), coverage(after)
    write_csv("halal_coverage_before_after.csv", [{"measure": k, names[0]: first[k], names[1]: second[k], "change": second[k] - first[k]} for k in second])
    matched = [k for k in keys if k in everything and matched_words(everything[k])]
    return {"candidates": len(candidates), "kebab_like_before": sum(k in old for k in matched), "kebab_like_collection_only": sum(k not in new for k in matched), "classes": Counter(r["classification"] for r in candidates),
            "classes_in_database": Counter(r["classification"] for r in candidates if r["key"] in new), "where": Counter(r["where"] for r in candidates), "unresolved": len(unresolved), "coverage": {k: [first[k], second[k]] for k in second}}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("version")
    parser.add_argument("--collection", required=True)
    parser.add_argument("--new-version", default="draft")
    parser.add_argument("--approved-by")
    options = parser.parse_args()
    (before, _), (places, information) = load(options.version), load(options.version)
    collection = {p["key"]: p for p in load(options.collection)[0]}
    after = apply(places, collection)
    print(reports(before, after, collection, (options.version, options.new_version)))
    if options.approved_by:
        present = {p["key"] for p in after}
        rejected = [r for r in read_jsonl(DATA / "validated" / options.version / "rejected.jsonl") if r["key"] not in present]
        print(publish({"places": after, "visitor_information": information, "rejected": rejected}, options.new_version, options.version, options.approved_by)["counts"])


if __name__ == "__main__":
    main()

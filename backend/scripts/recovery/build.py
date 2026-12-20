"""Consolidate raw extracts into staging, then finalise an approved dataset.

    python -m scripts.recovery.build stage
    python -m scripts.recovery.build finalize --version 2026.12.1 --approved-by "Name"

`stage` never overwrites review decisions already entered by a person.
"""

import argparse
import csv
import hashlib
import json
from collections import Counter, defaultdict
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path

from app.core.cities import get_city
from app.core.place_catalog import DESTINATION_CATEGORIES, get_category
from scripts.recovery import taxonomy
from scripts.recovery.duplicates import build_groups, completeness, find_pairs
from scripts.recovery.normalize import (
    check_opening_hours, clean_text, looks_like_personal_name, match_key, normalize_address,
    normalize_website, personal_data_findings, security_findings,
)
from scripts.seed_places import SEED_PLACES

ROOT = Path(__file__).resolve().parents[3]
DATA, REPORTS = ROOT / "data", ROOT / "reports" / "database_recovery"
DOCKER, DUMP = "docker_pg16_20260821", "precloud_dump_20260820"
STAGED = f"staged_{DUMP}"
OSM_LICENSE = {"attribution": "OpenStreetMap contributors", "license": "ODbL-1.0"}
TEXT_FIELDS = ("name", "description", "address", "opening_hours", "website", "operator")
COMPARED = (*TEXT_FIELDS, "category", "dietary_options")
DIETS = {
    "diet:halal": "halal", "diet:kosher": "kosher", "diet:vegetarian": "vegetarian",
    "diet:vegan": "vegan", "diet:gluten_free": "gluten_free",
}
OTHER_CLAIMS = (
    ("religion", "religion"), ("denomination", "denomination"), ("mass_times", "service_times"),
    ("service_times", "service_times"), ("wheelchair", "wheelchair"), ("toilets:wheelchair", "wheelchair_toilet"),
)
WORSHIP = {"church", "mosque", "synagogue", "hindu_temple", "buddhist_temple", "gurdwara", "place_of_worship"}
WORSHIP_NAMES = ("chiesa", "basilica", "santuario", "cattedrale", "duomo", "cappella", "moschea", "sinagoga", "parrocchia")
IMAGE_FIELDS = (
    "source", "source_image_id", "image_url", "thumbnail_url", "source_page_url",
    "attribution", "license", "license_url", "is_primary",
)
DATASET_FIELDS = (
    "key", "source", "source_id", "name", "category", "description", "address", "city", "country_code",
    "latitude", "longitude", "price_level", "rating", "dietary_options", "opening_hours", "website",
    "operator", "categories", "sources", "claims", "images",
)
# Flags that need a person, with the suggested answer. Other flags are only counted.
REVIEW_FLAGS = {
    "security_finding": "reject",
    "outside_turin_municipality": "reject",
    "museum_exhibit_not_a_place": "reject",
    "name_suggests_closed_or_former": "approve",  # many are living places, such as "Giardino Ex Fiamca"
    "invalid_coordinates": "reject",
    "unsupported_category": "reject",
    "snapshot_identity_conflict": "approve",
    "worship_name_without_worship_category": "approve",
    "outside_search_area": "approve",
    "only_in_old_snapshot": "approve",
    "previously_rejected_by_reviewer": "approve",
}


def read_jsonl(path: Path) -> list[dict]:
    if not path.exists():
        return []
    with path.open(encoding="utf-8") as handle:
        return [json.loads(line) for line in handle]


def write_jsonl(path: Path, rows: list[dict]) -> str:
    body = "".join(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n" for row in rows).encode("utf-8")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(body)
    return hashlib.sha256(body).hexdigest()


def write_csv(name: str, rows: list[dict]) -> None:
    REPORTS.mkdir(parents=True, exist_ok=True)
    with (REPORTS / name).open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        for row in rows:
            # A leading = + - @ would run as a formula when the file is opened in Excel.
            writer.writerow({k: f"'{v}" if isinstance(v, str) and v[:1] in tuple("=+-@") else v for k, v in row.items()})


def read_csv(name: str) -> list[dict]:
    path = REPORTS / name
    if not path.exists():
        return []
    with path.open(encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


# --- stage -----------------------------------------------------------------


def all_categories(tags: dict[str, str], primary: str) -> list[str]:
    """Every catalogue category supported by the raw tags, primary first."""

    found = [primary]
    for key in ("tourism", "amenity", "leisure", "shop", "historic"):
        if key not in tags:
            continue
        category = get_category({k: v for k, v in tags.items() if k in {key, "religion", "building", "information"}})
        if category and category not in found:
            found.append(category)
    return found


def normalise(row: dict) -> dict:
    website, problem = normalize_website(row["website"])
    return {
        **{field: clean_text(row[field]) for field in ("name", "description", "opening_hours", "operator")},
        "address": normalize_address(row["address"]), "website": website, "website_problem": problem,
        "category": row["category"], "dietary_options": sorted(row["dietary_options"] or []),
        "latitude": row["latitude"], "longitude": row["longitude"], "price_level": row["price_level"],
        "rating": float(row["rating"]) if row["rating"] is not None else None,
    }


def claims_for(source_id: str, options: list[str], tags: dict[str, str], observed: str | None) -> list[dict]:
    """Turn source tags into claims. OSM is crowd-sourced, so a positive tag is a
    third-party report and never a certification."""

    claims: dict[str, dict] = {}

    def add(kind: str, value: str, excerpt: str | None) -> None:
        claims.setdefault(kind, {
            "claim_type": kind, "claim_value": value[:200],
            "status": "explicitly_negative" if value == "no" else "third_party_reported",
            "source": "osm", "source_ref": source_id, "source_url": f"https://www.openstreetmap.org/{source_id}",
            "evidence_excerpt": excerpt, "observed_at": observed,
        })

    for tag, diet in DIETS.items():
        if tags.get(tag):
            add(f"diet_{diet}", tags[tag], f"{tag}={tags[tag]}")
        elif diet in options:
            add(f"diet_{diet}", "yes", None)
    for tag, kind in OTHER_CLAIMS:
        if tags.get(tag):
            add(kind, tags[tag], f"{tag}={tags[tag]}")
    return list(claims.values())


def flags_for(record: dict, tags: dict[str, str], website_problem: str | None) -> set[str]:
    flags = set()
    text = " ".join(str(record[field]) for field in TEXT_FIELDS if record[field])
    name = match_key(record["name"])
    if security_findings(text) or security_findings(json.dumps(tags, ensure_ascii=False)):
        flags.add("security_finding")
    if personal_data_findings(text):
        flags.add("contact_detail_in_text")
    if looks_like_personal_name(record["operator"]):
        flags.add("operator_may_be_private_person")
    if website_problem:
        flags.add(f"website_{website_problem}")
    if (hours := check_opening_hours(record["opening_hours"])) in {"malformed", "comment_only"}:
        flags.add(f"opening_hours_{hours}")
    if "ex" in name.split() or any(key.split(":")[0] in {"disused", "abandoned", "demolished"} for key in tags):
        flags.add("name_suggests_closed_or_former")
    if record["category"] == "historic_site" and name.startswith("sarcofago"):
        flags.add("museum_exhibit_not_a_place")
    if name.startswith(WORSHIP_NAMES) and not WORSHIP & set(record["categories"]) and record["category"] in {"attraction", "monument", "historic_site"}:
        flags.add("worship_name_without_worship_category")
    if (town := record["declared_municipality"]) and town.casefold() not in {"torino", "turin"}:
        flags.add("outside_turin_municipality")
    latitude, longitude = record["latitude"], record["longitude"]
    south, west, north, east = get_city("turin").bounding_box
    if not (-90 <= latitude <= 90 and -180 <= longitude <= 180) or (latitude, longitude) == (0, 0):
        flags.add("invalid_coordinates")
    elif not (south <= latitude <= north and west <= longitude <= east):
        flags.add("outside_search_area")
    if record["category"] not in DESTINATION_CATEGORIES:
        flags.add("unsupported_category")
    return flags


def compare_snapshots(record: dict, new: dict, old: dict) -> list[dict]:
    conflicts = []
    for field in COMPARED:
        if not new[field] or not old[field] or new[field] == old[field]:
            continue
        cosmetic = isinstance(new[field], str) and match_key(new[field]) == match_key(old[field])
        hide = field == "operator"
        conflicts.append({
            "key": record["key"], "name": record["name"], "field": field,
            "docker_2026_08_21": "[withheld: may name a person]" if hide else new[field],
            "dump_2026_08_20": "[withheld: may name a person]" if hide else old[field],
            "severity": "cosmetic" if cosmetic else "identity" if field in {"name", "category"} else "attribute",
            "proposed_value_from": DOCKER,
            "reason": "Collected more recently. Confirm against the live source.",
        })
    return conflicts


def seed_records() -> list[dict]:
    """The two PostgreSQL 18 rows, rebuilt from the seed script that created them."""

    records = []
    for number, seed in enumerate(SEED_PLACES, 1):
        seed_id = f"place/{number}"
        records.append({
            **{field: seed[field] for field in (
                "name", "description", "address", "category", "latitude", "longitude",
                "price_level", "rating", "city", "country_code",
            )},
            "key": f"legacy_seed:{seed_id}", "source": "legacy_seed", "source_id": seed_id,
            "opening_hours": None, "website": None, "operator": None, "declared_municipality": None,
            "dietary_options": sorted(seed["dietary_options"]), "categories": [seed["category"]], "images": [],
            "snapshots": ["seed_places.py"], "has_raw_tags": False, "opening_hours_status": "missing",
            "flags": ["no_source_attribution"],
            "claims": [{
                "claim_type": f"diet_{diet}", "claim_value": "yes", "status": "unverified", "source": "legacy_seed",
                "source_ref": seed_id, "source_url": None, "evidence_excerpt": None, "observed_at": None,
            } for diet in sorted(seed["dietary_options"])],
            "sources": [{
                "source": "legacy_seed", "source_id": seed_id, "source_url": None, "attribution": None,
                "license": None, "source_timestamp": None, "collected_at": None,
                "original_values": {"seed_places.py": {
                    field: seed[field] for field in ("name", "address", "category", "description", "dietary_options")
                }},
            }],
        })
    return records


def stage() -> dict:
    raw = DATA / "raw"
    docker = {row["source_id"]: row for row in read_jsonl(raw / DOCKER / "places.jsonl")}
    dump = {row["source_id"]: row for row in read_jsonl(raw / DUMP / "places.jsonl")}
    staged_rows = sorted(read_jsonl(raw / DUMP / "staged_places.jsonl"), key=lambda row: row["id"])
    if not docker or not dump:
        raise SystemExit("Raw extracts are missing. Run scripts.recovery.extract first.")
    origins = {DOCKER: docker, DUMP: dump, STAGED: {row["source_id"]: row for row in staged_rows}}  # latest run wins
    staged_source = {row["id"]: row["source_id"] for row in staged_rows}
    verdicts = {
        staged_source[decision["staged_place_id"]]: decision["verdict"]
        for decision in read_jsonl(raw / DUMP / "agent_review_decisions.jsonl") if decision["staged_place_id"]
    }
    images = defaultdict(list)
    for image in read_jsonl(raw / DUMP / "place_images.jsonl"):
        images[image["place_source_id"]].append({field: image[field] for field in IMAGE_FIELDS})

    records, conflicts = [], []
    for source_id in sorted(set().union(*origins.values())):
        rows = {name: table[source_id] for name, table in origins.items() if source_id in table}
        snapshots = {name: normalise(row) for name, row in rows.items()}
        first, *others = snapshots.values()
        merged = dict(first)
        for other in others:  # fill gaps only; a populated newer value always stays
            for field in COMPARED:
                merged[field] = merged[field] or other[field]
        website_problem = merged.pop("website_problem")
        payload = rows.get(STAGED, {}).get("source_payload") or {}
        tags, observed = payload.get("tags") or {}, payload.get("_citybuddy_source_timestamp")
        record = {
            **merged, "key": f"osm:{source_id}", "source": "osm", "source_id": source_id,
            "city": "Torino", "country_code": "IT", "declared_municipality": clean_text(tags.get("addr:city")),
            "categories": all_categories(tags, merged["category"]),
            "claims": claims_for(source_id, merged["dietary_options"], tags, observed),
            "sources": [{
                "source": "osm", "source_id": source_id, "source_url": f"https://www.openstreetmap.org/{source_id}",
                **OSM_LICENSE, "source_timestamp": observed,
                "collected_at": max(row["created_at"] for row in rows.values()),
                "original_values": {
                    name: {field: row[field] for field in COMPARED if field != "operator"} for name, row in rows.items()
                },
            }],
            "snapshots": list(snapshots), "has_raw_tags": bool(tags), "images": images[source_id],
            "opening_hours_status": check_opening_hours(merged["opening_hours"]),
        }
        flags = flags_for(record, tags, website_problem)
        if DOCKER in snapshots and DUMP in snapshots:
            found = compare_snapshots(record, snapshots[DOCKER], snapshots[DUMP])
            conflicts += found
            if any(conflict["severity"] == "identity" for conflict in found):
                flags.add("snapshot_identity_conflict")
        if DOCKER not in snapshots:
            flags.add("only_in_old_snapshot")
        if verdicts.get(source_id) == "reject":
            flags.add("previously_rejected_by_reviewer")
        records.append({**record, "flags": sorted(flags)})
    records += seed_records()

    groups = build_groups(records, find_pairs(records, taxonomy.group_of()))
    grouped = {key: group["group_id"] for group in groups for key in group["member_keys"]}
    for record in records:
        record["duplicate_group"] = grouped.get(record["key"])
        record["review_flags"] = sorted(set(record["flags"]) & REVIEW_FLAGS.keys())

    # Text copied from official websites has no licence on record, so it stays out of the dataset.
    evidence = [row for row in read_jsonl(raw / DUMP / "place_evidence.jsonl") if row["source_type"] != "citybuddy_place"]
    for row in evidence:
        row["security_findings"] = security_findings(row["content"])
        row["personal_data_findings"] = personal_data_findings(row["content"])
    write_jsonl(DATA / "staging" / "places.jsonl", records)
    write_jsonl(DATA / "staging" / "quarantined_evidence.jsonl", evidence)
    write_jsonl(DATA / "staging" / "duplicate_groups.jsonl", [{**g, "pairs": [asdict(p) for p in g["pairs"]]} for g in groups])
    write_review_files(records, groups, conflicts)
    coverage = write_reports(records)
    summary = summarise(records, groups, conflicts, evidence, coverage)
    (DATA / "staging" / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    return summary


# --- reports ---------------------------------------------------------------


def write_review_files(records: list[dict], groups: list[dict], conflicts: list[dict]) -> None:
    by_key = {record["key"]: record for record in records}
    write_csv("source_conflicts.csv", conflicts)
    write_csv("duplicate_candidates.csv", [{
        "group_id": group["group_id"], "pair_classification": pair.classification,
        "first_key": a["key"], "first_name": a["name"], "first_category": a["category"], "first_address": a["address"],
        "second_key": b["key"], "second_name": b["name"], "second_category": b["category"], "second_address": b["address"],
        "distance_metres": pair.distance_metres, "name_similarity": pair.name_similarity,
        "address_match": pair.address_match, "same_website": pair.same_website, "same_category": pair.same_category,
        "matching_rule": pair.reason,
    } for group in groups for pair in group["pairs"] for a, b in [(by_key[pair.first], by_key[pair.second])]])

    # Entered decisions survive a rerun, matched on the members and not on the group number.
    previous = {row["member_keys"]: row for row in read_csv("duplicate_review.csv") if row["decision"].strip()}
    review = []
    for group in groups:
        members = [by_key[key] for key in group["member_keys"]]
        member_keys = " | ".join(group["member_keys"])
        old = previous.get(member_keys, {})
        ambiguous = group["classification"] == "ambiguous"
        review.append({
            "group_id": group["group_id"], "classification": group["classification"],
            "decision": old.get("decision", ""), "recommended_decision": "retain" if ambiguous else "merge",
            "canonical_key": old.get("canonical_key") or group["canonical_key"], "reject_keys": old.get("reject_keys", ""),
            "names": " | ".join(dict.fromkeys(m["name"] for m in members)),
            "categories": " | ".join(sorted({m["category"] for m in members})), "member_keys": member_keys,
            "sources": " | ".join(sorted({s for m in members for s in m["snapshots"]})),
            "max_distance_metres": max(p.distance_metres for p in group["pairs"]),
            "min_name_similarity": min(p.name_similarity for p in group["pairs"]),
            "conflicting_fields": ", ".join(group["conflicting_fields"]),
            "reason": group["pairs"][-1 if ambiguous else 0].reason, "reviewer_notes": old.get("reviewer_notes", ""),
        })
    write_csv("duplicate_review.csv", review)

    culture = {key for key, group in taxonomy.group_of().items() if group == "culture_attractions"}
    previous = {row["key"]: row for row in read_csv("record_review.csv") if row["decision"].strip()}
    rows = []
    for record in records:
        if not record["review_flags"]:
            continue
        old = previous.get(record["key"], {})
        advice = {REVIEW_FLAGS[flag] for flag in record["review_flags"]}
        if record["review_flags"] == ["outside_turin_municipality"] and record["category"] in culture:
            advice = {"approve"}  # a landmark such as Stupinigi is a reasonable day trip
        rows.append({
            "key": record["key"], "decision": old.get("decision", ""),
            "recommended_decision": "reject" if "reject" in advice else "approve",
            "flags": ", ".join(record["review_flags"]), "name": record["name"], "category": record["category"],
            "address": record["address"], "declared_municipality": record["declared_municipality"],
            "already_in_docker": DOCKER in record["snapshots"], "source_url": record["sources"][0]["source_url"],
            "reviewer_notes": old.get("reviewer_notes", ""),
        })
    write_csv("record_review.csv", sorted(rows, key=lambda row: (row["flags"], row["name"])))


def write_reports(records: list[dict]) -> list[dict]:
    document = json.dumps(taxonomy.document(), ensure_ascii=False, indent=2)
    (REPORTS / "tourism_taxonomy.json").write_text(document + "\n", encoding="utf-8")
    by_category = defaultdict(list)
    for record in records:
        by_category[record["category"]].append(record)

    coverage = []
    for item in taxonomy.categories():
        if not item["parent_key"]:
            continue
        members = by_category[item["key"]]
        coverage.append({
            "group": item["parent_key"], "category": item["key"], "used_by_application": item["used_by_application"],
            "in_core_scope": item["in_core_scope"], "records": len(members),
            "as_secondary_category": sum(item["key"] in r["categories"][1:] for r in records),
            "in_docker": sum(DOCKER in r["snapshots"] for r in members), "in_old_dump": sum(DUMP in r["snapshots"] for r in members),
            **{f"with_{f}": sum(bool(r[f]) for r in members) for f in ("address", "opening_hours", "website", "images")},
            "gap": "never collected" if not item["used_by_application"] else "collected, none found" if not members else "",
        })
    write_csv("category_coverage_report.csv", coverage)

    scopes = [("ALL", records), *sorted(((c, m) for c, m in by_category.items() if m), key=lambda item: -len(item[1]))]
    missing = []
    for scope, members in scopes:
        for field in ("address", "description", "opening_hours", "website", "operator", "dietary_options", "price_level", "rating", "images"):
            absent = sum(not record[field] for record in members)
            missing.append({"scope": scope, "field": field, "records": len(members), "missing": absent, "missing_percent": round(100 * absent / len(members), 1)})
    write_csv("missing_values_report.csv", missing)

    halal = []
    for record in records:
        base = {"key": record["key"], "name": record["name"], "category": record["category"], "address": record["address"]}
        claims = [c for c in record["claims"] if c["claim_type"] in {"diet_halal", "diet_kosher"}]
        for claim in claims:
            halal.append({
                **base, "claim": claim["claim_type"], "claim_value": claim["claim_value"], "status": claim["status"],
                "source": claim["source"], "source_url": claim["source_url"], "observed_at": claim["observed_at"], "alcohol_availability": "unknown",
                "recommended_action": "Confirm with the business or a certification body before presenting as verified.",
            })
        if "halal" in match_key(f"{record['name']} {record['description'] or ''}") and not any(c["claim_type"] == "diet_halal" for c in claims):
            halal.append({
                **base, "claim": "diet_halal", "claim_value": "not stated", "status": "unverified", "source": "word in name or description",
                "source_url": record["sources"][0]["source_url"], "observed_at": None, "alcohol_availability": "unknown",
                "recommended_action": "Not evidence of halal status. Ask the business.",
            })
    write_csv("halal_verification_report.csv", halal)

    worship = []
    for record in records:
        unclear = "worship_name_without_worship_category" in record["flags"]
        if not unclear and not WORSHIP & set(record["categories"]):
            continue
        claims = {claim["claim_type"]: claim["claim_value"] for claim in record["claims"]}
        worship.append({
            "key": record["key"], "name": record["name"], "all_categories": " | ".join(record["categories"]), "address": record["address"],
            **{kind: claims.get(kind, "unknown") for kind in ("religion", "denomination", "service_times", "wheelchair")},
            "opening_hours": record["opening_hours"] or "unknown", "source_url": record["sources"][0]["source_url"], "needs_category_review": unclear,
        })
    write_csv("worship_verification_report.csv", worship)
    return coverage


def summarise(records: list[dict], groups: list[dict], conflicts: list[dict], evidence: list[dict], coverage: list[dict]) -> dict:
    total, parents = len(records), taxonomy.group_of()

    def count(values) -> dict:
        return dict(Counter(values).most_common())

    def repeated(values) -> list[int]:
        return [n for n in Counter(values).values() if n > 1]

    same_name = repeated((match_key(r["name"]), r["category"]) for r in records)
    certain = [g for g in groups if g["classification"] != "ambiguous"]
    return {
        "total_records": total,
        "records_by_source": count(r["source"] for r in records),
        "snapshot_combinations": count(" + ".join(r["snapshots"]) for r in records),
        "taxonomy_groups": count(parents[r["category"]] for r in records),
        "categories": count(r["category"] for r in records),
        "multi_category_records": sum(len(r["categories"]) > 1 for r in records),
        "with_raw_tags": sum(r["has_raw_tags"] for r in records),
        "flags": count(flag for r in records for flag in r["flags"]),
        "records_needing_review": sum(bool(r["review_flags"]) for r in records),
        "opening_hours": count(r["opening_hours_status"] for r in records),
        "declared_municipalities": count(str(r["declared_municipality"]) for r in records),
        "missing_source_timestamp": sum(not r["sources"][0]["source_timestamp"] for r in records),
        "missing_license": sum(not r["sources"][0]["license"] for r in records),
        "duplicate_source_identifiers": total - len({r["key"] for r in records}),
        "same_name_and_category": {"sets": len(same_name), "records": sum(same_name)},
        "same_name_and_address_sets": len(repeated((match_key(r["name"]), match_key(r["address"])) for r in records if r["address"])),
        "shared_exact_point_sets": len(repeated((r["latitude"], r["longitude"]) for r in records)),
        "duplicate_groups": count(g["classification"] for g in groups),
        "records_in_duplicate_groups": count(g["classification"] for g in groups for _ in g["member_keys"]),
        "estimated_unique_records": total - sum(len(g["member_keys"]) - 1 for g in certain),
        "unique_if_ambiguous_also_merged": total - sum(len(g["member_keys"]) - 1 for g in groups),
        "conflicts": count(f"{c['severity']}:{c['field']}" for c in conflicts),
        "claims": count(f"{c['claim_type']}:{c['status']}" for r in records for c in r["claims"]),
        "images": count(i["license"] for r in records for i in r["images"]),
        "quarantined_evidence": {
            "rows": len(evidence), "with_security_finding": sum(bool(e["security_findings"]) for e in evidence),
            "with_contact_details": sum(bool(e["personal_data_findings"]) for e in evidence),
        },
        "three_or_more_optional_fields": sum(completeness(r) >= 3 for r in records),
        "categories_without_data": [c["category"] for c in coverage if c["gap"]],
    }


# --- finalize --------------------------------------------------------------


def load_decisions(name: str, key: str, assume: str | None) -> dict[str, dict]:
    rows = read_csv(name)
    blank = [row[key] for row in rows if not row["decision"].strip()]
    if blank and assume is None:
        raise SystemExit(f"{name}: {len(blank)} rows still have no decision, for example {blank[0]}.")
    for row in rows:
        row["decision"] = (row["decision"].strip() or assume or "").lower()
        if row["decision"] not in {"approve", "merge", "reject", "retain"}:
            raise SystemExit(f"{name}: unknown decision '{row['decision']}' for {row[key]}.")
    return {row[key]: row for row in rows}


def combine(target: dict, other: dict) -> None:
    """Keep the canonical values, fill their gaps and carry over all evidence."""

    if other["source"] != "legacy_seed":  # its values have no source, so they stay provenance only
        for field in ("address", "description", "opening_hours", "website", "operator"):
            target[field] = target[field] or other[field]
        target["dietary_options"] = sorted({*target["dietary_options"], *other["dietary_options"]})
    target["categories"] += [c for c in other["categories"] if c not in target["categories"]]
    target["sources"] += other["sources"]
    target["claims"] += other["claims"]
    known = {image["source_image_id"] for image in target["images"]}
    has_image = bool(target["images"])
    target["images"] += [
        {**image, "is_primary": image["is_primary"] and not has_image}
        for image in other["images"] if image["source_image_id"] not in known
    ]


def finalize(version: str, approved_by: str, output: Path, assume: str | None = None) -> dict:
    """Apply the human decisions. Refuses to run while any decision is blank."""

    records = {record["key"]: record for record in read_jsonl(DATA / "staging" / "places.jsonl")}
    if assume == "recommended":
        advice = {row["key"]: row["recommended_decision"] for row in read_csv("record_review.csv")}
    record_rows = load_decisions("record_review.csv", "key", "approve" if assume else None)
    rejected = {key for key, row in record_rows.items() if row["decision"] == "reject"}
    if assume == "recommended":
        rejected |= {key for key, value in advice.items() if value == "reject"}
    group_rows = load_decisions("duplicate_review.csv", "group_id", "approve" if assume == "recommended" else assume)
    for group_id, row in group_rows.items():
        decision = row["recommended_decision"] if row["decision"] == "approve" else row["decision"]
        members = row["member_keys"].split(" | ")
        if decision == "reject":
            chosen = {key.strip() for key in row["reject_keys"].split("|") if key.strip()}
            if not chosen or not chosen <= set(members):
                raise SystemExit(f"{group_id}: a reject decision needs valid reject_keys.")
            rejected |= chosen
        elif decision == "merge":
            remaining = [key for key in members if key not in rejected]
            if len(remaining) < 2:
                continue
            if row["canonical_key"] not in remaining:
                raise SystemExit(f"{group_id}: canonical_key is not an accepted member of the group.")
            for key in remaining:
                if key != row["canonical_key"]:
                    combine(records[row["canonical_key"]], records.pop(key))
    kept = [record for key, record in sorted(records.items()) if key not in rejected]
    unsourced = [record["key"] for record in kept if record["source"] == "legacy_seed"]
    if unsourced:
        raise SystemExit(f"{unsourced} have no source attribution. Merge or reject them.")

    files = {
        "places.jsonl": write_jsonl(output / "places.jsonl", [{f: record[f] for f in DATASET_FIELDS} for record in kept]),
        "categories.jsonl": write_jsonl(output / "categories.jsonl", [
            {f: item[f] for f in ("key", "parent_key", "labels", "is_assignable", "in_core_scope")} for item in taxonomy.categories()
        ]),
        "rejected.jsonl": write_jsonl(output / "rejected.jsonl", [{"key": key} for key in sorted(rejected)]),
    }
    manifest = {
        "version": version, "approved_by": approved_by, "approved_at": datetime.now(timezone.utc).isoformat(),
        "test_only": assume is not None, "files": files,
        "counts": {
            "places": len(kept), "rejected": len(rejected), "merged_away": sum(len(r["sources"]) - 1 for r in kept),
            "images": sum(len(r["images"]) for r in kept), "claims": sum(len(r["claims"]) for r in kept),
        },
    }
    (output / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("stage")
    final = commands.add_parser("finalize")
    final.add_argument("--version", required=True)
    final.add_argument("--approved-by", required=True)
    final.add_argument("--output", type=Path)
    final.add_argument(
        "--test-only-assume", choices=("recommended",),
        help="Fill blank decisions with the recommendation. The importer accepts the result only for test databases.",
    )
    arguments = parser.parse_args()
    if arguments.command == "stage":
        result = stage()
    else:
        output = arguments.output or DATA / "validated" / arguments.version
        result = finalize(arguments.version, arguments.approved_by, output, arguments.test_only_assume)
    print(json.dumps(result, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()

"""Reusable data-quality checks with Great Expectations and pandas.

    python -m scripts.enrichment.quality 2026.12.1 [2026.12.2]     # validated releases
    python -m scripts.enrichment.quality staging/2026.12.2         # a staging folder

Critical checks block a release. The others describe known gaps and never block.
A passing check proves that a value is well formed and sourced, not that it is true.
"""

import argparse
import json
import os
import re
from collections import Counter
from datetime import datetime, timezone

os.environ.setdefault("GX_ANALYTICS_ENABLED", "false")  # no usage data leaves this computer

import great_expectations as gx
import pandas as pd
from great_expectations import expectations as gxe

from app.core.place_catalog import DESTINATION_CATEGORIES
from app.core.cities import get_city
from scripts.recovery import taxonomy
from scripts.recovery.build import DATA, DIETS, WORSHIP, read_jsonl
from scripts.recovery.normalize import check_opening_hours, match_key, normalize_website, personal_data_findings, security_findings

PLACEHOLDERS = {"", "n/a", "na", "none", "null", "unknown", "tbd", "test", "-", "?", "address unavailable", "non specificato", "lorem ipsum"}
TEXT = ("name", "description", "address", "opening_hours", "website", "operator")
CLAIM_STATUSES = ["certified", "business_confirmed", "third_party_reported", "partial", "conflicting", "explicitly_negative", "unverified"]
FOOD = {"restaurant", "cafe", "bar", "pub", "fast_food", "bakery", "ice_cream"}
CULTURE = {"museum", "gallery", "theatre", "cinema", "library"}
SERVICES = {"pharmacy", "hospital", "emergency_service"}
SENSITIVE = ("diet_halal", "diet_kosher")
# Great Turin including the airport and Sacra di San Michele.
SOUTH, WEST, NORTH, EAST = 44.8, 7.3, 45.3, 8.0


def is_placeholder(value: object) -> bool:
    return isinstance(value, str) and value.strip().casefold() in PLACEHOLDERS


def age_days(value: str | None, today: datetime) -> float | None:
    return (today - datetime.fromisoformat(value.replace("Z", "+00:00"))).days if value else None


def frames(places: list[dict], information: list[dict]) -> dict[str, pd.DataFrame]:
    """Flatten the nested records into one table per subject."""

    today = datetime.now(timezone.utc)
    cities = {name for name in get_city("turin").search_names}
    place_rows, claim_rows, source_rows, category_rows = [], [], [], []
    for place in places:
        text = " ".join(str(place[field]) for field in TEXT if place[field])
        claims = {claim["claim_type"]: claim for claim in place["claims"]}
        diets = {f"diet_{diet}" for diet in place["dietary_options"]}
        supported = {c["claim_type"] for c in place["claims"] if c["claim_type"].startswith("diet_") and c["claim_value"] != "no"}
        newest = max((s["source_timestamp"] or "" for s in place["sources"]), default="") or None
        place_rows.append({
            **{field: place[field] for field in ("key", "source", "source_id", "category", "country_code", *TEXT)},
            "latitude": place["latitude"], "longitude": place["longitude"],
            "city": place["city"], "city_is_known": place["city"].casefold() in cities,
            "has_placeholder": any(is_placeholder(place[field]) for field in TEXT),
            "repeated_spaces": any(isinstance(place[f], str) and place[f] != " ".join(place[f].split()) for f in TEXT),
            "opening_hours_valid": check_opening_hours(place["opening_hours"]) in {"ok", "missing", "comment_only"},
            "website_valid": not place["website"] or normalize_website(place["website"])[0] == place["website"],
            "security_finding": bool(security_findings(text)), "contact_detail": bool(personal_data_findings(text)),
            "primary_listed_first": place["categories"][0] == place["category"],
            "categories_unique": len(set(place["categories"])) == len(place["categories"]),
            "diets_supported": diets <= supported, "unsupported_diets": ",".join(sorted(diets - supported)),
            "licensed_source": any(s["license"] and s["attribution"] for s in place["sources"]),
            "source_urls": all(s["source_url"] for s in place["sources"] if s["source"] != "legacy_seed"),
            "stated_religion": (claims.get("religion") or {}).get("claim_value"),
            "wheelchair": (claims.get("wheelchair") or {}).get("claim_value"),
            "source_age_days": age_days(newest, today), "is_food": place["category"] in FOOD,
            "is_culture": place["category"] in CULTURE, "is_worship": place["category"] in WORSHIP, "is_service": place["category"] in SERVICES,
            "same_spot": f"{match_key(place['name'])}|{place['category']}|{place['latitude']:.5f}|{place['longitude']:.5f}",
            "rating_valid": place["rating"] is None or 0 <= place["rating"] <= 5,
        })
        for claim in place["claims"]:
            claim_rows.append({
                "place_key": place["key"], **{f: claim.get(f) for f in ("claim_type", "claim_value", "status", "source", "source_ref", "source_url", "verified_by", "observed_at")},
                "identity": "|".join((place["key"], claim["claim_type"], claim["source"], claim["source_ref"])),
                "sensitive": claim["claim_type"] in SENSITIVE,
                "negative_consistent": (claim["claim_value"] == "no") == (claim["status"] == "explicitly_negative") or claim["status"] in {"unverified", "conflicting"},
                "certification_supported": claim["status"] != "certified" or bool(claim.get("verified_by") and claim["source_url"]),
                "confirmation_supported": claim["status"] != "business_confirmed" or claim["source"] == "official_website",
                "security_finding": bool(security_findings(f"{claim['claim_value']} {claim.get('evidence_excerpt') or ''}")),
            })
        source_rows += [{"place_key": place["key"], "identity": f"{s['source']}:{s['source_id']}", **{f: s[f] for f in ("source", "source_url", "license", "attribution", "collected_at")}} for s in place["sources"]]
        category_rows += [{"place_key": place["key"], "category": category} for category in place["categories"]]
    info = pd.DataFrame(information or [], columns=["kind", "title", "category_key", "valid_from", "valid_to", "check_again_after", "source_ref", "source_url"]).astype(object)
    info["period_valid"] = [
        not (row.get("valid_from") and row.get("valid_to")) or row["valid_from"] <= row["valid_to"] for row in information
    ]
    return {
        "places": pd.DataFrame(place_rows), "claims": pd.DataFrame(claim_rows), "sources": pd.DataFrame(source_rows),
        "categories": pd.DataFrame(category_rows), "visitor_information": info,
    }


def suites() -> dict[str, list]:
    """Expectations per table. `meta` names the quality dimension and whether a failure blocks a release."""

    def check(kind, dimension: str, blocking: bool = True, **options):
        return kind(**options, meta={"dimension": dimension, "blocking": blocking})

    def true(column: str, dimension: str, blocking: bool = True, mostly: float = 1):
        return check(gxe.ExpectColumnValuesToBeInSet, dimension, blocking, column=column, value_set=[True], mostly=mostly)

    def false(column: str, dimension: str, blocking: bool = True):
        return check(gxe.ExpectColumnValuesToBeInSet, dimension, blocking, column=column, value_set=[False])

    def filled(column: str, mostly: float, only: str | None = None):
        options = {"row_condition": gx.expectations.row_conditions.Column(only) == True} if only else {}  # noqa: E712
        return check(gxe.ExpectColumnValuesToNotBeNull, "completeness", False, column=column, mostly=mostly, **options)

    assignable = sorted(item["key"] for item in taxonomy.categories() if item["is_assignable"])
    present = [check(gxe.ExpectColumnValuesToNotBeNull, "completeness", column=c) for c in ("key", "source_id", "name", "category", "latitude", "longitude", "city")]
    return {
        "places": [
            *present, false("has_placeholder", "completeness"),
            check(gxe.ExpectColumnValuesToBeUnique, "uniqueness", column="key"),
            check(gxe.ExpectColumnValuesToBeUnique, "uniqueness", column="same_spot"),
            check(gxe.ExpectColumnValuesToBeInSet, "validity", column="category", value_set=sorted(DESTINATION_CATEGORIES)),
            check(gxe.ExpectColumnValuesToBeBetween, "validity", column="latitude", min_value=SOUTH, max_value=NORTH),
            check(gxe.ExpectColumnValuesToBeBetween, "validity", column="longitude", min_value=WEST, max_value=EAST),
            check(gxe.ExpectColumnValuesToBeInSet, "validity", column="country_code", value_set=["IT"]),
            check(gxe.ExpectColumnValueLengthsToBeBetween, "validity", column="name", min_value=1, max_value=200),
            true("website_valid", "validity"), true("rating_valid", "validity"),
            true("opening_hours_valid", "validity", blocking=False),
            true("primary_listed_first", "consistency"), true("categories_unique", "consistency"), true("city_is_known", "consistency"),
            false("repeated_spaces", "consistency"), true("diets_supported", "accuracy and provenance"),
            true("licensed_source", "accuracy and provenance"), true("source_urls", "accuracy and provenance"),
            false("security_finding", "security and privacy"), false("contact_detail", "security and privacy", blocking=False),
            filled("address", 0.5), filled("address", 0.5, "is_food"), filled("address", 0.8, "is_service"),
            filled("opening_hours", 0.5, "is_food"), filled("opening_hours", 0.6, "is_culture"), filled("website", 0.6, "is_culture"),
            filled("stated_religion", 0.95, "is_worship"), filled("wheelchair", 0.25), filled("description", 0.3),
            filled("source_age_days", 0.95),
            check(gxe.ExpectColumnValuesToBeBetween, "timeliness", False, column="source_age_days", min_value=0, max_value=1095, mostly=0.8),
        ],
        "claims": [
            check(gxe.ExpectColumnValuesToBeUnique, "uniqueness", column="identity"),
            check(gxe.ExpectColumnValuesToBeInSet, "validity", column="status", value_set=CLAIM_STATUSES),
            check(gxe.ExpectColumnValueLengthsToBeBetween, "validity", column="claim_value", min_value=1, max_value=200),
            true("negative_consistent", "consistency"), true("certification_supported", "accuracy and provenance"),
            true("confirmation_supported", "accuracy and provenance"), false("security_finding", "security and privacy"),
            check(gxe.ExpectColumnValuesToNotBeNull, "accuracy and provenance", False, column="source_url", mostly=0.95),
            check(gxe.ExpectColumnValuesToNotBeNull, "timeliness", False, column="observed_at", mostly=0.95),
        ],
        "sources": [
            check(gxe.ExpectColumnValuesToBeUnique, "uniqueness", column="identity"),
            check(gxe.ExpectColumnValuesToNotBeNull, "accuracy and provenance", False, column="license", mostly=0.99),
            check(gxe.ExpectColumnValuesToNotBeNull, "timeliness", False, column="collected_at", mostly=0.99),
        ],
        "categories": [
            check(gxe.ExpectColumnValuesToBeInSet, "referential integrity", column="category", value_set=assignable),
            check(gxe.ExpectCompoundColumnsToBeUnique, "uniqueness", column_list=["place_key", "category"]),
        ],
        "visitor_information": [
            check(gxe.ExpectColumnValuesToBeUnique, "uniqueness", column="source_ref"),
            check(gxe.ExpectColumnValuesToNotBeNull, "accuracy and provenance", column="source_url"),
            check(gxe.ExpectColumnValuesToNotBeNull, "timeliness", column="check_again_after"),
            check(gxe.ExpectColumnValuesToBeInSet, "referential integrity", column="category_key", value_set=assignable),
            true("period_valid", "consistency"),
        ],
    }


def validate(places: list[dict], information: list[dict]) -> dict:
    """Run every suite. Returns plain data that can be written as the report."""

    context = gx.get_context(mode="ephemeral")
    context.variables.progress_bars = {"globally": False, "metric_calculations": False}
    source, tables, checks = context.data_sources.add_pandas("torinobuddy"), frames(places, information), []
    for table, expectations in suites().items():
        if tables[table].empty:
            continue
        batch = source.add_dataframe_asset(table).add_batch_definition_whole_dataframe("all").get_batch({"dataframe": tables[table]})
        outcome = batch.validate(gx.ExpectationSuite(name=table, expectations=expectations))
        for item in outcome.results:
            config, result = item.expectation_config, item.result
            options = {k: v for k, v in config.kwargs.items() if k not in {"batch_id", "column", "value_set", "row_condition"}}
            subject = config.kwargs.get("column") or "+".join(config.kwargs.get("column_list", []))
            condition = config.kwargs.get("row_condition")
            checks.append({
                "table": table, "expectation": config.type, "column": subject, "applies_to": _condition(condition), "options": options,
                "dimension": config.meta["dimension"], "blocking": config.meta["blocking"], "success": bool(item.success),
                "checked": result.get("element_count"), "unexpected": result.get("unexpected_count"),
                "unexpected_percent": round(result.get("unexpected_percent") or 0, 2),
                "examples": [str(v)[:80] for v in (result.get("partial_unexpected_list") or [])[:5] if v is not None and not isinstance(v, (bool, dict))],
                "error": (item.exception_info or {}).get("exception_message") if not item.success and not result else None,
            })
    names = [f"{c['table']}.{c['column']} ({c['expectation'].removeprefix('expect_')})" + (f" for {c['applies_to']}" if c["applies_to"] else "") for c in checks]
    return {
        "engine": f"great_expectations {gx.__version__}", "rows": {name: len(table) for name, table in tables.items()},
        "evaluated": len(checks), "passed": sum(c["success"] for c in checks),
        "critical_failures": [n for n, c in zip(names, checks, strict=True) if not c["success"] and c["blocking"]],
        "warnings": [n for n, c in zip(names, checks, strict=True) if not c["success"] and not c["blocking"]], "checks": checks,
    }


def _condition(condition: object) -> str | None:
    found = re.search(r"is_[a-z]+", str(condition)) if condition else None
    return found.group(0) if found else None


def metrics(places: list[dict], information: list[dict]) -> dict[str, float]:
    """Plain counts and percentages, comparable between releases."""

    table, total = frames(places, information)["places"], len(places)
    result: dict[str, float] = {"places": total, "categories in use": table["category"].nunique()}
    for field in ("address", "description", "opening_hours", "website", "operator"):
        result[f"{field} filled, %"] = round(100 * table[field].notna().mean(), 1)
    for group in ("food", "culture", "worship", "service"):
        part = table[table[f"is_{group}"]]
        for field in ("address", "opening_hours", "website"):
            result[f"{group} places: {field} filled, %"] = round(100 * part[field].notna().mean(), 1) if len(part) else 0.0
    result["wheelchair information, places"] = int(table["wheelchair"].notna().sum())
    result["worship places with a stated religion, %"] = round(100 * table[table["is_worship"]]["stated_religion"].notna().mean(), 1)
    result["places with the true municipality, not Torino"] = int((table["city"] != "Torino").sum())
    result["places with a source date, %"] = round(100 * table["source_age_days"].notna().mean(), 1)
    result["median age of the source record, days"] = float(table["source_age_days"].median())
    claims = [(p, c) for p in places for c in p["claims"]]
    result["claims"] = len(claims)
    for status in CLAIM_STATUSES:
        result[f"claims: {status}"] = sum(c["status"] == status for _, c in claims)
    for diet in DIETS.values():
        result[f"places offering {diet}"] = sum(diet in p["dietary_options"] for p in places)
    result["places in more than one category"] = sum(len(p["categories"]) > 1 for p in places)
    result["placeholder values"] = int(table["has_placeholder"].sum())
    result["malformed opening hours"] = int((~table["opening_hours_valid"]).sum())
    result["duplicate keys"] = int(table["key"].duplicated().sum())
    result["images"] = sum(len(p["images"]) for p in places)
    result["dated visitor information"] = len(information)
    return result


def load(name: str) -> tuple[list[dict], list[dict]]:
    folder = DATA / name if name.startswith("staging/") else DATA / "validated" / name
    return read_jsonl(folder / "places.jsonl"), read_jsonl(folder / "visitor_information.jsonl")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("datasets", nargs="+")
    failed = False
    for name in parser.parse_args().datasets:
        outcome = validate(*load(name))
        failed |= bool(outcome["critical_failures"])
        problems = [c for c in outcome["checks"] if not c["success"]]
        print(json.dumps({"dataset": name, **{k: outcome[k] for k in ("evaluated", "passed", "critical_failures", "warnings")}, "problems": problems}, ensure_ascii=False, indent=1))
        print(json.dumps(dict(Counter(c["dimension"] for c in outcome["checks"]))))
    raise SystemExit(failed)


if __name__ == "__main__":
    main()

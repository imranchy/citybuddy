"""Evaluation-ready export and the data-quality reports of one validated release.

    python -m scripts.enrichment.export 2026.12.2 --before 2026.12.1

Writes data/exports/<version>/ (internal, redistributable and evaluation_datasets), a ZIP beside
it, and the tables in reports/data_quality/. Reads files only, never a database.
"""

import argparse
import csv
import hashlib
import json
import shutil
import zipfile
from collections import Counter, defaultdict
from pathlib import Path
from urllib.parse import urlsplit

import pandas as pd

from app.core.place_catalog import DESTINATION_CATEGORIES
from scripts.enrichment import quality
from scripts.recovery.build import DATA, WORSHIP, read_jsonl
from scripts.recovery.normalize import security_findings

BACKEND = Path(__file__).resolve().parents[2]
REPORTS = DATA.parent / "reports" / "data_quality"
GAPS = ("address", "description", "opening_hours", "website")
# Sources whose facts may go into a public dataset. Everything else stays in the internal files.
OPEN_SOURCES = {"osm", "official_website"}
LICENCES = [  # name, address, licence or terms, use in the app, in the public export, note
    ("OpenStreetMap through Overpass", "https://www.openstreetmap.org/copyright", "ODbL 1.0", "yes", "yes", "Credit OpenStreetMap contributors. A public dataset made from it must also use ODbL."),
    ("Wikimedia Commons images", "https://commons.wikimedia.org/", "Per image: CC BY, CC BY-SA, CC0 or public domain", "yes", "links only", "Author and licence are stored for each image."),
    ("Official websites of places", "see websites_and_sources_consulted.csv", "Facts only; no page text is republished", "yes", "facts without quotations", "Short evidence quotations stay in the internal files."),
    ("Turismo Torino e Provincia", "https://turismotorino.org/", "No open licence found", "facts with credit", "no", "Ask for permission before republishing."),
    ("Comunità Ebraica di Torino", "https://torinoebraica.it/", "No open licence found", "facts with credit", "no", "Source of the kosher supervision statements."),
    ("2night", "https://2night.it/", "No open licence found", "one fact with credit", "no", "Third-party article about Da Demir."),
    ("Domani newspaper", "https://www.editorialedomani.it/", "No open licence found", "one fact with credit", "no", "Article about Circolo Arci Jigeenyi that quotes a worker on its halal kitchen."),
    ("GTT timetable file (GTFS)", "https://www.gtt.to.it/", "Non-commercial conditions", "no", "no", "Downloaded for a private cross-check only. Nothing was imported."),
    ("Wikidata", "https://www.wikidata.org/", "CC0", "no", "no", "The interface refused automated requests without contact details. Not bypassed."),
    ("City of Turin open data", "https://aperto.comune.torino.it/", "Per dataset", "no", "no", "Not reachable for automated reading during this task."),
    ("First two sample places", "scripts/seed_places.py", "Project's own", "yes", "no", "Merged into the matching records with their original values."),
]


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_csv(path: Path, rows: list[dict], columns: list[str] | None = None) -> None:
    columns = columns or list(dict.fromkeys(key for row in rows for key in row))
    with path.open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(file, columns, extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            writer.writerow({k: _cell(row.get(k)) for k in columns})


def _cell(value: object) -> object:
    if isinstance(value, (dict, list)):
        return json.dumps(value, ensure_ascii=False)
    # A leading formula sign would run as a formula in a spreadsheet.
    return f"'{value}" if isinstance(value, str) and value[:1] in "=+-@\t" and value[1:2].isalpha() else value


def write_table(folder: Path, name: str, rows: list[dict]) -> None:
    write_csv(folder / f"{name}.csv", rows)
    with (folder / f"{name}.jsonl").open("w", encoding="utf-8", newline="\n") as file:
        file.writelines(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n" for row in rows)
    pd.DataFrame([{k: json.dumps(v, ensure_ascii=False) if isinstance(v, (dict, list)) else v for k, v in row.items()} for row in rows]).to_parquet(folder / f"{name}.parquet", index=False)


def export_tables(places: list[dict], information: list[dict], categories: list[dict], flags: dict[str, set], public: bool) -> dict[str, list[dict]]:
    if public:
        places = [p for p in places if p["source"] in OPEN_SOURCES]
    labels = {item["key"]: item["labels"] for item in categories}
    rows, claims, images, sources = [], [], [], []
    for place in places:
        facts = [c for c in place["claims"] if not public or c["source"] in OPEN_SOURCES]
        grouped = defaultdict(list)
        for claim in facts:
            topic = claim["claim_type"]
            group = "dietary" if topic.startswith(("diet_", "halal", "kosher", "alcohol")) else "religious" if topic in {"religion", "denomination", "service_times", "visiting_rules"} else "accessibility" if topic.startswith("wheelchair") else "other"
            grouped[group].append(f"{topic}={claim['claim_value']} ({claim['status']})")
            claims.append({"place_key": place["key"], "place_name": place["name"], **{k: v for k, v in claim.items() if not (public and k == "evidence_excerpt")}})
        diets = place["dietary_options"]
        if public:
            diets = [d for d in diets if any(c["claim_type"] == f"diet_{d}" for c in facts)]
        rows.append({
            **{k: place[k] for k in ("key", "name", "category", "categories", "description", "address", "city", "country_code", "latitude", "longitude", "opening_hours", "website", "operator", "price_level", "rating")},
            "category_label_en": labels[place["category"]]["en"], "category_label_it": labels[place["category"]]["it"], "dietary_options": diets,
            **{f"{g}_information": grouped[g] for g in ("dietary", "religious", "accessibility")},
            "source_types": sorted({s["source"] for s in place["sources"] if not public or s["source"] in OPEN_SOURCES}),
            "source_urls": [s["source_url"] for s in place["sources"] if s["source_url"] and (not public or s["source"] in OPEN_SOURCES)],
            "source_updated_at": max((s["source_timestamp"] or "" for s in place["sources"]), default="") or None,
            "collected_at": max((s["collected_at"] or "" for s in place["sources"]), default="") or None,
            "quality_flags": sorted(flags.get(place["key"], ())), "known_gaps": [field for field in GAPS if not place[field]],
        })
        images += [{"place_key": place["key"], "place_name": place["name"], **image} for image in place["images"]]
        sources += [{"place_key": place["key"], **{k: s[k] for k in ("source", "source_id", "source_url", "attribution", "license", "source_timestamp", "collected_at")}} for s in place["sources"] if not public or s["source"] in OPEN_SOURCES]
    tables = {"places": rows, "claims": claims, "images": images, "sources": sources, "taxonomy": [{**{k: c.get(k) for k in ("key", "parent_key", "is_assignable", "in_core_scope")}, **{f"label_{lang}": text for lang, text in c["labels"].items()}} for c in categories]}
    if not public:
        tables["visitor_information"] = information
    return tables


def consulted(folder: Path) -> list[dict]:
    rows = []
    for file in sorted(folder.glob("*.jsonl")):
        if "targets" in file.name:
            continue
        for item in read_jsonl(file):
            found = item.get("statements") or item.get("objects") or item.get("business") or []
            rows.append({"url": item["url"], "host": urlsplit(item["url"]).hostname, "researched_for": item.get("name") or item.get("title"), "place_key": item.get("key"),
                         "outcome": item["status"], "reason": item.get("reason"), "pages_read": len(item.get("pages") or []) or int(item["status"] == "read"),
                         "facts_found": len(found), "checked_at": item.get("checked_at") or item.get("collected_at"), "batch": file.stem})
    return rows


def coverage(places: list[dict]) -> Counter:
    return Counter(p["category"] for p in places)


def worship_and_halal(places: list[dict], queue: list[dict]) -> list[dict]:
    leads = {r["key"]: r for r in queue if r["issue"] == "halal_status_unconfirmed"}
    rows = []
    for place in places:
        claims = defaultdict(list)
        for claim in place["claims"]:
            claims[claim["claim_type"]].append(claim)
        halal, about = claims.get("diet_halal", []), place["key"] in leads
        if halal or about or place["category"] in WORSHIP or place["category"] == "prayer_place":
            first = halal[0] if halal else None
            text = lambda topic: "; ".join(c["claim_value"] for c in claims.get(topic, [])) or None  # noqa: E731
            rows.append({
                "key": place["key"], "name": place["name"], "category": place["category"], "address": place["address"], "city": place["city"],
                "halal": first["claim_value"] if first else "unknown" if about else None, "halal_status": first["status"] if first else "unknown" if about else None,
                "halal_menu_scope": text("halal_menu_scope"), "alcohol": text("alcohol"), "halal_source": first["source_url"] if first else leads[place["key"]]["proposed_value"] if about else None,
                "religion": text("religion"), "denomination": text("denomination"), "service_times": text("service_times"), "visiting_rules": text("visiting_rules"),
                "wheelchair": text("wheelchair"), "opening_hours": place["opening_hours"], "website": place["website"],
            })
    return sorted(rows, key=lambda r: (r["halal_status"] is None, r["category"] == "church", r["category"], r["name"]))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("version")
    parser.add_argument("--before", required=True)
    options = parser.parse_args()
    staging, release = DATA / "staging" / options.version, DATA / "validated" / options.version
    places, information = quality.load(options.version)
    old, old_information = quality.load(options.before)
    categories, manifest = read_jsonl(release / "categories.jsonl"), json.loads((release / "manifest.json").read_text(encoding="utf-8"))
    queue, changes, pairs = (read_jsonl(staging / f"{name}.jsonl") for name in ("review_queue", "transformations", "duplicates"))
    flags = defaultdict(set)
    for row in queue:
        flags[row["key"]].add(row["issue"])

    # Reports
    REPORTS.mkdir(parents=True, exist_ok=True)
    first, second = quality.metrics(old, old_information), quality.metrics(places, information)
    write_csv(REPORTS / "dq_metrics_before_after.csv", [{"metric": k, options.before: first[k], options.version: second[k], "change": round(second[k] - first[k], 1)} for k in second])
    before, after = coverage(old), coverage(places)
    details = {item["key"]: item for item in categories}
    rows = []
    for key in sorted(DESTINATION_CATEGORIES, key=lambda k: (details[k]["parent_key"], k)):
        members = [p for p in places if p["category"] == key]
        rows.append({"group": details[key]["parent_key"], "category": key, "label": details[key]["labels"]["en"], options.before: before[key], options.version: after[key], "change": after[key] - before[key],
                     **{f"{field} filled, %": round(100 * sum(bool(p[field]) for p in members) / len(members), 1) if members else None for field in GAPS}})
    write_csv(REPORTS / "category_coverage_before_after.csv", rows)
    outcomes = {options.before: quality.validate(old, old_information), options.version: quality.validate(places, information)}
    (REPORTS / "great_expectations_validation_report.json").write_text(json.dumps({"note": "A passing check proves form and provenance, not that a fact is true.", "releases": outcomes}, ensure_ascii=False, indent=1), encoding="utf-8")
    known = {(p["key"], c["claim_type"], c["source"], c["source_ref"]) for p in old for c in p["claims"]}
    new_claims = [(p, c) for p in places for c in p["claims"] if (p["key"], c["claim_type"], c["source"], c["source_ref"]) not in known]
    existed = {p["key"] for p in old}
    summary = [{"kind": "field changed", "field": r["field"], "key": r["key"], "name": r["name"], "before": r["original_value"], "after": r["corrected_value"], "rule_or_status": r["rule"], "source": r["source"]} for r in changes]
    summary += [{"kind": "claim added", "field": c["claim_type"], "key": p["key"], "name": p["name"], "before": None, "after": c["claim_value"], "rule_or_status": c["status"], "source": c["source_url"]} for p, c in new_claims]
    summary += [{"kind": "place added", "field": p["category"], "key": p["key"], "name": p["name"], "before": None, "after": p["address"], "rule_or_status": p["sources"][0]["license"], "source": p["sources"][0]["source_url"]} for p in places if p["key"] not in existed]
    write_csv(REPORTS / "enrichment_summary.csv", summary)
    write_csv(REPORTS / "duplicate_resolution_report.csv", pairs)
    write_csv(REPORTS / "unresolved_review_queue.csv", sorted(queue, key=lambda r: (r["priority"], r["issue"], r["name"])))
    religious = worship_and_halal(places, queue)
    write_csv(REPORTS / "halal_and_worship_coverage.csv", religious)
    write_csv(REPORTS / "source_and_licensing_manifest.csv", [dict(zip(("source", "address", "licence_or_terms", "used_in_app", "in_public_export", "note"), row, strict=True)) for row in LICENCES])
    web = consulted(DATA / "raw" / "web_20261219")
    write_csv(REPORTS / "websites_and_sources_consulted.csv", web)
    (REPORTS / "final_release_manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=1), encoding="utf-8")

    # Export
    target = DATA / "exports" / options.version
    if target.exists():
        shutil.rmtree(target)
    files = {}
    for audience, public in (("internal", False), ("redistributable", True)):
        (target / audience).mkdir(parents=True)
        for name, table in export_tables(places, information, categories, flags, public).items():
            write_table(target / audience, name, table)
            files[f"{audience}/{name}"] = len(table)
    shutil.copy(REPORTS / "source_and_licensing_manifest.csv", target / "redistributable")
    (target / "redistributable" / "LICENSE_AND_ATTRIBUTION.md").write_text(
        "# Licence and attribution\n\nThis database is derived from OpenStreetMap and is available under the Open Database License (ODbL) 1.0:"
        " https://opendatacommons.org/licenses/odbl/1-0/\n\n© OpenStreetMap contributors. Images are links to Wikimedia Commons; each row names its author and licence."
        "\n\nDietary, religious and accessibility claims carry a status. `third_party_reported` is not a confirmation by the business.\n", encoding="utf-8")
    for source in sorted((BACKEND / "evaluation" / "datasets").rglob("*")):
        if source.is_file():
            copy = target / "evaluation_datasets" / source.relative_to(BACKEND / "evaluation" / "datasets")
            copy.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(source, copy)
    listing = [{"file": f.relative_to(target).as_posix(), "bytes": f.stat().st_size, "sha256": digest(f)} for f in sorted(target.rglob("*")) if f.is_file()]
    unsafe = [f["file"] for f in listing if f["file"].endswith(".csv") and not f["file"].startswith("evaluation") and "postgresql://" in (target / f["file"]).read_text(encoding="utf-8-sig")]
    result = {"release": options.version, "manifest_sha256": digest(release / "manifest.json"), "created_for": "evaluation preparation; nothing has been published", "rows": files,
              "separation": "evaluation_datasets holds existing test questions. They are not tourism facts and were never imported.", "secrets_found": unsafe, "files": listing}
    (target / "evaluation_export_manifest.json").write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
    archive = target.parent / f"torinobuddy-{options.version}.zip"
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as bundle:
        for file in sorted(target.rglob("*")):
            if file.is_file():
                bundle.write(file, file.relative_to(target.parent).as_posix())
    (REPORTS / "evaluation_export_manifest.json").write_text(json.dumps({**result, "archive": archive.name, "archive_sha256": digest(archive)}, ensure_ascii=False, indent=1), encoding="utf-8")

    print(json.dumps({
        "metrics": {k: [first[k], second[k]] for k in second}, "quality": {k: {x: v[x] for x in ("evaluated", "passed", "critical_failures")} for k, v in outcomes.items()},
        "changes": Counter(r["field"] for r in changes), "new_claims": Counter(f"{c['source']}:{c['status']}" for _, c in new_claims), "enriched_existing": len({p["key"] for p, _ in new_claims if p["key"] in existed} | {r["key"] for r in changes}),
        "web": Counter(f"{r['outcome']}" for r in web), "hosts": len({r["host"] for r in web}), "failures": Counter((r["reason"] or "")[:60] for r in web if r["outcome"] == "failed").most_common(8),
        "halal": Counter(r["halal_status"] for r in religious if r["halal_status"]), "worship": {k: [before[k], after[k]] for k in sorted(WORSHIP)}, "queue": Counter((r["priority"], r["issue"]).__str__() for r in queue),
        "groups": {g: [sum(r[v] for r in rows if r["group"] == g) for v in (options.before, options.version)] for g in dict.fromkeys(r["group"] for r in rows)},
        "information": Counter(i["kind"] for i in information), "export_rows": files, "zip_mb": round(archive.stat().st_size / 1e6, 1), "suspicious_text": sum(bool(security_findings(p["name"])) for p in places), "secrets": unsafe,
    }, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()

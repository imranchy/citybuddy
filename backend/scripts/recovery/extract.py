"""Export recovered databases to raw JSONL, read-only and without changing values.

    python -m scripts.recovery.extract --source docker_pg16_20260821=postgresql://... \
        --source precloud_dump_20260820=postgresql://...
"""

import argparse
import hashlib
import json
from pathlib import Path

import psycopg
from psycopg.rows import dict_row

DATA_DIR = Path(__file__).resolve().parents[3] / "data"
TABLES = {
    "places": "SELECT id, name, source, source_id, category, description, address, city, country_code,"
    " ST_Y(location::geometry) AS latitude, ST_X(location::geometry) AS longitude, price_level, rating,"
    " dietary_options, opening_hours, website, operator, created_at FROM places ORDER BY id",
    "place_images": "SELECT i.*, p.source AS place_source, p.source_id AS place_source_id"
    " FROM place_images i JOIN places p ON p.id = i.place_id ORDER BY i.id",
    # Vectors stay in the dump; only their identity is exported.
    "place_evidence": "SELECT e.id, e.place_id, e.source_type, e.source_id, e.source_url, e.content_type,"
    " e.source_fetched_at, e.language, e.title, e.content, e.attribution, e.license, e.fingerprint,"
    " e.embedding_model, vector_dims(e.embedding) AS embedding_dimensions, e.created_at,"
    " p.source AS place_source, p.source_id AS place_source_id"
    " FROM place_evidence e JOIN places p ON p.id = e.place_id ORDER BY e.id",
    "staged_places": "SELECT * FROM staged_places ORDER BY id",
    "staged_place_images": "SELECT * FROM staged_place_images ORDER BY id",
    "validation_issues": "SELECT * FROM validation_issues ORDER BY id",
    "agent_review_decisions": "SELECT * FROM agent_review_decisions ORDER BY id",
    "ingestion_runs": "SELECT * FROM ingestion_runs ORDER BY id",
    "place_facts": "SELECT * FROM place_facts ORDER BY id",
}


def extract(name: str, dsn: str, output: Path) -> dict[str, dict]:
    target = output / name
    target.mkdir(parents=True, exist_ok=True)
    manifest: dict[str, dict] = {}
    with psycopg.connect(dsn, row_factory=dict_row) as connection:
        connection.read_only = True
        for table, query in TABLES.items():
            rows = connection.execute(query).fetchall()
            if not rows:
                manifest[table] = {"rows": 0}
                continue
            body = "".join(
                json.dumps(row, ensure_ascii=False, default=str, sort_keys=True) + "\n" for row in rows
            ).encode("utf-8")
            (target / f"{table}.jsonl").write_bytes(body)
            manifest[table] = {"rows": len(rows), "sha256": hashlib.sha256(body).hexdigest()}
    (target / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", action="append", required=True, metavar="NAME=DSN")
    parser.add_argument("--output", type=Path, default=DATA_DIR / "raw")
    arguments = parser.parse_args()
    for item in arguments.source:
        name, _, dsn = item.partition("=")
        manifest = extract(name, dsn, arguments.output)
        print(name, {table: entry["rows"] for table, entry in manifest.items()})


if __name__ == "__main__":
    main()

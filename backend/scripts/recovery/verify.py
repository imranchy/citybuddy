"""Compare databases by logical content. Read-only; row ids and timestamps of creation are ignored.

    python -m scripts.recovery.verify FIRST_ENV_VARIABLE [SECOND_ENV_VARIABLE]

Each argument names an environment variable that holds a connection string.
Exits with 1 when integrity fails or the two databases differ.
"""

import argparse
import hashlib
import json
import os

import psycopg

PLACE = "p.source || ':' || p.source_id"
# Text output of each logical row; the same on PostgreSQL 16 and 18.
CONTENT = {
    "places": f"SELECT jsonb_build_array({PLACE}, p.name, p.category, p.description, p.address, p.city, p.country_code,"
    " round(ST_Y(p.location::geometry)::numeric, 7), round(ST_X(p.location::geometry)::numeric, 7), p.price_level, p.rating,"
    " (SELECT to_jsonb(array_agg(o ORDER BY o COLLATE \"C\")) FROM unnest(p.dietary_options) o), p.opening_hours, p.website, p.operator)::text FROM places p",
    "tourism_categories": "SELECT jsonb_build_array(key, parent_key, labels, is_assignable, in_core_scope)::text FROM tourism_categories",
    "place_categories": f"SELECT jsonb_build_array({PLACE}, c.category_key, c.is_primary)::text FROM place_categories c JOIN places p ON p.id = c.place_id",
    "place_sources": f"SELECT jsonb_build_array({PLACE}, s.source, s.source_id, s.source_url, s.attribution, s.license,"
    " s.source_timestamp AT TIME ZONE 'UTC', s.original_values)::text FROM place_sources s JOIN places p ON p.id = s.place_id",
    "place_claims": f"SELECT jsonb_build_array({PLACE}, c.claim_type, c.claim_value, c.status, c.source, c.source_ref, c.source_url, c.evidence_excerpt, c.verified_by)::text"
    " FROM place_claims c JOIN places p ON p.id = c.place_id",
    "place_images": f"SELECT jsonb_build_array({PLACE}, i.source, i.source_image_id, i.image_url, i.attribution, i.license, i.is_primary)::text"
    " FROM place_images i JOIN places p ON p.id = i.place_id",
    "visitor_information": f"SELECT jsonb_build_array({PLACE}, v.kind, v.title, v.category_key, v.details, v.valid_from, v.valid_to, v.check_again_after,"
    " v.source, v.source_ref, v.source_url, v.attribution)::text FROM visitor_information v LEFT JOIN places p ON p.id = v.place_id",
}
MUST_BE_ZERO = {
    "duplicate_source_ids": "SELECT count(*) FROM (SELECT 1 FROM places GROUP BY source, source_id HAVING count(*) > 1) d",
    "places_without_primary_category": "SELECT count(*) FROM places p WHERE NOT EXISTS"
    " (SELECT 1 FROM place_categories c WHERE c.place_id = p.id AND c.is_primary AND c.category_key = p.category)",
    "places_without_licensed_source": "SELECT count(*) FROM places p WHERE NOT EXISTS"
    " (SELECT 1 FROM place_sources s WHERE s.place_id = p.id AND s.license IS NOT NULL AND s.attribution IS NOT NULL)",
    "orphans": "SELECT (SELECT count(*) FROM place_sources c LEFT JOIN places p ON p.id = c.place_id WHERE p.id IS NULL)"
    " + (SELECT count(*) FROM place_claims c LEFT JOIN places p ON p.id = c.place_id WHERE p.id IS NULL)"
    " + (SELECT count(*) FROM place_images c LEFT JOIN places p ON p.id = c.place_id WHERE p.id IS NULL)",
    "several_primary_images": "SELECT count(*) FROM (SELECT 1 FROM place_images WHERE is_primary GROUP BY place_id HAVING count(*) > 1) d",
    "certified_without_verifier": "SELECT count(*) FROM place_claims WHERE status = 'certified' AND verified_by IS NULL",
    "invalid_coordinates": "SELECT count(*) FROM places WHERE NOT ST_Covers(ST_MakeEnvelope(7.3, 44.8, 8.0, 45.3, 4326), location::geometry)",
    "information_without_source_or_end": "SELECT count(*) FROM visitor_information WHERE source_url IS NULL OR check_again_after IS NULL OR valid_to < valid_from",
    "unsafe_websites": "SELECT count(*) FROM places WHERE website IS NOT NULL AND website !~* '^https?://'",
}
CENTRE = "ST_SetSRID(ST_MakePoint(7.6858, 45.0714), 4326)::geography"  # Piazza Castello
SAMPLES = {
    "categories": "SELECT category, count(*) FROM places GROUP BY 1 ORDER BY 1",
    "within_1km_of_piazza_castello": f"SELECT category, count(*) FROM places WHERE ST_DWithin(location, {CENTRE}, 1000) GROUP BY 1 ORDER BY 1",
    "ten_nearest_museums": f"SELECT source_id, round(ST_Distance(location, {CENTRE})::numeric, 0)::int FROM places"
    f" WHERE category = 'museum' ORDER BY ST_Distance(location, {CENTRE}), source_id LIMIT 10",
    "vegetarian_restaurants": "SELECT count(*) FROM places WHERE city = 'Torino' AND category = 'restaurant' AND 'vegetarian' = ANY(dietary_options)",
    "halal_claims": "SELECT status, count(*) FROM place_claims WHERE claim_type = 'diet_halal' GROUP BY 1 ORDER BY 1",
}


def snapshot(dsn: str) -> dict:
    """Logical fingerprint of one database."""

    with psycopg.connect(dsn.replace("postgresql+psycopg://", "postgresql://", 1)) as connection:
        connection.read_only = True
        result: dict = {"counts": {}, "checksums": {}}
        for name, query in CONTENT.items():
            rows = sorted(row[0] for row in connection.execute(query))
            result["counts"][name] = len(rows)
            result["checksums"][name] = hashlib.sha256("\n".join(rows).encode("utf-8")).hexdigest()
        result["integrity"] = {name: connection.execute(query).fetchone()[0] for name, query in MUST_BE_ZERO.items()}
        result["samples"] = {name: [list(row) for row in connection.execute(query)] for name, query in SAMPLES.items()}
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("variables", nargs="+")
    results = [snapshot(os.environ[name]) for name in parser.parse_args().variables]
    differences = [part for part in results[0] if any(other[part] != results[0][part] for other in results[1:])]
    failures = [name for result in results for name, value in result["integrity"].items() if value]
    print(json.dumps({"databases": len(results), "counts": results[0]["counts"], "integrity_failures": failures, "differences": differences}, indent=1))
    raise SystemExit(bool(differences or failures))


if __name__ == "__main__":
    main()

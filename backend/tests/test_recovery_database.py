"""Importer behaviour on a real, disposable and migrated database.

Set RECOVERY_TEST_DATABASE_URL to a database whose name starts with tb_test_.
Every test rolls back.
"""

import copy
import os
import unittest

import psycopg
from psycopg.conninfo import conninfo_to_dict

from scripts.recovery import importer, taxonomy

DSN = os.environ.get("RECOVERY_TEST_DATABASE_URL", "")


def place(source_id: str, **values) -> dict:
    name = values.get("name", "Test Place")
    return {
        "key": f"osm:{source_id}", "source": "osm", "source_id": source_id, "name": name, "category": "restaurant",
        "description": None, "address": None, "city": "Torino", "country_code": "IT", "latitude": 45.07, "longitude": 7.68,
        "price_level": None, "rating": None, "dietary_options": [], "opening_hours": None, "website": None, "operator": None,
        "categories": ["restaurant"], "images": [],
        "claims": [{"claim_type": "diet_halal", "claim_value": "yes", "status": "third_party_reported", "source": "osm",
                    "source_ref": source_id, "source_url": None, "evidence_excerpt": None, "observed_at": None}],
        "sources": [{"source": "osm", "source_id": source_id, "source_url": None, "attribution": "OpenStreetMap contributors",
                     "license": "ODbL-1.0", "source_timestamp": None, "collected_at": None, "original_values": {"raw": {"name": name}}}],
        **values,
    }


@unittest.skipUnless(DSN, "RECOVERY_TEST_DATABASE_URL is not set")
class ImporterTests(unittest.TestCase):
    def setUp(self) -> None:
        self.assertTrue(conninfo_to_dict(DSN)["dbname"].startswith("tb_test_"))
        self.connection = psycopg.connect(DSN)
        self.addCleanup(self.connection.close)
        self.addCleanup(self.connection.rollback)

    def run_import(self, *places: dict, version: str = "unit.1", rejected: tuple = (), deletes: bool = False) -> dict:
        data = {"places": list(places), "categories": taxonomy.categories(), "rejected": [{"key": key} for key in rejected]}
        return importer.import_release(self.connection, {"version": version}, data, version, "unit test", deletes)

    def value(self, query: str, *parameters):
        return self.connection.execute(query, parameters).fetchone()[0]

    def test_second_import_changes_nothing(self) -> None:
        self.assertGreater(self.run_import(place("node/t1"))["total_changes"], 0)
        self.assertEqual(self.run_import(place("node/t1"))["total_changes"], 0)

    def test_changed_content_needs_a_new_version(self) -> None:
        self.run_import(place("node/t1"))
        data = {"places": [], "categories": [], "rejected": []}
        with self.assertRaises(importer.ImportRefused):
            importer.import_release(self.connection, {"version": "unit.1"}, data, "other content", "unit test")

    def test_gaps_are_filled_but_manual_edits_are_kept(self) -> None:
        self.run_import(place("node/t1"))
        self.connection.execute("UPDATE places SET name = 'Corrected by hand' WHERE source_id = 'node/t1'")
        result = self.run_import(place("node/t1", website="https://example.org"), version="unit.2")
        self.assertEqual(result["protected_values"], [{"key": "osm:node/t1", "field": "name"}])
        self.assertEqual(self.value("SELECT name || website FROM places WHERE source_id = 'node/t1'"), "Corrected by handhttps://example.org")

    def test_corrections_replace_known_values_and_the_old_category(self) -> None:
        self.run_import(place("node/t1", category="bar", categories=["bar"]))
        source = {**place("node/t1")["sources"][0], "original_values": {"old": {"category": "bar", "city": "Torino"}, "note": "plain text"}}
        corrected = place("node/t1", category="cafe", categories=["cafe"], city="Collegno", sources=[source])
        # One transaction has one clock; make the first release visibly older.
        self.connection.execute("UPDATE dataset_releases SET applied_at = applied_at - interval '1 hour' WHERE version = 'unit.1'")
        self.run_import(corrected, version="unit.2")
        self.assertEqual(self.run_import(corrected, version="unit.2")["total_changes"], 0)
        row = "SELECT p.category || p.city || string_agg(c.category_key || c.is_primary, ',') FROM places p JOIN place_categories c ON c.place_id = p.id WHERE source_id = 'node/t1' GROUP BY p.id"
        self.assertEqual(self.value(row), "cafeCollegnocafetrue")
        importer.rollback_release(self.connection, "unit.2")
        self.assertEqual(self.value(row), "barTorinobartrue")

    def test_dated_information_is_linked_repeatable_and_reversible(self) -> None:
        item = {"kind": "price", "title": "Ticket", "category_key": "museum", "place_key": "osm:node/t1", "details": {"adult": "5 EUR"},
                "valid_from": None, "valid_to": None, "check_again_after": "2027-03-01", "source": "official_website", "source_ref": "unit",
                "source_url": "https://example.org/", "attribution": "Unit", "collected_at": "2026-12-19T00:00:00+00:00"}
        data = {"places": [place("node/t1")], "categories": taxonomy.categories(), "rejected": [], "visitor_information": [item]}
        for expected in (True, False):
            result = importer.import_release(self.connection, {"version": "unit.1"}, copy.deepcopy(data), "unit.1", "unit test")
            self.assertEqual(result["total_changes"] > 0, expected)
        linked = "SELECT count(*) FROM visitor_information v JOIN places p ON p.id = v.place_id WHERE v.source_ref = 'unit' AND p.source_id = 'node/t1'"
        self.assertEqual(self.value(linked), 1)
        importer.rollback_release(self.connection, "unit.1")
        self.assertEqual(self.value(linked), 0)

    def test_missing_values_never_erase_stored_ones(self) -> None:
        self.run_import(place("node/t1", opening_hours="Mo-Su 10:00-12:00"))
        self.run_import(place("node/t1"), version="unit.2")
        self.assertEqual(self.value("SELECT opening_hours FROM places WHERE source_id = 'node/t1'"), "Mo-Su 10:00-12:00")

    def test_verified_claim_survives_an_import(self) -> None:
        self.run_import(place("node/t1"))
        self.connection.execute("UPDATE place_claims SET status = 'certified', verified_by = 'Person' WHERE source_ref = 'node/t1'")
        self.run_import(place("node/t1"), version="unit.2")
        self.assertEqual(self.value("SELECT status FROM place_claims WHERE source_ref = 'node/t1'"), "certified")

    def test_merge_deletes_only_with_permission_and_without_evidence(self) -> None:
        self.run_import(place("node/t1"), place("node/t2"))
        merged = place("node/t1")
        merged["sources"] += copy.deepcopy(place("node/t2")["sources"])
        count = "SELECT count(*) FROM places WHERE source_id = 'node/t2'"
        self.assertEqual(len(self.run_import(merged, version="unit.2")["skipped_deletions"]), 1)
        self.assertEqual(self.value(count), 1)
        self.connection.execute(
            "INSERT INTO place_facts (place_id, fact_type, value, source_type, source_url, evidence_excerpt, fingerprint, extractor_model, review_status)"
            " SELECT id, 'x', 'y', 'official_site', 'https://example.org', 'z', 'f', 'none', 'approved' FROM places WHERE source_id = 'node/t2'")
        self.assertEqual(len(self.run_import(merged, version="unit.3", deletes=True)["skipped_deletions"]), 1)
        self.connection.execute("DELETE FROM place_facts")
        self.run_import(merged, version="unit.4", deletes=True)
        self.assertEqual(self.value(count), 0)
        self.assertEqual(self.value("SELECT p.source_id FROM place_sources s JOIN places p ON p.id = s.place_id WHERE s.source_id = 'node/t2'"), "node/t1")

    def test_rollback_restores_rows_and_refuses_after_later_edits(self) -> None:
        self.run_import(place("node/t1"), place("node/t2"))
        snapshot = "SELECT md5(string_agg(to_jsonb(p)::text, '' ORDER BY id)) FROM places p"
        before = self.value(snapshot)
        self.run_import(place("node/t1", website="https://example.org"), version="unit.2", rejected=("osm:node/t2",), deletes=True)
        self.assertNotEqual(self.value(snapshot), before)
        self.connection.execute("UPDATE dataset_releases SET applied_at = now() + interval '1 minute' WHERE version = 'unit.2'")
        importer.rollback_release(self.connection, "unit.2")
        self.assertEqual(self.value(snapshot), before)
        self.connection.execute("UPDATE places SET name = 'Edited' WHERE source_id = 'node/t1'")
        with self.assertRaises(importer.ImportRefused):
            importer.rollback_release(self.connection, "unit.1")

    def test_hostile_text_is_stored_as_text(self) -> None:
        self.run_import(place("node/t1", name="x'); DROP TABLE places;--"))
        self.assertEqual(self.value("SELECT name FROM places WHERE source_id = 'node/t1'"), "x'); DROP TABLE places;--")

    def test_database_rejects_unknown_category_and_status(self) -> None:
        bad = place("node/t1")
        bad["claims"][0]["status"] = "probably"
        with self.assertRaises(psycopg.errors.CheckViolation):
            self.run_import(bad)


if __name__ == "__main__":
    unittest.main()

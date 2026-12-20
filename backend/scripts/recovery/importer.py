"""Import an approved dataset release into one database, in a single transaction.

The connection string is read from the environment variable IMPORT_DATABASE_URL, so a
password never appears on the command line and the application database is never a
silent default.

    python -m scripts.recovery.importer DATASET_DIR                      # dry run
    python -m scripts.recovery.importer DATASET_DIR --approval FILE --apply
    python -m scripts.recovery.importer --rollback VERSION --apply

A dry run performs the whole import and then rolls it back, so its numbers are exact.
Run it again with the same release and it changes nothing.
"""

import argparse
import hashlib
import json
import os
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path
from typing import Any

import psycopg
from psycopg import sql
from psycopg.conninfo import conninfo_to_dict
from psycopg.rows import tuple_row
from psycopg.types.json import Jsonb

from app.core.ingestion import validate_place_candidate
from app.core.place_catalog import DESTINATION_CATEGORIES

# A place needs a stable identity: an OSM object, or a page of the business or the tourism board.
PLACE_SOURCES = {"osm", "official_website", "turismo_torino"}
NO_ADDRESS = "Address unavailable"  # places.address is NOT NULL; the application knows this placeholder
TEST_DATABASE_PREFIX = "tb_test_"
PLACE_TEXT = ("name", "category", "description", "address", "opening_hours", "website", "operator", "city")
IDENTITY = {
    "places": ("id",), "place_sources": ("id",), "place_claims": ("id",), "place_images": ("id",),
    "place_categories": ("place_id", "category_key"), "visitor_information": ("id",),
}
CHILD_KEYS = {
    "place_sources": ("source", "source_id"),
    "place_claims": ("place_id", "claim_type", "source", "source_ref"),
    "place_images": ("place_id", "source", "source_image_id"),
    "place_categories": ("place_id", "category_key"),
}


class ImportRefused(Exception):
    """The import is unsafe or not approved. Nothing was changed."""


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_release(directory: Path) -> tuple[dict, dict[str, list[dict]]]:
    manifest = json.loads((directory / "manifest.json").read_text(encoding="utf-8"))
    data = {}
    for name, digest in manifest["files"].items():
        if sha256(directory / name) != digest:
            raise ImportRefused(f"{name} does not match the manifest. The dataset was changed after approval.")
        with (directory / name).open(encoding="utf-8") as handle:
            data[name.removesuffix(".jsonl")] = [json.loads(line) for line in handle]
    errors = []
    for place in data["places"]:
        if place["source"] not in PLACE_SOURCES:
            errors.append(f"{place['key']}: unknown source")
        errors += [f"{place['key']}: {f.message}" for f in validate_place_candidate(place) if f.severity == "error" and f.code != "unsupported_source"]
        if place["website"] and not place["website"].startswith(("http://", "https://")):
            errors.append(f"{place['key']}: unsafe website")
        if place["categories"][0] != place["category"]:
            errors.append(f"{place['key']}: primary category is not listed first")
    if errors:
        raise ImportRefused(f"{len(errors)} invalid records, for example: {errors[:3]}")
    return manifest, data


def check_approval(manifest_path: Path, approval_path: Path | None, database: str) -> dict:
    """A person signs one release for one database. The signature covers the exact file content."""

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    is_test = database.startswith(TEST_DATABASE_PREFIX)
    if manifest["test_only"] and not is_test:
        raise ImportRefused("This release contains assumed decisions and may only enter a test database.")
    if approval_path is None:
        if is_test:
            return {"approved_by": "automated test"}
        raise ImportRefused("--apply needs --approval FILE for this database.")
    approval = json.loads(approval_path.read_text(encoding="utf-8"))
    expected = {"version": manifest["version"], "manifest_sha256": sha256(manifest_path), "database": database}
    wrong = [key for key, value in expected.items() if approval.get(key) != value]
    if wrong or not approval.get("approved_by"):
        raise ImportRefused(f"The approval file does not match this release and database: {wrong or ['approved_by']}")
    return approval


def same(current: Any, new: Any) -> bool:
    if current == new:
        return True
    if isinstance(current, list) and isinstance(new, list):  # dietary options have no order
        return sorted(current) == sorted(new)
    if isinstance(current, str) and isinstance(new, str) and current[4:5] == "-" and "T" in current:
        try:
            return datetime.fromisoformat(current) == datetime.fromisoformat(new)
        except ValueError:
            return False
    return False


class Writer:
    """Writes rows and records the before and after image of every change."""

    def __init__(self, connection: psycopg.Connection, version: str) -> None:
        self.connection, self.version = connection, version
        self.counts: Counter[str] = Counter()
        self.log: list[tuple] = []

    def _record(self, table: str, key: str, action: str, before: dict | None, after: dict | None) -> None:
        row = after or before or {}
        self.counts[f"{table}.{action}"] += 1
        self.log.append((
            self.version, table, row[IDENTITY[table][0]], key, action,
            Jsonb(before) if before else None, Jsonb(after) if after else None,
        ))

    def insert(self, table: str, key: str, values: dict[str, Any], location: tuple[float, float] | None = None) -> dict:
        columns = [sql.Identifier(c) for c in values]
        holders = [sql.Placeholder()] * len(values)
        parameters = [Jsonb(v) if isinstance(v, dict) else v for v in values.values()]
        if location:
            columns.append(sql.Identifier("location"))
            holders.append(sql.SQL("ST_SetSRID(ST_MakePoint(%s, %s), 4326)::geography"))
            parameters += [location[1], location[0]]
        row = self.connection.execute(sql.SQL("INSERT INTO {t} AS t ({c}) VALUES ({v}) RETURNING to_jsonb(t)").format(
            t=sql.Identifier(table), c=sql.SQL(", ").join(columns), v=sql.SQL(", ").join(holders),
        ), parameters).fetchone()[0]
        self._record(table, key, "insert", None, row)
        return row

    def update(self, table: str, key: str, before: dict, changes: dict[str, Any], location: tuple[float, float] | None = None) -> dict:
        assignments = [sql.SQL("{} = %s").format(sql.Identifier(c)) for c in changes]
        parameters = [Jsonb(v) if isinstance(v, dict) else v for v in changes.values()]
        if location:
            assignments.append(sql.SQL("location = ST_SetSRID(ST_MakePoint(%s, %s), 4326)::geography"))
            parameters += [location[1], location[0]]
        row = self.connection.execute(sql.SQL("UPDATE {t} AS t SET {s} WHERE {w} RETURNING to_jsonb(t)").format(
            t=sql.Identifier(table),
            s=sql.SQL(", ").join(assignments), w=_where(table),
        ), [*parameters, *_identity(table, before)]).fetchone()[0]
        self._record(table, key, "update", before, row)
        return row

    def delete(self, table: str, key: str, before: dict) -> None:
        self.connection.execute(
            sql.SQL("DELETE FROM {} AS t WHERE {}").format(sql.Identifier(table), _where(table)), _identity(table, before)
        )
        self._record(table, key, "delete", before, None)

    def flush(self) -> None:
        with self.connection.cursor() as cursor:
            cursor.executemany(
                "INSERT INTO data_change_log (release_version, table_name, row_id, logical_key, action, before, after)"
                " VALUES (%s, %s, %s, %s, %s, %s, %s)", self.log,
            )
        self.log.clear()


def _where(table: str) -> sql.Composed:
    return sql.SQL(" AND ").join(sql.SQL("t.{} = %s").format(sql.Identifier(c)) for c in IDENTITY[table])


def _identity(table: str, row: dict) -> list:
    return [row[column] for column in IDENTITY[table]]


def _rows(connection: psycopg.Connection, table: str) -> list[dict]:
    return [row for (row,) in connection.execute(sql.SQL("SELECT to_jsonb(t) FROM {} AS t").format(sql.Identifier(table)))]


def import_release(connection: psycopg.Connection, manifest: dict, data: dict[str, list[dict]], digest: str,
                   approved_by: str, allow_deletes: bool = False) -> dict:
    """Write one release. The caller owns the transaction and decides on commit."""

    connection.execute("SET LOCAL lock_timeout = '10s'")
    connection.execute("SET LOCAL TIME ZONE 'UTC'")
    if connection.execute("SELECT to_regclass('dataset_releases')").fetchone()[0] is None:
        raise ImportRefused("The canonical tables do not exist. Apply the approved migrations first.")
    connection.execute("SELECT pg_advisory_xact_lock(hashtext('torinobuddy-dataset-import'))")
    version = manifest["version"]
    release = connection.execute("SELECT manifest_sha256, status FROM dataset_releases WHERE version = %s", [version]).fetchone()
    if release and (release[0] != digest or release[1] != "applied"):
        raise ImportRefused(f"Release {version} already exists with other content or was rolled back. Use a new version.")
    if not release:
        connection.execute(
            "INSERT INTO dataset_releases (version, manifest_sha256, approved_by, status) VALUES (%s, %s, %s, 'applied')",
            [version, digest, approved_by],
        )
    for item in data["categories"]:
        connection.execute(
            "INSERT INTO tourism_categories (key, parent_key, labels, is_assignable, in_core_scope) VALUES (%s, %s, %s, %s, %s)"
            " ON CONFLICT (key) DO UPDATE SET parent_key = EXCLUDED.parent_key, labels = EXCLUDED.labels,"
            " is_assignable = EXCLUDED.is_assignable, in_core_scope = EXCLUDED.in_core_scope",
            [item["key"], item["parent_key"], Jsonb(item["labels"]), item["is_assignable"], item["in_core_scope"]],
        )

    writer, protected, skipped = Writer(connection, version), [], []
    places = {(row["source"], row["source_id"]): row for row in _rows(connection, "places")}
    children: dict[str, dict[tuple, dict]] = {
        table: {tuple(row[c] for c in key): row for row in _rows(connection, table)} for table, key in CHILD_KEYS.items()
    }
    points = {row[0]: row[1:] for row in connection.execute("SELECT id, ST_Y(location::geometry), ST_X(location::geometry) FROM places")}

    for place in data["places"]:
        _import_place(writer, place, places, children, points, protected, skipped, allow_deletes)
    for item in data["rejected"]:
        source, _, source_id = item["key"].partition(":")
        if row := places.get((source, source_id)):
            _delete_place(writer, row, places, children, skipped, allow_deletes, "rejected by reviewer")
    _sync_visitor_information(writer, data.get("visitor_information", []), places)
    writer.flush()
    summary = {"changes": dict(sorted(writer.counts.items())), "total_changes": sum(writer.counts.values()),
               "protected_values": protected, "skipped_deletions": skipped}
    if not release:
        connection.execute("UPDATE dataset_releases SET summary = %s WHERE version = %s", [
            Jsonb({"changes": summary["changes"], "protected": len(protected), "skipped_deletions": len(skipped)}), version,
        ])
    return summary


def _import_place(writer: Writer, place: dict, places: dict, children: dict, points: dict,
                  protected: list, skipped: list, allow_deletes: bool) -> None:
    key, identity = place["key"], (place["source"], place["source_id"])
    values = {field: place[field] for field in (*PLACE_TEXT, "dietary_options", "price_level", "rating")}
    values["address"] = values["address"] or NO_ADDRESS
    point = (place["latitude"], place["longitude"])
    aliases = [
        places[alias] for source in place["sources"]
        if (alias := (source["source"], source["source_id"])) != identity and alias in places
    ]
    row = places.get(identity)
    if row is None and aliases:
        # The target knows this place only under a merged identifier. Keep the row id, so links
        # still work, and take the approved content. place_sources keeps the original values.
        before = aliases.pop(0)
        row = writer.update("places", key, before, {**values, "source": identity[0], "source_id": identity[1]}, location=point)
        del places[before["source"], before["source_id"]]
        places[identity] = row
    elif row is None:
        row = writer.insert("places", key, {
            **values, "source": identity[0], "source_id": identity[1], "country_code": place["country_code"],
        }, location=point)
        places[identity] = row
    else:
        known = defaultdict(list)
        for source in place["sources"]:
            for original in source["original_values"].values():
                if isinstance(original, dict):
                    for field, value in original.items():
                        known[field].append(value)
        changes = {}
        for field, new in values.items():
            current = row[field]
            if field in place.get("cleared", ()) and new is None and current is not None and current in known[field]:
                changes[field] = None  # the release says that this value is no longer true
                continue
            if new in (None, [], NO_ADDRESS) or same(current, new) or (field == "rating" and current is not None and float(current) == new):
                continue
            if current in (None, [], NO_ADDRESS) or current in known[field]:
                changes[field] = new
            else:  # edited in the target after collection
                protected.append({"key": key, "field": field})
        if changes:
            places[identity] = row = writer.update("places", key, row, changes)
        if row["id"] in points and max(abs(a - b) for a, b in zip(points[row["id"]], point, strict=True)) > 1e-5:
            protected.append({"key": key, "field": "location"})

    _sync_children(writer, place, row, children)
    for alias in aliases:
        _delete_place(writer, alias, places, children, skipped, allow_deletes, f"merged into {key}")


def _sync_children(writer: Writer, place: dict, row: dict, children: dict) -> None:
    key, place_id = place["key"], row["id"]

    def sync(table: str, logical: str, values: dict) -> None:
        identity = tuple(values[c] for c in CHILD_KEYS[table])
        current = children[table].get(identity)
        if current is None:
            children[table][identity] = writer.insert(table, logical, values)
            return
        if current.get("verified_by"):  # a person verified this claim; an import never replaces it
            return
        changes = {c: v for c, v in values.items() if v is not None and not same(current[c], v)}
        if changes:
            children[table][identity] = writer.update(table, logical, current, changes)

    for source in place["sources"]:
        sync("place_sources", f"{source['source']}:{source['source_id']}", {"place_id": place_id, **source})
    for claim in place["claims"]:
        sync("place_claims", f"{key}/{claim['claim_type']}/{claim['source_ref']}", {"place_id": place_id, **claim})
    wanted = {row["category"]: True, **{c: False for c in place["categories"] if c != row["category"]}}
    stored = {c: children["place_categories"].get((place_id, c)) for c in DESTINATION_CATEGORIES}
    for category, current in stored.items():  # settle an outdated primary before setting the new one
        if current and current["is_primary"] and not wanted.get(category):
            if category not in wanted and not stored.get(row["category"]):  # the main category was corrected
                changed = writer.update("place_categories", f"{key}/{category}", current, {"category_key": row["category"]})
                del children["place_categories"][place_id, category]
                children["place_categories"][place_id, row["category"]] = changed
            else:
                children["place_categories"][place_id, category] = writer.update("place_categories", f"{key}/{category}", current, {"is_primary": False})
    for category, primary in wanted.items():
        sync("place_categories", f"{key}/{category}", {"place_id": place_id, "category_key": category, "is_primary": primary})
    has_primary = any(i["place_id"] == place_id and i["is_primary"] for i in children["place_images"].values()) if place["images"] else False
    for image in place["images"]:
        if (place_id, image["source"], image["source_image_id"]) not in children["place_images"]:
            sync("place_images", f"{key}/{image['source_image_id']}", {"place_id": place_id, **image, "is_primary": image["is_primary"] and not has_primary})
            has_primary = has_primary or image["is_primary"]
        else:  # the same file: only follow it when it moved to another address
            addresses = {field: image[field] for field in ("image_url", "thumbnail_url", "source_page_url")}
            sync("place_images", f"{key}/{image['source_image_id']}", {
                "place_id": place_id, "source": image["source"], "source_image_id": image["source_image_id"], **addresses,
            })


def _sync_visitor_information(writer: Writer, items: list[dict], places: dict) -> None:
    if not items:
        return
    if writer.connection.execute("SELECT to_regclass('visitor_information')").fetchone()[0] is None:
        raise ImportRefused("The visitor_information table does not exist. Apply the migrations first.")
    stored = {(row["source"], row["source_ref"]): row for row in _rows(writer.connection, "visitor_information")}
    for item in items:
        values = {field: value for field, value in item.items() if field != "place_key"}
        place = places.get(tuple((item.get("place_key") or ":").split(":", 1)))
        values["place_id"] = place["id"] if place else None
        key, current = f"{item['source']}:{item['source_ref']}", stored.get((item["source"], item["source_ref"]))
        if current is None:
            writer.insert("visitor_information", key, values)
        elif changes := {c: v for c, v in values.items() if v is not None and not same(current[c], v)}:
            writer.update("visitor_information", key, current, changes)


def _delete_place(writer: Writer, row: dict, places: dict, children: dict, skipped: list, allowed: bool, reason: str) -> None:
    key = f"{row['source']}:{row['source_id']}"
    if not allowed:
        skipped.append({"key": key, "reason": f"{reason}; deletions not approved"})
        return
    attached = writer.connection.execute(
        "SELECT (SELECT count(*) FROM place_evidence WHERE place_id = %(id)s) + (SELECT count(*) FROM place_facts WHERE place_id = %(id)s)"
        " + (SELECT count(*) FROM staged_places WHERE target_place_id = %(id)s) + (SELECT count(*) FROM staged_place_images WHERE place_id = %(id)s)",
        {"id": row["id"]},
    ).fetchone()[0]
    if attached:
        skipped.append({"key": key, "reason": f"{reason}; {attached} evidence, fact or staging rows still refer to it"})
        return
    if writer.connection.execute("SELECT to_regclass('visitor_information')").fetchone()[0]:
        for event in _rows(writer.connection, "visitor_information"):  # events outlive the place; record the lost link for a rollback
            if event["place_id"] == row["id"]:
                writer.update("visitor_information", f"{event['source']}:{event['source_ref']}", event, {"place_id": None})
    for table, rows in children.items():
        for identity, child in [(i, c) for i, c in rows.items() if c["place_id"] == row["id"]]:
            writer.delete(table, f"{key}/{table}", child)
            del rows[identity]
    writer.delete("places", key, row)
    del places[row["source"], row["source_id"]]


def rollback_release(connection: psycopg.Connection, version: str) -> dict:
    """Undo the newest applied release. Refuses if any affected row changed since."""

    connection.execute("SET LOCAL lock_timeout = '10s'")
    connection.execute("SET LOCAL TIME ZONE 'UTC'")
    connection.execute("SELECT pg_advisory_xact_lock(hashtext('torinobuddy-dataset-import'))")
    newest = connection.execute("SELECT version FROM dataset_releases WHERE status = 'applied' ORDER BY applied_at DESC LIMIT 1").fetchone()
    if not newest or newest[0] != version:
        raise ImportRefused(f"{version} is not the newest applied release.")
    entries = connection.execute(
        "SELECT table_name, action, before, after, logical_key FROM data_change_log WHERE release_version = %s ORDER BY id DESC", [version]
    ).fetchall()
    for table, action, before, after, key in entries:
        name = sql.Identifier(table)
        if action != "delete":
            current = connection.execute(sql.SQL("SELECT to_jsonb(t) FROM {} AS t WHERE {} FOR UPDATE").format(name, _where(table)), _identity(table, after)).fetchone()
            if not current or current[0] != after:
                raise ImportRefused(f"{table} {key} was changed after the import. Review it by hand.")
        if action == "insert":
            if table == "places" and connection.execute(
                "SELECT EXISTS (SELECT 1 FROM place_evidence WHERE place_id = %(id)s) OR EXISTS (SELECT 1 FROM place_facts WHERE place_id = %(id)s)", {"id": after["id"]}
            ).fetchone()[0]:
                raise ImportRefused(f"{key} has gained evidence since the import. Review it by hand.")
            connection.execute(sql.SQL("DELETE FROM {} AS t WHERE {}").format(name, _where(table)), _identity(table, after))
        elif action == "delete":
            connection.execute(sql.SQL("INSERT INTO {t} SELECT * FROM jsonb_populate_record(NULL::{t}, %s)").format(t=name), [Jsonb(before)])
        else:
            changed = [c for c in before if before[c] != after[c]]
            columns = sql.SQL(", ").join(map(sql.Identifier, changed))
            connection.execute(sql.SQL("UPDATE {t} AS t SET ({c}) = ROW(r.*) FROM (SELECT {c} FROM jsonb_populate_record(NULL::{t}, %s)) AS r WHERE {w}").format(
                t=name, c=columns, w=_where(table),
            ), [Jsonb(before), *_identity(table, after)])
    connection.execute("UPDATE dataset_releases SET status = 'rolled_back' WHERE version = %s", [version])
    return {"reverted_changes": len(entries)}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("dataset", type=Path, nargs="?")
    parser.add_argument("--approval", type=Path, help="Signed approval JSON for this release and database.")
    parser.add_argument("--allow-deletes", action="store_true", help="Also remove rejected and merged rows. The approval file must allow it too.")
    parser.add_argument("--rollback", metavar="VERSION")
    parser.add_argument("--apply", action="store_true", help="Commit. Without it nothing is saved.")
    arguments = parser.parse_args()
    dsn = os.environ.get("IMPORT_DATABASE_URL")
    if not dsn:
        parser.error("set IMPORT_DATABASE_URL first")
    if bool(arguments.dataset) == bool(arguments.rollback):
        parser.error("give either a dataset directory or --rollback VERSION")
    dsn = dsn.replace("postgresql+psycopg://", "postgresql://", 1)
    database = str(conninfo_to_dict(dsn).get("dbname", ""))
    try:
        if arguments.dataset:
            manifest, data = load_release(arguments.dataset)
            manifest_path = arguments.dataset / "manifest.json"
            approval = check_approval(manifest_path, arguments.approval, database) if arguments.apply else {"approved_by": "dry run"}
            if arguments.apply and arguments.allow_deletes and arguments.approval and approval.get("allow_deletes") is not True:
                raise ImportRefused("The approval file does not allow deletions.")
        with psycopg.connect(dsn, row_factory=tuple_row) as connection:
            if arguments.rollback:
                result = rollback_release(connection, arguments.rollback)
            else:
                result = import_release(connection, manifest, data, sha256(manifest_path), approval["approved_by"], arguments.allow_deletes)
            if not arguments.apply:
                connection.rollback()
    except ImportRefused as refusal:
        raise SystemExit(f"Refused: {refusal}") from None
    except psycopg.Error as error:
        raise SystemExit(f"Database error, nothing was saved: {type(error).__name__}: {error.diag.message_primary or 'connection failed'}") from None
    print(json.dumps({"database": database, "saved": arguments.apply, **result}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()

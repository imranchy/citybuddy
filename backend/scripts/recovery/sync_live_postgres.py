"""Bring the live (hosted) PostgreSQL database to the release that Docker holds.

    python -m scripts.recovery.sync_live_postgres 2026.12.12 --host HOST --user USER

It asks for the database password, which is never shown, logged or stored.
Order: backup, full rehearsal on a temporary copy inside Docker, a summary, your typed
confirmation, then the live database. Any problem stops it before the live database changes.
New tables get row level security, so the host's public data API cannot read or change them.
"""

import argparse
import getpass
import hashlib
import os
import subprocess
from datetime import datetime
from pathlib import Path

import psycopg
from psycopg import sql
from sqlalchemy.engine import URL

from app.db.database import engine
from scripts.recovery.build import DATA
from scripts.recovery.sync_local_postgres import BACKUPS, compare, prepare, remove_unsourced, run

COPY = "tb_test_live_copy"
EXTENSIONS = ("postgis", "vector")
COLUMNS = ("name", "category", "description", "address", "city", "country_code", "price_level", "rating", "dietary_options", "opening_hours", "website", "operator")
TABLES = "SELECT c.relname, c.relrowsecurity FROM pg_class c WHERE c.relnamespace = 'public'::regnamespace AND c.relkind = 'r'" \
         " AND NOT EXISTS (SELECT 1 FROM pg_depend d WHERE d.objid = c.oid AND d.deptype = 'e') ORDER BY 1"


def text(url: URL) -> str:
    return url.render_as_string(hide_password=False)


def restore(file: Path, copy: URL, tools: Path, schemas: dict[str, str], environment: dict[str, str], secret: str) -> None:
    """Load the dump into the copy. Settings that only newer servers know are left out."""

    with psycopg.connect(text(copy), autocommit=True) as connection:
        for name, schema in schemas.items():
            connection.execute(sql.SQL("CREATE SCHEMA IF NOT EXISTS {}").format(sql.Identifier(schema)))
            connection.execute(sql.SQL("CREATE EXTENSION IF NOT EXISTS {} SCHEMA {}").format(sql.Identifier(name), sql.Identifier(schema)))
        path = sql.SQL(", ").join(sql.Identifier(s) for s in dict.fromkeys(["public", *schemas.values()]))
        connection.execute(sql.SQL("ALTER DATABASE {} SET search_path = {}").format(sql.Identifier(COPY), path))
    script = run([str(tools / "pg_restore.exe"), "--no-owner", "--no-acl", "-f", "-", str(file)], environment, secret)
    lines = [line for line in script.splitlines() if not line.startswith(("SET transaction_timeout", "CREATE SCHEMA public", "COMMENT ON SCHEMA public"))]
    login = ["-h", copy.host, "-p", str(copy.port), "-U", copy.username, "-d", copy.database]
    done = subprocess.run([str(tools / "psql.exe"), *login, "-q", "-v", "ON_ERROR_STOP=1", "-o", os.devnull], input="\n".join(lines), text=True, encoding="utf-8",
                          capture_output=True, env={**os.environ, "PGPASSWORD": copy.password or ""})
    if done.returncode:
        raise SystemExit(f"Stopped. The backup could not be loaded into the copy: {done.stderr[-500:]}")


def remove_other_places(url: URL) -> int:
    """Places that the release does not hold. The backup keeps them."""

    with psycopg.connect(text(url)) as connection:
        return connection.execute("DELETE FROM places p WHERE NOT EXISTS (SELECT 1 FROM place_sources s WHERE s.place_id = p.id)").rowcount


def align_places(url: URL, docker: str) -> int:
    """Outdated values that earlier releases already corrected or emptied in Docker."""

    columns = sql.SQL(", ").join(sql.Identifier(name) for name in COLUMNS)
    query = sql.SQL("SELECT source, source_id, ST_X(location::geometry), ST_Y(location::geometry), {} FROM places").format(columns)
    with psycopg.connect(docker) as source:
        wanted = {row[:2]: row[2:] for row in source.execute(query).fetchall()}
    with psycopg.connect(text(url)) as connection:
        changed = [row[:2] for row in connection.execute(query).fetchall() if row[:2] in wanted and row[2:] != wanted[row[:2]]]
        for key in changed:
            connection.execute(sql.SQL("UPDATE places SET location = ST_SetSRID(ST_MakePoint(%s, %s), 4326)::geography, {} WHERE source = %s AND source_id = %s").format(
                sql.SQL(", ").join(sql.SQL("{} = %s").format(sql.Identifier(name)) for name in COLUMNS)), [*wanted[key], *key])
    return len(changed)


def protect_new_tables(url: URL, before: set[str]) -> None:
    with psycopg.connect(text(url)) as connection:
        new = [name for name, protected in connection.execute(TABLES).fetchall() if name not in before and not protected]
        for name in new:
            connection.execute(sql.SQL("ALTER TABLE public.{} ENABLE ROW LEVEL SECURITY").format(sql.Identifier(name)))
    print("  closed to the public data API:", ", ".join(new) or "no new tables")


def update(url: URL, release: Path, secret: str, before: set[str], docker: str) -> tuple[int, int]:
    """Returns how many places were added and removed."""

    changes = prepare(url, release, secret, "live update confirmed by the owner")["changes"]
    removed = remove_other_places(url)
    print(f"  places outside the release removed: {removed} | places with outdated values corrected: {align_places(url, docker)}")
    protect_new_tables(url, before)
    compare(text(url), docker)
    return changes.get("places.insert", 0), removed + changes.get("places.delete", 0)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("version")
    parser.add_argument("--host", required=True)
    parser.add_argument("--user", required=True)
    parser.add_argument("--port", type=int, default=5432)
    parser.add_argument("--database", default="postgres")
    parser.add_argument("--bin", type=Path, default=Path(r"C:\Program Files\PostgreSQL\18\bin"))
    parser.add_argument("--no-password", action="store_true", help="For a temporary test server only; it also turns encryption off.")
    options = parser.parse_args()
    release = DATA / "validated" / options.version
    docker_url = engine.url.set(drivername="postgresql")
    if docker_url.host not in {"127.0.0.1", "localhost"}:
        raise SystemExit("backend/.env does not point to Docker on this computer.")
    secret = "" if options.no_password else getpass.getpass(f"Password of the live database at {options.host}: ")
    mode = "disable" if options.no_password else "require"
    url = URL.create("postgresql", options.user, secret or None, options.host, options.port, options.database, query={"sslmode": mode})
    environment = {**os.environ, "PGPASSWORD": secret, "PGSSLMODE": mode}
    try:
        with psycopg.connect(text(url), connect_timeout=20) as connection:
            connection.read_only = True
            version = connection.execute("SHOW server_version").fetchone()[0]
            places = connection.execute("SELECT count(*) FROM public.places").fetchone()[0]
            tables = dict(connection.execute(TABLES).fetchall())
            schemas = dict(connection.execute("SELECT e.extname::text, n.nspname::text FROM pg_extension e JOIN pg_namespace n ON n.oid = e.extnamespace WHERE e.extname = ANY(%s)", [list(EXTENSIONS)]).fetchall())
    except psycopg.OperationalError as error:
        raise SystemExit("Could not connect. " + ("The password is wrong." if "password" in str(error) else "Is the project running?")) from None
    print("Connected:", version, "| places now:", places, "| tables open to the public data API:", ", ".join(t for t, on in tables.items() if not on) or "none")

    folder = BACKUPS / f"live-{datetime.now():%Y%m%d-%H%M%S}"
    folder.mkdir(parents=True)
    file = folder / "live-public.dump"
    run([str(options.bin / "pg_dump.exe"), "-h", options.host, "-p", str(options.port), "-U", options.user, "-Fc", "-n", "public", "-f", str(file), options.database], environment, secret)
    print("1. Backup:", file, f"{file.stat().st_size / 1e6:.1f} MB", hashlib.sha256(file.read_bytes()).hexdigest())

    print("2. Rehearsal on a temporary copy")
    copy, docker = docker_url.set(database=COPY), text(docker_url)
    with psycopg.connect(docker, autocommit=True) as connection:
        if connection.execute("SELECT 1 FROM pg_database WHERE datname = %s", [COPY]).fetchone():
            raise SystemExit(f"A database named {COPY} already exists. Look at it and remove it first.")
        connection.execute(sql.SQL("CREATE DATABASE {} TEMPLATE template0").format(sql.Identifier(COPY)))
    try:
        restore(file, copy, options.bin, schemas, environment, secret)
        added, removed = update(copy, release, secret, set(tables), docker)
    finally:
        with psycopg.connect(docker, autocommit=True) as connection:
            connection.execute(sql.SQL("DROP DATABASE {}").format(sql.Identifier(COPY)))

    print(f"\nThe live database will go from {places} to {len((release / 'places.jsonl').read_text(encoding='utf-8').splitlines())} places: {added} added, {removed} removed. The backup keeps the old ones.")
    if input("Type YES to update the live database: ").strip() != "YES":
        raise SystemExit("Stopped. The live database was not changed.")
    print("3. Live database (this can take 10 to 20 minutes)", flush=True)
    update(url, release, secret, set(tables), docker)
    print("Done. The live database holds the same data as Docker.")


if __name__ == "__main__":
    main()

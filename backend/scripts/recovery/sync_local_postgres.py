"""Back up local PostgreSQL 18, bring it to the release that Docker holds, and compare both.

    python -m scripts.recovery.sync_local_postgres 2026.12.5

It asks for the PostgreSQL password. The password is never shown, logged or stored.
Places that the release leaves out are removed here too, as in Docker.
Order: backup, full rehearsal on a temporary copy, then the real database. Any problem stops
it before the real database is touched. Docker is only read. The app keeps using Docker.
"""

import argparse
import getpass
import hashlib
import json
import os
import subprocess
import sys
import tempfile
from datetime import datetime
from pathlib import Path

import psycopg
from psycopg import sql
from sqlalchemy.engine import URL

from app.db.database import engine
from scripts.recovery.build import DATA
from scripts.recovery.verify import snapshot

BACKUPS = DATA.parent.parent / "citybuddy-db-backups"
BACKEND = Path(__file__).resolve().parents[2]
COPY = "tb_test_pg18_copy"


def run(command: list[str], environment: dict[str, str], secret: str) -> str:
    done = subprocess.run(command, env=environment, cwd=BACKEND, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if done.returncode:
        text = (done.stderr or done.stdout)[-600:]
        raise SystemExit(f"Stopped at: {Path(command[0]).name} {command[-1]}\n{text.replace(secret, '***') if secret else text}")
    return done.stdout


def prepare(url: URL, release: Path, secret: str, approved_by: str = "local sync started by the owner") -> dict:
    """Extensions, migrations and the approved data import for one database."""

    dsn = url.set(drivername="postgresql").render_as_string(hide_password=False)
    with psycopg.connect(dsn, autocommit=True) as connection:
        for extension in ("postgis", "vector"):
            connection.execute(sql.SQL("CREATE EXTENSION IF NOT EXISTS {}").format(sql.Identifier(extension)))
    environment = {**os.environ, "PYTHONUTF8": "1", "IMPORT_DATABASE_URL": dsn,
                   "DATABASE_URL": url.set(drivername="postgresql+psycopg").render_as_string(hide_password=False)}
    run([sys.executable, "-m", "alembic", "upgrade", "head"], environment, secret)
    approval = {"version": release.name, "manifest_sha256": hashlib.sha256((release / "manifest.json").read_bytes()).hexdigest(),
                "database": url.database, "approved_by": approved_by, "allow_deletes": True}
    with tempfile.TemporaryDirectory() as folder:
        file = Path(folder) / "approval.json"
        file.write_text(json.dumps(approval), encoding="utf-8")
        result = run([sys.executable, "-m", "scripts.recovery.importer", str(release), "--allow-deletes", "--approval", str(file), "--apply"], environment, secret)
    outcome = json.loads(result)
    print("  changes:", json.dumps(outcome["changes"]))
    return outcome


def remove_unsourced(url: URL) -> None:
    """Old sample places: no source, so they belong to no release. Their names are printed."""

    with psycopg.connect(url.set(drivername="postgresql").render_as_string(hide_password=False)) as connection:
        rows = connection.execute("DELETE FROM places p WHERE NOT EXISTS (SELECT 1 FROM place_sources s WHERE s.place_id = p.id) RETURNING name").fetchall()
    print("  removed old places without a source:", [name for (name,) in rows])


def compare(local: str, docker: str) -> None:
    first, second = snapshot(local), snapshot(docker)
    problems = [name for result in (first, second) for name, count in result["integrity"].items() if count]
    different = [f"{part}.{name}" for part in first for name in first[part] if first[part][name] != second[part][name]]
    if problems or different:
        raise SystemExit(f"Stopped. Integrity problems: {problems}. Different from Docker: {different}")
    print("  same content as Docker:", json.dumps(first["counts"]))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("version")
    parser.add_argument("--user", default="postgres")
    parser.add_argument("--port", type=int, default=5432)
    parser.add_argument("--database", default="citybuddy")
    parser.add_argument("--bin", type=Path, default=Path(r"C:\Program Files\PostgreSQL\18\bin"))
    parser.add_argument("--remove-unsourced", action="store_true", help="Also remove old places that have no source. The backup keeps them.")
    parser.add_argument("--no-password", action="store_true", help="For a temporary test server only.")
    options = parser.parse_args()
    release = DATA / "validated" / options.version
    docker = engine.url.set(drivername="postgresql").render_as_string(hide_password=False)
    if engine.url.port == options.port:
        raise SystemExit("The app itself uses this port. This script is only for the second, local server.")
    secret = "" if options.no_password else getpass.getpass(f"PostgreSQL password for user {options.user} on port {options.port}: ")
    url = URL.create("postgresql", options.user, secret or None, "127.0.0.1", options.port, options.database)
    copy, admin = url.set(database=COPY), url.set(database="postgres").render_as_string(hide_password=False)
    environment = {**os.environ, "PGPASSWORD": secret}
    try:
        with psycopg.connect(url.render_as_string(hide_password=False), connect_timeout=10) as connection:
            connection.read_only = True
            print("Connected:", connection.execute("SHOW server_version").fetchone()[0], "places now:", connection.execute("SELECT count(*) FROM places").fetchone()[0])
    except psycopg.OperationalError as error:
        raise SystemExit("Could not connect. " + ("The password is wrong." if "password" in str(error) else "Is the server running?")) from None

    folder = BACKUPS / f"local-pg18-{datetime.now():%Y%m%d-%H%M%S}"
    folder.mkdir(parents=True)
    file = folder / f"local-pg18-{options.database}.dump"
    login = ["-h", "127.0.0.1", "-p", str(options.port), "-U", options.user]
    run([str(options.bin / "pg_dump.exe"), *login, "-Fc", "-f", str(file), options.database], environment, secret)
    print("1. Backup:", file, hashlib.sha256(file.read_bytes()).hexdigest())

    print("2. Rehearsal on a temporary copy")
    with psycopg.connect(admin, autocommit=True) as connection:
        if connection.execute("SELECT 1 FROM pg_database WHERE datname = %s", [COPY]).fetchone():
            raise SystemExit(f"A database named {COPY} already exists. Look at it and remove it first.")
        connection.execute(sql.SQL("CREATE DATABASE {} TEMPLATE template0").format(sql.Identifier(COPY)))
    try:
        run([str(options.bin / "pg_restore.exe"), *login, "--no-owner", "--exit-on-error", "-d", COPY, str(file)], environment, secret)
        prepare(copy, release, secret)
        if options.remove_unsourced:
            remove_unsourced(copy)
        compare(copy.render_as_string(hide_password=False), docker)
    finally:
        with psycopg.connect(admin, autocommit=True) as connection:
            connection.execute(sql.SQL("DROP DATABASE {}").format(sql.Identifier(COPY)))

    print("3. Real local database")
    prepare(url, release, secret)
    if options.remove_unsourced:
        remove_unsourced(url)
    compare(url.render_as_string(hide_password=False), docker)
    print("Done. Both databases hold the same data. The app still uses Docker.")


if __name__ == "__main__":
    main()

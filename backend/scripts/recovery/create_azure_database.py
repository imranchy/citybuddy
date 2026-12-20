"""Create and fill the TorinoBuddy database on a new Azure PostgreSQL server.

    python -m scripts.recovery.create_azure_database 2026.12.12 --host HOST --user USER

It asks for the server password, which is never shown, logged or stored.
Only a database that does not exist yet, or that holds no places, is filled. Docker is only read.
The server must allow the extensions POSTGIS and VECTOR (server parameter azure.extensions).
"""

import argparse
import getpass

import psycopg
from psycopg import sql
from sqlalchemy.engine import URL

from app.db.database import engine
from scripts.recovery.build import DATA
from scripts.recovery.sync_live_postgres import align_places, text
from scripts.recovery.sync_local_postgres import compare, prepare


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("version")
    parser.add_argument("--host", required=True)
    parser.add_argument("--user", required=True)
    parser.add_argument("--port", type=int, default=5432)
    parser.add_argument("--database", default="torinobuddy")
    parser.add_argument("--no-encryption", action="store_true", help="For a temporary test server only.")
    options = parser.parse_args()
    release = DATA / "validated" / options.version
    docker = text(engine.url.set(drivername="postgresql"))
    secret = getpass.getpass(f"Password of {options.user} at {options.host}: ")
    url = URL.create("postgresql", options.user, secret or None, options.host, options.port, options.database,
                     query={"sslmode": "disable" if options.no_encryption else "require"})
    try:
        with psycopg.connect(text(url.set(database="postgres")), autocommit=True, connect_timeout=20) as connection:
            print("1. Connected: PostgreSQL", connection.execute("SHOW server_version").fetchone()[0])
            if not options.no_encryption:
                allowed = connection.execute("SHOW azure.extensions").fetchone()[0].lower().split(",")
                missing = {"postgis", "vector"} - {name.strip() for name in allowed}
                if missing:
                    raise SystemExit(f"Stopped. Allow these extensions on the server first: {', '.join(sorted(missing))}")
            if not connection.execute("SELECT 1 FROM pg_database WHERE datname = %s", [options.database]).fetchone():
                connection.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(options.database)))
        with psycopg.connect(text(url), connect_timeout=20) as connection:
            if connection.execute("SELECT to_regclass('public.places')").fetchone()[0] and connection.execute("SELECT count(*) FROM places").fetchone()[0]:
                raise SystemExit("Stopped. This database already holds places. Nothing was changed.")
    except psycopg.OperationalError as error:
        reason = "The user name or password is wrong." if "password" in str(error) else "Is the server running, and does its firewall allow this computer?"
        raise SystemExit(f"Could not connect. {reason}") from None
    print("2. Tables and places (this can take 10 to 20 minutes)", flush=True)
    prepare(url, release, secret, "new Azure database started by the owner")
    print("  values aligned with Docker:", align_places(url, docker))
    print("3. Comparison")
    compare(text(url), docker)
    print("Done. The Azure database holds the same data as Docker.")


if __name__ == "__main__":
    main()

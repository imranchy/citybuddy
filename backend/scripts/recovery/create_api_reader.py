"""Create the sign-in the public API uses: it can read TorinoBuddy's tables and change nothing.

    python -m scripts.recovery.create_api_reader --host HOST --user ADMIN

Asks for the administrator password, then for a new password for the reader. Neither is shown,
logged or stored, and the new one is hashed on this computer before it is sent.
Running it again sets a new password.
"""

import argparse
import getpass

import psycopg
from psycopg import sql

MINIMUM_LENGTH = 16


def create_reader(connection: psycopg.Connection, reader: str, secret: str) -> int:
    """Create or update the reader and return how many tables it can read."""
    hashed = connection.pgconn.encrypt_password(secret.encode(), reader.encode(), b"scram-sha-256").decode()
    role = sql.Identifier(reader)
    exists = connection.execute("SELECT 1 FROM pg_roles WHERE rolname = %s", [reader]).fetchone()
    action = sql.SQL("ALTER" if exists else "CREATE")
    connection.execute(sql.SQL("{} ROLE {} LOGIN NOCREATEDB NOCREATEROLE CONNECTION LIMIT 25 PASSWORD {}").format(action, role, sql.Literal(hashed)))
    connection.execute(sql.SQL("ALTER ROLE {} SET default_transaction_read_only = on").format(role))
    connection.execute(sql.SQL("ALTER ROLE {} SET statement_timeout = '30s'").format(role))
    connection.execute(sql.SQL("GRANT USAGE ON SCHEMA public TO {}").format(role))
    tables = connection.execute("SELECT tablename FROM pg_tables WHERE schemaname = 'public' AND tableowner = current_user").fetchall()
    for (table,) in tables:
        connection.execute(sql.SQL("GRANT SELECT ON {} TO {}").format(sql.Identifier("public", table), role))
    connection.execute(sql.SQL("ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT SELECT ON TABLES TO {}").format(role))
    return len(tables)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--host", required=True)
    parser.add_argument("--user", required=True)
    parser.add_argument("--port", type=int, default=5432)
    parser.add_argument("--database", default="torinobuddy")
    parser.add_argument("--reader", default="torinoapi")
    parser.add_argument("--no-encryption", action="store_true", help="For a temporary test server only.")
    options = parser.parse_args()
    admin_secret = getpass.getpass(f"Password of {options.user} (the administrator): ")
    secret = getpass.getpass(f"New password for {options.reader}, at least {MINIMUM_LENGTH} characters: ")
    if len(secret) < MINIMUM_LENGTH or not secret.isascii():
        raise SystemExit(f"Stopped. Use at least {MINIMUM_LENGTH} plain characters. Nothing was changed.")
    if secret == admin_secret:
        raise SystemExit("Stopped. Use a different password from the administrator's. Nothing was changed.")
    if getpass.getpass("The same new password again: ") != secret:
        raise SystemExit("Stopped. The two new passwords differ. Nothing was changed.")
    server = {"host": options.host, "port": options.port, "dbname": options.database, "connect_timeout": 20,
              "sslmode": "disable" if options.no_encryption else "require"}
    try:
        with psycopg.connect(**server, user=options.user, password=admin_secret) as connection:
            tables = create_reader(connection, options.reader, secret)
    except psycopg.OperationalError as error:
        reason = "The administrator password is wrong." if "password" in str(error) else "Does the server's firewall allow this computer?"
        raise SystemExit(f"Could not connect. {reason}") from None
    print(f"1. {options.reader} can read {tables} tables")
    with psycopg.connect(**server, user=options.reader, password=secret) as connection:
        print("2. Signed in as", options.reader, "- places:", connection.execute("SELECT count(*) FROM places").fetchone()[0])
        connection.rollback()
        connection.read_only = False
        try:
            connection.execute("DELETE FROM places WHERE false")
        except psycopg.errors.InsufficientPrivilege:
            print("3. Changing data is refused, as intended")
        else:
            raise SystemExit("Problem: this sign-in can change data. Do not use it.")
    print("Done. The API can use this sign-in.")


if __name__ == "__main__":
    main()

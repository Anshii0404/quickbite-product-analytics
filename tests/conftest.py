"""Shared test setup: project paths, cached CSV loads, and a psql helper."""
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
SQL = ROOT / "sql"
sys.path.insert(0, str(ROOT / "data_generation"))

TABLES = ["users", "events", "orders", "order_items", "restaurants", "dark_stores", "skus",
          "inventory_snapshots", "delivery_partners", "experiments", "subscriptions", "dim_date"]


def schema_columns() -> dict:
    """Column names per table, in order, parsed from the reference schema."""
    text = (SQL / "week_01" / "01_schema.sql").read_text(encoding="utf-8")
    tables = {}
    for name, body in re.findall(r"CREATE TABLE (\w+) \((.*?)\n\);", text, flags=re.S):
        cols = re.findall(r"^\s{4}([a-z_]+)\s+(?:INT|BIGINT|SMALLINT|VARCHAR|NUMERIC|TIMESTAMP|DATE|BOOLEAN|CHAR)",
                          body, flags=re.M)
        tables[name] = cols
    return tables


@pytest.fixture(scope="session")
def data_ready():
    missing = [t for t in TABLES if not (DATA / f"{t}.csv").exists()]
    if missing:
        pytest.skip(f"data/ is missing {missing}; run python data_generation/generate_data.py")
    return DATA


@pytest.fixture(scope="session")
def tables(data_ready):
    import check_patterns
    return check_patterns.load(data_ready)


@pytest.fixture(scope="session")
def metrics(tables):
    import check_patterns
    return check_patterns.compute_metrics(tables)


def _psql_path():
    found = shutil.which("psql")
    if found:
        return found
    default = Path(r"C:\Program Files\PostgreSQL\16\bin\psql.exe")
    return str(default) if default.exists() else None


def _password_file():
    """psql's own password file, kept outside the repository (never commit a password)."""
    if os.environ.get("PGPASSFILE"):
        return Path(os.environ["PGPASSFILE"])
    if os.name == "nt":
        return Path(os.environ.get("APPDATA", "")) / "postgresql" / "pgpass.conf"
    return Path.home() / ".pgpass"


@pytest.fixture(scope="session")
def psql():
    """Run SQL against the local quickbite database.

    Needs the password in PGPASSWORD or in psql's password file
    (%APPDATA%\\postgresql\\pgpass.conf on Windows).

    run(sql=...)     one statement, returns rows as lists of strings
    run(file=...)    a .sql file
    run(script=...)  several statements and psql commands fed on stdin, returns rows;
                     wrap them in BEGIN ... ROLLBACK to leave the database unchanged
    """
    exe = _psql_path()
    if not exe:
        pytest.skip("psql not found")
    if not os.environ.get("PGPASSWORD") and not _password_file().exists():
        pytest.skip("no PGPASSWORD and no pgpass.conf; database tests skipped")
    base = [exe, "-U", "postgres", "-h", "localhost", "-d", "quickbite", "-v", "ON_ERROR_STOP=1", "-X", "-w"]

    def run(sql=None, file=None, script=None):
        stdin = None
        if sql:
            args = base + ["-At", "-F", "|", "-c", sql]
        elif file:
            args = base + ["-q", "-f", str(file)]
        else:
            args = base + ["-q", "-At", "-F", "|"]
            stdin = script
        res = subprocess.run(args, input=stdin, capture_output=True, text=True, cwd=ROOT, timeout=900)
        if res.returncode != 0:
            raise AssertionError(f"psql failed: {res.stderr.strip()}")
        return [line.split("|") for line in res.stdout.strip().splitlines() if line]

    try:
        run("SELECT 1")
    except AssertionError as e:
        pytest.skip(f"cannot reach the quickbite database: {e}")
    return run

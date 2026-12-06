"""Week 1: the PostgreSQL database matches the CSV files and the SQL files run cleanly.

Needs the local database and PGPASSWORD in the environment; skipped otherwise.
These tests only READ the database; they never re-run the schema or load scripts.
"""
import pytest

from conftest import DATA, SQL, TABLES


@pytest.mark.parametrize("table", TABLES)
def test_database_row_counts_match_csv(psql, data_ready, table):
    with open(DATA / f"{table}.csv", encoding="utf-8") as f:
        csv_rows = sum(1 for _ in f) - 1
    db_rows = int(psql(f"SELECT COUNT(*) FROM {table}")[0][0])
    assert db_rows == csv_rows


def test_foreign_keys_and_indexes_exist(psql):
    fks = int(psql("SELECT COUNT(*) FROM pg_constraint WHERE contype = 'f' AND connamespace = 'public'::regnamespace")[0][0])
    assert fks == 15
    idx = {r[0] for r in psql("SELECT indexname FROM pg_indexes WHERE schemaname = 'public'")}
    assert {"idx_orders_user_ts", "idx_orders_ts", "idx_events_session"} <= idx
    assert not any("events_user" in i for i in idx), "events(user_id, event_ts) is left for the Level 5 exercise"


def test_week01_validation_script_runs(psql):
    psql(file=SQL / "week_01" / "03_validation.sql")


def test_h5_in_sql_matches_pandas(psql, metrics):
    rows = psql("""SELECT store_id, ROUND(COUNT(*) / 90.0, 1) FROM orders
                   WHERE status = 'delivered' AND business_line = 'qc' AND order_ts >= '2026-10-03'
                   GROUP BY store_id ORDER BY store_id""")
    for store, per_day in rows:
        assert abs(float(per_day) - metrics["store_orders_per_day"][int(store)]) < 0.11

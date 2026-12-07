"""Week 2: the cleaning solution runs in PostgreSQL and builds the expected clean views and log.

Needs the local database and its password (PGPASSWORD or pgpass.conf); skipped otherwise.
Everything runs inside BEGIN ... ROLLBACK, so the database is left exactly as it was:
your own views and dq_log are never replaced by the reference solution.
"""
import pytest

from conftest import SQL

WEEK = SQL / "week_02"
SOLUTIONS = WEEK / "solutions"


def parse_sections(rows):
    out, current = {}, None
    for row in rows:
        if row[0].startswith("@@"):
            current = row[0][2:]
            out[current] = []
        elif current:
            out[current].append(row)
    return out


def quiet_include(path, sink):
    return f"\\o '{sink.as_posix()}'\n\\i '{path.as_posix()}'\n\\o\n"


CHECKS = {
    "dq_log": "SELECT table_name, issue, rows_affected FROM dq_log ORDER BY issue_id;",
    "events_dupes_left": """SELECT COUNT(*) - COUNT(DISTINCT (session_id, event_name, event_ts)),
                                   COUNT(*), (SELECT COUNT(*) FROM events) FROM events_clean;""",
    "events_clean_kind": """SELECT c.relkind,
                                   (SELECT COUNT(*) FROM pg_indexes WHERE tablename = 'events_clean')
                            FROM pg_class c WHERE c.relname = 'events_clean';""",
    "raw_dupes":"SELECT COUNT(*) - COUNT(DISTINCT (session_id, event_name, event_ts)) FROM events;",
    "orders_clean": """SELECT COUNT(*),
                              COUNT(*) FILTER (WHERE status = 'cancelled' AND actual_mins IS NOT NULL),
                              COUNT(*) FILTER (WHERE actual_mins < 0),
                              COUNT(*) FILTER (WHERE is_late),
                              COUNT(*) FILTER (WHERE status = 'delivered' AND is_late IS NULL)
                       FROM orders_clean;""",
    "users_clean": "SELECT COUNT(*), COUNT(*) FILTER (WHERE city = 'Unknown'), COUNT(*) - COUNT(city) FROM users_clean;",
}


@pytest.fixture(scope="module")
def results(psql, tmp_path_factory):
    """Run the cleaning solution and the checks in one rolled-back transaction."""
    sink = tmp_path_factory.mktemp("psql") / "discard.txt"
    parts = ["BEGIN;\n", quiet_include(SOLUTIONS / "01_cleaning_solution.sql", sink)]
    for label, sql in CHECKS.items():
        parts.append(f"\\echo @@{label}\n{sql}\n")
    parts.append("ROLLBACK;\n")
    return parse_sections(psql(script="".join(parts)))


# ---------------------------------------------------------------- cleaning
def test_events_clean_has_no_duplicates(results):
    left, clean, raw = map(int, results["events_dupes_left"][0])
    raw_dupes = int(results["raw_dupes"][0][0])
    assert left == 0
    assert raw - clean == raw_dupes > 0
    assert 0.005 < raw_dupes / raw < 0.02           # config: duplicate_share 0.01


def test_events_clean_is_materialized_with_indexes(results):
    kind, indexes = results["events_clean_kind"][0]
    assert kind == "m", "events_clean should be a materialized view (stored), not a plain view"
    assert int(indexes) >= 3


def test_events_clean_in_your_database_is_fast(psql):
    """The events_clean you built answers a whole-table question in seconds, not tens of seconds."""
    import time
    if psql("SELECT relkind FROM pg_class WHERE relname = 'events_clean'") != [["m"]]:
        pytest.fail("events_clean is not a materialized view in your database; "
                    "run sql/week_02/solutions/01_cleaning_solution.sql (or your own 01_cleaning.sql)")
    start = time.perf_counter()
    psql("SELECT COUNT(*) FROM events_clean WHERE event_name = 'checkout_start'")
    assert time.perf_counter() - start < 3


def test_orders_clean_removes_impossible_times(results, tables):
    total, cancelled_with_time, negative, late, delivered_no_flag = map(int, results["orders_clean"][0])
    o = tables["orders"]
    assert total == len(o)
    assert cancelled_with_time == 0 and negative == 0
    ok = (o.status == "delivered") & (o.actual_mins >= 0)
    assert late == int((ok & (o.actual_mins > o.promised_mins + 5)).sum())
    assert delivered_no_flag == int(((o.status == "delivered") & (o.actual_mins < 0)).sum())


def test_users_clean_fills_missing_city(results, tables):
    total, unknown, nulls = map(int, results["users_clean"][0])
    assert total == len(tables["users"])
    assert unknown == int(tables["users"].city.isna().sum()) == 150
    assert nulls == 0


def test_dq_log_records_every_issue(results, tables):
    log = {issue: int(n) for _, issue, n in results["dq_log"]}
    o = tables["orders"]
    assert len(log) >= 6
    assert log["Missing city and city tier"] == 150
    assert log["Cancelled order with a delivery time"] == int(((o.status == "cancelled") & o.actual_mins.notna()).sum()) > 0
    assert log["Negative delivery time (delivered before ordered)"] == int((o.actual_mins < 0).sum()) == 25
    assert log["Duplicate events (same session, event name and time)"] == int(results["raw_dupes"][0][0])


# ---------------------------------------------------------------- data dictionary
@pytest.mark.parametrize("table,column", [
    ("users", "acquisition_channel"), ("users", "persona"), ("orders", "coupon_code"),
    ("orders", "promised_mins"), ("events", "event_name"), ("restaurants", "cuisine"),
    ("restaurants", "city"), ("skus", "category"), ("subscriptions", "plan"),
])
def test_data_dictionary_allowed_values_match_database(psql, table, column):
    from test_week02_files import dictionary_rows
    allowed = dictionary_rows()[(table, column)][3]
    for (value,) in psql(f"SELECT DISTINCT {column}::text FROM {table} WHERE {column} IS NOT NULL"):
        assert value in allowed, f"{table}.{column} value {value!r} is not in the dictionary"


# ---------------------------------------------------------------- your own work
def test_your_cleaning_file_runs(psql, tmp_path):
    """Your 01_cleaning.sql runs without errors (in a transaction that is rolled back)."""
    psql(script="BEGIN;\n" + quiet_include(WEEK / "01_cleaning.sql", tmp_path / "out.txt") + "ROLLBACK;\n")

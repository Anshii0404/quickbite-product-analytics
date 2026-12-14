"""Week 3, session 4: the dashboard views exist, answer in under 5 seconds, and reconcile.

Eight views from week 3, plus vw_order_churn added in week 4 (BRD requirement REQ-1).

Each view is checked against an independent number: the pattern checker's pandas results or the
session 1-3 analysis. The rebuild script itself runs inside BEGIN ... ROLLBACK.
"""
import re

import pytest

from conftest import SQL

FILE = SQL / "week_03" / "04_views.sql"
# Every vw_* name is a plain view ("v"): Power BI's PostgreSQL connector does not list materialized views.
# The slow ones read a stored mv_* copy (STORED), which is what keeps them under 5 seconds.
VIEWS = {
    "vw_daily_kpis": "v", "vw_city_monthly": "v", "vw_session_funnel": "v", "vw_cohort_retention": "v",
    "vw_user_churn": "v", "vw_order_churn": "v", "vw_store_daily": "v", "vw_store_fill_rate": "v",
    "vw_experiment_results": "v",
    # week 4: dimensions for the Power BI shared filters
    "vw_dim_city": "v", "vw_dim_device": "v", "vw_dim_business_line": "v",
}


STORED = ["mv_city_monthly", "mv_session_funnel", "mv_user_churn", "mv_order_churn", "mv_experiment_results", "mv_store_daily"]


def one(psql, sql):
    return psql(sql)[0]


def test_file_header():
    text = FILE.read_text(encoding="utf-8")
    assert text.splitlines()[1].startswith("-- QuickBite: week 3, file 04 - ")
    assert "-f sql/week_03/04_views.sql" in text
    assert set(re.findall(r"CREATE (?:MATERIALIZED )?VIEW (vw_\w+)", text)) == set(VIEWS)
    assert set(re.findall(r"CREATE MATERIALIZED VIEW (mv_\w+)", text)) == set(STORED)


def test_rebuild_script_runs(psql, tmp_path):
    psql(script="SET client_min_messages = warning;\nBEGIN;\n"
                f"\\o '{(tmp_path / 'out.txt').as_posix()}'\n\\i '{FILE.as_posix()}'\n\\o\nROLLBACK;\n")


@pytest.mark.parametrize("stored", STORED)
def test_slow_views_read_a_stored_copy(psql, stored):
    view = "vw_" + stored[3:]
    assert psql(f"SELECT relkind FROM pg_class WHERE relname = '{stored}'") == [["m"]], \
        f"{stored} missing: run sql/week_03/04_views.sql"
    (definition,) = psql(f"SELECT regexp_replace(pg_get_viewdef('{view}'::regclass), '\\s+', ' ', 'g')")[0]
    assert re.search(rf"FROM {stored}\b", definition), f"{view} must read {stored}"


@pytest.mark.parametrize("view,kind", VIEWS.items())
def test_view_exists_and_answers_in_under_5_seconds(psql, view, kind):
    assert psql(f"SELECT relkind FROM pg_class WHERE relname = '{view}'") == [[kind]], \
        f"{view} missing or of the wrong kind: run sql/week_03/04_views.sql"
    plan = "\n".join(r[0] for r in psql(f"EXPLAIN (ANALYZE, TIMING OFF) SELECT * FROM {view}"))
    ms = float(re.search(r"Execution Time: ([\d.]+) ms", plan).group(1))
    assert ms < 5000, f"{view} took {ms:.0f} ms"


def test_daily_kpis_and_city_monthly_reconcile_with_orders(psql, tables):
    o = tables["orders"]
    d = o[o.status == "delivered"]
    n, gov = one(psql, "SELECT SUM(delivered_orders), SUM(gov) FROM vw_daily_kpis")
    assert int(n) == len(d) and abs(float(gov) - d.gross_value.sum()) < 1
    n, gov = one(psql, "SELECT SUM(delivered_orders), SUM(gov) FROM vw_city_monthly")
    assert int(n) == len(d) and abs(float(gov) - d.gross_value.sum()) < 1
    nov = d[(d.order_ts >= "2026-11-01") & (d.order_ts < "2026-12-01")]
    (mtu,) = one(psql, "SELECT COUNT(DISTINCT user_id) FROM vw_daily_kpis "
                       "WHERE month = '2026-11-01' AND delivered_orders > 0")
    assert int(mtu) == nov.user_id.nunique()


def test_session_funnel_matches_the_session_1_funnel(psql):
    sessions, checkout, paid = map(int, one(psql, "SELECT SUM(sessions), SUM(checkout_start), SUM(payment_success) "
                                                 "FROM vw_session_funnel"))
    assert sessions == int(one(psql, "SELECT COUNT(DISTINCT session_id) FROM events_clean")[0])
    assert checkout > paid > 0
    android_t2 = one(psql, "SELECT ROUND(100.0 * SUM(payment_success) / SUM(checkout_start), 0) FROM vw_session_funnel "
                           "WHERE device_os = 'android' AND city_tier = 2 AND session_date < '2026-11-23'")
    assert 53 <= float(android_t2[0]) <= 57                                # H2: about 55%


def test_cohort_retention_is_dense_and_consistent(psql, tables):
    users = tables["users"]
    signups = users[(users.signup_ts >= "2026-01-05") & (users.signup_ts < "2026-12-28")]
    (cohort,) = one(psql, "SELECT SUM(cohort_users) FROM vw_cohort_retention WHERE week_number = 0")
    assert int(cohort) == len(signups)
    (bad,) = one(psql, "SELECT COUNT(*) FROM vw_cohort_retention WHERE active_users > cohort_users")
    assert int(bad) == 0
    rates = {r[0]: float(r[1]) for r in psql(
        "SELECT acquisition_channel, 100.0 * SUM(active_users) / SUM(cohort_users) FROM vw_cohort_retention "
        "WHERE week_number = 4 GROUP BY 1")}
    assert rates["instagram"] < rates["referral"]                          # H1 shows in the heatmap too


def test_user_churn_matches_h1(psql, metrics):
    rows = psql("SELECT acquisition_channel, ROUND(100.0 * AVG(d30_retained::int), 1) FROM vw_user_churn "
                "WHERE signup_ts >= '2026-01-01' AND signup_ts < '2026-12-01' GROUP BY 1")
    assert len(rows) == 4
    for channel, d30 in rows:
        assert abs(float(d30) - metrics["d30_by_channel"][channel]) <= 0.11
    assert int(one(psql, "SELECT COUNT(*) FROM vw_user_churn")[0]) == 50000


def test_store_views_match_h5(psql, metrics):
    for store, per_day in psql("SELECT store_id, ROUND(SUM(delivered_orders) / 90.0, 1) FROM vw_store_daily "
                               "WHERE order_date >= '2026-10-03' GROUP BY 1"):
        assert abs(float(per_day) - metrics["store_orders_per_day"][int(store)]) < 0.11
    fill = {int(t): float(f) for t, f in psql("SELECT city_tier, AVG(fill_rate_pct) FROM vw_store_fill_rate "
                                               "WHERE snapshot_date >= '2026-10-03' GROUP BY 1")}
    assert fill[1] - fill[2] > 5                                           # Tier 2 runs out far more often
    (bad,) = one(psql, "SELECT COUNT(*) FROM vw_store_daily WHERE p90_delivery_mins < p50_delivery_mins")
    assert int(bad) == 0


def test_experiment_results_match_the_session_3_readout(psql):
    rows = {r[0]: r for r in psql("SELECT metric, control, treatment, change, p_value, status "
                                  "FROM vw_experiment_results ORDER BY sort_order")}
    assert len(rows) == 7
    primary = rows["Checkout -> payment conversion per user (%)"]
    assert (primary[1], primary[2], primary[5]) == ("79.71", "82.76", "significant win")
    assert rows["Users in the test"][5] == "pass"
    assert rows["Cancellation rate (%)"][5] == "past the 2% line, not significant"
    assert rows["Payment-failure rate (% of checkout sessions)"][5] == "significantly better"
    assert rows["Decision by the pre-set rule"][5] == "DO NOT SHIP"
    assert rows["Recommendation"][5].startswith("SHIP")


def test_order_churn_matches_h3(psql, metrics):
    for bucket, pct in psql("SELECT late_so_far, ROUND(100.0 * SUM(last_orders) / SUM(orders), 2) "
                            "FROM vw_order_churn GROUP BY 1"):
        assert abs(float(pct) - metrics["last_order_pct_by_late"][bucket]) <= 0.011

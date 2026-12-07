"""Week 3, session 2: late deliveries (H3), coupons (H4), dark stores (H5) and the QC drill-down.

Runs sql/week_03/02_churn_coupons_stores.sql query by query (read-only) and checks the answers against
the pattern checker's independent pandas numbers and the planted patterns in config.yaml.
"""
import re
import time

import pytest

from conftest import SQL

FILE = SQL / "week_03" / "02_churn_coupons_stores.sql"
BLOCK = re.compile(r"^-- (H\d[a-z]|D\d)\. .*$", flags=re.M)    # "-- H3." alone is a section heading
LABELS = ["H3a", "H3b", "H3c", "H4a", "H4b", "H5a", "H5b", "H5c", "H5d", "D1", "D2", "D3", "D4"]


def blocks():
    text = FILE.read_text(encoding="utf-8")
    marks = list(BLOCK.finditer(text))
    return {m.group(1): text[m.end():marks[i + 1].start() if i + 1 < len(marks) else len(text)]
            for i, m in enumerate(marks)}


@pytest.fixture(scope="module")
def results(psql):
    script = "".join(f"\\echo @@{label}\n{sql}\n" for label, sql in blocks().items())
    start = time.perf_counter()
    rows = psql(script=script)
    out, current = {"seconds": time.perf_counter() - start}, None
    for row in rows:
        if row[0].startswith("@@"):
            current = row[0][2:]
            out[current] = []
        else:
            out[current].append(row)
    return out


def test_d4_stock_outs_did_not_rise(results):
    rows = {r[0]: float(r[2]) for r in results["D4"]}
    assert rows["21-27 Dec"] <= rows["14-20 Dec"]


def test_file_has_header_and_thirteen_queries():
    text = FILE.read_text(encoding="utf-8")
    assert text.splitlines()[1].startswith("-- QuickBite: week 3, file 02 - ")
    assert "-f sql/week_03/02_churn_coupons_stores.sql" in text
    assert list(blocks()) == LABELS


def test_whole_file_runs_in_under_a_minute(results):
    assert results["seconds"] < 60


# ---------------------------------------------------------------- H3
def test_h3a_matches_pandas_and_late_orders_double_churn(results, metrics):
    got = {r[0]: float(r[2]) for r in results["H3a"]}
    for bucket, pct in got.items():
        assert abs(pct - metrics["last_order_pct_by_late"][bucket]) <= 0.011
    assert got["2+"] > 2 * max(got["0"], got["1"])


def test_h3b_new_partners_and_festive_season_are_later(results):
    late = {(r[0], r[1], r[2]): float(r[4]) for r in results["H3b"]}
    for line in ("food", "qc"):
        for season in ("festive", "normal"):
            assert late[(line, "new partner", season)] > late[(line, "experienced", season)] + 3
        for partner in ("new partner", "experienced"):
            assert late[(line, partner, "festive")] > late[(line, partner, "normal")] + 2


def test_h3c_impact_is_consistent(results):
    orders, p2, p01, lost, value, gov = map(float, results["H3c"][0])
    assert p2 > p01
    assert abs(lost - orders * (p2 - p01) / 100) / lost < 0.01     # recomputed from rounded rates
    assert abs(gov - lost * value) / gov < 0.01


# ---------------------------------------------------------------- H4
def test_h4a_matches_pandas(results, metrics):
    got = {r[0]: (float(r[2]), float(r[3])) for r in results["H4a"]}
    for group, heavy in (("coupon-heavy", True), ("other", False)):
        assert abs(got[group][0] - metrics["coupon_avg_orders"][heavy]) <= 0.11
        assert abs(got[group][1] - metrics["coupon_churn_pct"][heavy]) <= 0.11


def test_h4b_is_rejected(results):
    heavy, other, diff, z, p, verdict = results["H4b"][0]
    assert verdict == "rejected"
    assert float(p) > 0.05 and abs(float(diff)) < 2


# ---------------------------------------------------------------- H5
def test_h5a_matches_pandas_and_tier2_is_below_break_even(results, metrics):
    for name, city, tier, opened, per_day, real, used, status in results["H5a"]:
        if int(tier) == 2:
            assert float(per_day) < 100 and status == "below break-even"
        else:
            assert float(per_day) > 100 and status == "above break-even"
    assert sorted(float(r[4]) for r in results["H5a"]) == sorted(metrics["store_orders_per_day"].values())


def test_h5b_tier2_stores_run_out_about_four_times_as_often(results):
    oos = {}
    for name, tier, pct in results["H5b"]:
        oos.setdefault(int(tier), []).append(float(pct))
    assert min(oos[2]) > 2.5 * max(oos[1])


def test_h5d_stock_out_exposure_is_confounded_with_engagement(results):
    rows = {(int(r[0]), r[1][0]): (float(r[3]), float(r[4])) for r in results["H5d"]}
    assert len(rows) == 6                                  # 2 tiers x 3 exposure levels
    assert rows[(1, "3")][1] < rows[(1, "1")][1] / 1.5     # high exposure = far fewer orders
    tier2 = [rows[(2, b)][0] for b in "123"]
    assert max(tier2) - min(tier2) < 10                    # no steady rise in Tier 2


def test_h5c_gap_is_consistent(results):
    stores, avg_per_day, short, gap = map(float, results["H5c"][0])
    assert stores == 4
    assert abs(short - stores * (100 - avg_per_day) * 30) / short < 0.01
    assert gap > short * 300                     # quick-commerce baskets average several hundred rupees


# ---------------------------------------------------------------- drill-down
def test_d1_weekly_changes_add_up(results):
    rows = results["D1"]
    assert len(rows) == 9
    for prev, cur in zip(rows, rows[1:]):
        expected = 100 * (int(cur[1]) - int(prev[1])) / int(prev[1])
        assert abs(float(cur[2]) - expected) < 0.06


def test_d2_shares_add_up_and_weekdays_carry_the_loss(results):
    by_dim = {}
    for dim, slice_, last, this, change, share_orders, share_loss in results["D2"]:
        by_dim.setdefault(dim, []).append((slice_, float(share_orders), float(share_loss)))
    for dim, rows in by_dim.items():
        assert abs(sum(r[1] for r in rows) - 100) <= len(rows) / 2 + 0.5
        assert abs(sum(r[2] for r in rows) - 100) <= len(rows) / 2 + 0.5
    weekday = [r for r in by_dim["weekday or weekend"] if r[0] == "weekday"][0]
    assert weekday[2] > weekday[1] + 15


def test_d3_fewer_ordering_users(results):
    rows = {r[0]: (int(r[1]), int(r[2])) for r in results["D3"]}
    assert rows["21-27 Dec"][0] < rows["14-20 Dec"][0]
    assert rows["21-27 Dec"][1] < rows["14-20 Dec"][1]

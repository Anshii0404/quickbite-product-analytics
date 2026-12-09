"""Week 4, session 3: the report pages guide uses fields and measures that exist, and its expected values are SQL's.

- Every Table[column] the guide names exists in the model (dimension tables by their Power BI names).
- Every measure the page 1 cards use is in the TMDL script.
- The card values and month-over-month labels the guide promises equal what the database gives.
- The page 1 acceptance table repeats the BRD's reference values (checks 1-6).
"""
import re

import pytest

from conftest import ROOT
from test_week04_power_bi import BRD, RENAMED, table_after, tmdl_measures

PAGES = ROOT / "docs" / "week_04_report_pages_guide.md"
FIX_FIRST = {"Rank", "Fix", "Owner", "GOV at stake (₹ lakh a month)", "Effort", "Score"}


def guide():
    return PAGES.read_text(encoding="utf-8")


def test_guide_fields_exist(psql):
    refs = set(re.findall(r"\b(Date|City|Device|Business line)\[(\w+)\]", guide()))
    assert len(refs) >= 5
    for table, column in refs:
        found = psql(f"SELECT 1 FROM information_schema.columns WHERE table_name = '{RENAMED[table]}' "
                     f"AND column_name = '{column}'")
        assert found, f"{table}[{column}]"


def test_page_1_cards_use_existing_measures():
    measures = {a or b for a, b in tmdl_measures()}
    cards = table_after(guide(), "| Callout | Measure |")
    assert len(cards) == 5
    for row in cards:
        assert row[1] in measures and row[3] in measures, row
    assert {"City GOV (Rs lakh)", "GOV (Rs lakh)"} <= measures
    assert "X-axis:** City GOV (Rs lakh)" in guide()


def test_fix_first_columns_match_the_table():
    section = guide()[guide().index("### 6. Fix first"):guide().index("### 7.")]
    listed = re.search(r"from the \*\*Fix first\*\* table: (.+?)\. Power BI", section, flags=re.S).group(1)
    columns = [c.strip() for c in listed.replace("\n", " ").split(",")]
    assert set(columns) <= FIX_FIRST and len(columns) == 5


def pct(new, old):
    return f"{100 * (new - old) / old:+.1f}%".replace("+-", "-")


def test_card_values_match_the_database(psql):
    month = {r[0]: (float(r[1]), int(r[2]), int(r[3])) for r in psql(
        "SELECT month, SUM(gov), SUM(delivered_orders), COUNT(DISTINCT user_id) FILTER (WHERE delivered_orders > 0) "
        "FROM vw_daily_kpis WHERE month IN ('2026-11-01', '2026-12-01') GROUP BY month")}
    (nov_gov, nov_orders, nov_mtu), (dec_gov, dec_orders, dec_mtu) = month["2026-11-01"], month["2026-12-01"]
    wou = dict((r[0], int(r[1])) for r in psql(
        "SELECT week_start, COUNT(DISTINCT user_id) FROM vw_daily_kpis WHERE delivered_orders > 0 "
        "AND week_start IN ('2026-11-23', '2026-12-21') GROUP BY week_start"))
    ((gov, orders),) = [(float(a), int(b)) for a, b in psql("SELECT SUM(gov), SUM(delivered_orders) FROM vw_daily_kpis")]
    values = f"{wou['2026-12-21']:,} · {gov / 1e5:,.1f} · {orders:,} · {gov / orders:.1f} · {dec_mtu:,}"
    labels = " · ".join([pct(wou["2026-12-21"], wou["2026-11-23"]), pct(dec_gov, nov_gov), pct(dec_orders, nov_orders),
                         pct(dec_gov / dec_orders, nov_gov / nov_orders), pct(dec_mtu, nov_mtu)])
    text = re.sub(r"\s+", " ", guide())
    assert f"cards read **{values}**" in text
    assert f"labels **{labels}**" in text
    assert f"12,685 for December; 12,790" in re.sub(r"\s+", " ", (ROOT / "docs" / "week_04_dax_measures.md")
                                                   .read_text(encoding="utf-8")) and nov_mtu == 12790


def test_page_1_checks_repeat_the_brd():
    brd = {r[0]: r[3] for r in table_after(BRD.read_text(encoding="utf-8"), "| Check | AC | Measure |")}
    rows = {r[0] + r[1][:20]: r[2] for r in table_after(guide(), "| AC | How to check | Expected |")}
    text = " ".join(rows.values())
    assert f"{int(brd['1']):,}" in text and f"{int(brd['2']):,}" in text and brd["3"] in text
    assert f"{int(brd['4']):,}" in text and f"{int(brd['5']):,}" in text and brd["6"] in text


def test_city_ranking_order(psql):
    top = psql("SELECT city FROM vw_city_monthly GROUP BY city ORDER BY SUM(gov) DESC LIMIT 2")
    assert [r[0] for r in top] == ["Mumbai", "Bengaluru"]
    lakh = psql("SELECT city, ROUND(SUM(gov) / 1e5, 1) FROM vw_city_monthly GROUP BY city ORDER BY SUM(gov) DESC LIMIT 2")
    assert f"just ahead of Bengaluru ({lakh[0][1]} against {lakh[1][1]})" in guide()


def test_city_filter_check_values(psql):
    """AC1.2: with 1-30 Nov and City = Mumbai the cards show Mumbai's distinct users; cities add up to the total."""
    rows = dict((r[0], int(r[1])) for r in psql(
        "SELECT city, COUNT(DISTINCT user_id) FROM vw_daily_kpis WHERE month = '2026-11-01' AND delivered_orders > 0 "
        "GROUP BY city"))
    (wou,) = psql("SELECT COUNT(DISTINCT user_id) FROM vw_daily_kpis WHERE delivered_orders > 0 "
                  "AND week_start = '2026-11-23' AND city = 'Mumbai'")[0]
    text = re.sub(r"\s+", " ", guide())
    assert f"MTU {rows['Mumbai']:,}, WOU {int(wou):,}" in text
    assert sum(rows.values()) == 12790 and "add up to exactly 12,790" in text

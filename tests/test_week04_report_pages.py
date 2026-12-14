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


def page2():
    text = guide()
    return text[text.index("## Page 2. Funnel"):]


def test_page_2_cards_and_funnel_match_the_database(psql):
    (opened, viewed, cart, checkout, paid) = [int(x) for x in psql(
        "SELECT SUM(app_open), SUM(view_item), SUM(add_to_cart), SUM(checkout_start), SUM(payment_success) "
        "FROM vw_session_funnel")[0]]
    text = re.sub(r"\s+", " ", page2())
    indian = f"{opened // 100000},{opened // 1000 % 100:02d},{opened % 1000:03d}"
    cards = f"{indian} · {100 * cart / viewed:.1f}% · {100 * checkout / cart:.1f}% · {100 * paid / checkout:.1f}%"
    assert f"No filters: **{cards}**" in text
    steps = ", ".join(f"{100 * n / opened:.2f}%" for n in (viewed, cart, checkout, paid))
    assert f"100%, {steps}" in text


def test_page_2_matrix_highlights_only_android_tier_2(psql):
    rows = psql("SELECT device_os, city_tier, 100.0 * SUM(payment_success) / SUM(checkout_start) "
                "FROM vw_session_funnel GROUP BY 1, 2")
    below = [(d, t) for d, t, p in rows if float(p) < 70]
    assert below == [("android", "2")]
    (check8,) = psql("SELECT ROUND(100.0 * SUM(payment_success) / SUM(checkout_start), 1) FROM vw_session_funnel "
                     "WHERE device_os = 'android' AND city_tier = 2 AND session_date < '2026-11-23'")[0]
    assert f"| {check8}%, the one red cell |" in page2()


def test_page_2_weekly_trend_gap(psql):
    (weeks, lowest, gap) = psql("""
        WITH w AS (SELECT date_trunc('week', session_date)::date wk, device_os || city_tier seg,
                          100.0 * SUM(payment_success) / SUM(checkout_start) p
                   FROM vw_session_funnel WHERE city_tier IS NOT NULL GROUP BY 1, 2),
             x AS (SELECT wk, MAX(p) FILTER (WHERE seg = 'android2') a2, MIN(p) FILTER (WHERE seg <> 'android2') nxt
                   FROM w WHERE wk BETWEEN '2026-01-05' AND '2026-12-21' GROUP BY wk)
        SELECT COUNT(*), SUM((a2 < nxt)::int), ROUND(MIN(nxt - a2), 1) FROM x""")[0]
    assert int(weeks) == int(lowest) == 51
    assert float(gap) >= 22 and f"at least {gap} points below" in page2()


def test_page_2_calculated_column_uses_existing_fields(psql):
    (formula,) = re.findall(r"^Device and tier = (.+)$", page2(), flags=re.M)
    for table, column in re.findall(r"(Device|City)\[(\w+)\]", formula):
        assert psql(f"SELECT 1 FROM information_schema.columns WHERE table_name = '{RENAMED[table]}' "
                    f"AND column_name = '{column}'"), f"{table}[{column}]"


def page3():
    text = guide()
    return text[text.index("## Page 3. Retention"):]


JAN_NOV = "signup_date >= '2026-01-01' AND signup_date < '2026-12-01'"


def test_page_3_cards_match_the_database(psql):
    (d7, d30, churn) = [float(x) for x in psql(
        f"SELECT 100.0 * AVG(d7_retained::int), 100.0 * AVG(d30_retained::int), "
        f"100.0 * SUM(churned::int) / COUNT(churned) FROM vw_user_churn WHERE {JAN_NOV}")[0]]
    (last,) = [float(x) for x in psql("SELECT 100.0 * SUM(last_orders) / SUM(orders) FROM vw_order_churn")[0]]
    assert f"**{d7:.1f}% · {d30:.1f}% · {churn:.1f}% · {last:.2f}%**" in re.sub(r"\s+", " ", page3())


def test_page_3_channel_and_late_delivery_values(psql):
    d30 = dict((c, float(v)) for c, v in psql(
        f"SELECT acquisition_channel, ROUND(100.0 * AVG(d30_retained::int), 1) FROM vw_user_churn WHERE {JAN_NOV} "
        "GROUP BY 1"))
    assert f"referral {d30['referral']}%, instagram {d30['instagram']}%" in page3()
    late = dict((k, float(v)) for k, v in psql(
        "SELECT late_so_far, ROUND(100.0 * SUM(last_orders) / SUM(orders), 2) FROM vw_order_churn GROUP BY 1"))
    (low,) = psql("SELECT ROUND(100.0 * SUM(last_orders) / SUM(orders), 2) FROM vw_order_churn "
                  "WHERE late_so_far IN ('0', '1')")[0]
    assert f"0: {late['0']}%, 1: {late['1']}% ({low}% together), 2+: {late['2+']}%" in page3()
    (unfiltered,) = psql("SELECT ROUND(100.0 * AVG(d30_retained::int), 1) FROM vw_user_churn "
                         "WHERE acquisition_channel = 'instagram'")[0]
    assert f"Instagram D30 would read {unfiltered}%" in page3()


def test_page_3_heatmap_week_range(psql):
    (top,) = psql("SELECT MAX(week_number) FROM vw_cohort_retention")[0]
    assert int(top) > 12 and "*is less than* 13 (weeks 0-12)" in page3()


def page4():
    text = guide()
    return text[text.index("## Page 4. Dark stores"):]


LAST_90 = "order_date >= '2026-10-03'"


def test_page_4_cards_match_the_database(psql):
    (contrib,) = [float(x) for x in psql(
        f"SELECT SUM(contribution) / SUM(delivered_orders) FROM vw_store_daily WHERE {LAST_90}")[0]]
    (fill,) = [float(x) for x in psql("SELECT 100.0 * SUM(skus_in_stock) / SUM(skus_tracked) FROM vw_store_fill_rate "
                                      "WHERE snapshot_date >= '2026-10-03'")[0]]
    (p50, p90) = [float(x) for x in psql(
        "SELECT percentile_cont(0.5) WITHIN GROUP (ORDER BY p50_delivery_mins), "
        f"percentile_cont(0.5) WITHIN GROUP (ORDER BY p90_delivery_mins) FROM vw_store_daily WHERE {LAST_90}")[0]]
    assert f"**{contrib:.1f} · {fill:.1f}% · {p50:.1f} · {p90:.1f}**" in re.sub(r"\s+", " ", page4())


def test_page_4_break_even_split_and_checks(psql):
    rows = psql(f"SELECT store_name, city_tier, ROUND(SUM(delivered_orders)::numeric / COUNT(DISTINCT order_date), 1), "
                f"MAX(break_even_orders) FROM vw_store_daily WHERE {LAST_90} GROUP BY 1, 2")
    below = sorted(name for name, tier, per_day, be in rows if float(per_day) < float(be))
    assert below == sorted(name for name, tier, _, _ in rows if tier == "2") and len(below) == 4
    per_day = {name: v for name, _, v, _ in rows}
    assert f"QB Malviya Nagar {per_day['QB Malviya Nagar']}, QB Whitefield {per_day['QB Whitefield']}" in page4()
    fill = dict((t, v) for t, v in psql(
        "SELECT city_tier, ROUND(100.0 * SUM(skus_in_stock) / SUM(skus_tracked), 1) FROM vw_store_fill_rate "
        "WHERE snapshot_date >= '2026-10-03' GROUP BY 1"))
    assert f"| {fill['2']}%, {fill['1']}% |" in page4()


def test_store_fill_rate_values_in_the_dax_doc(psql):
    fill = dict(psql("SELECT store_name, ROUND(100.0 * SUM(skus_in_stock) / SUM(skus_tracked), 1) "
                     "FROM vw_store_fill_rate WHERE snapshot_date >= '2026-10-03' GROUP BY 1"))
    text = (ROOT / "docs" / "week_04_dax_measures.md").read_text(encoding="utf-8")
    assert f"QB Malviya Nagar {fill['QB Malviya Nagar']}%, QB Whitefield {fill['QB Whitefield']}%" in text


def page5():
    text = guide()
    return text[text.index("## Page 5. Experiment readout"):]


def test_page_5_matches_the_experiment_view(psql):
    rows = {r[0]: r for r in psql("SELECT metric, role, control, treatment, change, p_value, ci95_low, ci95_high, status "
                                  "FROM vw_experiment_results")}
    primary = next(r for r in rows.values() if r[1] == "primary")
    text = re.sub(r"\s+", " ", page5())
    assert f"**{primary[4]} · +{primary[6]} to +{primary[7]} pts · 0.0000**" in text
    assert f"| {primary[4]}; +{primary[6]} to +{primary[7]} pts |" in text
    assert f"{float(primary[2]):.2f} against {float(primary[3]):.2f}" in text
    rule, rec = rows["Decision by the pre-set rule"][8], rows["Recommendation"][8]
    assert f"**{rule}** next to **{rec}**" in text and f"| {rule}; {rec};" in text
    users = rows["Users in the test"]
    assert f"{int(float(users[2])):,} against {int(float(users[3])):,}, p = {float(users[5]):.2f}" in text
    cancel = rows["Cancellation rate (%)"]
    assert f"rose {float(cancel[4]):.1f}% ({cancel[2]}% to {cancel[3]}%)" in text and f"p = {float(cancel[5]):.2f}" in text


def test_slicer_sync_example_matches_the_database(psql):
    (sessions, paid) = psql("SELECT SUM(app_open), ROUND(100.0 * SUM(payment_success) / SUM(checkout_start), 1) "
                            "FROM vw_session_funnel WHERE city = 'Bengaluru'")[0]
    s = int(sessions)
    indian = f"{s // 100000},{s // 1000 % 100:02d},{s % 1000:03d}"
    assert f"(Bengaluru: {indian} sessions, {paid}% checkout to payment)" in re.sub(r"\s+", " ", guide())

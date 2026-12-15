"""Week 5, session 1: the findings memo is built, two pages long, and every number in it matches the data.

The memo source is insights/week_05_findings_memo.html.j2; insights/week_05_make_memo.py fills its charts from
the database and prints insights/findings_memo.pdf. These tests check the committed output, not a fresh build
(Edge is not needed to run them).
"""
import re
import sys

import pytest

from conftest import ROOT

INSIGHTS = ROOT / "insights"
TEMPLATE = INSIGHTS / "week_05_findings_memo.html.j2"
HTML = INSIGHTS / "findings_memo.html"
PDF = INSIGHTS / "findings_memo.pdf"
LOG = ROOT / "docs" / "week_03_findings_log.md"

sys.path.insert(0, str(INSIGHTS))
import week_05_make_memo as memo  # noqa: E402


def html():
    return HTML.read_text(encoding="utf-8")


def text():
    """The memo as plain text, charts removed."""
    body = re.sub(r"<svg.*?</svg>", " ", html(), flags=re.S)
    body = re.sub(r"<style.*?</style>|<!--.*?-->", " ", body, flags=re.S)
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", body)).replace("&lt;", "<")


def test_pdf_is_two_pages():
    data = PDF.read_bytes()
    assert data.startswith(b"%PDF")
    assert re.findall(rb"/Count (\d+)", data) == [b"2"], "the memo must be exactly two pages"


def test_html_is_built_from_the_current_template():
    built = html()
    for line in TEMPLATE.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and "{{" not in line:
            assert line in built, f"rebuild the memo (python insights/week_05_make_memo.py): {line[:60]}"


def test_page_1_has_the_problem_the_three_sentence_answer_and_fix_first():
    t, h = text(), html()
    assert "Prepared by Anshika Jain" in t
    for heading in ["The problem", "The answer in three sentences", "Fix first", "Decisions outside the ranking",
                    "What I need from you", "Evidence for each finding"]:
        assert heading in t, heading
    answer = re.search(r'<div class="answer">(.*?)</div>', h, flags=re.S).group(1)
    assert len(re.findall(r"<li>", answer)) == 3
    assert h.index("Fix first") < h.index('class="page2"') < h.index("Evidence for each finding")


@pytest.mark.parametrize("name", list(memo.QUERIES))
def test_chart_values_match_the_database(psql, name):
    rows = psql(" ".join(memo.QUERIES[name].split()))
    built = html()
    assert rows, name
    for label, value in rows:
        assert f">{label}</text>" in built, f"{name}: {label} missing"
        decimals = 2 if name in ("experiment", "late") else 1
        assert f">{float(value):.{decimals}f}" in built, f"{name}: {label} = {value} missing"


@pytest.mark.parametrize("shown,sql", [
    ("5,77,610 orders", "SELECT SUM(delivered_orders) FROM vw_daily_kpis"),
    ("₹3,056.2 lakh", "SELECT ROUND(SUM(gov) / 100000, 1) FROM vw_daily_kpis"),
    ("6,525 in the latest full week", "SELECT COUNT(DISTINCT user_id) FROM vw_daily_kpis "
                                      "WHERE week_start = '2026-12-21' AND delivered_orders > 0"),
    ("55.0% of checkouts", "SELECT ROUND(100.0 * SUM(payment_success) / SUM(checkout_start), 1) FROM vw_session_funnel "
                           "WHERE device_os = 'android' AND city_tier = 2 AND session_date < '2026-11-23'"),
    ("29.6% still ordering", "SELECT ROUND(100.0 * AVG(d30_retained::int), 1) FROM vw_user_churn WHERE "
                             "acquisition_channel = 'instagram' AND signup_ts >= '2026-01-01' AND signup_ts < '2026-12-01'"),
    ("67.2% for referrals", "SELECT ROUND(100.0 * AVG(d30_retained::int), 1) FROM vw_user_churn WHERE "
                            "acquisition_channel = 'referral' AND signup_ts >= '2026-01-01' AND signup_ts < '2026-12-01'"),
    ("4.87% against about 2%", "SELECT ROUND(100.0 * SUM(last_orders) / SUM(orders), 2) FROM vw_order_churn "
                               "WHERE late_so_far = '2+'"),
    ("+3.05 points", "SELECT change FROM vw_experiment_results WHERE role = 'primary'"),
    ("95% CI +1.79 to +4.32", "SELECT ci95_low || ' ' || ci95_high FROM vw_experiment_results WHERE role = 'primary'"),
    ("56.9% of coupon-heavy users churned against 58.3%",
     "SELECT string_agg(r::text, ' ' ORDER BY h DESC) FROM (SELECT coupon_heavy AS h, ROUND(100.0 * AVG(churned::int), 1) AS r "
     "FROM vw_user_churn WHERE delivered_orders >= 3 GROUP BY 1) x"),
])
def test_headline_numbers_match_the_database(psql, shown, sql):
    assert shown in text(), f"memo text changed: {shown}"
    (value,) = psql(sql)[0]
    for v in value.split():
        number = float(v)
        written = re.findall(r"\d[\d,]*\.?\d*", shown.replace("95%", ""))
        assert any(abs(float(w.replace(",", "")) - number) < 1e-9 for w in written), f"{shown}: database says {v}"


def test_rupee_figures_come_from_the_findings_log():
    t, log = text(), LOG.read_text(encoding="utf-8")
    fixes = [29.0, 8.6, 7.4, 13.8]
    for figure in re.findall(r"₹([\d.,]+) lakh", t):
        value = float(figure.replace(",", ""))
        if figure in ("3,056.2", "1", "59"):
            continue  # year GOV (checked against the database above), the unit note, the rounded headline
        if value == 58.8:
            assert round(sum(fixes), 1) == 58.8
            continue
        assert re.search(rf"₹{value:g}(\.0)? lakh", log), f"₹{figure} lakh is not in the findings log"
    assert "₹5.9 crore" in t and abs(58.8 * 10 / 100 - 5.9) < 0.05  # ₹58.8 lakh x 10 = ₹5.88 crore real
    assert "₹59 lakh" in t  # the headline rounds ₹58.8 lakh

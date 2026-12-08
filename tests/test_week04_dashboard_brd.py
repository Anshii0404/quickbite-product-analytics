"""Week 4: the dashboard BRD is complete and its reference values match the views Power BI reads.

Every row of section 6 ("Reference values for acceptance testing") is re-run against the database,
so the acceptance criteria can never drift from the data.
"""
import re

import pytest

from conftest import ROOT

BRD = ROOT / "docs" / "week_04_dashboard_brd.md"


def text():
    return BRD.read_text(encoding="utf-8")


def reference_rows():
    block = text().split("## 6. Reference values", 1)[1].split("\n## ", 1)[0]
    rows = []
    for line in block.splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) == 5 and cells[0].isdigit():
            rows.append(cells)
    return rows


def test_brd_has_the_required_sections():
    t = text()
    for heading in ["## 1. Purpose", "## 2. Stakeholders and user stories", "## 3. KPI definitions",
                    "## 4. Shared filters", "## 5. Page requirements", "## 6. Reference values",
                    "## 9. Sign-off (mock)"]:
        assert heading in t, heading
    assert len(re.findall(r"^\| US\d \|", t, flags=re.M)) == 6
    assert len(re.findall(r"^### Page \d\.", t, flags=re.M)) == 5


def test_every_acceptance_criterion_on_a_number_has_a_reference_check():
    t = text()
    acs = set(re.findall(r"AC\d\.\d", t))
    referenced = {r[1] for r in reference_rows()}
    for ac in ["AC1.1", "AC1.2", "AC1.3", "AC2.1", "AC2.2", "AC3.1", "AC3.3", "AC4.1", "AC4.2", "AC4.3",
               "AC5.1", "AC5.2"]:
        assert ac in acs and ac in referenced, ac


@pytest.mark.parametrize("row", reference_rows(), ids=lambda r: f"check{r[0]}")
def test_reference_value_matches_the_database(psql, row):
    number, ac, measure, expected, query = row
    sql = query.strip("`")
    assert "|" not in sql
    (got,) = psql(sql)[0]
    try:
        assert float(got) == pytest.approx(float(expected), abs=1e-9), f"check {number} ({measure})"
    except ValueError:
        assert got == expected, f"check {number} ({measure})"


def test_ac2_3_android_tier2_is_the_lowest_line_every_week(psql):
    rows = psql("""
        WITH w AS (
            SELECT DATE_TRUNC('week', session_date)::date AS wk,
                   device_os = 'android' AND city_tier = 2 AS android_t2,
                   device_os, city_tier,
                   100.0 * SUM(payment_success) / SUM(checkout_start) AS conv
            FROM vw_session_funnel
            WHERE city_tier IS NOT NULL AND session_date >= '2026-01-05' AND session_date < '2026-12-28'
            GROUP BY 1, 2, 3, 4
        )
        SELECT wk, MIN(conv) FILTER (WHERE NOT android_t2) - MAX(conv) FILTER (WHERE android_t2)
        FROM w GROUP BY wk ORDER BY wk""")
    assert len(rows) == 51
    assert min(float(gap) for _, gap in rows) >= 22


def test_brd_is_signed_off_before_the_build():
    """Version 1.0 is the baseline the Power BI report is built and accepted against."""
    t = text()
    assert re.search(r"^\| Version \| 1\.0, signed off, 8 Dec 2026", t, flags=re.M)
    block = t.split("## 9. Sign-off (mock)", 1)[1]
    rows = [line for line in block.splitlines() if line.startswith("| ") and "---" not in line][1:]
    assert len(rows) == 6
    assert all("Approved" in r or "approved" in r for r in rows), rows
    assert "Pending" not in block

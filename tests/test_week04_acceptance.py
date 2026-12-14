"""Week 4, Session 4: the acceptance record matches the BRD, and the report and its screenshots exist.

`docs/week_04_acceptance.md` records what the finished Power BI report showed for each of the 19 reference
values in the BRD (section 6). These tests check that every check is recorded, that the "BRD value" column was
copied correctly, that the number the report showed rounds to the BRD value, and that the files are in place.
"""
import re

import pytest

from conftest import ROOT

DOC = ROOT / "docs" / "week_04_acceptance.md"
BRD = ROOT / "docs" / "week_04_dashboard_brd.md"
PBIX = ROOT / "dashboard" / "QuickBite.pbix"
SHOTS = ["page_1_executive_kpis", "page_2_funnel", "page_3_retention", "page_4_dark_stores",
         "page_5_experiment"]


def table_rows(text, after, ncols):
    block = text.split(after, 1)[1].split("\n## ", 1)[0]
    rows = []
    for line in block.splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) == ncols and cells[0].isdigit():
            rows.append(cells)
    return rows


def brd_values():
    rows = table_rows(BRD.read_text(encoding="utf-8"), "## 6. Reference values", 5)
    return {r[0]: (r[1], r[3]) for r in rows}


def results():
    return table_rows(DOC.read_text(encoding="utf-8"), "## Results", 7)


def numbers(shown):
    return [float(n.replace(",", "")) for n in re.findall(r"\d[\d,]*\.?\d*", shown)]


def test_all_19_checks_are_recorded_once():
    assert [r[0] for r in results()] == [str(n) for n in range(1, 20)]
    assert "19 of 19 pass" in DOC.read_text(encoding="utf-8")


@pytest.mark.parametrize("row", results(), ids=lambda r: f"check{r[0]}")
def test_recorded_value_matches_the_brd(row):
    check, ac, page, _filter, brd_value, shown, result = row
    assert result == "Pass"
    assert (ac, brd_value) == brd_values()[check], f"check {check}: copied wrongly from the BRD"
    assert page == ac[2], "AC1.x is on page 1, AC2.x on page 2, ..."
    try:
        expected = float(brd_value)
    except ValueError:
        assert shown.startswith(brd_value)
        return
    got = numbers(shown)
    if check == "18":
        # 0 and 1 late deliveries are separate bars; each is "about 2%" (AC3.3)
        assert len(got) >= 2 and all(abs(g - expected) < 0.1 for g in got if g > 1)
    elif "lakh" in shown:
        assert got[0] * 100000 == pytest.approx(expected, abs=5000)
    else:
        first = re.search(r"\d[\d,]*(?:\.(\d+))?", shown)
        decimals = len(first.group(1) or "")
        assert got[0] == round(expected, decimals), f"check {check}"


def test_screenshots_exist_and_are_jpegs():
    doc = DOC.read_text(encoding="utf-8")
    for name in SHOTS:
        path = ROOT / "dashboard" / "screenshots" / f"{name}.jpg"
        assert f"dashboard/screenshots/{name}.jpg" in doc
        assert path.stat().st_size > 20_000, name
        assert path.read_bytes()[:3] == b"\xff\xd8\xff", f"{name} is not a JPEG"


def test_report_file_exists():
    assert PBIX.stat().st_size > 1_000_000
    assert PBIX.read_bytes()[:2] == b"PK", "a .pbix file is a zip archive"

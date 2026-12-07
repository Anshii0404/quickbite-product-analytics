"""Week 3: the findings log has a verdict for every hypothesis and a consistent "Fix first" ranking."""
import re

from conftest import ROOT

LOG = ROOT / "docs" / "week_03_findings_log.md"
EFFORT = {"Low": 1, "Medium": 2, "High": 3}


def table_rows(header_start):
    text = LOG.read_text(encoding="utf-8")
    block = text[text.index(header_start):]
    rows = []
    for line in block.splitlines()[2:]:
        if not line.startswith("|"):
            break
        rows.append([c.strip() for c in line.strip().strip("|").split("|")])
    return rows


def test_every_hypothesis_has_a_verdict():
    rows = {r[0]: r for r in table_rows("| # | Hypothesis |")}
    assert set(rows) == {"H1", "H2", "H3", "H4", "H5", "Exp"}
    for key, r in rows.items():
        assert re.match(r"\*\*(Confirmed|Rejected)", r[2]), f"{key} has no verdict"
        assert r[3] and r[5], f"{key} needs evidence and its SQL source"


def test_fix_first_scores_are_impact_over_effort_and_ranked():
    rows = table_rows("| Rank | Fix |")
    assert [int(r[0]) for r in rows] == [1, 2, 3, 4]
    scores = []
    for r in rows:
        lakh = float(re.search(r"₹([\d.]+) lakh", r[3]).group(1))
        assert abs(float(r[5]) - lakh / EFFORT[r[4]]) < 0.06
        scores.append(float(r[5]))
    assert scores == sorted(scores, reverse=True)

"""Week 3, session 1: retention by channel (H1) and the checkout funnel (H2).

Runs sql/week_03/01_retention_funnel.sql query by query (read-only) and checks the answers against
the pattern checker's independent pandas numbers and the planted patterns in config.yaml.
"""
import re
import time

import pytest

from conftest import SQL

FILE = SQL / "week_03" / "01_retention_funnel.sql"
BLOCK = re.compile(r"^-- (H\d[a-c])\. .*$", flags=re.M)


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
    seconds = time.perf_counter() - start
    out, current = {}, None
    for row in rows:
        if row[0].startswith("@@"):
            current = row[0][2:]
            out[current] = []
        else:
            out[current].append(row)
    out["seconds"] = seconds
    return out


def test_file_has_header_and_six_queries():
    text = FILE.read_text(encoding="utf-8")
    assert text.splitlines()[1].startswith("-- QuickBite: week 3, file 01 - ")
    assert "-f sql/week_03/01_retention_funnel.sql" in text
    assert list(blocks()) == ["H1a", "H1b", "H1c", "H2a", "H2b", "H2c"]


def test_whole_file_runs_in_under_a_minute(results):
    assert results["seconds"] < 60


# ---------------------------------------------------------------- H1
def test_h1a_matches_pandas(results, metrics):
    got = {r[0]: (float(r[3]), float(r[4])) for r in results["H1a"]}
    for channel, (d7, d30) in got.items():
        assert abs(d7 - metrics["d7_by_channel"][channel]) <= 0.11
        assert abs(d30 - metrics["d30_by_channel"][channel]) <= 0.11


def test_h1a_instagram_retains_about_half_as_well_as_referral(results):
    rows = results["H1a"]
    assert rows[0][0] == "instagram" and rows[-1][0] == "referral"      # sorted by D30
    d30 = {r[0]: float(r[4]) for r in rows}
    assert 0.35 < d30["instagram"] / d30["referral"] < 0.55


def test_h1b_gap_is_old_but_the_mix_is_new(results):
    rows = results["H1b"]
    assert len(rows) == 47
    weeks_insta_lower = sum(float(r[5]) < float(r[6]) for r in rows)
    assert weeks_insta_lower == len(rows)
    early = [float(r[2]) for r in rows if r[0] < "2026-09-21"]
    late = [float(r[2]) for r in rows if r[0] >= "2026-10-05"]
    assert max(early) < 30 < 40 < min(late)


def test_h1c_impact_is_consistent(results):
    signups, insta, other, lost, value, gov = map(float, results["H1c"][0])
    assert other > insta
    assert abs(lost - signups * (other - insta) / 100) <= 2
    assert abs(gov - lost * value) / gov < 0.01
    assert 300 < lost < 450


# ---------------------------------------------------------------- H2
def test_h2a_funnel_narrows_step_by_step(results):
    steps = {int(r[0]): int(r[2]) for r in results["H2a"]}
    assert [steps[i] for i in range(1, 6)] == sorted((steps[i] for i in range(1, 6)), reverse=True)
    assert 0 < steps[0] < steps[1]                     # search is optional


def test_h2b_only_android_tier2_payment_drops(results, metrics):
    got = {(r[0], int(r[1])): [float(x) for x in r[3:6]] for r in results["H2b"]}
    assert len(got) == 4
    for (os_, tier), (view_cart, cart_checkout, checkout_pay) in got.items():
        assert view_cart > 85 and cart_checkout > 90
        expected = metrics["payment_conversion"][f"{os_}_tier{tier}"]
        assert abs(checkout_pay - expected) < 1.5           # pandas: all dates, raw events
        if (os_, tier) == ("android", 2):
            assert 50 < checkout_pay < 60
        else:
            assert 82 < checkout_pay < 88


def test_h2c_impact_is_consistent(results):
    checkouts, conv, other, lost, aov, gov = map(float, results["H2c"][0])
    assert other - conv > 25
    assert abs(lost - checkouts * (other - conv) / 100) <= 30
    assert abs(gov - lost * aov) / gov < 0.01

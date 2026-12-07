"""Week 3, session 3: the one-tap checkout experiment readout.

Runs sql/week_03/03_experiment.sql query by query (read-only) and checks it against the pattern checker
and the planted design in config.yaml (control about 85% session conversion, +4% relative lift, no effect
on cancellations).
"""
import re
import time

import pytest

from conftest import SQL

FILE = SQL / "week_03" / "03_experiment.sql"
BLOCK = re.compile(r"^-- (E\d[b]?)\. .*$", flags=re.M)
LABELS = ["E1", "E2", "E3", "E3b", "E4", "E5", "E6"]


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


def test_file_has_header_and_seven_queries():
    text = FILE.read_text(encoding="utf-8")
    assert text.splitlines()[1].startswith("-- QuickBite: week 3, file 03 - ")
    assert "-f sql/week_03/03_experiment.sql" in text
    assert list(blocks()) == LABELS


def test_whole_file_runs_in_under_a_minute(results):
    assert results["seconds"] < 60


def test_e1_split_matches_pandas_and_passes(results, metrics):
    control, treatment, share, chi2, p, check, early = results["E1"][0]
    assert {"control": int(control), "treatment": int(treatment)} == metrics["exp_users"]
    assert check == "pass" and float(p) > 0.05
    assert int(early) < 10


def test_e2_primary_lift_is_significant_and_near_the_planted_4_percent(results):
    n_c, n_t, conv_c, conv_t, lift, rel, z, p, low, high = map(float, results["E2"][0])
    assert 2 < rel < 6
    assert p < 0.05 and z > 1.96
    assert 0 < low < lift < high
    assert abs(lift - (conv_t - conv_c)) < 0.011


def test_e3_guardrails(results):
    g = {r[0].split(" (")[0]: (float(r[3]), r[4]) for r in results["E3"]}
    assert g["AOV"][1] == "ok" and abs(g["AOV"][0]) < 2
    assert g["payment-failure rate"][0] < 0 and g["payment-failure rate"][1] == "ok"
    assert g["cancellation rate"][1] == "WORSE by more than 2%"          # by the literal rule


def test_e3b_cancellation_breach_is_noise_and_failures_really_fell(results):
    g = {r[0]: r for r in results["E3b"]}
    cancel, failure = g["cancellation rate"], g["payment-failure rate"]
    assert float(cancel[5]) > 0.05 and float(cancel[6]) < 0 < float(cancel[7])
    assert cancel[8].startswith("above the 2% line, but not significant")
    assert float(failure[3]) < 0 and float(failure[5]) < 0.05 and float(failure[7]) < 0


def test_e4_no_novelty_effect(results):
    lifts = [float(r[4]) for r in results["E4"]]
    assert len(lifts) == 2 and all(l > 0 for l in lifts)
    assert lifts[1] >= 0.5 * lifts[0]                 # the lift holds in week 2


def test_e5_one_tap_does_not_fix_android_tier2(results):
    seg = {r[0]: (float(r[2]), float(r[3])) for r in results["E5"]}
    assert seg["Android Tier-2"][0] < 75 < seg["everyone else"][0]


def test_e6_rule_says_no_recommendation_says_ship(results):
    lift, p, win, ok, by_rule, harm, recommendation, orders, gov = results["E6"][0]
    assert win == "t" and ok == "f" and harm == "f"
    assert by_rule == "DO NOT SHIP"
    assert recommendation.startswith("SHIP")
    assert float(orders) > 0 and float(gov) > float(orders) * 300

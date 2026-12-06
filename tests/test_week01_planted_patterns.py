"""Week 1: every planted pattern (business problem, H1-H5, experiment) is present in the data."""
import math


def test_aov_matches_benchmarks(metrics):
    assert 350 <= metrics["aov"]["food"] <= 450
    assert 650 <= metrics["aov"]["qc"] <= 750


def test_business_problem_signups_up_orders_flat(metrics):
    s, o = metrics["signups_by_quarter"], metrics["orders_by_quarter"]
    assert s[4] / s[3] >= 1.25, "Q4 signups should be well above Q3"
    assert 0.9 <= o[4] / o[3] <= 1.15, "Q4 orders should stay roughly flat"


def test_h1_instagram_retains_about_half_of_referral(metrics):
    d30 = metrics["d30_by_channel"]
    assert 0.3 <= d30["instagram"] / d30["referral"] <= 0.6
    assert min(d30, key=d30.get) == "instagram"


def test_h2_android_tier2_payment_drop(metrics):
    c = metrics["payment_conversion"]
    assert c["android_tier2"] < 65
    for seg in ("android_tier1", "ios_tier1", "ios_tier2"):
        assert c[seg] > 80, seg


def test_h3_two_late_orders_raise_churn(metrics):
    p = metrics["last_order_pct_by_late"]
    base = (p["0"] + p["1"]) / 2
    assert p["2+"] / base >= 2.0


def test_h4_coupons_make_no_real_difference(metrics):
    churn, n = metrics["coupon_churn_pct"], metrics["coupon_avg_orders"]
    assert abs(churn[True] - churn[False]) < 5, "H4 is planted FALSE: churn should be similar"
    assert n[True] / n[False] > 0.85


def test_h5_tier2_stores_below_break_even(metrics):
    per, tier = metrics["store_orders_per_day"], metrics["store_tier"]
    for store, value in per.items():
        if tier[store] == 1:
            assert value > 100, f"Tier-1 store {store} should be above break-even"
        else:
            assert 30 <= value < 100, f"Tier-2 store {store} should be below break-even"


def test_experiment_lift_and_balanced_split(metrics):
    users, conv = metrics["exp_users"], metrics["exp_conversion"]
    lift = conv["treatment"] / conv["control"]
    assert 1.02 <= lift <= 1.07, f"relative lift {lift:.3f}"
    total = users["control"] + users["treatment"]
    chi2 = sum((users[v] - total / 2) ** 2 / (total / 2) for v in users)
    p_value = math.erfc(math.sqrt(chi2 / 2))
    assert p_value > 0.01, "sample-ratio mismatch: the split should be close to 50/50"

"""Week 1: the generated CSV files are complete and consistent with the schema."""
import pandas as pd
import pytest
import yaml

from conftest import DATA, ROOT, TABLES, schema_columns

EXPECTED_ROWS = {  # (min, max) for the seeded data
    "users": (50_000, 50_000), "events": (4_500_000, 5_800_000), "orders": (550_000, 650_000),
    "order_items": (1_500_000, 2_000_000), "restaurants": (3_000, 3_000), "dark_stores": (8, 8),
    "skus": (500, 500), "inventory_snapshots": (1_000_000, 1_200_000), "delivery_partners": (1_400, 1_600),
    "experiments": (8_000, 15_000), "subscriptions": (15_000, 40_000), "dim_date": (365, 365),
}


def test_config_is_valid():
    cfg = yaml.safe_load((ROOT / "data_generation" / "config.yaml").read_text(encoding="utf-8"))
    assert abs(sum(c["weight"] for c in cfg["cities"]) - 1) < 1e-9
    for tier, mix in cfg["persona_mix"].items():
        assert len(mix) == len(cfg["personas"]) and abs(sum(mix) - 1) < 1e-9, f"tier {tier}"
    n_ch = len(cfg["users"]["channels"])
    for key in ("first_order_prob", "first_churn", "churn_per_order"):
        assert len(cfg["channels_behaviour"][key]) == n_ch
    assert abs(sum(cfg["events"]["early_fail_depth_probs"]) - 1) < 1e-9
    qc_cities = {s["city"] for s in cfg["dark_stores"]}
    assert qc_cities <= {c["name"] for c in cfg["cities"]}


def test_schema_defines_all_tables():
    assert sorted(schema_columns()) == sorted(TABLES)


@pytest.mark.parametrize("table", TABLES)
def test_csv_header_matches_schema(data_ready, table):
    with open(DATA / f"{table}.csv", encoding="utf-8") as f:
        header = f.readline().strip().split(",")
    assert header == schema_columns()[table], "CSV column order must match CREATE TABLE (\\copy maps by position)"


@pytest.mark.parametrize("table", TABLES)
def test_row_counts_in_expected_range(data_ready, table):
    with open(DATA / f"{table}.csv", encoding="utf-8") as f:
        n = sum(1 for _ in f) - 1
    lo, hi = EXPECTED_ROWS[table]
    assert lo <= n <= hi, f"{table}: {n:,} rows, expected {lo:,}-{hi:,}"


def test_primary_keys_unique(tables):
    assert tables["users"].user_id.is_unique
    assert tables["orders"].order_id.is_unique
    ev_ids = pd.read_csv(DATA / "events.csv", usecols=["event_id"]).event_id
    assert ev_ids.is_unique


def test_orders_have_exactly_one_place(tables):
    o = tables["orders"]
    food, qc = o.business_line.eq("food"), o.business_line.eq("qc")
    assert (food & o.restaurant_id.notna() & o.store_id.isna()).sum() == food.sum()
    assert (qc & o.store_id.notna() & o.restaurant_id.isna()).sum() == qc.sum()


def test_orders_reference_known_users_and_stay_in_2026(tables):
    o, u = tables["orders"], tables["users"]
    assert o.user_id.isin(u.user_id).all()
    assert o.order_ts.min() >= pd.Timestamp("2026-01-01")
    assert o.order_ts.max() < pd.Timestamp("2027-01-01")
    signup = o.merge(u[["user_id", "signup_ts"]], on="user_id")
    assert (signup.order_ts >= signup.signup_ts).all(), "no order may come before its user's signup"


def test_planted_data_quality_issues_exist(tables):
    """Week 2 cleaning needs these to find; they must not disappear silently."""
    o, u = tables["orders"], tables["users"]
    assert u.city.isna().sum() == 150
    assert (o.actual_mins < 0).sum() == 25
    assert ((o.status == "cancelled") & o.actual_mins.notna()).sum() > 0

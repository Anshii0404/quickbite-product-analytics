"""Quick pandas check that the planted patterns are present in data/*.csv.

Run after generate_data.py:   python data_generation/check_patterns.py
The same checks exist in SQL (sql/week_01/03_validation.sql); this script
exists so the generator can be tuned without loading PostgreSQL each time.
compute_metrics() is also used by the automated tests in tests/.
"""
from pathlib import Path

import numpy as np
import pandas as pd

DATA = Path(__file__).resolve().parent.parent / "data"
CUTOFF = pd.Timestamp("2026-12-01")  # last 30 days define churn
EXP_START, EXP_END = pd.Timestamp("2026-11-23"), pd.Timestamp("2026-12-07")


def load(data_dir: Path = DATA) -> dict:
    return {
        "users": pd.read_csv(data_dir / "users.csv", parse_dates=["signup_ts"]),
        "orders": pd.read_csv(data_dir / "orders.csv", parse_dates=["order_ts"]),
        "events": pd.read_csv(data_dir / "events.csv", usecols=["user_id", "session_id", "event_name"]),
        "experiments": pd.read_csv(data_dir / "experiments.csv"),
        "dark_stores": pd.read_csv(data_dir / "dark_stores.csv"),
    }


def compute_metrics(t: dict) -> dict:
    """Every planted pattern as plain numbers (percentages are 0-100)."""
    users, orders, ev, exp, stores = t["users"], t["orders"], t["events"], t["experiments"].copy(), t["dark_stores"]
    deliv = orders[orders["status"] == "delivered"].copy()
    m = {}

    m["aov"] = deliv.groupby("business_line")["gross_value"].mean().round(1).to_dict()

    s26 = users[users.signup_ts.dt.year == 2026]
    m["signups_by_quarter"] = s26.groupby(s26.signup_ts.dt.quarter).size().to_dict()
    m["orders_by_quarter"] = deliv.groupby(deliv.order_ts.dt.quarter).size().to_dict()
    m["orders_by_month"] = deliv.groupby(deliv.order_ts.dt.month).size().to_dict()

    # H1: D7 = order on days 1-7 after signup, D30 = days 8-30
    c = s26[s26.signup_ts < CUTOFF][["user_id", "acquisition_channel", "signup_ts"]]
    j = c.merge(deliv[["user_id", "order_ts"]], on="user_id", how="left")
    age = (j.order_ts.dt.normalize() - j.signup_ts.dt.normalize()).dt.days
    j = j.assign(d7=age.between(1, 7), d30=age.between(8, 30))
    r = j.groupby(["acquisition_channel", "user_id"])[["d7", "d30"]].max().groupby(level=0).mean() * 100
    m["d7_by_channel"] = r["d7"].round(1).to_dict()
    m["d30_by_channel"] = r["d30"].round(1).to_dict()

    # H2: checkout -> payment conversion per session, by device x tier
    ev = ev.assign(chk=ev.event_name.eq("checkout_start"), paid=ev.event_name.eq("payment_success"))
    s = ev.groupby("session_id").agg(user_id=("user_id", "first"), chk=("chk", "max"), paid=("paid", "max"))
    s = s[s.chk].merge(users[["user_id", "device_os", "city_tier"]], on="user_id").dropna(subset=["city_tier"])
    conv = s.groupby(["device_os", "city_tier"]).paid.mean() * 100
    m["payment_conversion"] = {f"{os}_tier{int(tier)}": round(v, 1) for (os, tier), v in conv.items()}

    # H3: chance an order is the user's last, by late deliveries so far (orders 3+, before Dec)
    d = deliv.sort_values(["user_id", "order_ts"]).copy()
    d["late"] = (d.actual_mins > d.promised_mins + 5).astype(int)
    d["n"] = d.groupby("user_id").cumcount() + 1
    d["late_so_far"] = d.groupby("user_id").late.cumsum()
    d["is_last"] = d.groupby("user_id").order_ts.shift(-1).isna()
    h = d[(d.n >= 3) & (d.order_ts < CUTOFF)]
    bucket = np.where(h.late_so_far >= 2, "2+", h.late_so_far.astype(str))
    m["last_order_pct_by_late"] = (h.groupby(bucket).is_last.mean() * 100).round(2).to_dict()

    # H4: coupon-heavy vs other users (3+ delivered orders, welcome coupon excluded)
    d["coupon_used"] = d.coupon_code.notna() & (d.coupon_code != "WELCOME50")
    g = d.groupby("user_id").agg(n=("order_id", "size"), coupon=("coupon_used", "mean"), last=("order_ts", "max"))
    g = g[g.n >= 3]
    g["heavy"] = g.coupon >= 0.5
    m["coupon_churn_pct"] = (g.groupby("heavy")["last"].apply(lambda x: (x < CUTOFF).mean() * 100)).round(1).to_dict()
    m["coupon_avg_orders"] = g.groupby("heavy").n.mean().round(1).to_dict()

    # H5: delivered QC orders per store per day over the last 90 days
    q = deliv[(deliv.business_line == "qc") & (deliv.order_ts >= "2026-10-03")]
    per = (q.groupby("store_id").size() / 90).round(1)
    m["store_orders_per_day"] = {int(k): v for k, v in per.items()}
    m["store_tier"] = dict(zip(stores.store_id.astype(int), stores.city_tier.astype(int)))

    # Experiment: share of assigned users with an order in the window
    win = orders[(orders.order_ts >= EXP_START) & (orders.order_ts < EXP_END)]
    exp["converted"] = exp.user_id.isin(win.user_id)
    m["exp_users"] = exp.groupby("variant").size().to_dict()
    m["exp_conversion"] = (exp.groupby("variant").converted.mean() * 100).round(2).to_dict()
    return m


def main():
    m = compute_metrics(load())
    print("\n== Volumes / AOV:", m["aov"])
    print("\n== Business problem")
    print("  signups by quarter:", m["signups_by_quarter"])
    print("  orders by quarter: ", m["orders_by_quarter"])
    print("\n== H1: retention by channel (D7, D30 %)")
    for ch in sorted(m["d30_by_channel"], key=m["d30_by_channel"].get):
        print(f"  {ch:<15} {m['d7_by_channel'][ch]:>6} {m['d30_by_channel'][ch]:>6}")
    print("\n== H2: checkout -> payment conversion %:", m["payment_conversion"])
    print("\n== H3: % of orders that are the user's last, by late orders so far:", m["last_order_pct_by_late"])
    print("\n== H4: coupon-heavy (True) vs others - churn %:", m["coupon_churn_pct"],
          " avg orders:", m["coupon_avg_orders"])
    print("\n== H5: QC orders per store per day (break-even 100):", m["store_orders_per_day"])
    print("\n== Experiment: users", m["exp_users"], " conversion %", m["exp_conversion"])


if __name__ == "__main__":
    main()

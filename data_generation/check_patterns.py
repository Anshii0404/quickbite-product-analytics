"""Quick pandas check that the planted patterns are present in data/*.csv.

Run after generate_data.py:   python data_generation/check_patterns.py
The same checks exist in SQL (sql/checks/week1_validation.sql); this script
exists so the generator can be tuned without loading PostgreSQL each time.
"""
from pathlib import Path

import numpy as np
import pandas as pd

DATA = Path(__file__).resolve().parent.parent / "data"
CUTOFF = pd.Timestamp("2026-12-01")  # last 30 days define churn


def main():
    users = pd.read_csv(DATA / "users.csv", parse_dates=["signup_ts"])
    orders = pd.read_csv(DATA / "orders.csv", parse_dates=["order_ts"])
    ev = pd.read_csv(DATA / "events.csv", usecols=["user_id", "session_id", "event_name"])
    exp = pd.read_csv(DATA / "experiments.csv")
    stores = pd.read_csv(DATA / "dark_stores.csv")
    deliv = orders[orders["status"] == "delivered"].copy()

    print("\n== Volumes")
    for f in sorted(DATA.glob("*.csv")):
        n = sum(1 for _ in open(f, encoding="utf-8")) - 1
        print(f"  {f.stem:<20} {n:>10,}")
    print(f"  AOV food {deliv.loc[deliv.business_line == 'food', 'gross_value'].mean():.0f}, "
          f"qc {deliv.loc[deliv.business_line == 'qc', 'gross_value'].mean():.0f}")

    print("\n== Business problem: delivered orders and signups by quarter (2026)")
    q_orders = deliv.groupby(deliv.order_ts.dt.quarter).size()
    s26 = users[users.signup_ts.dt.year == 2026]
    q_signups = s26.groupby(s26.signup_ts.dt.quarter).size()
    print(pd.DataFrame({"orders": q_orders, "signups": q_signups}).to_string())
    m = deliv.groupby(deliv.order_ts.dt.month).size()
    print("  monthly orders:", m.tolist())

    print("\n== H1: D7 / D30 retention by channel (2026 signups before Dec)")
    c = s26[s26.signup_ts < CUTOFF][["user_id", "acquisition_channel", "signup_ts"]]
    j = c.merge(deliv[["user_id", "order_ts"]], on="user_id", how="left")
    j["age"] = (j.order_ts.dt.normalize() - j.signup_ts.dt.normalize()).dt.days
    j["d7"] = j.age.between(1, 7)
    j["d30"] = j.age.between(8, 30)
    r = j.groupby(["acquisition_channel", "user_id"])[["d7", "d30"]].max().groupby(level=0).mean() * 100
    print(r.round(1).sort_values("d30").to_string())

    print("\n== H2: checkout -> payment conversion by device x tier (sessions)")
    s = ev.groupby("session_id").agg(user_id=("user_id", "first"),
                                     chk=("event_name", lambda x: (x == "checkout_start").any()),
                                     paid=("event_name", lambda x: (x == "payment_success").any()))
    s = s[s.chk].merge(users[["user_id", "device_os", "city_tier"]], on="user_id")
    print((s.groupby(["device_os", "city_tier"]).paid.mean() * 100).round(1).to_string())

    print("\n== H3: chance an order is the user's last, by late deliveries so far (orders 3+, before Dec)")
    d = deliv.sort_values(["user_id", "order_ts"]).copy()
    d["late"] = (d.actual_mins > d.promised_mins + 5).astype(int)
    d["n"] = d.groupby("user_id").cumcount() + 1
    d["late_so_far"] = d.groupby("user_id").late.cumsum()
    d["is_last"] = d.groupby("user_id").order_ts.shift(-1).isna()
    h = d[(d.n >= 3) & (d.order_ts < CUTOFF)]
    h = h.assign(bucket=np.where(h.late_so_far >= 2, "2+", h.late_so_far.astype(str)))
    print((h.groupby("bucket").is_last.mean() * 100).round(2).to_string())

    print("\n== H4: coupon-heavy vs other users (3+ delivered orders, welcome coupon excluded) - should look similar")
    d["coupon_used"] = d.coupon_code.notna() & (d.coupon_code != "WELCOME50")
    g = d.groupby("user_id").agg(n=("order_id", "size"), coupon=("coupon_used", "mean"),
                                 last=("order_ts", "max"))
    g = g[g.n >= 3]
    g["coupon_heavy"] = g.coupon >= 0.5
    print(g.groupby("coupon_heavy").agg(users=("n", "size"), avg_orders=("n", "mean"),
                                        churn_pct=("last", lambda x: (x < CUTOFF).mean() * 100)).round(1).to_string())

    print("\n== H5: delivered QC orders per store per day, Oct 3 - Dec 31 (break-even = 100)")
    q = deliv[(deliv.business_line == "qc") & (deliv.order_ts >= "2026-10-03")]
    per = q.groupby("store_id").size() / 90
    print(stores.set_index("store_id")[["store_name", "city_tier"]].assign(orders_per_day=per.round(1)).to_string())

    print("\n== Experiment: share of assigned users with an order in the window")
    win = orders[(orders.order_ts >= "2026-11-23") & (orders.order_ts < "2026-12-07")]
    exp["converted"] = exp.user_id.isin(win.user_id)
    print(exp.groupby("variant").agg(users=("user_id", "size"), conversion=("converted", "mean")).round(4).to_string())


if __name__ == "__main__":
    main()

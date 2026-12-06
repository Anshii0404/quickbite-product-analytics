"""QuickBite synthetic data generator.

Builds the 12 CSV files for the QuickBite product-analytics project from
data_generation/config.yaml. Run it from the project folder:

    python data_generation/generate_data.py

The data is a simulated 10% user sample of a food-delivery and quick-commerce
app for calendar year 2026. Patterns for hypotheses H1-H5 and the one-tap
checkout experiment are planted on purpose (see config.yaml); random noise
sits around every pattern, so query results will not match the targets exactly.
"""
from __future__ import annotations

import argparse
import bisect
import random
import time
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parent.parent

CUISINE_MENUS = {
    "North Indian": [("Paneer Butter Masala", "Main course", 260), ("Dal Makhani", "Main course", 220),
                     ("Butter Naan", "Bread", 50), ("Tandoori Roti", "Bread", 30), ("Chicken Tikka", "Starter", 290),
                     ("Jeera Rice", "Rice", 150), ("Gulab Jamun", "Dessert", 90), ("Sweet Lassi", "Beverage", 80)],
    "South Indian": [("Masala Dosa", "Main course", 120), ("Idli Vada Combo", "Main course", 100),
                     ("Uttapam", "Main course", 130), ("Filter Coffee", "Beverage", 50), ("Medu Vada", "Starter", 70),
                     ("Curd Rice", "Rice", 110), ("Kesari Bath", "Dessert", 70)],
    "Chinese": [("Veg Hakka Noodles", "Main course", 180), ("Chicken Fried Rice", "Rice", 210),
                ("Veg Manchurian", "Starter", 190), ("Chilli Chicken", "Starter", 250), ("Spring Rolls", "Starter", 160),
                ("Hot and Sour Soup", "Starter", 130), ("Iced Tea", "Beverage", 90)],
    "Biryani": [("Chicken Dum Biryani", "Rice", 290), ("Veg Biryani", "Rice", 220), ("Mutton Biryani", "Rice", 380),
                ("Raita", "Starter", 50), ("Mirchi Ka Salan", "Main course", 90), ("Double Ka Meetha", "Dessert", 110)],
    "Pizza and Fast Food": [("Margherita Pizza", "Main course", 240), ("Farmhouse Pizza", "Main course", 340),
                            ("Veg Burger", "Main course", 140), ("Chicken Burger", "Main course", 190),
                            ("French Fries", "Starter", 110), ("Garlic Bread", "Starter", 130), ("Cold Coffee", "Beverage", 120)],
    "Desserts and Bakery": [("Chocolate Brownie", "Dessert", 120), ("Red Velvet Pastry", "Dessert", 140),
                            ("Blueberry Cheesecake", "Dessert", 190), ("Ice Cream Tub", "Dessert", 220),
                            ("Hot Chocolate", "Beverage", 150)],
    "Healthy": [("Quinoa Salad Bowl", "Main course", 280), ("Grilled Chicken Bowl", "Main course", 320),
                ("Fruit Bowl", "Starter", 160), ("Green Smoothie", "Beverage", 170), ("Paneer Wrap", "Main course", 210)],
}
CUISINE_WEIGHTS = [0.24, 0.16, 0.16, 0.16, 0.14, 0.07, 0.07]

SKU_CATALOGUE = {  # category: (share, price range in rupees, products)
    "Fruits and Vegetables": (0.18, (30, 160), ["Bananas", "Apples", "Onions", "Tomatoes", "Potatoes", "Spinach", "Mangoes", "Carrots"]),
    "Dairy and Bread": (0.15, (25, 140), ["Toned Milk", "Curd", "Paneer", "Butter", "Brown Bread", "Eggs", "Cheese Slices"]),
    "Snacks": (0.15, (20, 120), ["Potato Chips", "Namkeen Mix", "Cookies", "Chocolate Bar", "Nachos", "Roasted Peanuts"]),
    "Beverages": (0.12, (30, 180), ["Cola", "Orange Juice", "Green Tea", "Instant Coffee", "Energy Drink", "Coconut Water"]),
    "Staples": (0.14, (60, 450), ["Basmati Rice", "Toor Dal", "Atta", "Sunflower Oil", "Sugar", "Rock Salt"]),
    "Instant Food": (0.10, (15, 150), ["Instant Noodles", "Ready Poha", "Pasta", "Frozen Peas", "Oats"]),
    "Personal Care": (0.08, (40, 320), ["Shampoo", "Toothpaste", "Soap Bar", "Face Wash", "Deodorant"]),
    "Household": (0.08, (40, 300), ["Dishwash Gel", "Detergent", "Floor Cleaner", "Garbage Bags", "Tissue Roll"]),
}
BRANDS = ["FreshFarm", "GoodHarvest", "DailyBasket", "SnackCo", "PureNest", "UrbanPantry", "BrightHome", "Sipz"]
SIZES = ["Small", "Regular", "Large", "Family Pack"]
REST_ADJ = ["Spice", "Royal", "Urban", "Golden", "Green", "Tasty", "Little", "Grand", "Desi", "Happy", "Coastal", "Midnight"]
REST_NOUN = ["Kitchen", "Tandoor", "Bowl", "Express", "Corner", "House", "Cafe", "Diner", "Grill", "Dhaba", "Bites", "Table"]
COUPONS = {"food": ["SAVE20", "FLAT100"], "qc": ["QUICK15", "SAVE20"]}


def to_ts(start: pd.Timestamp, days) -> pd.Series:
    """Convert float day offsets from 1 Jan into timestamps rounded to the second."""
    secs = np.round(np.asarray(days, dtype=float) * 86400).astype("int64")
    return pd.Series(start + pd.to_timedelta(secs, unit="s"))


def cdf(weights):
    w = np.asarray(weights, dtype=float)
    return (np.cumsum(w) / w.sum()).tolist()


class Generator:
    def __init__(self, cfg: dict):
        self.cfg = cfg
        self.rng = np.random.default_rng(cfg["seed"])
        self.py = random.Random(cfg["seed"])
        self.year = cfg["year"]
        self.start = pd.Timestamp(f"{self.year}-01-01")
        self.dates = pd.date_range(self.start, f"{self.year}-12-31", freq="D")
        self.ndays = len(self.dates)

    def day(self, value) -> int:
        """Day offset from 1 Jan of the simulated year for a date or ISO string."""
        return (pd.Timestamp(value) - self.start).days

    # ------------------------------------------------------------------ calendar
    def build_calendar(self):
        c = self.cfg["calendar"]
        dow = self.dates.dayofweek.values
        fest = (self.dates >= pd.Timestamp(c["festive_start"])) & (self.dates <= pd.Timestamp(c["festive_end"]))
        mult = np.where(dow >= 5, c["weekend_mult"], 1.0) * np.where(fest, c["festive_mult"], 1.0)
        self.mult = mult.tolist()
        self.mmax = float(mult.max())
        self.festive = fest.tolist()
        self.dim_date = pd.DataFrame({
            "calendar_date": self.dates.date,
            "week_start": (self.dates - pd.to_timedelta(dow, unit="D")).date,
            "month": self.dates.month,
            "month_name": self.dates.strftime("%b"),
            "quarter": self.dates.quarter,
            "day_of_week": self.dates.strftime("%a"),
            "is_weekend": dow >= 5,
            "is_festive": fest,
        })

    # ------------------------------------------------------------------ cities and stores
    def build_places(self):
        self.cities = self.cfg["cities"]
        self.city_names = [c["name"] for c in self.cities]
        self.city_tier = [c["tier"] for c in self.cities]
        self.city_w = np.array([c["weight"] for c in self.cities], dtype=float)
        self.city_w /= self.city_w.sum()

        rows, self.store_open = [], []
        self.city_stores = {i: [] for i in range(len(self.cities))}
        for s in self.cfg["dark_stores"]:
            ci = self.city_names.index(s["city"])
            idx = len(rows)
            rows.append({"store_id": s["store_id"], "store_name": s["name"], "city": s["city"],
                         "city_tier": self.city_tier[ci], "opened_date": pd.Timestamp(s["opened"]).date(),
                         "daily_capacity": s["capacity"]})
            self.store_open.append(self.day(s["opened"]))
            self.city_stores[ci].append(idx)
        self.dark_stores = pd.DataFrame(rows)
        self.store_ids = self.dark_stores["store_id"].tolist()
        self.store_tier = self.dark_stores["city_tier"].tolist()
        # first day each city has quick commerce
        self.city_qc_day = {ci: min(self.store_open[s] for s in st) if st else 10**6
                            for ci, st in self.city_stores.items()}

    def build_restaurants(self):
        rc = self.cfg["restaurants"]
        n = rc["total"]
        r = self.rng
        city = r.choice(len(self.cities), n, p=self.city_w)
        cuisines = list(CUISINE_MENUS)
        cuisine = r.choice(len(cuisines), n, p=np.array(CUISINE_WEIGHTS) / sum(CUISINE_WEIGHTS))
        rating = np.clip(r.normal(4.0, 0.35, n), 3.0, 4.9).round(1)
        popularity = (r.pareto(1.3, n) + 1) * (1 + 0.15 * (rating - 4.0))
        onboard = np.where(r.random(n) < rc["pre_2026_share"], r.integers(-1400, 0, n), r.integers(0, 330, n))
        names = [f"{self.py.choice(REST_ADJ)} {self.py.choice(REST_NOUN)}" for _ in range(n)]
        self.rest_cuisine = cuisine
        self.rest_price_mult = r.uniform(0.8, 1.35, n)
        self.restaurants = pd.DataFrame({
            "restaurant_id": np.arange(1, n + 1),
            "restaurant_name": names,
            "city": [self.city_names[c] for c in city],
            "cuisine": [cuisines[c] for c in cuisine],
            "rating": rating,
            "commission_pct": r.integers(16, 26, n),
            "onboarded_date": to_ts(self.start, onboard).dt.date,
        })
        # per city: restaurants sorted by onboarding day, with cumulative popularity for weighted picks
        self.city_rest = {}
        for ci in range(len(self.cities)):
            idx = np.flatnonzero(city == ci)
            idx = idx[np.argsort(onboard[idx], kind="stable")]
            self.city_rest[ci] = (onboard[idx].tolist(), np.cumsum(popularity[idx]).tolist(), idx.tolist())

    def build_skus_and_inventory(self):
        st = self.cfg["stock"]
        n = st["skus"]
        r = self.rng
        cats = list(SKU_CATALOGUE)
        shares = np.array([SKU_CATALOGUE[c][0] for c in cats])
        cat = r.choice(len(cats), n, p=shares / shares.sum())
        names, prices = [], []
        for c in cat:
            _, (lo, hi), products = SKU_CATALOGUE[cats[c]]
            names.append(f"{self.py.choice(BRANDS)} {self.py.choice(products)} {self.py.choice(SIZES)}")
            prices.append(round(self.py.uniform(lo, hi)))
        self.sku_price = np.array(prices)
        pop = 1.0 / np.arange(1, n + 1) ** 0.9
        self.sku_pop = r.permutation(pop / pop.sum())
        self.skus = pd.DataFrame({
            "sku_id": np.arange(1, n + 1),
            "sku_name": names,
            "category": [cats[c] for c in cat],
            "brand": [nm.split(" ")[0] for nm in names],
            "mrp": self.sku_price,
            "margin_pct": r.integers(8, 31, n),
        })
        base_oos = r.beta(1.2, 40, n)
        nstores = len(self.store_ids)
        self.inv = np.ones((nstores, self.ndays, n), dtype=bool)
        frames = []
        for s in range(nstores):
            p = np.clip(base_oos * st["tier_oos_factor"][self.store_tier[s]], 0, 0.9)
            self.inv[s] = r.random((self.ndays, n)) >= p[None, :]
            d0 = max(self.store_open[s], 0)
            days = np.arange(d0, self.ndays)
            frames.append(pd.DataFrame({
                "store_id": self.store_ids[s],
                "sku_id": np.tile(np.arange(1, n + 1), len(days)),
                "snapshot_date": np.repeat(self.dates[d0:].date, n),
                "in_stock": self.inv[s, d0:, :].ravel(),
            }))
        self.inventory = pd.concat(frames, ignore_index=True)

    def build_partners(self):
        pc = self.cfg["partners"]
        r = self.rng
        rows = []
        # food partners per city; store partners per dark store
        food_counts = np.maximum(10, np.round(self.city_w * pc["food_total"]).astype(int))
        for ci, k in enumerate(food_counts):
            join = np.where(r.random(k) < 0.55, r.integers(-700, 0, k), r.integers(0, 330, k))
            rows += [(ci, None, int(j)) for j in join]
        for s, sid in enumerate(self.store_ids):
            k = pc["per_store"]
            o = max(self.store_open[s], -700)
            join = np.where(r.random(k) < 0.5, r.integers(o - 20, o + 10, k), r.integers(o + 10, 330, k))
            ci = self.city_names.index(self.dark_stores.loc[s, "city"])
            rows += [(ci, sid, int(j)) for j in join]
        df = pd.DataFrame(rows, columns=["ci", "store_id", "join_day"])
        df["partner_id"] = np.arange(1, len(df) + 1)
        self.food_pool, self.store_pool = {}, {}
        for ci, g in df[df["store_id"].isna()].groupby("ci"):
            g = g.sort_values("join_day")
            self.food_pool[ci] = (g["join_day"].tolist(), g["partner_id"].tolist())
        for sid, g in df[df["store_id"].notna()].groupby("store_id"):
            g = g.sort_values("join_day")
            self.store_pool[self.store_ids.index(int(sid))] = (g["join_day"].tolist(), g["partner_id"].tolist())
        self.partners = pd.DataFrame({
            "partner_id": df["partner_id"],
            "city": [self.city_names[c] for c in df["ci"]],
            "store_id": df["store_id"].astype("Int64"),
            "joined_date": to_ts(self.start, df["join_day"]).dt.date,
        })

    # ------------------------------------------------------------------ users
    def build_users(self):
        uc = self.cfg["users"]
        r = self.rng
        n = uc["total"]
        pre = r.random(n) < uc["pre_2026_share"]
        month_w = np.array(uc["monthly_signup_weights"], dtype=float)
        month = r.choice(12, n, p=month_w / month_w.sum())
        month_start = np.array([self.day(date(self.year, m + 1, 1)) for m in range(12)])
        month_len = np.array([pd.Timestamp(self.year, m + 1, 1).days_in_month for m in range(12)])
        signup = np.where(pre, r.uniform(-365, 0, n), month_start[month] + r.uniform(0, 1, n) * month_len[month])
        signup = np.floor(signup) + r.uniform(0.33, 0.97, n)  # daytime signups
        city = r.choice(len(self.cities), n, p=self.city_w)
        tier = np.array(self.city_tier)[city]
        android = r.random(n) < np.where(tier == 1, uc["android_share"][1], uc["android_share"][2])
        q4 = (~pre) & (month >= 9)
        mix_a = np.array(uc["channel_mix_jan_sep"]); mix_b = np.array(uc["channel_mix_oct_dec"])
        channel = np.where(q4, r.choice(4, n, p=mix_b / mix_b.sum()), r.choice(4, n, p=mix_a / mix_a.sum()))
        pm = self.cfg["persona_mix"]
        persona = np.where(tier == 1, r.choice(5, n, p=pm[1]), r.choice(5, n, p=pm[2]))
        order = np.argsort(signup, kind="stable")  # user_id follows signup order
        self.u_signup = signup[order]
        self.u_pre = pre[order]
        self.u_city = city[order]
        self.u_tier = tier[order]
        self.u_android = android[order]
        self.u_channel = channel[order]
        self.u_persona = persona[order]
        self.n_users = n

    # ------------------------------------------------------------------ order lifecycle
    def setup_lifecycle(self):
        cfg = self.cfg
        self.persona_names = list(cfg["personas"])
        P = [cfg["personas"][p] for p in self.persona_names]
        self.p_rate = [p["annual_orders"] / 365.0 for p in P]
        self.p_qc = [p["qc_share"] for p in P]
        self.p_coupon = [p["coupon_prob"] for p in P]
        self.p_churn = [p["churn_mult"] for p in P]
        self.p_basket = np.array([p["basket_mult"] for p in P])
        self.p_hours = [cdf(cfg["hour_profiles"][p["hours"]]) for p in P]
        cb = cfg["channels_behaviour"]
        self.ch_first_prob, self.ch_first_churn, self.ch_churn = cb["first_order_prob"], cb["first_churn"], cb["churn_per_order"]
        self.d = cfg["delivery"]
        e = cfg["experiment"]
        self.exp_start, self.exp_end = self.day(e["start"]), self.day(e["end"])
        # plain-list copies: much faster than numpy scalars inside the per-order loop
        self.L_city, self.L_tier = self.u_city.tolist(), self.u_tier.tolist()
        self.L_persona, self.L_channel = self.u_persona.tolist(), self.u_channel.tolist()
        self.L_signup, self.L_pre = self.u_signup.tolist(), self.u_pre.tolist()
        self.exp_variant = {}   # user index -> (variant, assigned day float)
        self.member_end = {}    # user index -> last day of current membership chain
        self.subs = []

    def next_time(self, t: float, rate: float) -> float:
        """Next order time via thinning: candidates at the peak rate, kept in proportion to the day's multiplier."""
        py, mult, mmax = self.py, self.mult, self.mmax
        while True:
            t += py.expovariate(rate * mmax)
            if t >= self.ndays:
                return t
            if py.random() * mmax < mult[int(t)]:
                return t

    def is_member(self, u: int, d: int) -> bool:
        return self.member_end.get(u, -1) >= d

    def maybe_join(self, u: int, d: int):
        m = self.cfg["membership"]
        plans = m["plans"]
        pick = plans[0] if self.py.random() < plans[0]["share"] else plans[1]
        s = d
        while s < self.ndays:
            e = s + pick["days"] - 1
            self.subs.append((u, pick["plan"], s, e, pick["price"]))
            self.member_end[u] = e
            if self.py.random() >= m["renew_prob"]:
                break
            s = e + 1

    def make_order(self, u: int, t: float, first_ever: bool):
        """Create one order for user u at time t (days). Returns the order tuple."""
        py = self.py
        d = int(t)
        ci, tier, p = self.L_city[u], self.L_tier[u], self.L_persona[u]
        qc_ok = d >= self.city_qc_day[ci]
        line = "qc" if qc_ok and py.random() < self.p_qc[p] * self.cfg["tier_qc_mult"][tier] else "food"
        hour = bisect.bisect_left(self.p_hours[p], py.random())
        ts = d + (hour * 60 + py.random() * 60) / 1440.0
        if ts < self.L_signup[u]:
            ts = self.L_signup[u] + py.uniform(0.005, 0.05)
        d = min(int(ts), self.ndays - 1)
        rest = store = None
        oos_sku = -1
        if line == "food":
            days, cumw, ids = self.city_rest[ci]
            k = max(1, bisect.bisect_right(days, d))
            rest = ids[bisect.bisect_left(cumw, py.random() * cumw[k - 1])]
            joins, pids = self.food_pool[ci]
            promised = py.choice(self.d["promised_mins"]["food"])
        else:
            opened = [s for s in self.city_stores[ci] if self.store_open[s] <= d]
            store = py.choice(opened)
            joins, pids = self.store_pool[store]
            promised = py.choice(self.d["promised_mins"]["qc"])
        k = max(1, bisect.bisect_right(joins, d))
        j = py.randrange(k)
        partner, new_partner = pids[j], (d - joins[j]) < self.d["new_partner_days"]
        cancelled = py.random() < self.d["cancel_rate"]
        p_late = self.d["late_prob"][line][tier] + (self.d["festive_late_add"] if self.festive[d] else 0.0) \
            + (self.d["new_partner_late_add"] if new_partner else 0.0)
        late = py.random() < p_late
        delay = 5 + py.expovariate(1 / 7.0) + 0.5 if late else py.uniform(-8 if line == "food" else -4, 4.9)
        actual = max(3, round(promised + delay))
        late = actual > promised + self.d["late_tolerance_mins"]
        if first_ever and py.random() < self.cfg["coupons"]["welcome_prob"]:
            coupon = "WELCOME50"
        elif py.random() < self.p_coupon[p]:
            coupon = py.choice(COUPONS[line])
        else:
            coupon = None
        if line == "qc" and not cancelled and py.random() < self.cfg["stock"]["oos_session_prob"][self.store_tier[store]]:
            out = np.flatnonzero(~self.inv[store, d])
            if len(out):
                oos_sku = int(out[py.randrange(len(out))])
        return (u, ts, line, rest, store, partner, coupon, cancelled, promised, actual,
                self.is_member(u, d), oos_sku, late and not cancelled)

    def simulate_orders(self):
        cfg, py = self.cfg, self.py
        ms = cfg["membership"]
        orders = []
        pre_churned = cfg["users"]["pre_2026_already_churned"]
        for u in range(self.n_users):
            ch, p, tier = self.L_channel[u], self.L_persona[u], self.L_tier[u]
            rate = self.p_rate[p] * cfg["tier_rate_mult"][tier]
            pre = self.L_pre[u]
            if pre:
                if py.random() < pre_churned:
                    continue
                t = self.next_time(0.0, rate)
            else:
                if py.random() > self.ch_first_prob[ch]:
                    continue
                t = self.L_signup[u] + py.expovariate(1 / cfg["channels_behaviour"]["first_order_delay_days"])
            n_done, late_count = 0, 0
            while t < self.ndays:
                o = self.make_order(u, t, first_ever=(not pre and n_done == 0))
                orders.append(o)
                d = int(o[1])
                if self.exp_start <= d <= self.exp_end and u not in self.exp_variant:
                    self.exp_variant[u] = (py.random() < 0.5, o[1] - py.uniform(0.002, 0.008))
                if o[7]:  # cancelled: no effect on lifecycle
                    t = self.next_time(o[1], rate)
                    continue
                n_done += 1
                late_count += o[12]
                if n_done >= ms["min_orders"] and not self.is_member(u, d) and py.random() < ms["join_prob_per_order"]:
                    self.maybe_join(u, d)
                if n_done == 1 and not pre:
                    churn = self.ch_first_churn[ch]
                else:
                    churn = self.ch_churn[ch] * self.p_churn[p]
                    if late_count >= 2:
                        churn *= self.d["late_churn_mult"]
                if o[11] >= 0:
                    churn += cfg["stock"]["oos_churn_add"]
                if py.random() < churn:
                    break
                r = rate * (ms["order_rate_mult"] if self.is_member(u, d) else 1.0)
                t = self.next_time(o[1], r)
        self.raw_orders = orders

    def simulate_experiment(self):
        """Add checkout-only users to the test and plant the treatment lift (see config: experiment)."""
        e = self.cfg["experiment"]
        py = self.py
        ordered = list(self.exp_variant)
        cols = ["u", "ts"]
        o = pd.DataFrame([(x[0], x[1]) for x in self.raw_orders], columns=cols)
        recent = o[(o["ts"] >= self.exp_start - 45) & (o["ts"] < self.exp_start)]["u"].unique()
        pool = np.setdiff1d(recent, np.array(ordered))
        pc = e["control_conversion"]
        n_fail = min(len(pool), round(len(ordered) * (1 - pc) / pc))
        fail_users = self.rng.choice(pool, n_fail, replace=False)
        self.exp_failed_only = {}
        for u in fail_users:
            u = int(u)
            self.exp_variant[u] = (py.random() < 0.5, self.exp_start + py.uniform(0, self.exp_end - self.exp_start + 1))
            self.exp_failed_only[u] = True
        # treatment converts relative_lift better: flip that many treatment failed-only users to converted
        conv = {False: [0, 0], True: [0, 0]}
        for u, (v, _) in self.exp_variant.items():
            conv[v][1] += 1
            conv[v][0] += 0 if u in self.exp_failed_only else 1
        target = pc * (1 + e["relative_lift"]) * conv[True][1]
        flips = max(0, round(target - conv[True][0]))
        candidates = [u for u in self.exp_failed_only if self.exp_variant[u][0]]
        py.shuffle(candidates)
        for u in candidates[:flips]:
            del self.exp_failed_only[u]
            t = self.exp_variant[u][1] + py.uniform(0.002, 0.006)
            self.raw_orders.append(self.make_order(u, t, first_ever=False))

    # ------------------------------------------------------------------ tables from the simulation
    def build_orders_and_items(self):
        cols = ["u", "ts", "line", "rest", "store", "partner", "coupon", "cancelled", "promised", "actual",
                "member", "oos_sku", "late"]
        o = pd.DataFrame(self.raw_orders, columns=cols).sort_values("ts", kind="stable").reset_index(drop=True)
        o["order_id"] = np.arange(1, len(o) + 1)
        r = self.rng
        n = len(o)
        is_qc = (o["line"] == "qc").to_numpy()
        basket = self.p_basket[self.u_persona[o["u"].to_numpy()]]
        n_items = np.where(is_qc, 2 + r.poisson(2.1 * basket), 1 + r.poisson(1.0 * basket))
        n_items = np.minimum(n_items, np.where(is_qc, 12, 6))
        oi = np.repeat(np.arange(n), n_items)
        qc_item = is_qc[oi]
        m = len(oi)
        sku = np.full(m, -1)
        sku[qc_item] = r.choice(len(self.sku_price), qc_item.sum(), p=self.sku_pop)
        price = np.zeros(m)
        price[qc_item] = self.sku_price[sku[qc_item]]
        menu_item = np.empty(m, dtype=object)
        category = np.empty(m, dtype=object)
        category[qc_item] = self.skus["category"].to_numpy()[sku[qc_item]]
        rest_idx = o["rest"].to_numpy()[oi]
        cuisines = list(CUISINE_MENUS)
        for c, name in enumerate(cuisines):
            mask = (~qc_item) & (self.rest_cuisine[np.where(qc_item, 0, rest_idx).astype(int)] == c)
            menu = CUISINE_MENUS[name]
            pick = r.integers(0, len(menu), mask.sum())
            menu_item[mask] = [menu[i][0] for i in pick]
            category[mask] = [menu[i][1] for i in pick]
            price[mask] = np.round(np.array([menu[i][2] for i in pick]) *
                                   self.rest_price_mult[rest_idx[mask].astype(int)])
        qty = 1 + r.poisson(np.where(qc_item, 0.35, 0.15))
        self.order_items = pd.DataFrame({
            "order_item_id": np.arange(1, m + 1),
            "order_id": o["order_id"].to_numpy()[oi],
            "sku_id": pd.array(np.where(qc_item, sku + 1, 0), dtype="Int64").astype("Int64"),
            "menu_item": menu_item,
            "category": category,
            "qty": qty,
            "unit_price": price,
        })
        self.order_items.loc[~qc_item, "sku_id"] = pd.NA
        gross = np.bincount(oi, weights=qty * price, minlength=n)
        first_sku = np.full(n, -1)
        first_pos = np.r_[0, np.cumsum(n_items)[:-1]]
        first_sku[is_qc] = sku[first_pos[is_qc]]

        # discounts and fees
        code = o["coupon"].fillna("").to_numpy()
        disc = np.zeros(n)
        disc = np.where(code == "WELCOME50", np.minimum(gross * 0.5, 100), disc)
        disc = np.where(code == "SAVE20", np.minimum(gross * 0.2, 80), disc)
        disc = np.where((code == "FLAT100") & (gross >= 499), 100, disc)
        disc = np.where(code == "QUICK15", np.minimum(gross * 0.15, 60), disc)
        member = o["member"].to_numpy()
        fee = np.where(is_qc, np.where(gross >= 199, 0, 25), np.where(gross >= 600, 20, 39))
        fee = np.where(member, 0, fee)

        status = np.where(o["cancelled"], "cancelled", "delivered")
        actual = o["actual"].astype("float").to_numpy().copy()
        cancelled = o["cancelled"].to_numpy()
        keep_time = r.random(n) < self.d["cancelled_with_time_share"]
        actual[cancelled & ~keep_time] = np.nan
        neg = r.choice(np.flatnonzero(~cancelled), self.d["negative_time_orders"], replace=False)
        actual[neg] = -r.integers(1, 11, len(neg))

        self.orders_internal = o.assign(gross=gross, first_sku=first_sku)
        self.orders = pd.DataFrame({
            "order_id": o["order_id"],
            "user_id": o["u"] + 1,
            "business_line": o["line"],
            "restaurant_id": pd.array(np.where(is_qc, 0, o["rest"].fillna(-1).astype(int) + 1), dtype="Int64"),
            "store_id": pd.array(np.where(is_qc, [self.store_ids[int(s)] if s == s else 0 for s in o["store"]], 0), dtype="Int64"),
            "partner_id": o["partner"],
            "order_ts": to_ts(self.start, o["ts"]),
            "gross_value": np.round(gross, 2),
            "discount": np.round(disc, 2),
            "delivery_fee": fee,
            "coupon_code": o["coupon"],
            "status": status,
            "promised_mins": o["promised"],
            "actual_mins": pd.array(actual, dtype="Float64").astype("Int64"),
        })
        self.orders.loc[is_qc, "restaurant_id"] = pd.NA
        self.orders.loc[~is_qc, "store_id"] = pd.NA

    def build_events(self):
        """App events: one converting session per order plus failed sessions (see config: events)."""
        ec = self.cfg["events"]
        exp = self.cfg["experiment"]
        r = self.rng
        o = self.orders_internal
        n = len(o)
        u = o["u"].to_numpy()
        ts = o["ts"].to_numpy()
        is_qc = (o["line"] == "qc").to_numpy()
        rest = np.where(is_qc, -1, o["rest"].fillna(-1).to_numpy()).astype(int)
        store = np.where(is_qc, o["store"].fillna(-1).to_numpy(), -1).astype(int)
        at2 = self.u_android[u] & (self.u_tier[u] == 2)
        variant = np.array([self.exp_variant.get(int(x), (None, 0))[0] is True for x in u])
        in_window = (ts >= self.exp_start) & (ts < self.exp_end + 1) & np.isin(u, list(self.exp_variant))
        treat = in_window & variant
        cf_rate = np.where(at2, ec["checkout_fail_rate_android_tier2"], ec["checkout_fail_rate"])
        cf_rate = np.where(treat, np.where(at2, exp["checkout_fail_rate_android_tier2_treatment"],
                                           exp["checkout_fail_rate_treatment"]), cf_rate)
        sess = []  # (kind, user, start, end, line_is_qc, rest, store, view_sku, oos_sku, depth, has_search)

        def add(kind, idx, start, end, depth=None, search=None, view_sku=None, oos=None):
            k = len(idx)
            sess.append(pd.DataFrame({
                "kind": kind, "u": u[idx], "start": start, "end": end, "qc": is_qc[idx],
                "rest": rest[idx], "store": store[idx],
                "view_sku": view_sku if view_sku is not None else np.where(is_qc[idx], r.choice(len(self.sku_price), k, p=self.sku_pop), -1),
                "oos_sku": oos if oos is not None else np.full(k, -1),
                "depth": depth if depth is not None else np.full(k, 9),
                "search": search if search is not None else np.zeros(k, dtype=bool),
            }))

        idx = np.arange(n)
        add("convert", idx, ts - r.uniform(3, 15, n) / 1440, ts, search=r.random(n) < ec["search_prob"],
            view_sku=np.where(is_qc, o["first_sku"].to_numpy(), -1), oos=o["oos_sku"].to_numpy())
        k_ef = r.poisson(ec["early_fail_sessions_per_order"], n)
        ie = np.repeat(idx, k_ef)
        st = ts[ie] - r.uniform(0.5, 72, len(ie)) / 24
        add("early", ie, st, st + r.uniform(1, 6, len(ie)) / 1440,
            depth=r.choice(4, len(ie), p=ec["early_fail_depth_probs"]) + 1)
        k_cf = r.poisson(cf_rate)
        ic = np.repeat(idx, k_cf)
        st = ts[ic] - r.uniform(5 / 60, 6, len(ic)) / 24
        add("checkout_fail", ic, st, st + r.uniform(2, 8, len(ic)) / 1440)
        S = pd.concat(sess, ignore_index=True)
        # experiment users who reached checkout in the window but never paid
        fo = list(self.exp_failed_only)
        if fo:
            fu = np.repeat(np.array(fo), 1 + (r.random(len(fo)) < 0.4))
            st = np.array([self.exp_variant[int(x)][1] for x in fu]) + r.uniform(0, 0.2, len(fu))
            ci = self.u_city[fu]
            S = pd.concat([S, pd.DataFrame({
                "kind": "checkout_fail", "u": fu, "start": st, "end": st + r.uniform(2, 8, len(fu)) / 1440,
                "qc": False, "rest": [self.city_rest[c][2][0] for c in ci], "store": -1,
                "view_sku": -1, "oos_sku": -1, "depth": 9, "search": False})], ignore_index=True)
        S["start"] = np.maximum(S["start"].to_numpy(), np.maximum(self.u_signup[S["u"].to_numpy()], 0.0) + 1e-4)
        S["end"] = np.maximum(S["end"].to_numpy(), S["start"].to_numpy() + 1e-4)
        S = S.sort_values("start", kind="stable").reset_index(drop=True)
        S["session_id"] = np.arange(1, len(S) + 1)

        steps = {
            "convert": [("app_open", 0.0), ("search", 0.15), ("view_item", 0.35), ("item_unavailable", 0.45),
                        ("add_to_cart", 0.6), ("checkout_start", 0.85), ("payment_success", 1.0)],
            "early": [("app_open", 0.0), ("search", 0.33), ("view_item", 0.66), ("add_to_cart", 1.0)],
            "checkout_fail": [("app_open", 0.0), ("view_item", 0.3), ("add_to_cart", 0.55),
                              ("checkout_start", 0.8), ("payment_failed", 1.0)],
        }
        frames = []
        for kind, kind_steps in steps.items():
            g = S[S["kind"] == kind]
            for level, (name, frac) in enumerate(kind_steps, start=1):
                if kind == "convert":
                    mask = np.ones(len(g), bool)
                    if name == "search":
                        mask = g["search"].to_numpy()
                    elif name == "item_unavailable":
                        mask = g["oos_sku"].to_numpy() >= 0
                elif kind == "early":
                    mask = g["depth"].to_numpy() >= level
                else:
                    mask = np.ones(len(g), bool)
                h = g[mask]
                sku = np.full(len(h), -1)
                if name in ("view_item", "add_to_cart"):
                    sku = h["view_sku"].to_numpy()
                elif name == "item_unavailable":
                    sku = h["oos_sku"].to_numpy()
                frames.append(pd.DataFrame({
                    "user": h["u"].to_numpy(), "session_id": h["session_id"].to_numpy(), "event_name": name,
                    "t": h["start"].to_numpy() + frac * (h["end"].to_numpy() - h["start"].to_numpy()),
                    "qc": h["qc"].to_numpy(), "rest": h["rest"].to_numpy(), "store": h["store"].to_numpy(),
                    "sku": sku,
                }))
        E = pd.concat(frames, ignore_index=True).sort_values(["t", "session_id"], kind="stable").reset_index(drop=True)
        dup = r.choice(len(E), int(len(E) * ec["duplicate_share"]), replace=False)
        E = pd.concat([E, E.iloc[np.sort(dup)]], ignore_index=True)
        uu = E["user"].to_numpy()
        self.events = pd.DataFrame({
            "event_id": np.arange(1, len(E) + 1),
            "user_id": uu + 1,
            "session_id": E["session_id"],
            "event_name": E["event_name"],
            "event_ts": to_ts(self.start, E["t"]),
            "device_os": np.where(self.u_android[uu], "android", "ios"),
            "business_line": np.where(E["qc"], "qc", "food"),
            "restaurant_id": pd.array(np.where(E["rest"] >= 0, E["rest"] + 1, 0), dtype="Int64"),
            "store_id": pd.array(np.array(self.store_ids)[np.maximum(E["store"].to_numpy(), 0)], dtype="Int64"),
            "sku_id": pd.array(np.where(E["sku"] >= 0, E["sku"] + 1, 0), dtype="Int64"),
        })
        for c, src in (("restaurant_id", "rest"), ("store_id", "store"), ("sku_id", "sku")):
            self.events.loc[(E[src] < 0).to_numpy(), c] = pd.NA

    def build_user_table(self):
        n = self.n_users
        ch = self.cfg["users"]["channels"]
        city = np.array([self.city_names[c] for c in self.u_city], dtype=object)
        tier = pd.array(self.u_tier, dtype="Int64")
        null_idx = self.rng.choice(n, self.cfg["users"]["null_city_users"], replace=False)
        city[null_idx] = None
        tier[null_idx] = pd.NA
        self.users = pd.DataFrame({
            "user_id": np.arange(1, n + 1),
            "signup_ts": to_ts(self.start, self.u_signup),
            "city": city,
            "city_tier": tier,
            "acquisition_channel": [ch[c] for c in self.u_channel],
            "device_os": np.where(self.u_android, "android", "ios"),
            "persona": [self.persona_names[p] for p in self.u_persona],
        })
        e = self.cfg["experiment"]
        ex = sorted(self.exp_variant.items())
        self.experiments = pd.DataFrame({
            "user_id": [u + 1 for u, _ in ex],
            "experiment_name": e["name"],
            "variant": ["treatment" if v else "control" for _, (v, _) in ex],
            "assigned_ts": to_ts(self.start, [t for _, (_, t) in ex]),
        })
        s = pd.DataFrame(self.subs, columns=["u", "plan", "s", "e", "price"]).sort_values(["s", "u"])
        self.subscriptions = pd.DataFrame({
            "subscription_id": np.arange(1, len(s) + 1),
            "user_id": s["u"].to_numpy() + 1,
            "plan": s["plan"].to_numpy(),
            "start_date": to_ts(self.start, s["s"]).dt.date,
            "end_date": to_ts(self.start, s["e"]).dt.date,
            "price": s["price"].to_numpy(),
        })

    # ------------------------------------------------------------------ output
    def write(self, out: Path):
        out.mkdir(parents=True, exist_ok=True)
        tables = {
            "users": self.users, "events": self.events, "orders": self.orders, "order_items": self.order_items,
            "restaurants": self.restaurants, "dark_stores": self.dark_stores, "skus": self.skus,
            "inventory_snapshots": self.inventory, "delivery_partners": self.partners,
            "experiments": self.experiments, "subscriptions": self.subscriptions, "dim_date": self.dim_date,
        }
        for name, df in tables.items():
            t0 = time.time()
            df.to_csv(out / f"{name}.csv", index=False, date_format="%Y-%m-%d %H:%M:%S")
            print(f"  {name:<20} {len(df):>10,} rows  ({time.time() - t0:.1f}s)")

    def run(self, out: Path):
        steps = [("calendar", self.build_calendar), ("cities and dark stores", self.build_places),
                 ("restaurants", self.build_restaurants), ("SKUs and inventory", self.build_skus_and_inventory),
                 ("delivery partners", self.build_partners), ("users", self.build_users),
                 ("order lifecycle", lambda: (self.setup_lifecycle(), self.simulate_orders())),
                 ("experiment", self.simulate_experiment), ("orders and items", self.build_orders_and_items),
                 ("app events", self.build_events), ("user tables", self.build_user_table)]
        for label, fn in steps:
            t0 = time.time()
            fn()
            print(f"Built {label} ({time.time() - t0:.1f}s)")
        print(f"Writing CSV files to {out}")
        self.write(out)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", type=Path, default=Path(__file__).with_name("config.yaml"))
    ap.add_argument("--out", type=Path, default=ROOT / "data")
    args = ap.parse_args()
    with open(args.config, encoding="utf-8") as f:
        cfg = yaml.safe_load(f)
    t0 = time.time()
    Generator(cfg).run(args.out)
    print(f"Done in {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()

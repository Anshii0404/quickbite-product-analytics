-- =====================================================================
-- QuickBite: week 3, file 04 - the 8 views behind the Power BI dashboard
-- Product analytics, session 4. Builds on the week 2 clean views.
-- Run from the project folder (about 30 seconds); re-running rebuilds
-- every view, which is also how to refresh them after a data reload:
--   psql -U postgres -h localhost -d quickbite -f sql/week_03/04_views.sql
--
-- All logic lives here, so Power BI only displays it. Every view keeps the
-- dashboard's shared filters as columns: date, city, city tier, business
-- line, device. Counts are kept additive (Power BI sums them) and distinct
-- users are left for Power BI to count where they must work under any filter.
--
--   page 1 Executive KPIs        vw_daily_kpis, vw_city_monthly
--   page 2 Funnel                vw_session_funnel
--   page 3 Retention             vw_cohort_retention, vw_user_churn, vw_order_churn
--                                (vw_order_churn added in week 4: BRD requirement REQ-1)
--   page 4 Dark-store economics  vw_store_daily, vw_store_fill_rate
--   page 5 Experiment readout    vw_experiment_results
--   shared filters (week 4)      vw_dim_city, vw_dim_device, vw_dim_business_line;
--                                dates use the dim_date table
--
-- Each view must answer in under 5 seconds. The slow ones (5M app events,
-- window functions) are MATERIALIZED (stored) as mv_*, like events_clean, and
-- a plain vw_* view on top passes their rows through: Power BI's PostgreSQL
-- connector lists only tables and plain views, so it reads every vw_* name.
-- =====================================================================

-- Start clean: drop any earlier version of the 8 views, plain or materialized.
DO $$
DECLARE r record;
BEGIN
    FOR r IN SELECT c.relname, c.relkind
             FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace
             WHERE n.nspname = 'public'
               AND c.relname IN ('vw_daily_kpis', 'vw_city_monthly', 'vw_session_funnel', 'vw_cohort_retention',
                                 'vw_user_churn', 'vw_order_churn', 'vw_store_daily', 'vw_store_fill_rate',
                                 'vw_experiment_results', 'vw_dim_city', 'vw_dim_device', 'vw_dim_business_line',
                                 'mv_city_monthly', 'mv_session_funnel', 'mv_user_churn', 'mv_order_churn',
                                 'mv_experiment_results', 'mv_store_daily')
    LOOP
        -- IF EXISTS: dropping a stored view with CASCADE also drops the plain view on top of it
        IF r.relkind = 'm' THEN EXECUTE format('DROP MATERIALIZED VIEW IF EXISTS %I CASCADE', r.relname);
        ELSIF r.relkind = 'v' THEN EXECUTE format('DROP VIEW IF EXISTS %I CASCADE', r.relname);
        END IF;
    END LOOP;
END $$;


-- ---------------------------------------------------------------------
-- 1. vw_daily_kpis: one row per user, day and business line
-- Page 1 KPI cards (WOU, GOV, orders, AOV, MTU) and the GOV trend.
-- Kept at user level so Power BI can count distinct ordering users for any
-- week, month, city or device: WOU = DISTINCTCOUNT(user_id) where
-- delivered_orders > 0 in the week.
-- ---------------------------------------------------------------------
CREATE VIEW vw_daily_kpis AS
SELECT o.order_ts::date                                               AS order_date,
       DATE_TRUNC('week', o.order_ts)::date                           AS week_start,
       DATE_TRUNC('month', o.order_ts)::date                          AS month,
       o.user_id,
       o.business_line,
       u.city,
       u.city_tier,
       u.device_os,
       u.acquisition_channel,
       COUNT(*) FILTER (WHERE o.status = 'delivered')                 AS delivered_orders,
       COUNT(*) FILTER (WHERE o.status = 'cancelled')                 AS cancelled_orders,
       COALESCE(SUM(o.gross_value) FILTER (WHERE o.status = 'delivered'), 0) AS gov,
       COALESCE(SUM(o.discount)    FILTER (WHERE o.status = 'delivered'), 0) AS discount,
       COUNT(*) FILTER (WHERE o.is_late)                              AS late_orders,
       COUNT(*) FILTER (WHERE o.is_late IS NOT NULL)                  AS timed_orders
FROM orders_clean o
JOIN users_clean u ON u.user_id = o.user_id
GROUP BY 1, 2, 3, 4, 5, 6, 7, 8, 9;


-- ---------------------------------------------------------------------
-- 2. vw_city_monthly: one row per month, city and business line
-- Page 1 city ranking, with month-over-month GOV change.
-- mtu here counts users within that city and line; do not add it across rows.
-- MATERIALIZED (added 12 Dec 2026): the distinct count sorts 577,000 orders
-- on disk and took 7-8 s as a view on a busy laptop.
-- ---------------------------------------------------------------------
CREATE MATERIALIZED VIEW mv_city_monthly AS
WITH m AS (
    SELECT DATE_TRUNC('month', o.order_ts)::date                            AS month,
           u.city,
           u.city_tier,
           o.business_line,
           COUNT(*) FILTER (WHERE o.status = 'delivered')                   AS delivered_orders,
           COUNT(*) FILTER (WHERE o.status = 'cancelled')                   AS cancelled_orders,
           COALESCE(SUM(o.gross_value) FILTER (WHERE o.status = 'delivered'), 0) AS gov,
           COALESCE(SUM(o.discount)    FILTER (WHERE o.status = 'delivered'), 0) AS discount,
           COUNT(DISTINCT o.user_id) FILTER (WHERE o.status = 'delivered')  AS mtu,
           COUNT(*) FILTER (WHERE o.is_late)                                AS late_orders,
           COUNT(*) FILTER (WHERE o.is_late IS NOT NULL)                    AS timed_orders
    FROM orders_clean o
    JOIN users_clean u ON u.user_id = o.user_id
    GROUP BY 1, 2, 3, 4
)
SELECT m.*,
       ROUND(gov / NULLIF(delivered_orders, 0), 2)                                       AS aov,
       ROUND(100.0 * (gov - LAG(gov) OVER w) / NULLIF(LAG(gov) OVER w, 0), 1)             AS gov_mom_pct
FROM m
WINDOW w AS (PARTITION BY city, business_line ORDER BY month);

CREATE VIEW vw_city_monthly AS SELECT * FROM mv_city_monthly;   -- what Power BI reads


-- ---------------------------------------------------------------------
-- 3. vw_session_funnel: one row per day, business line, device, city
-- Page 2: sessions reaching each step. Step conversion = next step / step,
-- summed over any filter (all columns are additive session counts).
-- MATERIALIZED: it reads all 5M events.
-- ---------------------------------------------------------------------
CREATE MATERIALIZED VIEW mv_session_funnel AS
WITH s AS (
    SELECT session_id,
           MIN(user_id)                                AS user_id,
           MIN(event_ts)::date                         AS session_date,
           MIN(business_line)                          AS business_line,
           MIN(device_os)                              AS device_os,
           BOOL_OR(event_name = 'app_open')            AS app_open,
           BOOL_OR(event_name = 'search')              AS search,
           BOOL_OR(event_name = 'view_item')           AS view_item,
           BOOL_OR(event_name = 'add_to_cart')         AS add_to_cart,
           BOOL_OR(event_name = 'checkout_start')      AS checkout_start,
           BOOL_OR(event_name = 'payment_success')     AS payment_success,
           BOOL_OR(event_name = 'payment_failed')      AS payment_failed
    FROM events_clean
    GROUP BY session_id
)
SELECT s.session_date,
       s.business_line,
       s.device_os,
       u.city,
       u.city_tier,
       COUNT(*)                                     AS sessions,
       COUNT(*) FILTER (WHERE s.app_open)           AS app_open,
       COUNT(*) FILTER (WHERE s.search)             AS search,
       COUNT(*) FILTER (WHERE s.view_item)          AS view_item,
       COUNT(*) FILTER (WHERE s.add_to_cart)        AS add_to_cart,
       COUNT(*) FILTER (WHERE s.checkout_start)     AS checkout_start,
       COUNT(*) FILTER (WHERE s.payment_success)    AS payment_success,
       COUNT(*) FILTER (WHERE s.payment_failed)     AS payment_failed
FROM s
JOIN users_clean u ON u.user_id = s.user_id
GROUP BY 1, 2, 3, 4, 5;

-- The name Power BI reads: its PostgreSQL connector does not list materialized
-- views, so this plain view passes the stored rows through (no extra cost).
CREATE VIEW vw_session_funnel AS SELECT * FROM mv_session_funnel;


-- ---------------------------------------------------------------------
-- 4. vw_cohort_retention: signup week x weeks since signup
-- Page 3 cohort heatmap. One row per signup week, channel, city, device and
-- week number (0 = the signup week), including weeks with no orders, so
-- retention = SUM(active_users) / SUM(cohort_users) for any one week number
-- under any filter. Signups 5 Jan - 27 Dec 2026, weeks up to 27 Dec.
-- ---------------------------------------------------------------------
CREATE VIEW vw_cohort_retention AS
WITH cohort AS (
    SELECT user_id, DATE_TRUNC('week', signup_ts)::date AS signup_week,
           acquisition_channel, city, city_tier, device_os
    FROM users_clean
    WHERE signup_ts >= '2026-01-05' AND signup_ts < '2026-12-28'
),
cells AS (
    SELECT signup_week, acquisition_channel, city, city_tier, device_os, COUNT(*) AS cohort_users
    FROM cohort
    GROUP BY 1, 2, 3, 4, 5
),
grid AS (
    SELECT c.*, w.week_number
    FROM cells c
    CROSS JOIN LATERAL generate_series(0, ('2026-12-28'::date - c.signup_week) / 7 - 1) AS w(week_number)
),
active AS (
    SELECT c.signup_week, c.acquisition_channel, c.city, c.device_os,
           (o.order_ts::date - c.signup_week) / 7    AS week_number,
           COUNT(DISTINCT c.user_id)                 AS active_users
    FROM cohort c
    JOIN orders_clean o ON o.user_id = c.user_id AND o.status = 'delivered' AND o.order_ts < '2026-12-28'
    GROUP BY 1, 2, 3, 4, 5
)
SELECT g.signup_week, g.acquisition_channel, g.city, g.city_tier, g.device_os,
       g.week_number, g.cohort_users,
       COALESCE(a.active_users, 0) AS active_users
FROM grid g
LEFT JOIN active a
       ON a.signup_week = g.signup_week AND a.acquisition_channel = g.acquisition_channel
      AND a.city = g.city AND a.device_os = g.device_os AND a.week_number = g.week_number;


-- ---------------------------------------------------------------------
-- 5. vw_user_churn: one row per user
-- Page 3 D7/D30 by channel and churn by late-delivery count, plus the
-- flags behind H3, H4 and H5. churned follows the metric dictionary: 2+
-- delivered orders and none in the last 30 days (none on or after 1 Dec).
-- MATERIALIZED: it reads all 5M events for stock-out exposure.
-- ---------------------------------------------------------------------
CREATE MATERIALIZED VIEW mv_user_churn AS
WITH o AS (
    SELECT o.user_id,
           COUNT(*)                                                                    AS delivered_orders,
           COUNT(*) FILTER (WHERE o.is_late)                                           AS late_orders,
           SUM(o.gross_value)                                                          AS lifetime_gov,
           MIN(o.order_ts)                                                             AS first_order_ts,
           MAX(o.order_ts)                                                             AS last_order_ts,
           AVG(CASE WHEN o.coupon_code IS NOT NULL AND o.coupon_code <> 'WELCOME50' THEN 1.0 ELSE 0 END) AS coupon_share,
           BOOL_OR(o.order_ts::date - u.signup_ts::date BETWEEN 1 AND 7)               AS d7,
           BOOL_OR(o.order_ts::date - u.signup_ts::date BETWEEN 8 AND 30)              AS d30
    FROM orders_clean o
    JOIN users_clean u ON u.user_id = o.user_id
    WHERE o.status = 'delivered'
    GROUP BY o.user_id
),
qc AS (
    SELECT user_id,
           COUNT(DISTINCT session_id)                                                  AS qc_sessions,
           COUNT(DISTINCT session_id) FILTER (WHERE event_name = 'item_unavailable')   AS qc_sessions_with_stock_out
    FROM events_clean
    WHERE business_line = 'qc'
    GROUP BY user_id
)
SELECT u.user_id, u.signup_ts, u.signup_ts::date AS signup_date,
       DATE_TRUNC('week', u.signup_ts)::date AS signup_week,
       u.acquisition_channel, u.city, u.city_tier, u.device_os, u.persona,
       COALESCE(o.delivered_orders, 0)                       AS delivered_orders,
       COALESCE(o.late_orders, 0)                            AS late_orders,
       CASE WHEN COALESCE(o.late_orders, 0) >= 2 THEN '2+' ELSE COALESCE(o.late_orders, 0)::text END AS late_bucket,
       COALESCE(o.lifetime_gov, 0)                           AS lifetime_gov,
       o.first_order_ts,
       o.last_order_ts,
       COALESCE(o.d7, FALSE)                                 AS d7_retained,
       COALESCE(o.d30, FALSE)                                AS d30_retained,
       CASE WHEN COALESCE(o.delivered_orders, 0) >= 2
            THEN o.last_order_ts < '2026-12-01' END          AS churned,
       COALESCE(o.coupon_share >= 0.5, FALSE)                AS coupon_heavy,
       EXISTS (SELECT 1 FROM subscriptions s WHERE s.user_id = u.user_id) AS member,
       COALESCE(q.qc_sessions, 0)                            AS qc_sessions,
       COALESCE(q.qc_sessions_with_stock_out, 0)             AS qc_sessions_with_stock_out
FROM users_clean u
LEFT JOIN o  ON o.user_id = u.user_id
LEFT JOIN qc q ON q.user_id = u.user_id;

CREATE UNIQUE INDEX ON mv_user_churn (user_id);

-- The name Power BI reads: its PostgreSQL connector does not list materialized
-- views, so this plain view passes the stored rows through (no extra cost).
CREATE VIEW vw_user_churn AS SELECT * FROM mv_user_churn;


-- ---------------------------------------------------------------------
-- 5b. vw_order_churn: chance an order is the user's last, by late
-- deliveries so far (H3). One row per month, city, device, business line
-- and late bucket. Orders from a user's 3rd onwards, placed before 1 Dec, so
-- "last" means the user stopped ordering. Share = SUM(last_orders) /
-- SUM(orders) under any filter. Per order, not per user: per user, people
-- with many orders collect more late deliveries but also churn less, which
-- hides the effect (BRD requirement REQ-1).
-- MATERIALIZED: the window functions over 577,000 orders took 6.5 s as a view.
-- ---------------------------------------------------------------------
CREATE MATERIALIZED VIEW mv_order_churn AS
WITH o AS (
    SELECT o.user_id, o.order_ts, o.business_line,
           CASE WHEN o.is_late THEN 1 ELSE 0 END                                AS late,
           ROW_NUMBER() OVER (PARTITION BY o.user_id ORDER BY o.order_ts)       AS order_no,
           LEAD(o.order_ts) OVER (PARTITION BY o.user_id ORDER BY o.order_ts)   AS next_order_ts
    FROM orders_clean o
    WHERE o.status = 'delivered'
),
c AS (
    SELECT *, SUM(late) OVER (PARTITION BY user_id ORDER BY order_ts
                              ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS late_so_far
    FROM o
)
SELECT DATE_TRUNC('month', c.order_ts)::date                                   AS month,
       u.city,
       u.city_tier,
       u.device_os,
       c.business_line,
       CASE WHEN c.late_so_far >= 2 THEN '2+' ELSE c.late_so_far::text END     AS late_so_far,
       COUNT(*)                                                                AS orders,
       COUNT(*) FILTER (WHERE c.next_order_ts IS NULL)                         AS last_orders
FROM c
JOIN users_clean u ON u.user_id = c.user_id
WHERE c.order_no >= 3 AND c.order_ts < '2026-12-01'
GROUP BY 1, 2, 3, 4, 5, 6;

-- The name Power BI reads: its PostgreSQL connector does not list materialized
-- views, so this plain view passes the stored rows through (no extra cost).
CREATE VIEW vw_order_churn AS SELECT * FROM mv_order_churn;


-- ---------------------------------------------------------------------
-- 6. vw_store_daily: one row per dark store and day
-- Page 4 orders a day against break-even, P50/P90 delivery time, and
-- contribution per order. contribution = product margin + delivery fee -
-- discount: what an order earns before rider and store running costs,
-- which this data does not have.
-- Stored (materialized) since 14 Dec 2026: the margin join over every order
-- item took about 5.0 s as a plain view, at the 5-second limit.
-- ---------------------------------------------------------------------
CREATE MATERIALIZED VIEW mv_store_daily AS
WITH margin AS (
    SELECT i.order_id, SUM(i.qty * i.unit_price * k.margin_pct / 100.0) AS product_margin
    FROM order_items i
    JOIN skus k ON k.sku_id = i.sku_id
    GROUP BY i.order_id
)
SELECT o.order_ts::date                                                    AS order_date,
       s.store_id, s.store_name, s.city, s.city_tier, s.daily_capacity,
       100                                                                 AS break_even_orders,
       COUNT(*)                                                            AS delivered_orders,
       SUM(o.gross_value)                                                  AS gov,
       SUM(o.discount)                                                     AS discount,
       SUM(o.delivery_fee)                                                 AS delivery_fees,
       ROUND(SUM(m.product_margin), 2)                                     AS product_margin,
       ROUND(SUM(m.product_margin) + SUM(o.delivery_fee) - SUM(o.discount), 2) AS contribution,
       COUNT(*) FILTER (WHERE o.is_late)                                   AS late_orders,
       COUNT(*) FILTER (WHERE o.is_late IS NOT NULL)                       AS timed_orders,
       PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY o.actual_mins)          AS p50_delivery_mins,
       PERCENTILE_CONT(0.9) WITHIN GROUP (ORDER BY o.actual_mins)          AS p90_delivery_mins
FROM orders_clean o
JOIN dark_stores s ON s.store_id = o.store_id
LEFT JOIN margin m ON m.order_id = o.order_id
WHERE o.status = 'delivered'
GROUP BY 1, 2, 3, 4, 5, 6;

CREATE VIEW vw_store_daily AS SELECT * FROM mv_store_daily;   -- what Power BI reads


-- ---------------------------------------------------------------------
-- 7. vw_store_fill_rate: one row per dark store and day
-- Page 4 fill rate = in-stock product-days / product-days tracked.
-- ---------------------------------------------------------------------
CREATE VIEW vw_store_fill_rate AS
SELECT i.snapshot_date,
       s.store_id, s.store_name, s.city, s.city_tier,
       COUNT(*)                                         AS skus_tracked,
       COUNT(*) FILTER (WHERE i.in_stock)               AS skus_in_stock,
       ROUND(100.0 * COUNT(*) FILTER (WHERE i.in_stock) / COUNT(*), 2) AS fill_rate_pct
FROM inventory_snapshots i
JOIN dark_stores s ON s.store_id = i.store_id
GROUP BY 1, 2, 3, 4, 5;


-- ---------------------------------------------------------------------
-- 8. vw_experiment_results: one row per check of the one-tap checkout test
-- Page 5 cards and table. Same method as sql/week_03/03_experiment.sql:
-- per-user primary metric, two-proportion tests for the guardrail rates.
-- change is relative (%) except the primary metric, which is in points.
-- MATERIALIZED: it reads the events of every user in the test.
-- ---------------------------------------------------------------------
CREATE MATERIALIZED VIEW mv_experiment_results AS
WITH s AS (
    SELECT x.user_id, x.variant, e.session_id,
           BOOL_OR(e.event_name = 'checkout_start')  AS checkout,
           BOOL_OR(e.event_name = 'payment_success') AS paid,
           BOOL_OR(e.event_name = 'payment_failed')  AS failed
    FROM experiments x
    JOIN events_clean e ON e.user_id = x.user_id
                       AND e.event_ts >= x.assigned_ts AND e.event_ts < '2026-12-07'
    WHERE x.experiment_name = 'one_tap_checkout'
    GROUP BY 1, 2, 3
),
per_user AS (
    SELECT user_id, variant, AVG(CASE WHEN paid THEN 1.0 ELSE 0 END) AS conversion
    FROM s WHERE checkout GROUP BY 1, 2
),
prim AS (
    SELECT variant, COUNT(*) AS n, AVG(conversion) AS m, VAR_SAMP(conversion) AS v
    FROM per_user GROUP BY variant
),
fail AS (
    SELECT variant, COUNT(*) AS n, AVG(CASE WHEN failed THEN 1.0 ELSE 0 END) AS p
    FROM s WHERE checkout GROUP BY variant
),
ord AS (
    SELECT x.variant,
           COUNT(*)                                                                  AS n,
           AVG(CASE WHEN o.status = 'cancelled' THEN 1.0 ELSE 0 END)                 AS cancel_p,
           COUNT(*) FILTER (WHERE o.status = 'delivered')                            AS n_delivered,
           AVG(o.gross_value) FILTER (WHERE o.status = 'delivered')                  AS aov,
           VAR_SAMP(o.gross_value) FILTER (WHERE o.status = 'delivered')             AS aov_var
    FROM experiments x
    JOIN orders_clean o ON o.user_id = x.user_id
                       AND o.order_ts >= x.assigned_ts AND o.order_ts < '2026-12-07'
    WHERE x.experiment_name = 'one_tap_checkout'
    GROUP BY x.variant
),
arms AS (
    SELECT COUNT(*) FILTER (WHERE variant = 'control')   AS c,
           COUNT(*) FILTER (WHERE variant = 'treatment') AS t
    FROM experiments WHERE experiment_name = 'one_tap_checkout'
),
srm AS (
    SELECT c, t, (POWER(c - (c + t) / 2.0, 2) + POWER(t - (c + t) / 2.0, 2)) / ((c + t) / 2.0) AS chi2 FROM arms
),
primary_row AS (
    SELECT 100 * c.m AS control, 100 * t.m AS treatment, 100 * (t.m - c.m) AS change,
           SQRT(c.v / c.n + t.v / t.n) AS se, t.m - c.m AS diff
    FROM prim c JOIN prim t ON t.variant = 'treatment' WHERE c.variant = 'control'
),
prop AS (   -- two-proportion guardrails: p1 control, p2 treatment
    SELECT 'Cancellation rate (%)' AS metric, 2 AS sort_order, c.n AS n1, c.cancel_p AS p1, t.n AS n2, t.cancel_p AS p2
    FROM ord c JOIN ord t ON t.variant = 'treatment' WHERE c.variant = 'control'
    UNION ALL
    SELECT 'Payment-failure rate (% of checkout sessions)', 3, c.n, c.p, t.n, t.p
    FROM fail c JOIN fail t ON t.variant = 'treatment' WHERE c.variant = 'control'
),
prop_tested AS (
    SELECT *,
           (p2 - p1) / SQRT(((n1 * p1 + n2 * p2) / (n1 + n2)) * (1 - (n1 * p1 + n2 * p2) / (n1 + n2)) * (1.0 / n1 + 1.0 / n2)) AS z,
           SQRT(p1 * (1 - p1) / n1 + p2 * (1 - p2) / n2) AS se
    FROM prop
),
aov_row AS (
    SELECT c.aov AS control, t.aov AS treatment,
           (t.aov - c.aov) / SQRT(c.aov_var / c.n_delivered + t.aov_var / t.n_delivered) AS z,
           SQRT(c.aov_var / c.n_delivered + t.aov_var / t.n_delivered) AS se
    FROM ord c JOIN ord t ON t.variant = 'treatment' WHERE c.variant = 'control'
),
checks AS (
    SELECT 'Users in the test' AS metric, 'sample' AS role, 0 AS sort_order,
           c::numeric AS control, t::numeric AS treatment, NULL::numeric AS change,
           erfc(SQRT(chi2 / 2))::numeric AS p_value, NULL::numeric AS ci95_low, NULL::numeric AS ci95_high,
           CASE WHEN erfc(SQRT(chi2 / 2)) < 0.01 THEN 'FAIL: split broken' ELSE 'pass' END AS status
    FROM srm
    UNION ALL
    SELECT 'Checkout -> payment conversion per user (%)', 'primary', 1,
           control, treatment, change,
           erfc(ABS(diff / se) / SQRT(2)), 100 * (diff - 1.96 * se), 100 * (diff + 1.96 * se),
           CASE WHEN erfc(ABS(diff / se) / SQRT(2)) < 0.05 AND diff > 0 THEN 'significant win'
                WHEN erfc(ABS(diff / se) / SQRT(2)) < 0.05 THEN 'significant loss'
                ELSE 'no significant change' END
    FROM primary_row
    UNION ALL
    SELECT 'AOV (Rs)', 'guardrail', 4, control, treatment, 100 * (treatment - control) / control,
           erfc(ABS(z) / SQRT(2)), 100 * (treatment - control - 1.96 * se) / control,
           100 * (treatment - control + 1.96 * se) / control,
           CASE WHEN treatment < control * 0.98 AND erfc(ABS(z) / SQRT(2)) < 0.05 THEN 'significantly worse'
                WHEN treatment < control * 0.98 THEN 'past the 2% line, not significant'
                ELSE 'ok' END
    FROM aov_row
    UNION ALL
    SELECT metric, 'guardrail', sort_order, 100 * p1, 100 * p2, 100 * (p2 - p1) / p1,
           erfc(ABS(z) / SQRT(2)), 100 * (p2 - p1 - 1.96 * se) / p1, 100 * (p2 - p1 + 1.96 * se) / p1,
           CASE WHEN p2 > p1 * 1.02 AND erfc(ABS(z) / SQRT(2)) < 0.05 THEN 'significantly worse'
                WHEN p2 > p1 * 1.02 THEN 'past the 2% line, not significant'
                WHEN p2 < p1 AND erfc(ABS(z) / SQRT(2)) < 0.05 THEN 'significantly better'
                ELSE 'ok' END
    FROM prop_tested
)
SELECT metric, role, sort_order,
       ROUND(control::numeric, 2) AS control, ROUND(treatment::numeric, 2) AS treatment,
       ROUND(change::numeric, 2) AS change, ROUND(p_value::numeric, 4) AS p_value,
       ROUND(ci95_low::numeric, 2) AS ci95_low, ROUND(ci95_high::numeric, 2) AS ci95_high,
       status
FROM checks
UNION ALL
-- The literal rule: a significant win, and no guardrail past its 2% line
-- (significant or not).
SELECT 'Decision by the pre-set rule', 'decision', 5, NULL, NULL, NULL, NULL, NULL, NULL,
       CASE WHEN bool_or(role = 'primary' AND status = 'significant win')
                 AND NOT bool_or(role = 'guardrail' AND status IN ('significantly worse', 'past the 2% line, not significant'))
                 AND NOT bool_or(role = 'sample' AND status LIKE 'FAIL%')
            THEN 'SHIP' ELSE 'DO NOT SHIP' END
FROM checks
UNION ALL
-- The recommendation: a significant win, and no guardrail significantly worse.
SELECT 'Recommendation', 'decision', 6, NULL, NULL, NULL, NULL, NULL, NULL,
       CASE WHEN bool_or(role = 'primary' AND status = 'significant win')
                 AND NOT bool_or(role = 'guardrail' AND status = 'significantly worse')
                 AND bool_and(NOT (role = 'sample' AND status LIKE 'FAIL%'))
            THEN 'SHIP, and monitor cancellations for 2 weeks' ELSE 'DO NOT SHIP' END
FROM checks
ORDER BY sort_order;

-- The name Power BI reads: its PostgreSQL connector does not list materialized
-- views, so this plain view passes the stored rows through (no extra cost).
CREATE VIEW vw_experiment_results AS SELECT * FROM mv_experiment_results;


-- ---------------------------------------------------------------------
-- 10-12. Dimensions for the shared filters (added in week 4)
-- Power BI links each of these, one to many, to every view that has the
-- column, so one slicer filters every page. Every value used in a view must
-- appear here, or its rows fall out of filtered visuals (tested).
-- ---------------------------------------------------------------------
CREATE VIEW vw_dim_city AS
SELECT city,
       city_tier,
       CASE WHEN city_tier IS NULL THEN 'Unknown' ELSE 'Tier ' || city_tier END AS tier_label,
       city IN (SELECT city FROM dark_stores)                                    AS has_dark_store
FROM (SELECT DISTINCT city, city_tier FROM users_clean) c;

CREATE VIEW vw_dim_device AS
SELECT device_os,
       CASE device_os WHEN 'android' THEN 'Android' WHEN 'ios' THEN 'iOS' END AS device_label
FROM (SELECT DISTINCT device_os FROM users_clean) d;

CREATE VIEW vw_dim_business_line AS
SELECT business_line,
       CASE business_line WHEN 'food' THEN 'Food delivery' WHEN 'qc' THEN 'Quick commerce' END AS business_line_label
FROM (VALUES ('food'), ('qc')) b(business_line);
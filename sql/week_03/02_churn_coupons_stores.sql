-- =====================================================================
-- QuickBite: week 3, file 02 - late deliveries (H3), coupons (H4),
-- dark stores (H5) and the "QC orders fell" drill-down
-- Product analytics, session 2. Uses the week 2 clean views.
-- Run from the project folder (about 30 seconds; read-only):
--   psql -U postgres -h localhost -d quickbite -f sql/week_03/02_churn_coupons_stores.sql
-- In DBeaver, run one query at a time (Ctrl+Enter) to read each result.
--
-- Definitions (project document, metric dictionary):
--   late     = is_late in orders_clean: delivered more than 5 minutes after the promise
--   churned  = no delivered order in the last 30 days of data (none on or after 1 Dec 2026)
--   break-even for a dark store = 1,000 real orders a day = 100 in this sampled data
-- Numbers are in sampled data: one QuickBite user or order stands for 10 real ones.
-- =====================================================================


-- =====================================================================
-- H3. "Late deliveries make users stop ordering."
-- =====================================================================

-- H3a. Chance that an order is the user's last, by late orders so far --
-- Orders from a user's 3rd onwards, placed before 1 Dec (so "last" means churned).
-- Expect: about 2% after 0-1 late orders, about 5% after 2 or more.
WITH o AS (
    SELECT user_id, order_ts,
           CASE WHEN is_late THEN 1 ELSE 0 END                           AS late,
           ROW_NUMBER() OVER (PARTITION BY user_id ORDER BY order_ts)   AS order_no,
           LEAD(order_ts) OVER (PARTITION BY user_id ORDER BY order_ts) AS next_order_ts
    FROM orders_clean
    WHERE status = 'delivered'
),
c AS (
    SELECT *, SUM(late) OVER (PARTITION BY user_id ORDER BY order_ts
                              ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS late_so_far
    FROM o
)
SELECT CASE WHEN late_so_far >= 2 THEN '2+' ELSE late_so_far::text END         AS late_orders_so_far,
       COUNT(*)                                                                AS orders,
       ROUND(100.0 * AVG(CASE WHEN next_order_ts IS NULL THEN 1 ELSE 0 END), 2) AS pct_last_order
FROM c
WHERE order_no >= 3 AND order_ts < '2026-12-01'
GROUP BY 1
ORDER BY 1;


-- H3b. What makes deliveries late: partner tenure and the festive season --
-- New partner = joined less than 90 days before the order.
SELECT o.business_line,
       CASE WHEN o.order_ts::date - p.joined_date < 90 THEN 'new partner' ELSE 'experienced' END AS partner,
       CASE WHEN d.is_festive THEN 'festive' ELSE 'normal' END                                   AS season,
       COUNT(*)                                                                                  AS delivered_orders,
       ROUND(100.0 * AVG(CASE WHEN o.is_late THEN 1.0 ELSE 0 END), 1)                            AS late_pct
FROM orders_clean o
JOIN delivery_partners p ON p.partner_id = o.partner_id
JOIN dim_date d          ON d.calendar_date = o.order_ts::date
WHERE o.status = 'delivered' AND o.is_late IS NOT NULL
GROUP BY 1, 2, 3
ORDER BY 1, 2, 3;


-- H3c. Sized impact ---------------------------------------------------
-- Users who stop ordering because of repeated late deliveries, per month:
-- orders placed after 2+ late deliveries x (their chance of being the last
-- order - the chance after 0-1 late), over Jun-Nov, divided by 6.
WITH o AS (
    SELECT user_id, order_ts,
           CASE WHEN is_late THEN 1 ELSE 0 END                           AS late,
           ROW_NUMBER() OVER (PARTITION BY user_id ORDER BY order_ts)   AS order_no,
           LEAD(order_ts) OVER (PARTITION BY user_id ORDER BY order_ts) AS next_order_ts
    FROM orders_clean
    WHERE status = 'delivered'
),
c AS (
    SELECT *, SUM(late) OVER (PARTITION BY user_id ORDER BY order_ts
                              ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS late_so_far
    FROM o
),
g AS (
    SELECT late_so_far >= 2                                                  AS after_2_late,
           COUNT(*)                                                          AS orders,
           AVG(CASE WHEN next_order_ts IS NULL THEN 1.0 ELSE 0 END)          AS p_last
    FROM c
    WHERE order_no >= 3 AND order_ts >= '2026-06-01' AND order_ts < '2026-12-01'
    GROUP BY 1
),
value AS (
    SELECT SUM(gross_value) / COUNT(DISTINCT user_id) AS gov_per_ordering_user
    FROM orders_clean
    WHERE status = 'delivered' AND order_ts >= '2026-11-01' AND order_ts < '2026-12-01'
)
SELECT ROUND(h.orders / 6.0)                                  AS orders_after_2_late_per_month,
       ROUND(100 * h.p_last, 2)                               AS pct_last_after_2_late,
       ROUND(100 * b.p_last, 2)                               AS pct_last_after_0_1_late,
       ROUND(h.orders / 6.0 * (h.p_last - b.p_last))          AS users_lost_per_month,
       ROUND(v.gov_per_ordering_user)                         AS gov_per_ordering_user,
       ROUND(h.orders / 6.0 * (h.p_last - b.p_last) * v.gov_per_ordering_user) AS monthly_gov_at_stake
FROM g h
JOIN g b ON NOT b.after_2_late
CROSS JOIN value v
WHERE h.after_2_late;


-- =====================================================================
-- H4. "Users who rely on coupons stop ordering sooner." (planted FALSE)
-- =====================================================================

-- H4a. Coupon-heavy users against the rest -----------------------------
-- Users with 3+ delivered orders. Coupon-heavy = half or more of their orders
-- used a coupon, not counting the one-off WELCOME50.
WITH u AS (
    SELECT user_id,
           COUNT(*)                                                       AS orders,
           AVG(CASE WHEN coupon_code IS NOT NULL AND coupon_code <> 'WELCOME50' THEN 1.0 ELSE 0 END) AS coupon_share,
           MAX(order_ts)                                                  AS last_order_ts
    FROM orders_clean
    WHERE status = 'delivered'
    GROUP BY user_id
    HAVING COUNT(*) >= 3
)
SELECT CASE WHEN coupon_share >= 0.5 THEN 'coupon-heavy' ELSE 'other' END              AS user_group,
       COUNT(*)                                                                         AS users,
       ROUND(AVG(orders), 1)                                                            AS avg_orders,
       ROUND(100.0 * AVG(CASE WHEN last_order_ts < '2026-12-01' THEN 1 ELSE 0 END), 1) AS churn_pct
FROM u
GROUP BY 1
ORDER BY 1;


-- H4b. Is the difference real? A two-proportion z-test -----------------
-- z = (p1 - p2) / sqrt(p (1 - p) (1/n1 + 1/n2)), p = the pooled churn rate.
-- Two-sided p-value = erfc(|z| / sqrt(2)). The difference is real only if
-- p < 0.05 AND it is big enough to matter (here: 2 percentage points).
WITH u AS (
    SELECT user_id,
           AVG(CASE WHEN coupon_code IS NOT NULL AND coupon_code <> 'WELCOME50' THEN 1.0 ELSE 0 END) >= 0.5 AS heavy,
           MAX(order_ts) < '2026-12-01'                                   AS churned
    FROM orders_clean
    WHERE status = 'delivered'
    GROUP BY user_id
    HAVING COUNT(*) >= 3
),
g AS (
    SELECT COUNT(*) FILTER (WHERE heavy)                                     AS n1,
           AVG(CASE WHEN churned THEN 1.0 ELSE 0 END) FILTER (WHERE heavy)   AS p1,
           COUNT(*) FILTER (WHERE NOT heavy)                                 AS n2,
           AVG(CASE WHEN churned THEN 1.0 ELSE 0 END) FILTER (WHERE NOT heavy) AS p2,
           AVG(CASE WHEN churned THEN 1.0 ELSE 0 END)                        AS p
    FROM u
),
z AS (
    SELECT *, (p1 - p2) / SQRT(p * (1 - p) * (1.0 / n1 + 1.0 / n2)) AS z FROM g
)
SELECT ROUND(100 * p1, 1)                                   AS coupon_heavy_churn_pct,
       ROUND(100 * p2, 1)                                   AS other_churn_pct,
       ROUND(100 * (p1 - p2), 1)                            AS difference_pts,
       ROUND(z::numeric, 2)                                 AS z_score,
       ROUND(erfc(ABS(z) / SQRT(2))::numeric, 3)            AS p_value,
       CASE WHEN erfc(ABS(z) / SQRT(2)) < 0.05 AND ABS(p1 - p2) >= 0.02
            THEN 'confirmed' ELSE 'rejected' END            AS verdict
FROM z;


-- =====================================================================
-- H5. "Tier-2 dark stores are below break-even."
-- =====================================================================

-- H5a. Orders a day per dark store against break-even (last 90 days) ---
-- 3 Oct - 31 Dec = 90 days. Break-even = 100 sampled orders a day (1,000 real).
SELECT s.store_name,
       s.city,
       s.city_tier,
       s.opened_date,
       ROUND(COUNT(o.order_id) / 90.0, 1)                                 AS orders_per_day,
       ROUND(COUNT(o.order_id) / 90.0 * 10)                               AS real_orders_per_day,
       ROUND(100 * COUNT(o.order_id) / 90.0 / s.daily_capacity)           AS capacity_used_pct,
       CASE WHEN COUNT(o.order_id) / 90.0 >= 100 THEN 'above break-even'
            ELSE 'below break-even' END                                   AS status
FROM dark_stores s
LEFT JOIN orders_clean o
       ON o.store_id = s.store_id AND o.status = 'delivered' AND o.order_ts >= '2026-10-03'
GROUP BY s.store_id, s.store_name, s.city, s.city_tier, s.opened_date, s.daily_capacity
ORDER BY orders_per_day DESC;


-- H5b. Stock-outs: share of products off the shelf, by store (last 90 days)
SELECT s.store_name,
       s.city_tier,
       ROUND(100.0 * AVG(CASE WHEN NOT i.in_stock THEN 1.0 ELSE 0 END), 1) AS out_of_stock_pct
FROM inventory_snapshots i
JOIN dark_stores s ON s.store_id = i.store_id
WHERE i.snapshot_date >= '2026-10-03'
GROUP BY s.store_name, s.city_tier
ORDER BY out_of_stock_pct DESC;


-- H5c. Sized impact ---------------------------------------------------
-- How much more quick-commerce GOV a month the stores below break-even need
-- to reach it: (100 - orders a day) x 30 days x their average order value.
WITH store AS (
    SELECT o.store_id,
           COUNT(*) / 90.0       AS orders_per_day,
           AVG(o.gross_value)    AS aov
    FROM orders_clean o
    WHERE o.status = 'delivered' AND o.business_line = 'qc' AND o.order_ts >= '2026-10-03'
    GROUP BY o.store_id
)
SELECT COUNT(*)                                                     AS stores_below_break_even,
       ROUND(AVG(orders_per_day), 1)                                AS avg_orders_per_day,
       ROUND(SUM(100 - orders_per_day) * 30)                        AS orders_short_per_month,
       ROUND(SUM((100 - orders_per_day) * 30 * aov))                AS monthly_gov_gap
FROM store
WHERE orders_per_day < 100;


-- H5d. Do stock-outs make users churn? (needs sql/week_03/04_views.sql)
-- Quick-commerce users with 5+ sessions and 2+ orders, by the share of their
-- sessions that hit an unavailable item. Read with care: users with high
-- exposure also order far less, so this cannot separate stock-outs from low
-- engagement. Settling it needs each order tied to its session, which the
-- data does not record. Result: no clear link (inconclusive).
SELECT city_tier,
       CASE WHEN 1.0 * qc_sessions_with_stock_out / qc_sessions >= 0.15 THEN '3 high (15%+)'
            WHEN 1.0 * qc_sessions_with_stock_out / qc_sessions >= 0.05 THEN '2 some (5-15%)'
            ELSE '1 low (under 5%)' END                            AS stock_out_exposure,
       COUNT(*)                                                     AS users,
       ROUND(100.0 * AVG(CASE WHEN churned THEN 1.0 ELSE 0 END), 1) AS churn_pct,
       ROUND(AVG(delivered_orders), 1)                              AS avg_orders
FROM vw_user_churn
WHERE churned IS NOT NULL AND qc_sessions >= 5 AND city_tier IS NOT NULL
GROUP BY 1, 2
ORDER BY 1, 2;


-- =====================================================================
-- Drill-down. "Quick-commerce orders fell last week: why?"
-- =====================================================================

-- D1. Weekly delivered QC orders: change on the week before and on the
-- average of the 4 weeks before (a single high or low week can mislead).
WITH w AS (
    SELECT DATE_TRUNC('week', order_ts)::date AS week_start, COUNT(*) AS orders
    FROM orders_clean
    WHERE status = 'delivered' AND business_line = 'qc'
      AND order_ts >= '2026-10-26' AND order_ts < '2026-12-28'          -- whole weeks only
    GROUP BY 1
)
SELECT week_start,
       orders,
       ROUND(100.0 * (orders - LAG(orders) OVER (ORDER BY week_start))
                   / LAG(orders) OVER (ORDER BY week_start), 1)                        AS vs_previous_week_pct,
       ROUND(100.0 * (orders / AVG(orders) OVER (ORDER BY week_start ROWS BETWEEN 4 PRECEDING AND 1 PRECEDING) - 1), 1)
                                                                                        AS vs_4_week_avg_pct
FROM w
ORDER BY week_start;


-- D2. Where did the latest week (21-27 Dec) lose orders against 14-20 Dec?
-- A slice explains the drop only if its share of the loss is far above its
-- share of orders (shares are within each dimension; an order with items in
-- several categories counts once in each).
WITH base AS (
    SELECT o.order_id, o.user_id, s.store_name, s.city_tier, u.device_os,
           TO_CHAR(o.order_ts, 'Dy')                                 AS day_name,
           o.order_ts >= '2026-12-21'                                AS this_week
    FROM orders_clean o
    JOIN dark_stores s ON s.store_id = o.store_id
    JOIN users_clean u ON u.user_id = o.user_id
    WHERE o.status = 'delivered' AND o.business_line = 'qc'
      AND o.order_ts >= '2026-12-14' AND o.order_ts < '2026-12-28'
),
slices AS (
    SELECT 'store' AS dimension, store_name AS slice, this_week, order_id FROM base
    UNION ALL SELECT 'city tier', 'Tier ' || city_tier, this_week, order_id FROM base
    UNION ALL SELECT 'device', device_os, this_week, order_id FROM base
    UNION ALL SELECT 'weekday or weekend',
                     CASE WHEN day_name IN ('Sat', 'Sun') THEN 'weekend' ELSE 'weekday' END, this_week, order_id FROM base
    UNION ALL SELECT DISTINCT 'category', i.category, b.this_week, b.order_id
              FROM base b JOIN order_items i ON i.order_id = b.order_id
),
counts AS (
    SELECT dimension, slice,
           COUNT(*) FILTER (WHERE NOT this_week) AS last_week,
           COUNT(*) FILTER (WHERE this_week)     AS this_week
    FROM slices
    GROUP BY dimension, slice
)
SELECT dimension,
       slice,
       last_week,
       this_week,
       ROUND(100.0 * (this_week - last_week) / last_week, 1)                                AS change_pct,
       ROUND(100.0 * last_week / SUM(last_week) OVER (PARTITION BY dimension), 0)           AS share_of_orders_pct,
       ROUND(100.0 * (last_week - this_week)
                   / SUM(last_week - this_week) OVER (PARTITION BY dimension), 0)           AS share_of_loss_pct
FROM counts
ORDER BY dimension, change_pct;


-- D3. Fewer users or fewer orders each? (latest week against the one before)
SELECT CASE WHEN order_ts >= '2026-12-21' THEN '21-27 Dec' ELSE '14-20 Dec' END AS week,
       COUNT(DISTINCT user_id)                                    AS ordering_users,
       COUNT(*)                                                   AS orders,
       ROUND(COUNT(*)::numeric / COUNT(DISTINCT user_id), 3)      AS orders_per_user
FROM orders_clean
WHERE status = 'delivered' AND business_line = 'qc'
  AND order_ts >= '2026-12-14' AND order_ts < '2026-12-28'
GROUP BY 1
ORDER BY 1;


-- D4. Did stock-outs get worse? Unavailable-item events per 100 product
-- views in quick-commerce sessions, latest week against the one before.
SELECT CASE WHEN event_ts >= '2026-12-21' THEN '21-27 Dec' ELSE '14-20 Dec' END AS week,
       COUNT(DISTINCT session_id)                                               AS qc_sessions,
       ROUND(100.0 * COUNT(*) FILTER (WHERE event_name = 'item_unavailable')
                   / NULLIF(COUNT(*) FILTER (WHERE event_name = 'view_item'), 0), 1) AS unavailable_per_100_views
FROM events_clean
WHERE business_line = 'qc' AND event_ts >= '2026-12-14' AND event_ts < '2026-12-28'
GROUP BY 1
ORDER BY 1;

-- =====================================================================
-- QuickBite: week 1, file 03 - validation (the week 1 exit check)
-- Run in DBeaver one query at a time, or all at once with:
--   psql -U postgres -h localhost -d quickbite -f sql/week_01/03_validation.sql
-- Each block says what you should see. Your numbers will be close, not identical,
-- to the expected values if you change config.yaml.
-- =====================================================================

-- 1. Row counts --------------------------------------------------------
-- Expect about: users 50,000 | events 5.1M | orders 595,000 | order_items 1.74M
--   restaurants 3,000 | dark_stores 8 | skus 500 | inventory_snapshots 1.11M
--   delivery_partners 1,500 | experiments 11,300 | subscriptions 28,000 | dim_date 365
SELECT 'users' AS table_name, COUNT(*) AS row_count FROM users
UNION ALL SELECT 'events', COUNT(*) FROM events
UNION ALL SELECT 'orders', COUNT(*) FROM orders
UNION ALL SELECT 'order_items', COUNT(*) FROM order_items
UNION ALL SELECT 'restaurants', COUNT(*) FROM restaurants
UNION ALL SELECT 'dark_stores', COUNT(*) FROM dark_stores
UNION ALL SELECT 'skus', COUNT(*) FROM skus
UNION ALL SELECT 'inventory_snapshots', COUNT(*) FROM inventory_snapshots
UNION ALL SELECT 'delivery_partners', COUNT(*) FROM delivery_partners
UNION ALL SELECT 'experiments', COUNT(*) FROM experiments
UNION ALL SELECT 'subscriptions', COUNT(*) FROM subscriptions
UNION ALL SELECT 'dim_date', COUNT(*) FROM dim_date;

-- 2. The business problem ----------------------------------------------
-- Expect: Q4 signups ~37% above Q3, while delivered orders stay roughly flat.
SELECT q.quarter,
       q.signups,
       o.delivered_orders
FROM (SELECT EXTRACT(QUARTER FROM signup_ts) AS quarter, COUNT(*) AS signups
      FROM users WHERE signup_ts >= '2026-01-01' GROUP BY 1) q
JOIN (SELECT EXTRACT(QUARTER FROM order_ts) AS quarter, COUNT(*) AS delivered_orders
      FROM orders WHERE status = 'delivered' GROUP BY 1) o USING (quarter)
ORDER BY q.quarter;

-- 3. H1: retention by acquisition channel ------------------------------
-- D7 = ordered on days 1-7 after signup; D30 = ordered on days 8-30.
-- Expect: instagram D30 roughly half of referral (about 30% vs 67%).
WITH cohort AS (
    SELECT user_id, acquisition_channel, signup_ts::date AS signup_day
    FROM users
    WHERE signup_ts >= '2026-01-01' AND signup_ts < '2026-12-01'
),
flags AS (
    SELECT c.user_id, c.acquisition_channel,
           MAX(CASE WHEN o.order_ts::date - c.signup_day BETWEEN 1 AND 7  THEN 1 ELSE 0 END) AS d7,
           MAX(CASE WHEN o.order_ts::date - c.signup_day BETWEEN 8 AND 30 THEN 1 ELSE 0 END) AS d30
    FROM cohort c
    LEFT JOIN orders o ON o.user_id = c.user_id AND o.status = 'delivered'
    GROUP BY c.user_id, c.acquisition_channel
)
SELECT acquisition_channel,
       COUNT(*)                       AS users,
       ROUND(100.0 * AVG(d7), 1)      AS d7_retention_pct,
       ROUND(100.0 * AVG(d30), 1)     AS d30_retention_pct
FROM flags
GROUP BY acquisition_channel
ORDER BY d30_retention_pct;

-- 4. H2: checkout -> payment conversion by device and city tier --------
-- Expect: ~85% everywhere except Android in Tier-2 (~55%).
WITH sessions AS (
    SELECT session_id, user_id,
           BOOL_OR(event_name = 'checkout_start')  AS reached_checkout,
           BOOL_OR(event_name = 'payment_success') AS paid
    FROM events
    GROUP BY session_id, user_id
)
SELECT u.device_os, u.city_tier,
       COUNT(*) FILTER (WHERE s.reached_checkout)                                   AS checkout_sessions,
       ROUND(100.0 * COUNT(*) FILTER (WHERE s.reached_checkout AND s.paid)
                   / COUNT(*) FILTER (WHERE s.reached_checkout), 1)                 AS payment_conversion_pct
FROM sessions s
JOIN users u USING (user_id)
WHERE u.city_tier IS NOT NULL
GROUP BY u.device_os, u.city_tier
ORDER BY u.device_os, u.city_tier;

-- 5. H3: late deliveries and churn -------------------------------------
-- For each delivered order (3rd onwards, before Dec), is it the user's LAST order?
-- Expect: ~2% when the user has had 0-1 late orders, ~5% once they've had 2+.
WITH o AS (
    SELECT user_id, order_ts,
           CASE WHEN actual_mins > promised_mins + 5 THEN 1 ELSE 0 END          AS is_late,
           ROW_NUMBER() OVER (PARTITION BY user_id ORDER BY order_ts)           AS order_no,
           LEAD(order_ts) OVER (PARTITION BY user_id ORDER BY order_ts)         AS next_order_ts
    FROM orders
    WHERE status = 'delivered'
),
c AS (
    SELECT *, SUM(is_late) OVER (PARTITION BY user_id ORDER BY order_ts
                                 ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS late_so_far
    FROM o
)
SELECT CASE WHEN late_so_far >= 2 THEN '2+' ELSE late_so_far::text END AS late_orders_so_far,
       COUNT(*)                                                         AS orders,
       ROUND(100.0 * AVG(CASE WHEN next_order_ts IS NULL THEN 1 ELSE 0 END), 2) AS pct_last_order
FROM c
WHERE order_no >= 3 AND order_ts < '2026-12-01'
GROUP BY 1
ORDER BY 1;

-- 6. H4: coupon-heavy users (planted FALSE) ----------------------------
-- Coupon-heavy = half or more of a user's orders used a coupon (welcome coupon excluded).
-- Expect: churn and order counts look about the same for both groups.
WITH u AS (
    SELECT user_id,
           COUNT(*)                                                                    AS orders,
           AVG(CASE WHEN coupon_code IS NOT NULL AND coupon_code <> 'WELCOME50' THEN 1.0 ELSE 0 END) AS coupon_share,
           MAX(order_ts)                                                               AS last_order_ts
    FROM orders
    WHERE status = 'delivered'
    GROUP BY user_id
    HAVING COUNT(*) >= 3
)
SELECT coupon_share >= 0.5                                        AS coupon_heavy,
       COUNT(*)                                                   AS users,
       ROUND(AVG(orders), 1)                                      AS avg_orders,
       ROUND(100.0 * AVG(CASE WHEN last_order_ts < '2026-12-01' THEN 1 ELSE 0 END), 1) AS churn_pct
FROM u
GROUP BY 1;

-- 7. H5: dark stores vs break-even (100 sampled orders/day = 1,000 real) -
-- Expect: Tier-1 stores ~135-140 a day; Tier-2 stores ~50 (below break-even).
SELECT s.store_id, s.store_name, s.city, s.city_tier,
       ROUND(COUNT(o.order_id) / 90.0, 1)        AS orders_per_day_last_90d,
       ROUND(COUNT(o.order_id) / 90.0 * 10)      AS real_equivalent
FROM dark_stores s
LEFT JOIN orders o
       ON o.store_id = s.store_id AND o.status = 'delivered' AND o.order_ts >= '2026-10-03'
GROUP BY s.store_id, s.store_name, s.city, s.city_tier
ORDER BY orders_per_day_last_90d DESC;

-- 8. Data-quality issues you should find in week 2 ----------------------
SELECT 'users with null city'               AS issue, COUNT(*) FROM users  WHERE city IS NULL
UNION ALL SELECT 'cancelled orders with a delivery time', COUNT(*) FROM orders WHERE status = 'cancelled' AND actual_mins IS NOT NULL
UNION ALL SELECT 'orders with negative delivery time',    COUNT(*) FROM orders WHERE actual_mins < 0
UNION ALL SELECT 'duplicate events (same session, name, time)', COUNT(*) - COUNT(DISTINCT (session_id, event_name, event_ts)) FROM events;

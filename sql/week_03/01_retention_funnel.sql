-- =====================================================================
-- QuickBite: week 3, file 01 - retention by channel (H1) and funnel (H2)
-- Product analytics, session 1. Uses the week 2 clean views.
-- Run from the project folder (about 30 seconds; read-only):
--   psql -U postgres -h localhost -d quickbite -f sql/week_03/01_retention_funnel.sql
-- In DBeaver, run one query at a time (Ctrl+Enter) to read each result.
--
-- Definitions (project document, metric dictionary):
--   D1  = a delivered order on the day after signup
--   D7  = a delivered order on days 1-7 after signup (signup day excluded)
--   D30 = a delivered order on days 8-30 after signup
--   GOV = sum of gross_value of delivered orders
-- Cohorts: signups from 1 Jan to 30 Nov 2026, so every user has a full
-- 30-day window before the data ends on 31 Dec.
-- Funnel: sessions before 23 Nov 2026, so the one-tap checkout experiment
-- (23 Nov - 6 Dec) does not blur the normal conversion rates.
-- Numbers are in sampled data: one QuickBite user or order stands for 10 real ones.
-- =====================================================================


-- =====================================================================
-- H1. "Users from paid social (Instagram) stop ordering sooner."
-- =====================================================================

-- H1a. Retention by acquisition channel -------------------------------
-- Expect: Instagram D30 about half of referral.
WITH cohort AS (
    SELECT u.user_id,
           u.acquisition_channel,
           MAX(CASE WHEN o.order_ts::date - u.signup_ts::date = 1            THEN 1 ELSE 0 END) AS d1,
           MAX(CASE WHEN o.order_ts::date - u.signup_ts::date BETWEEN 1 AND 7  THEN 1 ELSE 0 END) AS d7,
           MAX(CASE WHEN o.order_ts::date - u.signup_ts::date BETWEEN 8 AND 30 THEN 1 ELSE 0 END) AS d30
    FROM users_clean u
    LEFT JOIN orders_clean o ON o.user_id = u.user_id AND o.status = 'delivered'
    WHERE u.signup_ts >= '2026-01-01' AND u.signup_ts < '2026-12-01'
    GROUP BY u.user_id, u.acquisition_channel
)
SELECT acquisition_channel,
       COUNT(*)                     AS signups,
       ROUND(100.0 * AVG(d1), 1)    AS d1_pct,
       ROUND(100.0 * AVG(d7), 1)    AS d7_pct,
       ROUND(100.0 * AVG(d30), 1)   AS d30_pct
FROM cohort
GROUP BY acquisition_channel
ORDER BY d30_pct;


-- H1b. Weekly signup cohorts: retention over time, Instagram vs the rest --
-- One row per signup week. Shows whether the gap is steady or new, and how
-- the Q4 Instagram push changed the mix of who signs up.
WITH cohort AS (
    SELECT u.user_id,
           DATE_TRUNC('week', u.signup_ts)::date AS signup_week,
           u.acquisition_channel = 'instagram'   AS is_instagram,
           MAX(CASE WHEN o.order_ts::date - u.signup_ts::date BETWEEN 1 AND 7  THEN 1 ELSE 0 END) AS d7,
           MAX(CASE WHEN o.order_ts::date - u.signup_ts::date BETWEEN 8 AND 30 THEN 1 ELSE 0 END) AS d30
    FROM users_clean u
    LEFT JOIN orders_clean o ON o.user_id = u.user_id AND o.status = 'delivered'
    WHERE u.signup_ts >= '2026-01-05' AND u.signup_ts < '2026-11-30'      -- whole weeks only
    GROUP BY 1, 2, 3
)
SELECT signup_week,
       COUNT(*)                                                         AS signups,
       ROUND(100.0 * AVG(is_instagram::int), 1)                         AS instagram_share_pct,
       ROUND(100.0 * AVG(d7)  FILTER (WHERE is_instagram), 1)           AS d7_instagram,
       ROUND(100.0 * AVG(d7)  FILTER (WHERE NOT is_instagram), 1)       AS d7_others,
       ROUND(100.0 * AVG(d30) FILTER (WHERE is_instagram), 1)           AS d30_instagram,
       ROUND(100.0 * AVG(d30) FILTER (WHERE NOT is_instagram), 1)       AS d30_others
FROM cohort
GROUP BY signup_week
ORDER BY signup_week;


-- H1c. Sized impact ---------------------------------------------------
-- If Instagram signups in Oct-Nov had kept the other channels' D30 rate,
-- how many more users a month would still be ordering, and what GOV is that?
-- Value of an ordering user = GOV per monthly transacting user in November.
WITH cohort AS (
    SELECT u.user_id,
           u.acquisition_channel = 'instagram' AS is_instagram,
           MAX(CASE WHEN o.order_ts::date - u.signup_ts::date BETWEEN 8 AND 30 THEN 1 ELSE 0 END) AS d30
    FROM users_clean u
    LEFT JOIN orders_clean o ON o.user_id = u.user_id AND o.status = 'delivered'
    WHERE u.signup_ts >= '2026-10-01' AND u.signup_ts < '2026-12-01'
    GROUP BY 1, 2
),
by_group AS (
    SELECT is_instagram, COUNT(*) AS signups, AVG(d30) AS d30 FROM cohort GROUP BY is_instagram
),
value AS (
    SELECT SUM(gross_value) / COUNT(DISTINCT user_id) AS gov_per_ordering_user
    FROM orders_clean
    WHERE status = 'delivered' AND order_ts >= '2026-11-01' AND order_ts < '2026-12-01'
)
SELECT ROUND(i.signups / 2.0)                                    AS instagram_signups_per_month,
       ROUND(100 * i.d30, 1)                                     AS instagram_d30_pct,
       ROUND(100 * o.d30, 1)                                     AS other_channels_d30_pct,
       ROUND(i.signups / 2.0 * (o.d30 - i.d30))                  AS users_lost_per_month,
       ROUND(v.gov_per_ordering_user)                            AS gov_per_ordering_user,
       ROUND(i.signups / 2.0 * (o.d30 - i.d30) * v.gov_per_ordering_user) AS monthly_gov_at_stake
FROM by_group i
JOIN by_group o ON o.is_instagram = FALSE
CROSS JOIN value v
WHERE i.is_instagram;


-- =====================================================================
-- H2. "Android users in Tier-2 cities drop off at payment."
-- =====================================================================

-- H2a. The funnel: how many sessions reach each step ------------------
-- search is optional (people also browse), so it is shown as usage, not a step.
WITH s AS (
    SELECT session_id,
           BOOL_OR(event_name = 'app_open')        AS app_open,
           BOOL_OR(event_name = 'search')          AS search,
           BOOL_OR(event_name = 'view_item')       AS view_item,
           BOOL_OR(event_name = 'add_to_cart')     AS add_to_cart,
           BOOL_OR(event_name = 'checkout_start')  AS checkout_start,
           BOOL_OR(event_name = 'payment_success') AS payment_success
    FROM events_clean
    WHERE event_ts < '2026-11-23'
    GROUP BY session_id
),
steps AS (
    SELECT v.step_no, v.step, v.sessions
    FROM (SELECT COUNT(*) FILTER (WHERE app_open)        AS a,
                 COUNT(*) FILTER (WHERE view_item)       AS v,
                 COUNT(*) FILTER (WHERE add_to_cart)     AS c,
                 COUNT(*) FILTER (WHERE checkout_start)  AS k,
                 COUNT(*) FILTER (WHERE payment_success) AS p,
                 COUNT(*) FILTER (WHERE search)          AS srch
          FROM s) n
    CROSS JOIN LATERAL (VALUES (1, 'app_open', n.a), (2, 'view_item', n.v), (3, 'add_to_cart', n.c),
                               (4, 'checkout_start', n.k), (5, 'payment_success', n.p),
                               (0, 'used search (optional)', n.srch)) v(step_no, step, sessions)
)
SELECT step_no,
       step,
       sessions,
       ROUND(100.0 * sessions / MAX(sessions) FILTER (WHERE step_no = 1) OVER (), 1)   AS pct_of_app_opens,
       CASE WHEN step_no > 1 THEN
            ROUND(100.0 * sessions / LAG(sessions) OVER (ORDER BY step_no), 1) END     AS pct_of_previous_step
FROM steps
ORDER BY step_no;


-- H2b. Step conversion by device and city tier -------------------------
-- Expect: every step looks the same everywhere except checkout -> payment
-- for Android in Tier-2 (about 55% against about 85%).
WITH s AS (
    SELECT e.session_id,
           MIN(e.device_os)                           AS device_os,
           MIN(u.city_tier)                           AS city_tier,
           BOOL_OR(e.event_name = 'view_item')        AS view_item,
           BOOL_OR(e.event_name = 'add_to_cart')      AS add_to_cart,
           BOOL_OR(e.event_name = 'checkout_start')   AS checkout_start,
           BOOL_OR(e.event_name = 'payment_success')  AS payment_success
    FROM events_clean e
    JOIN users_clean u ON u.user_id = e.user_id
    WHERE e.event_ts < '2026-11-23' AND u.city_tier IS NOT NULL
    GROUP BY e.session_id
)
SELECT device_os,
       city_tier,
       COUNT(*) FILTER (WHERE checkout_start)                                              AS checkout_sessions,
       ROUND(100.0 * COUNT(*) FILTER (WHERE add_to_cart)     / NULLIF(COUNT(*) FILTER (WHERE view_item), 0), 1)      AS view_to_cart_pct,
       ROUND(100.0 * COUNT(*) FILTER (WHERE checkout_start)  / NULLIF(COUNT(*) FILTER (WHERE add_to_cart), 0), 1)    AS cart_to_checkout_pct,
       ROUND(100.0 * COUNT(*) FILTER (WHERE payment_success AND checkout_start)
                   / NULLIF(COUNT(*) FILTER (WHERE checkout_start), 0), 1)                 AS checkout_to_payment_pct
FROM s
GROUP BY device_os, city_tier
ORDER BY device_os, city_tier;


-- H2c. Sized impact ---------------------------------------------------
-- If Android Tier-2 checkouts converted like everyone else's, how many more
-- paid orders a month, and what GOV is that? Uses Sep 1 - Nov 22 (12 weeks
-- before the experiment) and the average delivered order value of Android
-- Tier-2 users in that period.
WITH s AS (
    SELECT e.session_id,
           MIN(e.device_os) = 'android' AND MIN(u.city_tier) = 2 AS android_tier2,
           BOOL_OR(e.event_name = 'checkout_start')               AS checkout_start,
           BOOL_OR(e.event_name = 'payment_success')              AS payment_success
    FROM events_clean e
    JOIN users_clean u ON u.user_id = e.user_id
    WHERE e.event_ts >= '2026-09-01' AND e.event_ts < '2026-11-23' AND u.city_tier IS NOT NULL
    GROUP BY e.session_id
),
rates AS (
    SELECT android_tier2,
           COUNT(*) FILTER (WHERE checkout_start)                                   AS checkouts,
           AVG(CASE WHEN payment_success THEN 1.0 ELSE 0 END) FILTER (WHERE checkout_start) AS conversion
    FROM s
    GROUP BY android_tier2
),
aov AS (
    SELECT AVG(o.gross_value) AS aov
    FROM orders_clean o
    JOIN users_clean u ON u.user_id = o.user_id
    WHERE o.status = 'delivered' AND u.device_os = 'android' AND u.city_tier = 2
      AND o.order_ts >= '2026-09-01' AND o.order_ts < '2026-11-23'
)
SELECT ROUND(a.checkouts * 30.0 / 83)                                AS android_tier2_checkouts_per_month,
       ROUND(100 * a.conversion, 1)                                  AS android_tier2_conversion_pct,
       ROUND(100 * r.conversion, 1)                                  AS everyone_else_conversion_pct,
       ROUND(a.checkouts * 30.0 / 83 * (r.conversion - a.conversion)) AS orders_lost_per_month,
       ROUND(x.aov)                                                  AS android_tier2_aov,
       ROUND(a.checkouts * 30.0 / 83 * (r.conversion - a.conversion) * x.aov) AS monthly_gov_at_stake
FROM rates a
JOIN rates r ON r.android_tier2 = FALSE
CROSS JOIN aov x
WHERE a.android_tier2;

-- =====================================================================
-- QuickBite: week 3, file 03 - experiment readout: one-tap checkout
-- Product analytics, session 3. Uses the week 2 clean views.
-- Run from the project folder (about 10 seconds; read-only):
--   psql -U postgres -h localhost -d quickbite -f sql/week_03/03_experiment.sql
-- In DBeaver, run one query at a time (Ctrl+Enter) to read each result.
--
-- The design was fixed before the test (project document, "Experiment design"):
--   hypothesis      one-tap checkout raises checkout -> payment conversion
--   unit and split  user, 50/50
--   primary metric  checkout -> payment conversion per user (baseline about 85%)
--   guardrails      AOV, cancellation rate, payment-failure rate
--   MDE             +4% relative; about 1,600 users per arm needed
--   duration        14 days: 23 Nov - 6 Dec 2026
--   decision rule   ship if the primary lift is significant at 5% AND no
--                   guardrail worsens by more than 2% (relative)
-- Only activity after a user's assignment and before 7 Dec counts.
--
-- Why per user: users were randomized, not sessions. One user's sessions
-- are not independent, so testing 25,000 sessions as if they were would
-- overstate the certainty. Each user gets one number (the share of their
-- checkout sessions that ended in payment) and the arms' averages are compared.
-- =====================================================================


-- E1. Sample-ratio check: did the 50/50 split work? -------------------
-- Chi-square on the arm sizes (1 degree of freedom): p = erfc(sqrt(chi2 / 2)).
-- A p-value below 0.01 would mean the assignment is broken and nothing
-- else in the readout could be trusted.
WITH arms AS (
    SELECT COUNT(*) FILTER (WHERE variant = 'control')   AS control_users,
           COUNT(*) FILTER (WHERE variant = 'treatment') AS treatment_users,
           COUNT(*) / 2.0                                AS expected,
           COUNT(*) FILTER (WHERE assigned_ts < '2026-11-23') AS assigned_before_start
    FROM experiments
    WHERE experiment_name = 'one_tap_checkout'
),
chi AS (
    SELECT *, (POWER(control_users - expected, 2) + POWER(treatment_users - expected, 2)) / expected AS chi2
    FROM arms
)
SELECT control_users,
       treatment_users,
       ROUND(100.0 * treatment_users / (control_users + treatment_users), 2) AS treatment_share_pct,
       ROUND(chi2::numeric, 3)                                                AS chi_square,
       ROUND(erfc(SQRT(chi2 / 2))::numeric, 3)                                AS p_value,
       CASE WHEN erfc(SQRT(chi2 / 2)) < 0.01 THEN 'FAIL: stop, the split is broken'
            ELSE 'pass' END                                                   AS sample_ratio_check,
       assigned_before_start
FROM chi;


-- E2. Primary metric: checkout -> payment conversion per user ----------
-- Lift, z-score, p-value and 95% confidence interval of the difference.
WITH s AS (
    SELECT x.user_id, x.variant, e.session_id,
           BOOL_OR(e.event_name = 'checkout_start')  AS checkout,
           BOOL_OR(e.event_name = 'payment_success') AS paid
    FROM experiments x
    JOIN events_clean e ON e.user_id = x.user_id
                       AND e.event_ts >= x.assigned_ts AND e.event_ts < '2026-12-07'
    WHERE x.experiment_name = 'one_tap_checkout'
    GROUP BY 1, 2, 3
),
per_user AS (
    SELECT user_id, variant, AVG(CASE WHEN paid THEN 1.0 ELSE 0 END) AS conversion
    FROM s
    WHERE checkout
    GROUP BY 1, 2
),
arm AS (
    SELECT variant, COUNT(*) AS n, AVG(conversion) AS mean, VAR_SAMP(conversion) AS var
    FROM per_user
    GROUP BY variant
),
t AS (
    SELECT c.n AS n_c, c.mean AS m_c, x.n AS n_t, x.mean AS m_t,
           x.mean - c.mean                    AS diff,
           SQRT(c.var / c.n + x.var / x.n)    AS se
    FROM arm c JOIN arm x ON x.variant = 'treatment'
    WHERE c.variant = 'control'
)
SELECT n_c                                                AS control_users,
       n_t                                                AS treatment_users,
       ROUND(100 * m_c, 2)                                AS control_conversion_pct,
       ROUND(100 * m_t, 2)                                AS treatment_conversion_pct,
       ROUND(100 * diff, 2)                               AS lift_pts,
       ROUND(100 * diff / m_c, 2)                         AS lift_relative_pct,
       ROUND((diff / se)::numeric, 2)                     AS z_score,
       ROUND(erfc(ABS(diff / se) / SQRT(2))::numeric, 4)  AS p_value,
       ROUND(100 * (diff - 1.96 * se), 2)                 AS ci95_low_pts,
       ROUND(100 * (diff + 1.96 * se), 2)                 AS ci95_high_pts
FROM t;


-- E3. Guardrails: AOV, cancellation rate, payment-failure rate ----------
-- Change = treatment against control, relative. Each must not get worse by
-- more than 2%: AOV must not fall more than 2%; the two rates must not rise
-- more than 2%.
WITH o AS (
    SELECT x.variant,
           AVG(o.gross_value) FILTER (WHERE o.status = 'delivered')         AS aov,
           AVG(CASE WHEN o.status = 'cancelled' THEN 1.0 ELSE 0 END)        AS cancel_rate
    FROM experiments x
    JOIN orders_clean o ON o.user_id = x.user_id
                       AND o.order_ts >= x.assigned_ts AND o.order_ts < '2026-12-07'
    WHERE x.experiment_name = 'one_tap_checkout'
    GROUP BY x.variant
),
s AS (
    SELECT x.variant, e.session_id,
           BOOL_OR(e.event_name = 'checkout_start') AS checkout,
           BOOL_OR(e.event_name = 'payment_failed') AS failed
    FROM experiments x
    JOIN events_clean e ON e.user_id = x.user_id
                       AND e.event_ts >= x.assigned_ts AND e.event_ts < '2026-12-07'
    WHERE x.experiment_name = 'one_tap_checkout'
    GROUP BY 1, 2
),
f AS (
    SELECT variant, AVG(CASE WHEN failed THEN 1.0 ELSE 0 END) AS failure_rate
    FROM s WHERE checkout GROUP BY variant
),
g AS (
    SELECT 'AOV (Rs)' AS guardrail, 'higher' AS better,
           c.aov AS control, t.aov AS treatment
    FROM o c JOIN o t ON t.variant = 'treatment' WHERE c.variant = 'control'
    UNION ALL
    SELECT 'cancellation rate (%)', 'lower', 100 * c.cancel_rate, 100 * t.cancel_rate
    FROM o c JOIN o t ON t.variant = 'treatment' WHERE c.variant = 'control'
    UNION ALL
    SELECT 'payment-failure rate (% of checkout sessions)', 'lower', 100 * c.failure_rate, 100 * t.failure_rate
    FROM f c JOIN f t ON t.variant = 'treatment' WHERE c.variant = 'control'
)
SELECT guardrail,
       ROUND(control, 2)                                     AS control,
       ROUND(treatment, 2)                                   AS treatment,
       ROUND(100 * (treatment - control) / control, 1)       AS change_pct,
       CASE WHEN better = 'higher' AND treatment < control * 0.98 THEN 'WORSE by more than 2%'
            WHEN better = 'lower'  AND treatment > control * 1.02 THEN 'WORSE by more than 2%'
            ELSE 'ok' END                                    AS status
FROM g;


-- E3b. Is a guardrail change real or noise? Two-proportion z-tests ------
-- The rule above compares point estimates. A 3% cancellation rate measured
-- on two weeks of orders moves around by itself, so a breach only counts as
-- harm if it is also statistically significant (p < 0.05). The confidence
-- interval of the relative change shows what the test can and cannot rule out.
WITH o AS (
    SELECT x.variant, COUNT(*) AS n,
           AVG(CASE WHEN o.status = 'cancelled' THEN 1.0 ELSE 0 END) AS p
    FROM experiments x
    JOIN orders_clean o ON o.user_id = x.user_id
                       AND o.order_ts >= x.assigned_ts AND o.order_ts < '2026-12-07'
    WHERE x.experiment_name = 'one_tap_checkout'
    GROUP BY x.variant
),
s AS (
    SELECT x.variant, e.session_id,
           BOOL_OR(e.event_name = 'checkout_start') AS checkout,
           BOOL_OR(e.event_name = 'payment_failed') AS failed
    FROM experiments x
    JOIN events_clean e ON e.user_id = x.user_id
                       AND e.event_ts >= x.assigned_ts AND e.event_ts < '2026-12-07'
    WHERE x.experiment_name = 'one_tap_checkout'
    GROUP BY 1, 2
),
f AS (
    SELECT variant, COUNT(*) AS n, AVG(CASE WHEN failed THEN 1.0 ELSE 0 END) AS p
    FROM s WHERE checkout GROUP BY variant
),
pairs AS (
    SELECT 'cancellation rate' AS guardrail, c.n AS n_c, c.p AS p_c, t.n AS n_t, t.p AS p_t
    FROM o c JOIN o t ON t.variant = 'treatment' WHERE c.variant = 'control'
    UNION ALL
    SELECT 'payment-failure rate', c.n, c.p, t.n, t.p
    FROM f c JOIN f t ON t.variant = 'treatment' WHERE c.variant = 'control'
),
z AS (
    SELECT *,
           (p_t - p_c) / SQRT(((n_c * p_c + n_t * p_t) / (n_c + n_t)) * (1 - (n_c * p_c + n_t * p_t) / (n_c + n_t))
                              * (1.0 / n_c + 1.0 / n_t))                              AS z,
           SQRT(p_c * (1 - p_c) / n_c + p_t * (1 - p_t) / n_t)                        AS se
    FROM pairs
)
SELECT guardrail,
       n_c                                                    AS control_n,
       n_t                                                    AS treatment_n,
       ROUND(100 * (p_t - p_c) / p_c, 1)                      AS change_pct,
       ROUND(z::numeric, 2)                                   AS z_score,
       ROUND(erfc(ABS(z) / SQRT(2))::numeric, 3)              AS p_value,
       ROUND(100 * (p_t - p_c - 1.96 * se) / p_c, 1)          AS ci95_low_pct,
       ROUND(100 * (p_t - p_c + 1.96 * se) / p_c, 1)          AS ci95_high_pct,
       CASE WHEN p_t > p_c * 1.02 AND erfc(ABS(z) / SQRT(2)) < 0.05 THEN 'significantly worse'
            WHEN p_t > p_c * 1.02 THEN 'above the 2% line, but not significant (noise)'
            ELSE 'ok' END                                     AS reading
FROM z;


-- E4. Novelty check: is the lift the same in week 1 and week 2? --------
-- A new design can win at first only because it is new. If the lift in week
-- 2 were much smaller than in week 1, the long-run gain would be overstated.
WITH s AS (
    SELECT x.variant,
           CASE WHEN MIN(e.event_ts) < '2026-11-30' THEN 'week 1 (23-29 Nov)' ELSE 'week 2 (30 Nov-6 Dec)' END AS test_week,
           BOOL_OR(e.event_name = 'checkout_start')  AS checkout,
           BOOL_OR(e.event_name = 'payment_success') AS paid
    FROM experiments x
    JOIN events_clean e ON e.user_id = x.user_id
                       AND e.event_ts >= x.assigned_ts AND e.event_ts < '2026-12-07'
    WHERE x.experiment_name = 'one_tap_checkout'
    GROUP BY x.variant, e.session_id
)
SELECT test_week,
       COUNT(*) FILTER (WHERE checkout)                                                        AS checkout_sessions,
       ROUND(100.0 * AVG(CASE WHEN paid THEN 1.0 ELSE 0 END) FILTER (WHERE checkout AND variant = 'control'), 2)   AS control_pct,
       ROUND(100.0 * AVG(CASE WHEN paid THEN 1.0 ELSE 0 END) FILTER (WHERE checkout AND variant = 'treatment'), 2) AS treatment_pct,
       ROUND(100.0 * (AVG(CASE WHEN paid THEN 1.0 ELSE 0 END) FILTER (WHERE checkout AND variant = 'treatment')
                    - AVG(CASE WHEN paid THEN 1.0 ELSE 0 END) FILTER (WHERE checkout AND variant = 'control')), 2) AS lift_pts
FROM s
GROUP BY test_week
ORDER BY test_week;


-- E5. Does one-tap checkout fix the Android Tier-2 problem (H2)? --------
-- Session-level conversion by segment and arm.
WITH s AS (
    SELECT x.variant,
           MIN(e.device_os) = 'android' AND MIN(u.city_tier) = 2     AS android_tier2,
           BOOL_OR(e.event_name = 'checkout_start')                  AS checkout,
           BOOL_OR(e.event_name = 'payment_success')                 AS paid
    FROM experiments x
    JOIN events_clean e ON e.user_id = x.user_id
                       AND e.event_ts >= x.assigned_ts AND e.event_ts < '2026-12-07'
    JOIN users_clean u ON u.user_id = x.user_id
    WHERE x.experiment_name = 'one_tap_checkout' AND u.city_tier IS NOT NULL
    GROUP BY x.variant, e.session_id
)
SELECT CASE WHEN android_tier2 THEN 'Android Tier-2' ELSE 'everyone else' END                AS segment,
       ROUND(100.0 * AVG(CASE WHEN paid THEN 1.0 ELSE 0 END) FILTER (WHERE checkout AND variant = 'control'), 1)   AS control_pct,
       ROUND(100.0 * AVG(CASE WHEN paid THEN 1.0 ELSE 0 END) FILTER (WHERE checkout AND variant = 'treatment'), 1) AS treatment_pct,
       ROUND(100.0 * (AVG(CASE WHEN paid THEN 1.0 ELSE 0 END) FILTER (WHERE checkout AND variant = 'treatment')
                    - AVG(CASE WHEN paid THEN 1.0 ELSE 0 END) FILTER (WHERE checkout AND variant = 'control')), 1) AS lift_pts
FROM s
GROUP BY 1
ORDER BY 1;


-- E6. The decision, and what shipping is worth -------------------------
-- decision_by_rule applies the pre-set rule to E2 and E3 literally (point
-- estimates). recommendation also asks whether a guardrail breach is real
-- (E3b): ship if the win is significant and no guardrail is significantly
-- worse by more than 2%. The gain = checkout sessions a month (Sep 1 - Nov 22,
-- all users) x the session-level lift x AOV.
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
arm AS (
    SELECT variant, COUNT(*) AS n, AVG(conversion) AS mean, VAR_SAMP(conversion) AS var
    FROM per_user GROUP BY variant
),
primary_test AS (
    SELECT x.mean - c.mean AS diff,
           erfc(ABS((x.mean - c.mean) / SQRT(c.var / c.n + x.var / x.n)) / SQRT(2)) AS p
    FROM arm c JOIN arm x ON x.variant = 'treatment' WHERE c.variant = 'control'
),
sess AS (
    SELECT variant,
           COUNT(*) FILTER (WHERE checkout)                                  AS n,
           AVG(CASE WHEN paid THEN 1.0 ELSE 0 END)   FILTER (WHERE checkout) AS conv,
           AVG(CASE WHEN failed THEN 1.0 ELSE 0 END) FILTER (WHERE checkout) AS fail
    FROM s GROUP BY variant
),
ord AS (
    SELECT x.variant,
           COUNT(*)                                                  AS n,
           AVG(o.gross_value) FILTER (WHERE o.status = 'delivered')  AS aov,
           AVG(CASE WHEN o.status = 'cancelled' THEN 1.0 ELSE 0 END) AS cancel_rate
    FROM experiments x
    JOIN orders_clean o ON o.user_id = x.user_id
                       AND o.order_ts >= x.assigned_ts AND o.order_ts < '2026-12-07'
    WHERE x.experiment_name = 'one_tap_checkout'
    GROUP BY x.variant
),
guard AS (
    SELECT (t.aov >= c.aov * 0.98)
           AND (t.cancel_rate <= c.cancel_rate * 1.02)
           AND (st.fail <= sc.fail * 1.02)                 AS guardrails_ok,
           -- a breach that is also significant at 5% (two-proportion z-test, pooled)
           (t.cancel_rate > c.cancel_rate * 1.02
            AND erfc(ABS(t.cancel_rate - c.cancel_rate)
                     / SQRT(((c.n * c.cancel_rate + t.n * t.cancel_rate) / (c.n + t.n))
                            * (1 - (c.n * c.cancel_rate + t.n * t.cancel_rate) / (c.n + t.n))
                            * (1.0 / c.n + 1.0 / t.n)) / SQRT(2)) < 0.05)
           OR (st.fail > sc.fail * 1.02
            AND erfc(ABS(st.fail - sc.fail)
                     / SQRT(((sc.n * sc.fail + st.n * st.fail) / (sc.n + st.n))
                            * (1 - (sc.n * sc.fail + st.n * st.fail) / (sc.n + st.n))
                            * (1.0 / sc.n + 1.0 / st.n)) / SQRT(2)) < 0.05)
           OR (t.aov < c.aov * 0.98)                       AS guardrail_harm_significant,
           st.conv - sc.conv                               AS session_lift
    FROM ord c JOIN ord t ON t.variant = 'treatment'
    JOIN sess sc ON sc.variant = 'control' JOIN sess st ON st.variant = 'treatment'
    WHERE c.variant = 'control'
),
volume AS (
    SELECT COUNT(DISTINCT e.session_id) * 30.0 / 83 AS checkout_sessions_per_month
    FROM events_clean e
    WHERE e.event_name = 'checkout_start' AND e.event_ts >= '2026-09-01' AND e.event_ts < '2026-11-23'
),
value AS (
    SELECT AVG(gross_value) AS aov FROM orders_clean
    WHERE status = 'delivered' AND order_ts >= '2026-09-01' AND order_ts < '2026-11-23'
)
SELECT ROUND(100 * p.diff, 2)                              AS primary_lift_pts,
       ROUND(p.p::numeric, 4)                              AS p_value,
       p.p < 0.05 AND p.diff > 0                           AS significant_win,
       g.guardrails_ok,
       CASE WHEN p.p < 0.05 AND p.diff > 0 AND g.guardrails_ok THEN 'SHIP'
            ELSE 'DO NOT SHIP' END                         AS decision_by_rule,
       g.guardrail_harm_significant,
       CASE WHEN p.p < 0.05 AND p.diff > 0 AND NOT g.guardrail_harm_significant
            THEN 'SHIP, and monitor cancellations for 2 weeks'
            ELSE 'DO NOT SHIP' END                         AS recommendation,
       ROUND(v.checkout_sessions_per_month * g.session_lift) AS extra_paid_orders_per_month,
       ROUND(v.checkout_sessions_per_month * g.session_lift * a.aov) AS monthly_gov_gain
FROM primary_test p CROSS JOIN guard g CROSS JOIN volume v CROSS JOIN value a;

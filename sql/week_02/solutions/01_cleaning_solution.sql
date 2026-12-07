-- =====================================================================
-- QuickBite: week 2, file 01 - data cleaning: REFERENCE SOLUTION
-- Try sql/week_02/01_cleaning.sql yourself first.
-- Builds events_clean, orders_clean, users_clean and the dq_log table.
-- Run from the project folder (re-running is safe):
--   psql -U postgres -h localhost -d quickbite -f sql/week_02/solutions/01_cleaning_solution.sql
-- =====================================================================

-- Step 0. The data-quality log
DROP TABLE IF EXISTS dq_log;
CREATE TABLE dq_log (
    issue_id       SERIAL        PRIMARY KEY,
    table_name     VARCHAR(30)   NOT NULL,
    issue          VARCHAR(120)  NOT NULL,
    rows_affected  INT           NOT NULL,
    action         VARCHAR(200)  NOT NULL
);

-- Step 1a. Count duplicate events
WITH numbered AS (
    SELECT event_id,
           ROW_NUMBER() OVER (PARTITION BY session_id, event_name, event_ts ORDER BY event_id) AS copy_no
    FROM events
)
SELECT COUNT(*) AS duplicate_events
FROM numbered
WHERE copy_no > 1;

-- Step 1b. events_clean: keep the first copy of each event.
-- A MATERIALIZED view stores the cleaned rows once, so later queries read them
-- directly instead of removing duplicates from 5.1M events every time
-- (measured: about 3-10 s per query as a plain view).
-- It is a snapshot: if the events table is reloaded, re-run this file.
DO $$
BEGIN
    -- an earlier version made events_clean a plain view; remove it if it is still there
    IF EXISTS (SELECT 1 FROM pg_class WHERE relname = 'events_clean' AND relkind = 'v') THEN
        DROP VIEW events_clean CASCADE;
    END IF;
END $$;
-- CASCADE also drops the week 3 dashboard views built on events_clean;
-- rebuild them afterwards with sql/week_03/04_views.sql.
DROP MATERIALIZED VIEW IF EXISTS events_clean CASCADE;

CREATE MATERIALIZED VIEW events_clean AS
SELECT event_id, user_id, session_id, event_name, event_ts, device_os,
       business_line, restaurant_id, store_id, sku_id
FROM (
    SELECT e.*,
           ROW_NUMBER() OVER (PARTITION BY session_id, event_name, event_ts ORDER BY event_id) AS copy_no
    FROM events e
) numbered
WHERE copy_no = 1;

-- Indexes: like the index at the back of a book, they let PostgreSQL jump
-- straight to one session or one event type instead of reading every row.
CREATE UNIQUE INDEX idx_events_clean_event_id   ON events_clean (event_id);
CREATE INDEX        idx_events_clean_session    ON events_clean (session_id, event_ts);
CREATE INDEX        idx_events_clean_event_name ON events_clean (event_name);
ANALYZE events_clean;

-- Step 1c. Log it
INSERT INTO dq_log (table_name, issue, rows_affected, action)
SELECT 'events', 'Duplicate events (same session, event name and time)',
       (SELECT COUNT(*) FROM events) - (SELECT COUNT(*) FROM events_clean),
       'Removed: events_clean keeps the first copy (lowest event_id)';

-- Step 2a. Nulls per column (only columns that can be null are listed)
SELECT 'users.city'           AS column_name, COUNT(*) - COUNT(city)          AS nulls FROM users
UNION ALL SELECT 'users.city_tier',      COUNT(*) - COUNT(city_tier)     FROM users
UNION ALL SELECT 'orders.restaurant_id', COUNT(*) - COUNT(restaurant_id) FROM orders
UNION ALL SELECT 'orders.store_id',      COUNT(*) - COUNT(store_id)      FROM orders
UNION ALL SELECT 'orders.coupon_code',   COUNT(*) - COUNT(coupon_code)   FROM orders
UNION ALL SELECT 'orders.actual_mins',   COUNT(*) - COUNT(actual_mins)   FROM orders;

-- Step 2b. Decisions
--   users.city / city_tier : a real gap (150 users) -> keep the users, show city as 'Unknown';
--                            leave them out of city-tier comparisons
--   orders.restaurant_id   : expected; quick-commerce orders have no restaurant -> keep
--   orders.store_id        : expected; food orders have no dark store -> keep
--   orders.coupon_code     : expected; NULL means no coupon was used -> keep
--   orders.actual_mins     : expected for cancelled orders (never delivered) -> keep

-- Step 2c. users_clean
CREATE OR REPLACE VIEW users_clean AS
SELECT user_id, signup_ts,
       COALESCE(city, 'Unknown') AS city,
       city_tier, acquisition_channel, device_os, persona
FROM users;

INSERT INTO dq_log (table_name, issue, rows_affected, action)
SELECT 'users', 'Missing city and city tier', COUNT(*),
       'Kept: users_clean shows city as Unknown; excluded from city-tier comparisons'
FROM users WHERE city IS NULL;

INSERT INTO dq_log (table_name, issue, rows_affected, action)
VALUES ('orders', 'Null restaurant_id, store_id, coupon_code by design', 0,
        'No action: NULL means quick-commerce order, food order or no coupon');

-- Step 3a-3c. Rule breaks
SELECT 'cancelled order with a delivery time' AS rule_break, COUNT(*) AS rows_found
       FROM orders WHERE status = 'cancelled' AND actual_mins IS NOT NULL
UNION ALL SELECT 'negative delivery time',          COUNT(*) FROM orders WHERE actual_mins < 0
UNION ALL SELECT 'negative money value',            COUNT(*) FROM orders WHERE gross_value < 0 OR discount < 0 OR delivery_fee < 0
UNION ALL SELECT 'discount above order value',      COUNT(*) FROM orders WHERE discount > gross_value
UNION ALL SELECT 'item quantity or price 0 or less', COUNT(*) FROM order_items WHERE qty <= 0 OR unit_price <= 0;

-- Step 3d. orders_clean
CREATE OR REPLACE VIEW orders_clean AS
SELECT order_id, user_id, business_line, restaurant_id, store_id, partner_id, order_ts,
       gross_value, discount, delivery_fee, coupon_code, status, promised_mins,
       clean_mins AS actual_mins,
       CASE WHEN status <> 'delivered' OR clean_mins IS NULL THEN NULL
            ELSE clean_mins > promised_mins + 5
       END AS is_late
FROM (
    SELECT o.*,
           CASE WHEN status = 'cancelled' OR actual_mins < 0 THEN NULL ELSE actual_mins END AS clean_mins
    FROM orders o
) o;

INSERT INTO dq_log (table_name, issue, rows_affected, action)
SELECT 'orders', 'Cancelled order with a delivery time', COUNT(*),
       'Fixed: actual_mins set to NULL in orders_clean'
FROM orders WHERE status = 'cancelled' AND actual_mins IS NOT NULL;

INSERT INTO dq_log (table_name, issue, rows_affected, action)
SELECT 'orders', 'Negative delivery time (delivered before ordered)', COUNT(*),
       'Fixed: actual_mins set to NULL in orders_clean; left out of delivery-time metrics'
FROM orders WHERE actual_mins < 0;

INSERT INTO dq_log (table_name, issue, rows_affected, action)
SELECT 'orders', 'Negative money value or discount above order value', COUNT(*),
       CASE WHEN COUNT(*) = 0 THEN 'Checked: none found' ELSE 'To investigate before using order values' END
FROM orders WHERE gross_value < 0 OR discount < 0 OR delivery_fee < 0 OR discount > gross_value;

INSERT INTO dq_log (table_name, issue, rows_affected, action)
SELECT 'order_items', 'Item quantity or price 0 or less', COUNT(*),
       CASE WHEN COUNT(*) = 0 THEN 'Checked: none found' ELSE 'To investigate before using item values' END
FROM order_items WHERE qty <= 0 OR unit_price <= 0;

-- Step 4. The log
SELECT * FROM dq_log ORDER BY issue_id;

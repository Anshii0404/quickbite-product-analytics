-- =====================================================================
-- QuickBite: week 1, file 04 - write the schema yourself (practice)
-- ON HOLD (decided 7 Dec 2026): optional practice, parked with the SQL
-- question levels until the project is built. Nothing depends on it; the
-- design reasoning is in docs/week_01_er_diagram.md, "Design choices".
-- Write your own CREATE TABLE statements for the 12 tables, then let the
-- query at the bottom compare them with the reference (01_schema.sql).
--
-- Your tables go in a separate schema called "practice", so they never
-- touch the real tables and data. Run the whole file from the project
-- folder as often as you like (it starts fresh each time):
--   psql -U postgres -h localhost -d quickbite -f sql/week_01/04_my_schema.sql
-- In DBeaver: run it with Alt+X (execute script).
--
-- Try it without opening 01_schema.sql. You may use the data dictionary
-- (docs/week_02_data_dictionary.md) for what each column holds, and look
-- at the data (SELECT ... FROM public.orders LIMIT 5) to choose types.
-- For each table decide: column types, which columns are NOT NULL, the
-- primary key, and any CHECK rule.
-- =====================================================================

DROP SCHEMA IF EXISTS practice CASCADE;
CREATE SCHEMA practice;
SET search_path TO practice;


-- ---------------------------------------------------------------------
-- 1. users: user_id, signup_ts, city, city_tier, acquisition_channel,
--    device_os, persona
-- ---------------------------------------------------------------------
-- Your CREATE TABLE:



-- ---------------------------------------------------------------------
-- 2. restaurants: restaurant_id, restaurant_name, city, cuisine, rating,
--    commission_pct, onboarded_date
-- ---------------------------------------------------------------------



-- ---------------------------------------------------------------------
-- 3. dark_stores: store_id, store_name, city, city_tier, opened_date,
--    daily_capacity
-- ---------------------------------------------------------------------



-- ---------------------------------------------------------------------
-- 4. skus: sku_id, sku_name, category, brand, mrp, margin_pct
-- ---------------------------------------------------------------------



-- ---------------------------------------------------------------------
-- 5. delivery_partners: partner_id, city, store_id, joined_date
-- ---------------------------------------------------------------------



-- ---------------------------------------------------------------------
-- 6. dim_date: calendar_date, week_start, month, month_name, quarter,
--    day_of_week, is_weekend, is_festive
-- ---------------------------------------------------------------------



-- ---------------------------------------------------------------------
-- 7. orders: order_id, user_id, business_line, restaurant_id, store_id,
--    partner_id, order_ts, gross_value, discount, delivery_fee,
--    coupon_code, status, promised_mins, actual_mins
-- Extra: a CHECK rule that a food order has a restaurant and no store,
-- and a quick-commerce (qc) order has a store and no restaurant.
-- ---------------------------------------------------------------------



-- ---------------------------------------------------------------------
-- 8. order_items: order_item_id, order_id, sku_id, menu_item, category,
--    qty, unit_price
-- ---------------------------------------------------------------------



-- ---------------------------------------------------------------------
-- 9. events: event_id, user_id, session_id, event_name, event_ts,
--    device_os, business_line, restaurant_id, store_id, sku_id
-- ---------------------------------------------------------------------



-- ---------------------------------------------------------------------
-- 10. inventory_snapshots: store_id, sku_id, snapshot_date, in_stock
--     Hint: one row per store, product and day. What is the primary key?
-- ---------------------------------------------------------------------



-- ---------------------------------------------------------------------
-- 11. experiments: user_id, experiment_name, variant, assigned_ts
-- ---------------------------------------------------------------------



-- ---------------------------------------------------------------------
-- 12. subscriptions: subscription_id, user_id, plan, start_date,
--     end_date, price
-- ---------------------------------------------------------------------



-- ---------------------------------------------------------------------
-- 13. Foreign keys: link the tables (ALTER TABLE ... ADD FOREIGN KEY ...
--     REFERENCES ...). The ER diagram (docs/week_01_er_diagram.md)
--     shows the 15 links.
-- ---------------------------------------------------------------------



-- =====================================================================
-- Compare with the reference (given: just run it)
-- Each row is one difference. No rows = your schema matches exactly.
-- Before you start, every column shows as "missing in yours".
-- =====================================================================
SET search_path TO public;

WITH ref_tables(table_name) AS (
    VALUES ('users'), ('restaurants'), ('dark_stores'), ('skus'), ('delivery_partners'), ('dim_date'),
           ('orders'), ('order_items'), ('events'), ('inventory_snapshots'), ('experiments'), ('subscriptions')
),
cols AS (
    SELECT c.table_schema, c.table_name, c.column_name, c.is_nullable,
           c.data_type
             || COALESCE('(' || c.character_maximum_length || ')', '')
             || CASE WHEN c.data_type = 'numeric' THEN '(' || c.numeric_precision || ',' || c.numeric_scale || ')' ELSE '' END
             AS col_type
    FROM information_schema.columns c
    JOIN ref_tables t ON t.table_name = c.table_name
    WHERE c.table_schema IN ('public', 'practice')
),
ref  AS (SELECT * FROM cols WHERE table_schema = 'public'),
mine AS (SELECT * FROM cols WHERE table_schema = 'practice'),
column_diffs AS (
    SELECT COALESCE(r.table_name, m.table_name)   AS table_name,
           COALESCE(r.column_name, m.column_name) AS column_name,
           CASE WHEN m.column_name IS NULL      THEN 'missing in yours'
                WHEN r.column_name IS NULL      THEN 'extra in yours'
                WHEN m.col_type <> r.col_type   THEN 'different type'
                WHEN m.is_nullable <> r.is_nullable THEN 'different NULL rule'
           END                                    AS difference,
           CASE WHEN m.column_name IS NOT NULL
                THEN m.col_type || CASE WHEN m.is_nullable = 'NO' THEN ' not null' ELSE '' END END AS yours,
           CASE WHEN r.column_name IS NOT NULL
                THEN r.col_type || CASE WHEN r.is_nullable = 'NO' THEN ' not null' ELSE '' END END AS reference
    FROM ref r
    FULL JOIN mine m ON m.table_name = r.table_name AND m.column_name = r.column_name
),
keys AS (
    SELECT tc.table_schema, tc.table_name, tc.constraint_type, COUNT(*) AS n
    FROM information_schema.table_constraints tc
    JOIN ref_tables t ON t.table_name = tc.table_name
    WHERE tc.table_schema IN ('public', 'practice')
      AND tc.constraint_type IN ('PRIMARY KEY', 'FOREIGN KEY', 'CHECK')
      AND tc.constraint_name NOT LIKE '%_not_null'          -- NOT NULL is compared above
    GROUP BY 1, 2, 3
),
key_diffs AS (
    SELECT r.table_name, '(' || r.constraint_type || ')' AS column_name,
           'different number of ' || r.constraint_type || ' constraints' AS difference,
           COALESCE(m.n, 0)::text AS yours, r.n::text AS reference
    FROM (SELECT * FROM keys WHERE table_schema = 'public') r
    LEFT JOIN (SELECT * FROM keys WHERE table_schema = 'practice') m
           ON m.table_name = r.table_name AND m.constraint_type = r.constraint_type
    WHERE COALESCE(m.n, 0) <> r.n
)
SELECT table_name, column_name, difference, yours, reference
FROM column_diffs WHERE difference IS NOT NULL
UNION ALL
SELECT * FROM key_diffs
ORDER BY table_name, column_name;

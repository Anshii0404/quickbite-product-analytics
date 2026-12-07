-- =====================================================================
-- QuickBite: week 2, file 01 - data cleaning (session 1, about 2.5 h)
-- Find the data-quality problems, decide what to do with each, build
-- clean views, and log every issue in a data-quality table.
--
-- Work through it in DBeaver one step at a time. Write your query in the
-- empty space under each task. Run the whole file again any time with:
--   psql -U postgres -h localhost -d quickbite -f sql/week_02/01_cleaning.sql
-- Re-running is safe: the views are replaced and the log is rebuilt.
-- Reference answers: sql/week_02/solutions/01_cleaning_solution.sql
--
-- What you build here is used by every later week:
--   events_clean  - events without duplicates (a materialized view: stored, fast)
--   orders_clean  - orders with impossible delivery times removed, plus is_late
--   users_clean   - users with a missing city shown as 'Unknown'
--   dq_log        - one row per issue: table, issue, rows affected, action
-- =====================================================================


-- ---------------------------------------------------------------------
-- Step 0. The data-quality log (given: just run it)
-- ---------------------------------------------------------------------
DROP TABLE IF EXISTS dq_log;
CREATE TABLE dq_log (
    issue_id       SERIAL        PRIMARY KEY,
    table_name     VARCHAR(30)   NOT NULL,
    issue          VARCHAR(120)  NOT NULL,
    rows_affected  INT           NOT NULL,
    action         VARCHAR(200)  NOT NULL
);


-- ---------------------------------------------------------------------
-- Step 1. Duplicate events
-- A duplicate is a second row with the same session_id, event_name and
-- event_ts (the app sent the same event twice).
--
-- 1a. Number each copy with ROW_NUMBER() OVER (PARTITION BY session_id,
--     event_name, event_ts ORDER BY event_id). Count the rows where the
--     number is above 1: those are the duplicates.
-- Hint: the week 1 validation file (query 8) says how many to expect.
-- ---------------------------------------------------------------------
-- Your query:



-- 1b. Save the events without duplicates as a MATERIALIZED view called
--     events_clean (CREATE MATERIALIZED VIEW events_clean AS ... keep copy
--     number 1). It must have the same columns as events. A materialized
--     view stores the result once, so it stays fast on 5M rows; a plain
--     view would remove the duplicates again on every query.
--     Re-running: start with DROP MATERIALIZED VIEW IF EXISTS events_clean;
--     then add an index: CREATE INDEX ON events_clean (session_id, event_ts);
-- Your query:



-- 1c. Log it: INSERT INTO dq_log (table_name, issue, rows_affected, action)
--     SELECT 'events', '...', COUNT(*), '...' FROM ...
-- Your query:



-- ---------------------------------------------------------------------
-- Step 2. Missing values (nulls)
-- 2a. Count the nulls in every column of users and orders.
-- Hint: COUNT(*) - COUNT(column) gives the nulls in one column.
-- ---------------------------------------------------------------------
-- Your query:



-- 2b. For each column with nulls, decide: is the null a problem, or does
--     it mean something? Write one line per column:
--     users.city:
--     users.city_tier:
--     orders.restaurant_id:
--     orders.store_id:
--     orders.coupon_code:
--     orders.actual_mins:

-- 2c. Save users with a missing city shown as 'Unknown' as a view called
--     users_clean (same columns as users; use COALESCE). Log the issue.
-- Your query:



-- ---------------------------------------------------------------------
-- Step 3. Rule breaks
-- 3a. Cancelled orders that still have a delivery time (actual_mins).
-- 3b. Orders with a negative delivery time: "delivered before it was
--     ordered", which is impossible.
-- 3c. Negative or impossible money and quantity values: gross_value,
--     discount, delivery_fee below 0, discount above gross_value,
--     order_items.qty or unit_price of 0 or less.
-- Count each one.
-- ---------------------------------------------------------------------
-- Your query:



-- 3d. Save orders with those delivery times set to NULL as a view called
--     orders_clean (same columns as orders), plus one extra column:
--     is_late = TRUE when a delivered order took more than promised_mins
--     + 5 minutes, FALSE when it was on time, NULL when there is no time.
--     Log each rule break you found (a check that found 0 rows is worth
--     logging too: it shows you looked).
-- Your query:



-- ---------------------------------------------------------------------
-- Step 4. Read your log
-- ---------------------------------------------------------------------
SELECT * FROM dq_log ORDER BY issue_id;

-- =====================================================================
-- QuickBite: week 1, file 02 - load the data
-- Loads data/*.csv, then adds foreign keys and indexes.
-- Run from the project folder (the \copy paths are relative to it):
--   psql -U postgres -h localhost -d quickbite -f sql/week_01/02_load.sql
-- Takes about 2-4 minutes; events.csv (~5M rows) is the slow one.
-- =====================================================================
\timing on
\set ON_ERROR_STOP on

\echo 'Loading dimensions...'
\copy users               FROM 'data/users.csv'               WITH (FORMAT csv, HEADER true)
\copy restaurants         FROM 'data/restaurants.csv'         WITH (FORMAT csv, HEADER true)
\copy dark_stores         FROM 'data/dark_stores.csv'         WITH (FORMAT csv, HEADER true)
\copy skus                FROM 'data/skus.csv'                WITH (FORMAT csv, HEADER true)
\copy delivery_partners   FROM 'data/delivery_partners.csv'   WITH (FORMAT csv, HEADER true)
\copy dim_date            FROM 'data/dim_date.csv'            WITH (FORMAT csv, HEADER true)

\echo 'Loading facts...'
\copy orders              FROM 'data/orders.csv'              WITH (FORMAT csv, HEADER true)
\copy order_items         FROM 'data/order_items.csv'         WITH (FORMAT csv, HEADER true)
\copy inventory_snapshots FROM 'data/inventory_snapshots.csv' WITH (FORMAT csv, HEADER true)
\copy experiments         FROM 'data/experiments.csv'         WITH (FORMAT csv, HEADER true)
\copy subscriptions       FROM 'data/subscriptions.csv'       WITH (FORMAT csv, HEADER true)
\copy events              FROM 'data/events.csv'              WITH (FORMAT csv, HEADER true)

\echo 'Adding foreign keys...'
ALTER TABLE delivery_partners   ADD FOREIGN KEY (store_id)      REFERENCES dark_stores;
ALTER TABLE orders              ADD FOREIGN KEY (user_id)       REFERENCES users;
ALTER TABLE orders              ADD FOREIGN KEY (restaurant_id) REFERENCES restaurants;
ALTER TABLE orders              ADD FOREIGN KEY (store_id)      REFERENCES dark_stores;
ALTER TABLE orders              ADD FOREIGN KEY (partner_id)    REFERENCES delivery_partners;
ALTER TABLE order_items         ADD FOREIGN KEY (order_id)      REFERENCES orders;
ALTER TABLE order_items         ADD FOREIGN KEY (sku_id)        REFERENCES skus;
ALTER TABLE inventory_snapshots ADD FOREIGN KEY (store_id)      REFERENCES dark_stores;
ALTER TABLE inventory_snapshots ADD FOREIGN KEY (sku_id)        REFERENCES skus;
ALTER TABLE experiments         ADD FOREIGN KEY (user_id)       REFERENCES users;
ALTER TABLE subscriptions       ADD FOREIGN KEY (user_id)       REFERENCES users;
ALTER TABLE events              ADD FOREIGN KEY (user_id)       REFERENCES users;
ALTER TABLE events              ADD FOREIGN KEY (restaurant_id) REFERENCES restaurants;
ALTER TABLE events              ADD FOREIGN KEY (store_id)      REFERENCES dark_stores;
ALTER TABLE events              ADD FOREIGN KEY (sku_id)        REFERENCES skus;

\echo 'Adding indexes...'
CREATE INDEX idx_orders_user_ts     ON orders (user_id, order_ts);
CREATE INDEX idx_orders_ts          ON orders (order_ts);
CREATE INDEX idx_orders_store       ON orders (store_id) WHERE store_id IS NOT NULL;
CREATE INDEX idx_order_items_order  ON order_items (order_id);
CREATE INDEX idx_events_session     ON events (session_id);
-- Deliberately NOT created: events (user_id, event_ts).
-- Level 5, question 2 asks you to time a query, add this index, and compare.

ANALYZE;
\echo 'Done. Next: run sql/week_01/03_validation.sql'
-- Reloading? 01_schema.sql drops the tables, which also drops the week 2 clean
-- views (events_clean, orders_clean, users_clean), dq_log and the week 3
-- dashboard views. Rebuild them, in this order, with:
--   psql -U postgres -h localhost -d quickbite -f sql/week_02/solutions/01_cleaning_solution.sql
--   psql -U postgres -h localhost -d quickbite -f sql/week_03/04_views.sql
\echo 'If you reloaded the data, rebuild: sql/week_02/solutions/01_cleaning_solution.sql, then sql/week_03/04_views.sql'

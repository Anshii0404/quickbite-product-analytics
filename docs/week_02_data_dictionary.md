# QuickBite data dictionary (week 2)

One row per column: what it means, an example value and the values it can take.
The `users` rows are filled in as an example; complete the rest in week 2, session 2 (about 1.5 h).
Use the database to check examples and allowed values, e.g. `SELECT DISTINCT status FROM orders;`.

Money is in Indian rupees. Times are local (IST) with no time zone.

## users

| Table | Column | Type | Meaning | Example | Allowed values |
| --- | --- | --- | --- | --- | --- |
| users | user_id | INT | Unique ID of a customer | 10234 | 1-50000, unique |
| users | signup_ts | TIMESTAMP | When the customer created their account | 2026-10-14 19:32:05 | 2025-01-01 to 2026-12-31 |
| users | city | VARCHAR(30) | Customer's home city | Jaipur | 8 cities; NULL for 150 users (shown as Unknown in users_clean) |
| users | city_tier | SMALLINT | Size class of the city: 1 = metro, 2 = smaller city | 2 | 1, 2; NULL when city is NULL |
| users | acquisition_channel | VARCHAR(20) | How the customer found QuickBite | instagram | organic, referral, google_search, instagram |
| users | device_os | VARCHAR(10) | Phone operating system used to sign up | android | android, ios |
| users | persona | VARCHAR(30) | Simulated behaviour type (would not exist in real data; used to check patterns) | deal_hunter | daily_office, weekly_family, deal_hunter, late_night_snacker, tier2_new_adopter |

## orders

| Table | Column | Type | Meaning | Example | Allowed values |
| --- | --- | --- | --- | --- | --- |
| orders | order_id | BIGINT |  |  |  |
| orders | user_id | INT |  |  |  |
| orders | business_line | VARCHAR(4) |  |  |  |
| orders | restaurant_id | INT |  |  |  |
| orders | store_id | SMALLINT |  |  |  |
| orders | partner_id | INT |  |  |  |
| orders | order_ts | TIMESTAMP |  |  |  |
| orders | gross_value | NUMERIC(10,2) |  |  |  |
| orders | discount | NUMERIC(10,2) |  |  |  |
| orders | delivery_fee | NUMERIC(6,2) |  |  |  |
| orders | coupon_code | VARCHAR(20) |  |  |  |
| orders | status | VARCHAR(10) |  |  |  |
| orders | promised_mins | SMALLINT |  |  |  |
| orders | actual_mins | SMALLINT |  |  |  |

## order_items

| Table | Column | Type | Meaning | Example | Allowed values |
| --- | --- | --- | --- | --- | --- |
| order_items | order_item_id | BIGINT |  |  |  |
| order_items | order_id | BIGINT |  |  |  |
| order_items | sku_id | INT |  |  |  |
| order_items | menu_item | VARCHAR(60) |  |  |  |
| order_items | category | VARCHAR(40) |  |  |  |
| order_items | qty | SMALLINT |  |  |  |
| order_items | unit_price | NUMERIC(8,2) |  |  |  |

## events

| Table | Column | Type | Meaning | Example | Allowed values |
| --- | --- | --- | --- | --- | --- |
| events | event_id | BIGINT |  |  |  |
| events | user_id | INT |  |  |  |
| events | session_id | BIGINT |  |  |  |
| events | event_name | VARCHAR(30) |  |  |  |
| events | event_ts | TIMESTAMP |  |  |  |
| events | device_os | VARCHAR(10) |  |  |  |
| events | business_line | VARCHAR(4) |  |  |  |
| events | restaurant_id | INT |  |  |  |
| events | store_id | SMALLINT |  |  |  |
| events | sku_id | INT |  |  |  |

## restaurants

| Table | Column | Type | Meaning | Example | Allowed values |
| --- | --- | --- | --- | --- | --- |
| restaurants | restaurant_id | INT |  |  |  |
| restaurants | restaurant_name | VARCHAR(60) |  |  |  |
| restaurants | city | VARCHAR(30) |  |  |  |
| restaurants | cuisine | VARCHAR(30) |  |  |  |
| restaurants | rating | NUMERIC(2,1) |  |  |  |
| restaurants | commission_pct | SMALLINT |  |  |  |
| restaurants | onboarded_date | DATE |  |  |  |

## dark_stores

| Table | Column | Type | Meaning | Example | Allowed values |
| --- | --- | --- | --- | --- | --- |
| dark_stores | store_id | SMALLINT |  |  |  |
| dark_stores | store_name | VARCHAR(40) |  |  |  |
| dark_stores | city | VARCHAR(30) |  |  |  |
| dark_stores | city_tier | SMALLINT |  |  |  |
| dark_stores | opened_date | DATE |  |  |  |
| dark_stores | daily_capacity | INT |  |  |  |

## skus

| Table | Column | Type | Meaning | Example | Allowed values |
| --- | --- | --- | --- | --- | --- |
| skus | sku_id | INT |  |  |  |
| skus | sku_name | VARCHAR(80) |  |  |  |
| skus | category | VARCHAR(40) |  |  |  |
| skus | brand | VARCHAR(30) |  |  |  |
| skus | mrp | NUMERIC(8,2) |  |  |  |
| skus | margin_pct | SMALLINT |  |  |  |

## delivery_partners

| Table | Column | Type | Meaning | Example | Allowed values |
| --- | --- | --- | --- | --- | --- |
| delivery_partners | partner_id | INT |  |  |  |
| delivery_partners | city | VARCHAR(30) |  |  |  |
| delivery_partners | store_id | SMALLINT |  |  |  |
| delivery_partners | joined_date | DATE |  |  |  |

## inventory_snapshots

| Table | Column | Type | Meaning | Example | Allowed values |
| --- | --- | --- | --- | --- | --- |
| inventory_snapshots | store_id | SMALLINT |  |  |  |
| inventory_snapshots | sku_id | INT |  |  |  |
| inventory_snapshots | snapshot_date | DATE |  |  |  |
| inventory_snapshots | in_stock | BOOLEAN |  |  |  |

## experiments

| Table | Column | Type | Meaning | Example | Allowed values |
| --- | --- | --- | --- | --- | --- |
| experiments | user_id | INT |  |  |  |
| experiments | experiment_name | VARCHAR(40) |  |  |  |
| experiments | variant | VARCHAR(10) |  |  |  |
| experiments | assigned_ts | TIMESTAMP |  |  |  |

## subscriptions

| Table | Column | Type | Meaning | Example | Allowed values |
| --- | --- | --- | --- | --- | --- |
| subscriptions | subscription_id | INT |  |  |  |
| subscriptions | user_id | INT |  |  |  |
| subscriptions | plan | VARCHAR(10) |  |  |  |
| subscriptions | start_date | DATE |  |  |  |
| subscriptions | end_date | DATE |  |  |  |
| subscriptions | price | NUMERIC(6,2) |  |  |  |

## dim_date

| Table | Column | Type | Meaning | Example | Allowed values |
| --- | --- | --- | --- | --- | --- |
| dim_date | calendar_date | DATE |  |  |  |
| dim_date | week_start | DATE |  |  |  |
| dim_date | month | SMALLINT |  |  |  |
| dim_date | month_name | CHAR(3) |  |  |  |
| dim_date | quarter | SMALLINT |  |  |  |
| dim_date | day_of_week | CHAR(3) |  |  |  |
| dim_date | is_weekend | BOOLEAN |  |  |  |
| dim_date | is_festive | BOOLEAN |  |  |  |

## Built in week 2 (sql/week_02/01_cleaning.sql)

`events_clean`, `orders_clean` and `users_clean` have the same columns as their source table; only the differences are listed.

| Table | Column | Type | Meaning | Example | Allowed values |
| --- | --- | --- | --- | --- | --- |
| events_clean | event_id | BIGINT | | | |
| orders_clean | actual_mins | SMALLINT | | | |
| orders_clean | is_late | BOOLEAN | | | |
| users_clean | city | VARCHAR | | | |
| dq_log | issue_id | SERIAL | | | |
| dq_log | table_name | VARCHAR(30) | | | |
| dq_log | issue | VARCHAR(120) | | | |
| dq_log | rows_affected | INT | | | |
| dq_log | action | VARCHAR(200) | | | |

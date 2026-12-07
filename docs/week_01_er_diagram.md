# QuickBite ER diagram (week 1)

Twelve tables in one PostgreSQL database. GitHub draws the diagram below; for a polished image, paste
[week_01_er_diagram.dbml](week_01_er_diagram.dbml) into [dbdiagram.io](https://dbdiagram.io) and export a PNG.
Both are generated from [01_schema.sql](../sql/week_01/01_schema.sql) and the 15 foreign keys in
[02_load.sql](../sql/week_01/02_load.sql). Column meanings: [data dictionary](week_02_data_dictionary.md).

```mermaid
erDiagram
    DARK_STORES |o--o{ DELIVERY_PARTNERS : "attached to"
    DELIVERY_PARTNERS ||--o{ ORDERS : "delivers"
    RESTAURANTS |o--o{ ORDERS : "cooks (food)"
    DARK_STORES |o--o{ ORDERS : "packs (qc)"
    USERS ||--o{ ORDERS : "places"
    ORDERS ||--o{ ORDER_ITEMS : "contains"
    SKUS |o--o{ ORDER_ITEMS : "is product (qc)"
    RESTAURANTS |o--o{ EVENTS : "browses"
    SKUS |o--o{ EVENTS : "views"
    DARK_STORES |o--o{ EVENTS : "served by"
    USERS ||--o{ EVENTS : "does"
    SKUS ||--o{ INVENTORY_SNAPSHOTS : "tracks"
    DARK_STORES ||--o{ INVENTORY_SNAPSHOTS : "stocks"
    USERS ||--o{ EXPERIMENTS : "enrols"
    USERS ||--o{ SUBSCRIPTIONS : "buys"
    DIM_DATE ||..o{ ORDERS : "order_ts::date (no key)"
    USERS {
        int user_id PK
        timestamp signup_ts
        varchar city
        smallint city_tier
        varchar acquisition_channel
        varchar device_os
        varchar persona
    }
    ORDERS {
        bigint order_id PK
        int user_id FK
        varchar business_line
        int restaurant_id FK
        smallint store_id FK
        int partner_id FK
        timestamp order_ts
        numeric gross_value
        numeric discount
        numeric delivery_fee
        varchar coupon_code
        varchar status
        smallint promised_mins
        smallint actual_mins
    }
    ORDER_ITEMS {
        bigint order_item_id PK
        bigint order_id FK
        int sku_id FK
        varchar menu_item
        varchar category
        smallint qty
        numeric unit_price
    }
    RESTAURANTS {
        int restaurant_id PK
        varchar restaurant_name
        varchar city
        varchar cuisine
        numeric rating
        smallint commission_pct
        date onboarded_date
    }
    DARK_STORES {
        smallint store_id PK
        varchar store_name
        varchar city
        smallint city_tier
        date opened_date
        int daily_capacity
    }
    SKUS {
        int sku_id PK
        varchar sku_name
        varchar category
        varchar brand
        numeric mrp
        smallint margin_pct
    }
    DELIVERY_PARTNERS {
        int partner_id PK
        varchar city
        smallint store_id FK
        date joined_date
    }
    EVENTS {
        bigint event_id PK
        int user_id FK
        bigint session_id
        varchar event_name
        timestamp event_ts
        varchar device_os
        varchar business_line
        int restaurant_id FK
        smallint store_id FK
        int sku_id FK
    }
    INVENTORY_SNAPSHOTS {
        smallint store_id PK,FK
        int sku_id PK,FK
        date snapshot_date PK
        boolean in_stock
    }
    EXPERIMENTS {
        int user_id PK,FK
        varchar experiment_name PK
        varchar variant
        timestamp assigned_ts
    }
    SUBSCRIPTIONS {
        int subscription_id PK
        int user_id FK
        varchar plan
        date start_date
        date end_date
        numeric price
    }
    DIM_DATE {
        date calendar_date PK
        date week_start
        smallint month
        char month_name
        smallint quarter
        char day_of_week
        boolean is_weekend
        boolean is_festive
    }
```

## How to read it

- **Three facts sit in the middle.** `orders` (what was bought), `events` (what was done in the app) and
  `order_items` (the lines of each order). Everything else describes them.
- **An order comes from a restaurant or a dark store, never both.** Food orders fill `restaurant_id`; quick-commerce
  orders fill `store_id`. A CHECK rule in the schema enforces it, so each of those two links is optional (`|o`).
- **Crow's foot = many.** One user places many orders; one order has many items; one dark store stocks many
  products every day (`inventory_snapshots`, one row per store, product and day).
- **`dim_date` has no foreign key.** Join it on the date: `orders.order_ts::date = dim_date.calendar_date`.
- **Week 2 adds clean versions** (`events_clean`, `orders_clean`, `users_clean`) with the same columns, plus the
  `dq_log` table; analysis uses those.

## Design choices (interview talking points)

Each choice below has the reason and its trade-off. In an interview, "what I chose, why, and what it cost" is
the answer they are listening for.

1. **Facts in the middle, descriptions around them (a star schema).** `orders`, `order_items` and `events` record
   things that happened; `users`, `restaurants`, `dark_stores`, `skus`, `delivery_partners` and `dim_date` describe
   them. *Why:* every question is "measure a fact, sliced by a description" (GOV by city, conversion by device), and
   Power BI is built for exactly this shape. *Trade-off:* some descriptions repeat (a city name is stored on users,
   restaurants and stores rather than in its own table), accepted because 8 cities never change.

2. **One `orders` table for food and quick commerce.** A `business_line` column says which, and a CHECK rule makes
   a food order have a restaurant and a quick-commerce order have a dark store, never both. *Why:* company-wide
   metrics (GOV, monthly transacting users, cross-line customers) become one simple query instead of a UNION of two
   tables. *Trade-off:* `restaurant_id` and `store_id` are each empty for part of the rows, which the CHECK rule
   keeps honest.

3. **Order lines in their own table.** One order has many items, so `order_items` holds one row per product line.
   *Why:* basket and category analysis need the lines. *Trade-off:* `orders.gross_value` repeats the sum of its
   lines; it is stored on purpose so that GOV questions do not join 1.7M lines each time (deliberate
   denormalisation).

4. **App behaviour separate from transactions.** `events` (5.1M rows, one per tap) is separate from `orders`
   (595K, one per purchase), and `session_id` groups the taps of one visit. *Why:* they have different grains: a
   session can end without an order, and those failed visits are exactly what funnel and checkout analysis
   needs. *Trade-off:* linking a session to its order is done by user and time, not by a key.

5. **A three-column key on `inventory_snapshots`.** The primary key is (store, product, day), which is the table's
   grain stated as a rule. *Why:* a second row for the same store, product and day is impossible, so stock-out
   rates cannot be double-counted. *Interview line:* "the primary key tells you what one row means."

6. **A calendar table, `dim_date`.** One row per day with weekend and festive flags. *Why:* those rules live in one
   place instead of in every query, and days with zero orders still appear (a plain GROUP BY on orders would hide
   them). *Trade-off:* it has no foreign key, because orders store a timestamp; join on `order_ts::date`.

7. **Exact types for money, small types for small numbers.** Money is `NUMERIC(10,2)` because floating-point types
   round (0.1 + 0.2 is not exactly 0.3); small ranges such as minutes or tier use `SMALLINT`; times are `TIMESTAMP`
   without a time zone because all of QuickBite runs on Indian time.

8. **NULL means something.** An empty `coupon_code` means no coupon; an empty `store_id` on an order means a food
   order. Real gaps are different: 150 users with no city are a data-quality issue, logged in `dq_log` and shown as
   Unknown in `users_clean`. *Interview line:* "I separate NULLs that carry meaning from NULLs that are missing data."

9. **Foreign keys and indexes added after loading.** The load script copies about 8.7M rows first, then adds the 15 foreign
   keys and the indexes. *Why:* checking every row as it arrives is much slower; adding the keys afterwards still
   proves every link is valid (the load fails if one is not).

10. **Raw data is never edited; cleaning lives in views.** `events_clean`, `orders_clean` and `users_clean` sit on
    top of the raw tables. *Why:* the original stays available for audit, and every fix is visible as SQL and
    logged in `dq_log`. `events_clean` is materialized (stored) because removing duplicates from 5.1M rows on
    every query took 3-10 s; stored, it takes about 0.3 s.

## Relationships

| From (many) | Column | To (one) | Meaning |
| --- | --- | --- | --- |
| delivery_partners | store_id | dark_stores | attached to |
| orders | partner_id | delivery_partners | delivers |
| orders | restaurant_id | restaurants | cooks (food) |
| orders | store_id | dark_stores | packs (qc) |
| orders | user_id | users | places |
| order_items | order_id | orders | contains |
| order_items | sku_id | skus | is product (qc) |
| events | restaurant_id | restaurants | browses |
| events | sku_id | skus | views |
| events | store_id | dark_stores | served by |
| events | user_id | users | does |
| inventory_snapshots | sku_id | skus | tracks |
| inventory_snapshots | store_id | dark_stores | stocks |
| experiments | user_id | users | enrols |
| subscriptions | user_id | users | buys |
| orders | order_ts::date | dim_date | calendar day (join only, no key) |

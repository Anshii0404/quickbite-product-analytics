-- =====================================================================
-- QuickBite: week 1, file 01 - reference schema
-- Creates the 12 tables with primary keys and CHECK rules only.
-- Foreign keys and indexes are added AFTER the bulk load (02_load.sql),
-- which is much faster than checking every row during the load.
--
-- Run from the project folder:
--   psql -U postgres -h localhost -d quickbite -f sql/week_01/01_schema.sql
-- Re-running it drops and recreates everything (the data must be reloaded).
-- =====================================================================

DROP TABLE IF EXISTS events, order_items, orders, inventory_snapshots, experiments,
    subscriptions, delivery_partners, restaurants, skus, dark_stores, users, dim_date CASCADE;

-- ---------------------------------------------------------------- dimensions
CREATE TABLE users (
    user_id              INT          PRIMARY KEY,
    signup_ts            TIMESTAMP    NOT NULL,
    city                 VARCHAR(30),              -- ~150 nulls on purpose (data quality)
    city_tier            SMALLINT,
    acquisition_channel  VARCHAR(20)  NOT NULL,    -- organic | referral | google_search | instagram
    device_os            VARCHAR(10)  NOT NULL,    -- android | ios
    persona              VARCHAR(30)  NOT NULL
);

CREATE TABLE restaurants (
    restaurant_id    INT           PRIMARY KEY,
    restaurant_name  VARCHAR(60)   NOT NULL,
    city             VARCHAR(30)   NOT NULL,
    cuisine          VARCHAR(30)   NOT NULL,
    rating           NUMERIC(2,1),
    commission_pct   SMALLINT      NOT NULL,       -- QuickBite's cut of food order value
    onboarded_date   DATE          NOT NULL
);

CREATE TABLE dark_stores (
    store_id        SMALLINT      PRIMARY KEY,
    store_name      VARCHAR(40)   NOT NULL,
    city            VARCHAR(30)   NOT NULL,
    city_tier       SMALLINT      NOT NULL,
    opened_date     DATE          NOT NULL,
    daily_capacity  INT           NOT NULL         -- sampled orders/day (x10 = real)
);

CREATE TABLE skus (
    sku_id      INT           PRIMARY KEY,
    sku_name    VARCHAR(80)   NOT NULL,
    category    VARCHAR(40)   NOT NULL,
    brand       VARCHAR(30)   NOT NULL,
    mrp         NUMERIC(8,2)  NOT NULL,
    margin_pct  SMALLINT      NOT NULL             -- QuickBite's product margin
);

CREATE TABLE delivery_partners (
    partner_id   INT          PRIMARY KEY,
    city         VARCHAR(30)  NOT NULL,
    store_id     SMALLINT,                         -- NULL = food delivery partner
    joined_date  DATE         NOT NULL
);

CREATE TABLE dim_date (
    calendar_date  DATE         PRIMARY KEY,
    week_start     DATE         NOT NULL,          -- Monday of the week
    month          SMALLINT     NOT NULL,
    month_name     CHAR(3)      NOT NULL,
    quarter        SMALLINT     NOT NULL,
    day_of_week    CHAR(3)      NOT NULL,
    is_weekend     BOOLEAN      NOT NULL,
    is_festive     BOOLEAN      NOT NULL
);

-- ---------------------------------------------------------------- facts
CREATE TABLE orders (
    order_id       BIGINT         PRIMARY KEY,
    user_id        INT            NOT NULL,
    business_line  VARCHAR(4)     NOT NULL CHECK (business_line IN ('food', 'qc')),
    restaurant_id  INT,
    store_id       SMALLINT,
    partner_id     INT            NOT NULL,
    order_ts       TIMESTAMP      NOT NULL,
    gross_value    NUMERIC(10,2)  NOT NULL,
    discount       NUMERIC(10,2)  NOT NULL,
    delivery_fee   NUMERIC(6,2)   NOT NULL,
    coupon_code    VARCHAR(20),
    status         VARCHAR(10)    NOT NULL CHECK (status IN ('delivered', 'cancelled')),
    promised_mins  SMALLINT       NOT NULL,
    actual_mins    SMALLINT,                       -- a few negatives on purpose (data quality)
    -- a food order has a restaurant, a quick-commerce order has a dark store, never both
    CONSTRAINT orders_line_place CHECK (
        (business_line = 'food' AND restaurant_id IS NOT NULL AND store_id IS NULL) OR
        (business_line = 'qc'   AND store_id IS NOT NULL AND restaurant_id IS NULL))
);

CREATE TABLE order_items (
    order_item_id  BIGINT        PRIMARY KEY,
    order_id       BIGINT        NOT NULL,
    sku_id         INT,                            -- quick commerce only
    menu_item      VARCHAR(60),                    -- food only
    category       VARCHAR(40)   NOT NULL,
    qty            SMALLINT      NOT NULL,
    unit_price     NUMERIC(8,2)  NOT NULL
);

CREATE TABLE events (
    event_id       BIGINT       PRIMARY KEY,
    user_id        INT          NOT NULL,
    session_id     BIGINT       NOT NULL,
    event_name     VARCHAR(30)  NOT NULL,
    event_ts       TIMESTAMP    NOT NULL,
    device_os      VARCHAR(10)  NOT NULL,
    business_line  VARCHAR(4)   NOT NULL,
    restaurant_id  INT,
    store_id       SMALLINT,
    sku_id         INT
);

CREATE TABLE inventory_snapshots (
    store_id       SMALLINT  NOT NULL,
    sku_id         INT       NOT NULL,
    snapshot_date  DATE      NOT NULL,
    in_stock       BOOLEAN   NOT NULL,
    PRIMARY KEY (store_id, sku_id, snapshot_date)
);

CREATE TABLE experiments (
    user_id          INT          NOT NULL,
    experiment_name  VARCHAR(40)  NOT NULL,
    variant          VARCHAR(10)  NOT NULL CHECK (variant IN ('control', 'treatment')),
    assigned_ts      TIMESTAMP    NOT NULL,
    PRIMARY KEY (user_id, experiment_name)
);

CREATE TABLE subscriptions (
    subscription_id  INT           PRIMARY KEY,
    user_id          INT           NOT NULL,
    plan             VARCHAR(10)   NOT NULL,       -- monthly | quarterly
    start_date       DATE          NOT NULL,
    end_date         DATE          NOT NULL,
    price            NUMERIC(6,2)  NOT NULL
);

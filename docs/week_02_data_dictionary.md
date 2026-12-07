# QuickBite data dictionary (week 2)

One row per column: what it means, an example value and the values it can take.
Values were checked against the database on 7 Dec 2026 (seed 42). If you change
`data_generation/config.yaml` and regenerate, counts and ranges move slightly.

- Money is in Indian rupees (₹). Times are local (IST) with no time zone.
- The data is simulated: one QuickBite "order" stands for 10 real orders (dark-store capacity and break-even use the same 1:10 scale).
- Use the clean versions for analysis: `events_clean`, `orders_clean`, `users_clean` (bottom of this page).

## users

One row per customer account (50,000).

| Table | Column | Type | Meaning | Example | Allowed values |
| --- | --- | --- | --- | --- | --- |
| users | user_id | INT | Unique ID of a customer | 10234 | 1-50000, unique |
| users | signup_ts | TIMESTAMP | When the customer created their account | 2025-07-06 10:30:13 | 2025-01-01 to 2026-12-31 |
| users | city | VARCHAR(30) | Customer's home city | Jaipur | 8 cities; NULL for 150 users (shown as Unknown in users_clean) |
| users | city_tier | SMALLINT | Size class of the city: 1 = metro, 2 = smaller city | 2 | 1, 2; NULL when city is NULL |
| users | acquisition_channel | VARCHAR(20) | How the customer found QuickBite | instagram | organic, referral, google_search, instagram |
| users | device_os | VARCHAR(10) | Phone operating system used to sign up | android | android, ios |
| users | persona | VARCHAR(30) | Simulated behaviour type (would not exist in real data; used to check patterns) | deal_hunter | daily_office, weekly_family, deal_hunter, late_night_snacker, tier2_new_adopter |

## orders

One row per order placed in 2026 (595,465), delivered or cancelled. Food orders come from a restaurant, quick-commerce (qc) orders from a dark store, never both.

| Table | Column | Type | Meaning | Example | Allowed values |
| --- | --- | --- | --- | --- | --- |
| orders | order_id | BIGINT | Unique ID of an order | 5 | 1-595465, unique |
| orders | user_id | INT | Customer who placed the order (users.user_id) | 13473 | Any users.user_id |
| orders | business_line | VARCHAR(4) | Which business took the order | qc | food (restaurant delivery), qc (quick commerce from a dark store) |
| orders | restaurant_id | INT | Restaurant that cooked a food order (restaurants.restaurant_id) | 1147 | Set for food orders; NULL for qc orders |
| orders | store_id | SMALLINT | Dark store that packed a qc order (dark_stores.store_id) | 4 | 1-8 for qc orders; NULL for food orders |
| orders | partner_id | INT | Delivery partner who carried the order (delivery_partners.partner_id) | 1254 | 1-1499 |
| orders | order_ts | TIMESTAMP | When the order was placed | 2026-01-01 00:06:44 | 2026-01-01 to 2026-12-31 |
| orders | gross_value | NUMERIC(10,2) | Basket value before any discount: sum of qty x unit_price of its items. GOV = sum over delivered orders | 279.00 | 24 to 4,437; average about 529 |
| orders | discount | NUMERIC(10,2) | Coupon discount taken off the basket | 50.00 | 0 to 100; 0 when no coupon (FLAT100 needs a basket of 499+) |
| orders | delivery_fee | NUMERIC(6,2) | Fee the customer paid for delivery | 25.00 | qc: 0 from ₹199, else 25; food: 20 from ₹600, else 39; members always 0 |
| orders | coupon_code | VARCHAR(20) | Coupon used on the order | SAVE20 | WELCOME50 (50% up to 100, first order), SAVE20 (20% up to 80), FLAT100 (100 off 499+), QUICK15 (15% up to 60); NULL = no coupon |
| orders | status | VARCHAR(10) | Final state of the order | delivered | delivered, cancelled (about 3%) |
| orders | promised_mins | SMALLINT | Delivery time shown to the customer at checkout | 10 | food: 30, 35, 40; qc: 10, 12, 15 |
| orders | actual_mins | SMALLINT | Minutes from order to doorstep | 14 | 6 to 115; NULL for cancelled orders. Errors fixed in orders_clean: 25 negative (-10 to -1), 866 on cancelled orders |

## order_items

One row per product line in an order (1,742,936). A food line has a menu item, a qc line has a SKU.

| Table | Column | Type | Meaning | Example | Allowed values |
| --- | --- | --- | --- | --- | --- |
| order_items | order_item_id | BIGINT | Unique ID of the line | 13 | 1-1742936, unique |
| order_items | order_id | BIGINT | Order the line belongs to (orders.order_id) | 5 | Any orders.order_id |
| order_items | sku_id | INT | Product bought in a qc order (skus.sku_id) | 481 | 1-500 for qc lines; NULL for food lines |
| order_items | menu_item | VARCHAR(60) | Dish bought in a food order | Paneer Wrap | Dish name for food lines; NULL for qc lines |
| order_items | category | VARCHAR(40) | Type of item | Main course | food: Starter, Main course, Rice, Bread, Dessert, Beverage; qc: the 8 skus categories |
| order_items | qty | SMALLINT | Number of units | 1 | 1-7 |
| order_items | unit_price | NUMERIC(8,2) | Price of one unit | 278.00 | 19 to 513 |

## events

One row per app event (5,110,733; 5,060,132 after removing duplicates). A session is one visit to the app; the funnel is app_open → search → view_item → add_to_cart → checkout_start → payment_success.

| Table | Column | Type | Meaning | Example | Allowed values |
| --- | --- | --- | --- | --- | --- |
| events | event_id | BIGINT | Unique ID of the event row | 1325261 | 1-5110733, unique |
| events | user_id | INT | Customer using the app (users.user_id) | 19027 | Any users.user_id |
| events | session_id | BIGINT | Visit the event belongs to | 313701 | 1-1189230 |
| events | event_name | VARCHAR(30) | What the customer did | add_to_cart | app_open, search, view_item, item_unavailable, add_to_cart, checkout_start, payment_failed, payment_success |
| events | event_ts | TIMESTAMP | When it happened | 2026-04-02 09:01:32 | 2026-01-01 to 2026-12-31 |
| events | device_os | VARCHAR(10) | Phone operating system | android | android, ios |
| events | business_line | VARCHAR(4) | Which business the visit was for | food | food, qc |
| events | restaurant_id | INT | Restaurant being browsed (food visits) | 1147 | Set for food events; NULL for qc events |
| events | store_id | SMALLINT | Dark store serving the visit (qc visits) | 1 | 1-8 for qc events; NULL for food events |
| events | sku_id | INT | Product viewed or added (qc visits) | 165 | 1-500 on qc view_item, item_unavailable and add_to_cart; NULL on other events and all food events |

## restaurants

One row per restaurant partner (3,000).

| Table | Column | Type | Meaning | Example | Allowed values |
| --- | --- | --- | --- | --- | --- |
| restaurants | restaurant_id | INT | Unique ID of a restaurant | 1 | 1-3000, unique |
| restaurants | restaurant_name | VARCHAR(60) | Display name (generated) | Coastal Tandoor | Text; 144 distinct names, so names repeat: use restaurant_id |
| restaurants | city | VARCHAR(30) | City the restaurant is in | Jaipur | Bengaluru, Mumbai, Delhi, Hyderabad, Jaipur, Lucknow, Indore, Kochi |
| restaurants | cuisine | VARCHAR(30) | Main cuisine | Pizza and Fast Food | North Indian, South Indian, Biryani, Chinese, Pizza and Fast Food, Desserts and Bakery, Healthy |
| restaurants | rating | NUMERIC(2,1) | Average customer rating | 3.6 | 3.0 to 4.9; average 4.0 |
| restaurants | commission_pct | SMALLINT | QuickBite's cut of the food order value, in % | 18 | 16-25 |
| restaurants | onboarded_date | DATE | When the restaurant joined QuickBite | 2025-10-12 | 2022-03-03 to 2026-11-26 |

## dark_stores

One row per quick-commerce warehouse (8).

| Table | Column | Type | Meaning | Example | Allowed values |
| --- | --- | --- | --- | --- | --- |
| dark_stores | store_id | SMALLINT | Unique ID of a dark store | 1 | 1-8, unique |
| dark_stores | store_name | VARCHAR(40) | Store name (neighbourhood) | QB Koramangala | 8 names |
| dark_stores | city | VARCHAR(30) | City the store serves | Bengaluru | Bengaluru, Mumbai (Tier 1); Jaipur, Lucknow (Tier 2) |
| dark_stores | city_tier | SMALLINT | Size class of the city | 1 | 1, 2 |
| dark_stores | opened_date | DATE | When the store started taking orders | 2025-03-10 | Tier 1: 2025; Tier 2: Jun-Jul 2026 |
| dark_stores | daily_capacity | INT | Orders a day the store can handle, in sampled orders (x10 = real) | 220 | 220 (Tier 1), 160 (Tier 2); break-even is 100 sampled = 1,000 real orders a day |

## skus

One row per quick-commerce product (500).

| Table | Column | Type | Meaning | Example | Allowed values |
| --- | --- | --- | --- | --- | --- |
| skus | sku_id | INT | Unique ID of a product | 1 | 1-500, unique |
| skus | sku_name | VARCHAR(80) | Product name (generated) | GoodHarvest Namkeen Mix Family Pack | Text |
| skus | category | VARCHAR(40) | Product group | Snacks | Beverages, Dairy and Bread, Fruits and Vegetables, Household, Instant Food, Personal Care, Snacks, Staples |
| skus | brand | VARCHAR(30) | Brand (generated) | GoodHarvest | 8 brands |
| skus | mrp | NUMERIC(8,2) | Maximum retail price | 59.00 | 19 to 446 |
| skus | margin_pct | SMALLINT | QuickBite's margin on the product, in % | 12 | 8-30 |

## delivery_partners

One row per delivery rider (1,499).

| Table | Column | Type | Meaning | Example | Allowed values |
| --- | --- | --- | --- | --- | --- |
| delivery_partners | partner_id | INT | Unique ID of a rider | 1 | 1-1499, unique |
| delivery_partners | city | VARCHAR(30) | City the rider works in | Bengaluru | The 8 cities |
| delivery_partners | store_id | SMALLINT | Dark store the rider is attached to | 3 | 1-8 for qc riders (480, 60 per store); NULL for food riders (1,019) |
| delivery_partners | joined_date | DATE | When the rider started. "New partner" = joined less than 90 days before the order | 2025-08-08 | 2024-02-03 to 2026-11-26 |

## inventory_snapshots

One row per dark store, product and day (1,114,000): was the product on the shelf?

| Table | Column | Type | Meaning | Example | Allowed values |
| --- | --- | --- | --- | --- | --- |
| inventory_snapshots | store_id | SMALLINT | Dark store (dark_stores.store_id) | 5 | 1-8 |
| inventory_snapshots | sku_id | INT | Product (skus.sku_id) | 481 | 1-500 |
| inventory_snapshots | snapshot_date | DATE | Day of the check; only days the store was open | 2026-07-15 | 2026-01-01 to 2026-12-31 |
| inventory_snapshots | in_stock | BOOLEAN | Whether the product was available that day | true | true, false (false = stock-out) |

## experiments

One row per user in an A/B test (11,285).

| Table | Column | Type | Meaning | Example | Allowed values |
| --- | --- | --- | --- | --- | --- |
| experiments | user_id | INT | User in the test (users.user_id) | 3 | Any users.user_id; once per experiment |
| experiments | experiment_name | VARCHAR(40) | Which test | one_tap_checkout | one_tap_checkout (23 Nov - 6 Dec 2026) |
| experiments | variant | VARCHAR(10) | Group the user was put in | treatment | control (old checkout), treatment (one-tap checkout) |
| experiments | assigned_ts | TIMESTAMP | When the user entered the test | 2026-11-23 19:51:42 | 2026-11-22 23:53 to 2026-12-06 23:45 |

## subscriptions

One row per paid membership period (28,284). Members get free delivery.

| Table | Column | Type | Meaning | Example | Allowed values |
| --- | --- | --- | --- | --- | --- |
| subscriptions | subscription_id | INT | Unique ID of the membership period | 1 | 1-28284, unique |
| subscriptions | user_id | INT | Member (users.user_id) | 800 | Any users.user_id; a user can renew, so several rows |
| subscriptions | plan | VARCHAR(10) | Plan length | monthly | monthly (30 days), quarterly (90 days) |
| subscriptions | start_date | DATE | First day of the period | 2026-01-02 | 2026-01-02 onwards |
| subscriptions | end_date | DATE | Last day of the period | 2026-01-31 | Up to 2027-03-30 |
| subscriptions | price | NUMERIC(6,2) | Price paid | 149.00 | 149 (monthly), 399 (quarterly) |

## dim_date

One row per day of 2026 (365): a calendar to join dates to.

| Table | Column | Type | Meaning | Example | Allowed values |
| --- | --- | --- | --- | --- | --- |
| dim_date | calendar_date | DATE | The day | 2026-01-01 | 2026-01-01 to 2026-12-31, unique |
| dim_date | week_start | DATE | Monday of that week | 2025-12-29 | Mondays |
| dim_date | month | SMALLINT | Month number | 1 | 1-12 |
| dim_date | month_name | CHAR(3) | Short month name | Jan | Jan-Dec |
| dim_date | quarter | SMALLINT | Calendar quarter | 1 | 1-4 |
| dim_date | day_of_week | CHAR(3) | Short day name | Thu | Mon-Sun |
| dim_date | is_weekend | BOOLEAN | Saturday or Sunday | false | true (104 days), false |
| dim_date | is_festive | BOOLEAN | In the Diwali festive season (20 Oct - 15 Nov) | false | true (27 days), false |

## Built in week 2 (sql/week_02/01_cleaning.sql)

`events_clean`, `orders_clean` and `users_clean` have the same columns as their source table; only the differences are listed.

| Table | Column | Type | Meaning | Example | Allowed values |
| --- | --- | --- | --- | --- | --- |
| events_clean | event_id | BIGINT | Same as events, with the 50,601 duplicates removed (first copy kept). A materialized view: stored and indexed; rebuild it after reloading events | 1325261 | 5,060,132 rows, unique |
| orders_clean | actual_mins | SMALLINT | Same as orders, but NULL when the time was impossible (cancelled or negative) | 14 | 6 to 115; NULL for all cancelled orders and the 25 negative times |
| orders_clean | is_late | BOOLEAN | Delivered more than 5 minutes after promised_mins | false | true (64,265), false; NULL when there is no valid delivery time |
| users_clean | city | VARCHAR | Same as users, with a missing city shown as Unknown | Jaipur | 8 cities, Unknown (150) |
| dq_log | issue_id | SERIAL | Number of the data-quality issue | 1 | 1-7 |
| dq_log | table_name | VARCHAR(30) | Table the issue is in | orders | events, users, orders, order_items |
| dq_log | issue | VARCHAR(120) | What is wrong | Negative delivery time (delivered before ordered) | Text |
| dq_log | rows_affected | INT | Rows with the issue | 25 | 0 or more |
| dq_log | action | VARCHAR(200) | What was done about it | Fixed: actual_mins set to NULL in orders_clean | Text |

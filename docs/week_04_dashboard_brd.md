# QuickBite dashboard: business requirements (week 4)

| | |
| --- | --- |
| Document | Business requirements for the QuickBite Power BI report |
| Version | 1.0, signed off, 8 Dec 2026 (0.2: open questions decided, 7 Dec 2026) |
| Author | Anshika Jain (Business Analyst) |
| Status | Approved (mock sign-off, section 9); baseline for the Power BI build |
| Data | QuickBite PostgreSQL database, 9 views in `sql/week_03/04_views.sql`; simulated data, Jan-Dec 2026, 10% sample |

## 1. Purpose

QuickBite's signups grew 40% last quarter, but monthly orders stayed flat and quick commerce loses money on each
order. Leadership wants to know why growth is not turning into revenue, and which cities, stores and user segments
to fix first. The week 3 analysis answered that (`docs/week_03_findings_log.md`). This report puts those answers in
front of the people who own each fix, and lets them track the numbers every week.

**In scope:** a 5-page Power BI report built only on the 9 SQL views; one question per page; shared filters.
**Out of scope:** live refresh from production, row-level security, mobile layout, forecasting, DAU/MAU stickiness
(no daily app-user view), and editing data from the report.

## 2. Stakeholders and user stories

| # | Stakeholder | User story | Page |
| --- | --- | --- | --- |
| US1 | Leadership (CEO, CFO) | As leadership, I want the headline KPIs and a ranked "Fix first" list, so that I can decide where to put the next quarter's effort. | 1 |
| US2 | Checkout Product Manager | As the checkout PM, I want to see where sessions drop out of the funnel by device and city tier, so that I can prioritise the payment fixes. | 2 |
| US3 | Head of Growth | As the head of growth, I want retention by acquisition channel and signup cohort, so that I can move budget to channels whose users keep ordering. | 3 |
| US4 | Delivery Operations lead | As the delivery ops lead, I want to see how late deliveries relate to churn, so that I can justify partner training and festive buffers. | 3 |
| US5 | Head of Quick-Commerce Operations | As the head of QC ops, I want to see which dark stores are below break-even and how often they run out of stock, so that I can pause openings and fix supply. | 4 |
| US6 | Checkout PM and leadership | As the checkout PM, I want the one-tap checkout test results with their confidence and guardrails, so that we can make the ship decision. | 5 |

## 3. KPI definitions

Copied from the project document's metric dictionary; each is computed in SQL or as a simple DAX ratio of view
columns, never re-derived differently in Power BI.

| KPI | Definition | Source | DAX measure (sketch) |
| --- | --- | --- | --- |
| WOU (North Star) | Distinct users with at least one delivered order in the ISO week | vw_daily_kpis | `DISTINCTCOUNT(user_id)` filtered to `delivered_orders > 0` |
| MTU | Distinct users with at least one delivered order in the calendar month | vw_daily_kpis | as WOU, by month |
| GOV | Sum of gross_value of delivered orders, before discounts | vw_daily_kpis | `SUM(gov)` |
| Delivered orders | Orders with status delivered | vw_daily_kpis | `SUM(delivered_orders)` |
| AOV | GOV ÷ delivered orders | vw_daily_kpis | `DIVIDE([GOV], [Delivered orders])` |
| Orders per MTU | Delivered orders ÷ MTU, per month | vw_daily_kpis | `DIVIDE([Delivered orders], [MTU])` |
| Discount rate | Total discount ÷ GOV | vw_daily_kpis | `DIVIDE(SUM(discount), [GOV])` |
| Late-delivery rate | Delivered orders more than 5 minutes past the promise ÷ delivered orders with a valid time | vw_daily_kpis, vw_store_daily | `DIVIDE(SUM(late_orders), SUM(timed_orders))` |
| Step conversion | Sessions reaching step N+1 ÷ sessions reaching step N | vw_session_funnel | e.g. `DIVIDE(SUM(payment_success), SUM(checkout_start))` |
| D7 / D30 retention | Share of signups with a delivered order on days 1-7 / days 8-30 after signup (signup day excluded) | vw_user_churn | `AVERAGE` of the d7_retained / d30_retained flags |
| Cohort retention | Active users ÷ cohort users, for one week number since the signup week | vw_cohort_retention | `DIVIDE(SUM(active_users), SUM(cohort_users))` |
| Churn rate | Users with 2+ delivered orders and none in the last 30 days ÷ users with 2+ delivered orders | vw_user_churn | `AVERAGE` of churned, blanks excluded |
| Orders per store per day | Delivered QC orders ÷ store ÷ day; break-even 100 sampled = 1,000 real | vw_store_daily | `DIVIDE(SUM(delivered_orders), DISTINCTCOUNT(order_date))` |
| Fill rate | In-stock product-days ÷ product-days tracked, per store | vw_store_fill_rate | `DIVIDE(SUM(skus_in_stock), SUM(skus_tracked))` |
| Contribution per order | (Product margin + delivery fee − discount) ÷ delivered orders; before rider and store costs | vw_store_daily | `DIVIDE(SUM(contribution), SUM(delivered_orders))` |

## 4. Shared filters and design rules

- **Filters on every page, synced:** date range, city, city tier, business line, device. A page whose view lacks a
  column ignores that filter and says so in a small note (for example, page 5 is fixed to the test window).
- **One question per page, written as the page title.** At most 6 visuals per page; KPI cards on top, detail below.
- **A "So what" box on each page:** two sentences on what the numbers mean and what to do, from the findings log.
- **Units in every title or axis** (₹, %, orders a day). Money in ₹ lakh on cards. The sampled-data note ("x10 for
  real scale") appears once, on page 1.
- **Colours:** one accent for the thing the page is about; grey for the rest; red only for "below break-even" and
  "significantly worse".

## 5. Page requirements and acceptance criteria

Acceptance criteria are tested with no filters unless a criterion says otherwise. "Matches SQL" means equal to the
reference value in section 6 after rounding.

### Page 1. Executive KPIs: "Is QuickBite growing, and what should we fix first?"

- **Visuals:** KPI cards (WOU, GOV, delivered orders, AOV, MTU) with month-over-month change; GOV trend by week,
  split by business line; city ranking by GOV; "Fix first" table (rank, fix, owner, GOV at stake, effort).
- **Sources:** vw_daily_kpis, vw_city_monthly; the Fix first table is entered from `docs/week_03_findings_log.md`.
- **Acceptance criteria:**
  - AC1.1 Year totals match SQL: delivered orders, GOV and AOV (checks 1-3).
  - AC1.2 MTU for November and WOU for the week of 21 Dec match SQL (checks 4-5); they stay correct when a city
    filter is applied (distinct counts are not summed).
  - AC1.3 Mumbai tops the city ranking for 2026 (check 6).
  - AC1.4 The Fix first table shows the 4 ranked fixes in the findings log order, with the H5 note beneath.

### Page 2. Funnel: "Where do sessions drop out, and for whom?"

- **Visuals:** funnel of 5 steps (app open → view item → add to cart → checkout → payment); step conversion matrix
  by device × city tier; weekly trend of checkout → payment, one line per device × tier.
- **Source:** vw_session_funnel.
- **Acceptance criteria:**
  - AC2.1 Checkout → payment for all sessions matches SQL (check 7).
  - AC2.2 With device = Android, tier = 2 and dates before 23 Nov, checkout → payment shows 55.0% (check 8) and is
    highlighted as the lowest cell in the matrix.
  - AC2.3 In the weekly trend, Android Tier-2 is the lowest line in every one of the 51 full weeks (5 Jan-27 Dec),
    at least 22 points below the next-lowest. (The one-tap test reached only about 5,600 users, so it does not show
    as a lift in this all-user trend; page 5 covers it.)

### Page 3. Retention: "Which users keep ordering, and what makes them stop?"

- **Visuals:** cohort heatmap (signup week × weeks since signup); D7 and D30 retention by channel (bars); chance an
  order is the user's last, by late deliveries so far (0, 1, 2+).
- **Sources:** vw_cohort_retention, vw_user_churn, vw_order_churn (added for REQ-1 below).
- **Acceptance criteria:**
  - AC3.1 D30 retention for Jan-Nov signups: Instagram and referral match SQL (checks 9-10).
  - AC3.2 The heatmap's colour scale is fixed (0-100%) so that cohorts can be compared across filters.
  - AC3.3 The late-delivery visual shows the chance an order is the last: about 2% after 0-1 late deliveries and
    4.87% after 2 or more (checks 18-19, matching week 3, H3a).

### Page 4. Dark-store economics: "Which dark stores are below break-even?"

- **Visuals:** orders a day per store with a break-even line at 100 (1,000 real); fill rate against orders a day
  (scatter, one dot per store); P50/P90 delivery minutes by store; contribution per order by store.
- **Sources:** vw_store_daily, vw_store_fill_rate.
- **Acceptance criteria:**
  - AC4.1 Last 90 days (3 Oct-31 Dec): QB Malviya Nagar and QB Whitefield orders a day match SQL (checks 11-12);
    the 4 Tier-2 stores are shown in red below the line.
  - AC4.2 Fill rate by tier for the last 90 days matches SQL (checks 13-14).
  - AC4.3 Contribution per order for the last 90 days matches SQL (check 15), with the note "before rider and store
    costs".

### Page 5. Experiment readout: "Should we ship one-tap checkout?"

- **Visuals:** control vs. treatment conversion with the 95% confidence interval; lift and p-value cards; guardrail
  table with status; sample-ratio check; recommendation box.
- **Source:** vw_experiment_results (fixed to the test window, 23 Nov-6 Dec 2026).
- **Acceptance criteria:**
  - AC5.1 Primary lift matches SQL (check 16) with its interval (+1.79 to +4.32 points).
  - AC5.2 Both "Decision by the pre-set rule: DO NOT SHIP" and "Recommendation: SHIP, and monitor cancellations for 2
    weeks" are shown, with one line on why they differ (check 17).

### Non-functional requirements

- NFR1 Each source view answers in under 5 seconds (tested in `tests/test_week03_views.py`); each page renders in
  under 3 seconds in Power BI Desktop.
- NFR2 Refresh: run `sql/week_03/04_views.sql`, then Refresh in Power BI Desktop. The report shows its data date.
- NFR3 Import mode (not DirectQuery): the data is small and static.

### Requirements raised while writing this document

- **REQ-1 (needed for AC3.3): an order-level late-delivery churn view.** Churn by a user's lifetime late count is
  misleading: users with many orders collect more late deliveries but also churn less, so per user the gap shrinks
  to 56.9% vs 60.0%. The week 3 finding is per order (an order after 2+ late deliveries is the last 4.87% of the
  time against about 2%). **Done on 7 Dec 2026:** `vw_order_churn` (month, city, tier, device, business line,
  late-so-far bucket, orders, last orders) in `sql/week_03/04_views.sql`; materialized, because the window
  functions took 6.5 s as a plain view (now about 2 ms).

## 6. Reference values for acceptance testing

Each value comes from the views the report reads; `tests/test_week04_dashboard_brd.py` re-runs every query
against the database, so this table cannot drift from the data.

| Check | AC | Measure | Expected | Query |
| --- | --- | --- | --- | --- |
| 1 | AC1.1 | Delivered orders, 2026 | 577610 | `SELECT SUM(delivered_orders) FROM vw_daily_kpis` |
| 2 | AC1.1 | GOV, 2026 (₹) | 305621355 | `SELECT ROUND(SUM(gov)) FROM vw_daily_kpis` |
| 3 | AC1.1 | AOV, 2026 (₹) | 529.1 | `SELECT ROUND(SUM(gov) / SUM(delivered_orders), 1) FROM vw_daily_kpis` |
| 4 | AC1.2 | MTU, Nov 2026 | 12790 | `SELECT COUNT(DISTINCT user_id) FROM vw_daily_kpis WHERE month = '2026-11-01' AND delivered_orders > 0` |
| 5 | AC1.2 | WOU, week of 21 Dec | 6525 | `SELECT COUNT(DISTINCT user_id) FROM vw_daily_kpis WHERE week_start = '2026-12-21' AND delivered_orders > 0` |
| 6 | AC1.3 | Top city by GOV, 2026 | Mumbai | `SELECT city FROM vw_city_monthly GROUP BY city ORDER BY SUM(gov) DESC LIMIT 1` |
| 7 | AC2.1 | Checkout → payment, all sessions (%) | 77.1 | `SELECT ROUND(100.0 * SUM(payment_success) / SUM(checkout_start), 1) FROM vw_session_funnel` |
| 8 | AC2.2 | Checkout → payment, Android Tier-2, before 23 Nov (%) | 55.0 | `SELECT ROUND(100.0 * SUM(payment_success) / SUM(checkout_start), 1) FROM vw_session_funnel WHERE device_os = 'android' AND city_tier = 2 AND session_date < '2026-11-23'` |
| 9 | AC3.1 | D30, Instagram, Jan-Nov signups (%) | 29.6 | `SELECT ROUND(100.0 * AVG(d30_retained::int), 1) FROM vw_user_churn WHERE acquisition_channel = 'instagram' AND signup_ts >= '2026-01-01' AND signup_ts < '2026-12-01'` |
| 10 | AC3.1 | D30, referral, Jan-Nov signups (%) | 67.2 | `SELECT ROUND(100.0 * AVG(d30_retained::int), 1) FROM vw_user_churn WHERE acquisition_channel = 'referral' AND signup_ts >= '2026-01-01' AND signup_ts < '2026-12-01'` |
| 11 | AC4.1 | Orders a day, QB Malviya Nagar, last 90 days | 48.6 | `SELECT ROUND(SUM(delivered_orders) / 90.0, 1) FROM vw_store_daily WHERE store_name = 'QB Malviya Nagar' AND order_date >= '2026-10-03'` |
| 12 | AC4.1 | Orders a day, QB Whitefield, last 90 days | 139.4 | `SELECT ROUND(SUM(delivered_orders) / 90.0, 1) FROM vw_store_daily WHERE store_name = 'QB Whitefield' AND order_date >= '2026-10-03'` |
| 13 | AC4.2 | Fill rate, Tier 2, last 90 days (%) | 88.1 | `SELECT ROUND(100.0 * SUM(skus_in_stock) / SUM(skus_tracked), 1) FROM vw_store_fill_rate WHERE city_tier = 2 AND snapshot_date >= '2026-10-03'` |
| 14 | AC4.2 | Fill rate, Tier 1, last 90 days (%) | 97.1 | `SELECT ROUND(100.0 * SUM(skus_in_stock) / SUM(skus_tracked), 1) FROM vw_store_fill_rate WHERE city_tier = 1 AND snapshot_date >= '2026-10-03'` |
| 15 | AC4.3 | Contribution per QC order, last 90 days (₹) | 105.9 | `SELECT ROUND(SUM(contribution) / SUM(delivered_orders), 1) FROM vw_store_daily WHERE order_date >= '2026-10-03'` |
| 16 | AC5.1 | Primary lift (points) | 3.05 | `SELECT change FROM vw_experiment_results WHERE role = 'primary'` |
| 17 | AC5.2 | Recommendation | SHIP, and monitor cancellations for 2 weeks | `SELECT status FROM vw_experiment_results WHERE metric = 'Recommendation'` |
| 18 | AC3.3 | Chance an order is the last, after 0-1 late deliveries (%) | 1.94 | `SELECT ROUND(100.0 * SUM(last_orders) / SUM(orders), 2) FROM vw_order_churn WHERE late_so_far IN ('0', '1')` |
| 19 | AC3.3 | Chance an order is the last, after 2+ late deliveries (%) | 4.87 | `SELECT ROUND(100.0 * SUM(last_orders) / SUM(orders), 2) FROM vw_order_churn WHERE late_so_far = '2+'` |

## 7. Assumptions and constraints

- The data is simulated and sampled at 10%; real-scale figures are 10 times the sampled ones.
- Efforts in the Fix first table were agreed with each owner in a mock discussion (7 Dec 2026).
- Power BI Desktop (free) on this laptop; the report is shared as a .pbix file and screenshots, not published to a
  workspace.

## 8. Decisions on the open questions

All three were decided on 7 Dec 2026.

| # | Question | Decision | Decided by |
| --- | --- | --- | --- |
| Q1 | Should page 5 show only the recommendation, or both the rule's verdict and the recommendation? | **Both**, side by side, with one line on why they differ (AC5.2) | Checkout PM (mock) |
| Q2 | Is ₹ lakh the right unit for leadership cards, or ₹ crore at real scale? | **₹ lakh**, sampled figures, with the "x10 for real scale" note on page 1 | Leadership (mock) |
| Q3 | Do the proposed efforts in the Fix first table stand? | **Yes**, all four accepted as proposed; the ranking is unchanged | Each owner (mock) |

## 9. Sign-off (mock)

| Role | Name | Decision | Date | Comments |
| --- | --- | --- | --- | --- |
| Leadership sponsor | (mock) | Approved | 8 Dec 2026 | Page 1 cards in ₹ lakh with the x10 note |
| Checkout Product Manager | (mock) | Approved | 8 Dec 2026 | Page 5 shows both verdicts (AC5.2) |
| Head of Growth | (mock) | Approved | 8 Dec 2026 | |
| Delivery Operations lead | (mock) | Approved | 8 Dec 2026 | |
| Head of QC Operations | (mock) | Approved | 8 Dec 2026 | |
| Business Analyst (author) | Anshika Jain | Submitted 7 Dec, approved 8 Dec 2026 | 8 Dec 2026 | Reviewed in full; no changes requested |

Signed off on 8 Dec 2026. Any change to scope, KPI definitions or acceptance criteria from here on is a change
request: record it in a new version line at the top with the date and the reason.

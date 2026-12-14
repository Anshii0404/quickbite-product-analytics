# QuickBite Power BI: DAX measures (week 4, session 2)

Every KPI in the BRD (section 3) as a measure to paste into Power BI Desktop. For each one: select its **home
table** in the Data pane → **New measure** → paste the whole block → Enter → set the **format** (Measure tools →
Format). "Check" names the BRD reference value it must reproduce (`docs/week_04_dashboard_brd.md`, section 6).

Table names assume the renames in the connection guide: **Date**, **City**, **Device**, **Business line**.

A measure cannot share its name with any column (Power BI ignores case), so the GOV and AOV measures are
named **GOV (Rs)** and **AOV (Rs)**: the views already have `gov` and `aov` columns (found 9 Dec). The KPIs keep
their BRD names on the report.

## Why measures, not columns

A measure is a formula Power BI recalculates for whatever is on screen: the same `AOV` measure gives the year's
AOV on a card, each city's AOV in a bar chart, and Tier-2 Android's AOV when those slicers are set. Ratios must
be measures: the AOV of all orders is total GOV ÷ total orders, not the average of each day's AOV.

## Page 1. Executive KPIs (home table: vw_daily_kpis)

```dax
GOV (Rs) = SUM ( vw_daily_kpis[gov] )
```
Format: whole number, thousands separator. Check 2: 305,621,355.

```dax
GOV (Rs lakh) = DIVIDE ( [GOV (Rs)], 100000 )
```
Format: decimal, 1 place. For the leadership cards (BRD decision Q2: ₹ lakh).

```dax
Delivered orders = SUM ( vw_daily_kpis[delivered_orders] )
```
Format: whole number. Check 1: 577,610.

```dax
AOV (Rs) = DIVIDE ( [GOV (Rs)], [Delivered orders] )
```
Format: decimal, 1 place. Check 3: 529.1.

```dax
Ordering users =
CALCULATE (
    DISTINCTCOUNT ( vw_daily_kpis[user_id] ),
    vw_daily_kpis[delivered_orders] > 0
)
```
Format: whole number. Distinct users with a delivered order in whatever period is on screen: on a weekly axis this
is **WOU**, on a monthly axis **MTU**. Never summed, so it stays correct under any filter. Check 4: 12,790 for
1-30 Nov.

```dax
WOU (latest full week) =
VAR LastDay = MAX ( vw_daily_kpis[order_date] )
VAR LastFullWeek =
    CALCULATE (
        MAX ( vw_daily_kpis[week_start] ),
        vw_daily_kpis[week_start] <= LastDay - 6
    )
RETURN
    CALCULATE ( [Ordering users], vw_daily_kpis[week_start] = LastFullWeek )
```
Format: whole number. The North Star card. The data ends on Thursday 31 Dec, so the latest full week starts 21 Dec.
Check 5: 6,525.

```dax
WOU vs 4 weeks before % =
VAR LastDay = MAX ( vw_daily_kpis[order_date] )
VAR LastFullWeek =
    CALCULATE (
        MAX ( vw_daily_kpis[week_start] ),
        vw_daily_kpis[week_start] <= LastDay - 6
    )
VAR ThisWeek = CALCULATE ( [Ordering users], vw_daily_kpis[week_start] = LastFullWeek )
VAR MonthBefore =
    CALCULATE (
        [Ordering users],
        REMOVEFILTERS ( 'Date' ),
        vw_daily_kpis[week_start] = LastFullWeek - 28
    )
RETURN DIVIDE ( ThisWeek - MonthBefore, MonthBefore )
```
Format: percentage, 1 place. The month-over-month label on the WOU card: the latest full week against the same
week 4 weeks earlier (21 Dec: 6,525 against 6,666 on 23 Nov, **-2.1%**).

### Latest month, for the page 1 cards

The year cards (GOV, delivered orders, AOV) show whatever dates the slicer selects; their month-over-month label
compares the **latest month in the selection** with the month before it. `REMOVEFILTERS ( 'Date' )` lets the month
before count even when the slicer starts later. With no filter the latest month is December 2026 (a full month: the
data ends on 31 Dec).

```dax
MTU (latest month) =
VAR LatestMonth = MAX ( vw_daily_kpis[month] )
RETURN
    CALCULATE ( [Ordering users], REMOVEFILTERS ( 'Date' ), vw_daily_kpis[month] = LatestMonth )
```
Format: whole number. The MTU card: 12,685 for December; 12,790 with the date slicer set to November (check 4).

```dax
GOV MoM % (latest month) =
VAR LatestMonth = MAX ( vw_daily_kpis[month] )
VAR ThisMonth = CALCULATE ( [GOV (Rs)], REMOVEFILTERS ( 'Date' ), vw_daily_kpis[month] = LatestMonth )
VAR MonthBefore = CALCULATE ( [GOV (Rs)], REMOVEFILTERS ( 'Date' ), vw_daily_kpis[month] = EDATE ( LatestMonth, -1 ) )
RETURN DIVIDE ( ThisMonth - MonthBefore, MonthBefore )
```
Format: percentage, 1 place. December against November: **-8.1%**.

```dax
Orders MoM % (latest month) =
VAR LatestMonth = MAX ( vw_daily_kpis[month] )
VAR ThisMonth = CALCULATE ( [Delivered orders], REMOVEFILTERS ( 'Date' ), vw_daily_kpis[month] = LatestMonth )
VAR MonthBefore = CALCULATE ( [Delivered orders], REMOVEFILTERS ( 'Date' ), vw_daily_kpis[month] = EDATE ( LatestMonth, -1 ) )
RETURN DIVIDE ( ThisMonth - MonthBefore, MonthBefore )
```
Format: percentage, 1 place. December against November: **-8.9%**.

```dax
AOV MoM % (latest month) =
VAR LatestMonth = MAX ( vw_daily_kpis[month] )
VAR ThisMonth = CALCULATE ( [AOV (Rs)], REMOVEFILTERS ( 'Date' ), vw_daily_kpis[month] = LatestMonth )
VAR MonthBefore = CALCULATE ( [AOV (Rs)], REMOVEFILTERS ( 'Date' ), vw_daily_kpis[month] = EDATE ( LatestMonth, -1 ) )
RETURN DIVIDE ( ThisMonth - MonthBefore, MonthBefore )
```
Format: percentage, 1 place. December against November: **+0.9%**.

```dax
MTU MoM % (latest month) =
VAR LatestMonth = MAX ( vw_daily_kpis[month] )
VAR MonthBefore = CALCULATE ( [Ordering users], REMOVEFILTERS ( 'Date' ), vw_daily_kpis[month] = EDATE ( LatestMonth, -1 ) )
RETURN DIVIDE ( [MTU (latest month)] - MonthBefore, MonthBefore )
```
Format: percentage, 1 place. December against November: **-0.8%**.

```dax
GOV MoM % =
VAR ThisMonth = [GOV (Rs)]
VAR LastMonth = CALCULATE ( [GOV (Rs)], DATEADD ( 'Date'[calendar_date], -1, MONTH ) )
RETURN DIVIDE ( ThisMonth - LastMonth, LastMonth )
```
Format: percentage, 1 place. Needs the Date table marked as a date table. Use on a card with a month selected.

```dax
MTU MoM % =
VAR ThisMonth = [Ordering users]
VAR LastMonth = CALCULATE ( [Ordering users], DATEADD ( 'Date'[calendar_date], -1, MONTH ) )
RETURN DIVIDE ( ThisMonth - LastMonth, LastMonth )
```
Format: percentage, 1 place.

```dax
Orders per ordering user = DIVIDE ( [Delivered orders], [Ordering users] )
```
Format: decimal, 2 places. Orders per MTU on a monthly axis.

```dax
Discount rate = DIVIDE ( SUM ( vw_daily_kpis[discount] ), [GOV (Rs)] )
```
Format: percentage, 1 place.

```dax
Cancellation rate =
DIVIDE (
    SUM ( vw_daily_kpis[cancelled_orders] ),
    SUM ( vw_daily_kpis[cancelled_orders] ) + [Delivered orders]
)
```
Format: percentage, 2 places.

```dax
Late-delivery rate =
DIVIDE ( SUM ( vw_daily_kpis[late_orders] ), SUM ( vw_daily_kpis[timed_orders] ) )
```
Format: percentage, 1 place.

## Page 1. City ranking (home table: vw_city_monthly)

```dax
City GOV = SUM ( vw_city_monthly[gov] )
```
Format: whole number. Check 6: Mumbai first.

```dax
City GOV (Rs lakh) = DIVIDE ( [City GOV], 100000 )
```
Format: decimal, 1 place. The city bar chart, sorted descending: money in ₹ lakh, like the cards (Power BI's
display units stop at thousands and millions). Mumbai 902.6, Bengaluru 896.2.

## Page 2. Funnel (home table: vw_session_funnel)

```dax
Sessions opened = SUM ( vw_session_funnel[app_open] )
Items viewed = SUM ( vw_session_funnel[view_item] )
Added to cart = SUM ( vw_session_funnel[add_to_cart] )
Checkouts started = SUM ( vw_session_funnel[checkout_start] )
Payments = SUM ( vw_session_funnel[payment_success] )
```
Five separate measures (paste one line at a time). Format: whole number. The funnel visual takes all five, in this
order.

```dax
Payment conversion = DIVIDE ( [Payments], [Checkouts started] )
```
Format: percentage, 1 place. Checkout → payment. Check 7: 77.1%; check 8: 55.0% for Android, Tier 2, before 23 Nov.

```dax
View to cart = DIVIDE ( [Added to cart], [Items viewed] )
Cart to checkout = DIVIDE ( [Checkouts started], [Added to cart] )
```
Format: percentage, 1 place. With Payment conversion, the three columns of the device × tier matrix.

## Page 3. Retention (home tables: vw_cohort_retention, vw_user_churn, vw_order_churn)

```dax
Cohort retention =
DIVIDE ( SUM ( vw_cohort_retention[active_users] ), SUM ( vw_cohort_retention[cohort_users] ) )
```
Home: vw_cohort_retention. Format: percentage, 0 places. Heatmap: rows signup_week, columns week_number; set the
colour scale to a fixed 0-100% (BRD AC3.2).

```dax
D7 retention =
DIVIDE (
    CALCULATE ( COUNTROWS ( vw_user_churn ), vw_user_churn[d7_retained] = TRUE () ),
    COUNTROWS ( vw_user_churn )
)
```
Home: vw_user_churn. Format: percentage, 1 place.

```dax
D30 retention =
DIVIDE (
    CALCULATE ( COUNTROWS ( vw_user_churn ), vw_user_churn[d30_retained] = TRUE () ),
    COUNTROWS ( vw_user_churn )
)
```
Home: vw_user_churn. Format: percentage, 1 place. Check 9: 29.6% for Instagram, Date 1 Jan-30 Nov; check 10:
67.2% for referral.

```dax
Churn rate =
DIVIDE (
    CALCULATE ( COUNTROWS ( vw_user_churn ), vw_user_churn[churned] = TRUE () ),
    CALCULATE ( COUNTROWS ( vw_user_churn ), NOT ISBLANK ( vw_user_churn[churned] ) )
)
```
Home: vw_user_churn. Format: percentage, 1 place. Users with 2+ orders and none in the last 30 days.

```dax
Chance an order is the last =
DIVIDE ( SUM ( vw_order_churn[last_orders] ), SUM ( vw_order_churn[orders] ) )
```
Home: vw_order_churn. Format: percentage, 2 places. Bar chart by late_so_far (0, 1, 2+). Checks 18-19: 1.94% for 0
and 1 together, 4.87% for 2+.

## Page 4. Dark-store economics (home tables: vw_store_daily, vw_store_fill_rate)

```dax
Orders per store per day =
AVERAGEX (
    VALUES ( vw_store_daily[store_name] ),
    DIVIDE (
        CALCULATE ( SUM ( vw_store_daily[delivered_orders] ) ),
        CALCULATE ( DISTINCTCOUNT ( vw_store_daily[order_date] ) )
    )
)
```
Home: vw_store_daily. Format: decimal, 1 place. Each store's orders ÷ its trading days, averaged over the stores
on screen. Checks 11-12: 48.6 for QB Malviya Nagar and 139.4 for QB Whitefield, Date 3 Oct-31 Dec.

```dax
Break-even orders = MAX ( vw_store_daily[break_even_orders] )
```
Home: vw_store_daily. Format: whole number. Add as a constant line at 100 on the orders-per-day chart (1,000 real).

```dax
Contribution per order =
DIVIDE ( SUM ( vw_store_daily[contribution] ), SUM ( vw_store_daily[delivered_orders] ) )
```
Home: vw_store_daily. Format: decimal, 1 place. Product margin + delivery fee - discount, before rider and store
costs. Check 15: 105.9 for Date 3 Oct-31 Dec.

```dax
Typical P50 minutes = MEDIAN ( vw_store_daily[p50_delivery_mins] )
Typical P90 minutes = MEDIAN ( vw_store_daily[p90_delivery_mins] )
```
Home: vw_store_daily. Format: decimal, 1 place. The median of each day's percentile (daily percentiles cannot be
added up), labelled "typical day" on the page.

```dax
Fill rate =
DIVIDE ( SUM ( vw_store_fill_rate[skus_in_stock] ), SUM ( vw_store_fill_rate[skus_tracked] ) )
```
Home: vw_store_fill_rate. Format: percentage, 1 place. Checks 13-14: 88.1% for Tier 2, 97.1% for Tier 1, Date 3
Oct-31 Dec.

```dax
Store fill rate =
CALCULATE (
    [Fill rate],
    TREATAS ( VALUES ( vw_store_daily[store_name] ), vw_store_fill_rate[store_name] )
)
```
Home: vw_store_daily. Format: percentage, 1 place. Fill rate for the stores of vw_store_daily on screen. The two store
views share no store table, so a store on a vw_store_daily axis would not filter vw_store_fill_rate; TREATAS passes
the store names across. For the scatter (one dot per store): QB Malviya Nagar 88.1%, QB Whitefield 97.0%.

## Page 5. Experiment readout (home table: vw_experiment_results)

```dax
Primary lift (pts) =
CALCULATE ( MAX ( vw_experiment_results[change] ), vw_experiment_results[role] = "primary" )
```
Format: decimal, 2 places. Check 16: 3.05.

```dax
Primary p-value =
CALCULATE ( MAX ( vw_experiment_results[p_value] ), vw_experiment_results[role] = "primary" )
```
Format: decimal, 4 places (shows 0.0000: say "p < 0.0001" in the card title).

```dax
Lift CI =
VAR Lo = CALCULATE ( MAX ( vw_experiment_results[ci95_low] ), vw_experiment_results[role] = "primary" )
VAR Hi = CALCULATE ( MAX ( vw_experiment_results[ci95_high] ), vw_experiment_results[role] = "primary" )
RETURN "+" & FORMAT ( Lo, "0.00" ) & " to +" & FORMAT ( Hi, "0.00" ) & " pts"
```
Text measure for a card: "+1.79 to +4.32 pts".

```dax
Decision by rule =
CALCULATE (
    MAX ( vw_experiment_results[status] ),
    vw_experiment_results[metric] = "Decision by the pre-set rule"
)
```

```dax
Recommendation =
CALCULATE (
    MAX ( vw_experiment_results[status] ),
    vw_experiment_results[metric] = "Recommendation"
)
```
Text measures; show both side by side (BRD decision Q1). Check 17: "SHIP, and monitor cancellations for 2 weeks".

The guardrail table is a plain **Table** visual on vw_experiment_results with metric, control, treatment, change,
p_value and status, filtered to role = "guardrail" and sorted by sort_order.

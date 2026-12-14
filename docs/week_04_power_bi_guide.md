# QuickBite Power BI: connect and model (week 4, session 2)

This guide connects Power BI Desktop to the QuickBite database and builds the data model behind the 5 pages in the
BRD (`docs/week_04_dashboard_brd.md`). The measures to paste are in `docs/week_04_dax_measures.md`. About 2 hours.

## How the pieces connect

All the logic lives in SQL views; Power BI only reads them and displays them. The model is a **star schema**: small
dimension tables (the filters) in the middle, linked one-to-many to the views that hold the numbers. One slicer on
a dimension then filters every view linked to it, on every page.

**Which filter reaches which page** (✓ = every view on the page is linked; ◐ = some views are; blank = none):

| Shared filter (dimension table) | Page 1 Executive KPIs | Page 2 Funnel | Page 3 Retention | Page 4 Dark stores | Page 5 Experiment |
| --- | --- | --- | --- | --- | --- |
| **Date** (dim_date) | ✓ | ✓ | ✓ | ✓ | |
| **City and tier** (vw_dim_city) | ✓ | ✓ | ✓ | ✓ | |
| **Device** (vw_dim_device) | ◐ | ✓ | ✓ | | |
| **Business line** (vw_dim_business_line) | ✓ | ✓ | ◐ | | |
| *Views behind the page* | vw_daily_kpis, vw_city_monthly | vw_session_funnel | vw_cohort_retention, vw_user_churn, vw_order_churn | vw_store_daily, vw_store_fill_rate | vw_experiment_results |

- **Page 1, device ◐:** vw_daily_kpis has a device; vw_city_monthly (the city ranking) does not.
- **Page 3, business line ◐:** only vw_order_churn has one; cohorts and users belong to no single line.
- **Page 4:** every dark-store order is quick commerce and the store views have no device, so those two slicers
  do not apply.
- **Page 5:** the experiment view is fixed to its test window (23 Nov-6 Dec), so no slicer applies.

The exact links, one per view and column, are the 25 rows in Part C.

## Part A. Connect to PostgreSQL (10 minutes)

1. Open **Power BI Desktop**. Close the start screen.
2. **Home → Get data → More... → Database → PostgreSQL database → Connect.**
3. In the dialog: **Server** `localhost`, **Database** `quickbite`, **Data connectivity mode: Import**. Leave
   "Advanced options" closed. Click **OK**.
   *Why Import:* the data is small and static, so Power BI keeps a copy and every page is fast (BRD NFR3).
4. A login box appears. Choose the **Database** tab (on the left), **User name** `postgres`, **Password**: type your
   PostgreSQL password yourself. Click **Connect**.
   - If you see an error about **encryption** or a **certificate**, click **OK**, then in the next box untick
     **Encrypt connections** (your local server does not use SSL) and connect again.
   - Power BI remembers the password for `localhost;quickbite`, so you type it once.
5. The **Navigator** opens with the database's tables and views.

## Part B. Load the 13 tables (10 minutes)

In the Navigator, tick these 13 (use the search box; names start with `vw_`), then click **Load** (not
Transform data):

| # | Name | Role | Rows (about) |
| --- | --- | --- | --- |
| 1 | dim_date | Dimension: dates | 365 |
| 2 | vw_dim_city | Dimension: city and tier | 9 |
| 3 | vw_dim_device | Dimension: device | 2 |
| 4 | vw_dim_business_line | Dimension: business line | 2 |
| 5 | vw_daily_kpis | Page 1: one row per user, day, business line | 571,000 |
| 6 | vw_city_monthly | Page 1: city ranking | 158 |
| 7 | vw_session_funnel | Page 2: sessions per step | 9,200 |
| 8 | vw_cohort_retention | Page 3: cohort heatmap | 82,500 |
| 9 | vw_user_churn | Page 3: one row per user | 50,000 |
| 10 | vw_order_churn | Page 3: chance an order is the last | 860 |
| 11 | vw_store_daily | Page 4: one row per store and day | 2,200 |
| 12 | vw_store_fill_rate | Page 4: fill rate per store and day | 2,200 |
| 13 | vw_experiment_results | Page 5: the test readout | 7 |

Loading takes about a minute. Then in the **Data** pane (right) you see 13 tables.

Power BI names each table after its schema, for example `public vw_daily_kpis`: remove the `public ` prefix from
all 13 (select the table, then edit the **Name** box under **Table tools**). The measures use the plain names.

**Name the dimensions simply** (right-click → Rename): `dim_date` → **Date**, `vw_dim_city` → **City**,
`vw_dim_device` → **Device**, `vw_dim_business_line` → **Business line**. The measures file uses these names.

**Mark the date table:** select **Date** → **Table tools → Mark as date table** → column `calendar_date` → OK. This
turns on time intelligence (month-over-month measures).

## Part C. Build the relationships (20 minutes)

Open **Model view** (the third icon on the left), then **Home → Manage relationships**. Power BI links columns
that share a name when it loads tables: keep the 17 City, Device and Business line links it makes (#9-25 below),
and delete the one between `vw_daily_kpis[user_id]` and `vw_user_churn[user_id]` (two fact tables must not filter
each other). Then add the 8 Date links (#1-8): **New relationship**, pick the view and click its date column, pick
**Date** and click `calendar_date`. Check **Cardinality: Many to one**, **Cross filter direction: Single**,
**Make this relationship active**, then **Save**.

| # | From (many) | Column | To (one) | Column |
| --- | --- | --- | --- | --- |
| 1 | vw_daily_kpis | order_date | Date | calendar_date |
| 2 | vw_city_monthly | month | Date | calendar_date |
| 3 | vw_session_funnel | session_date | Date | calendar_date |
| 4 | vw_cohort_retention | signup_week | Date | calendar_date |
| 5 | vw_user_churn | signup_date | Date | calendar_date |
| 6 | vw_order_churn | month | Date | calendar_date |
| 7 | vw_store_daily | order_date | Date | calendar_date |
| 8 | vw_store_fill_rate | snapshot_date | Date | calendar_date |
| 9 | vw_daily_kpis | city | City | city |
| 10 | vw_city_monthly | city | City | city |
| 11 | vw_session_funnel | city | City | city |
| 12 | vw_cohort_retention | city | City | city |
| 13 | vw_user_churn | city | City | city |
| 14 | vw_order_churn | city | City | city |
| 15 | vw_store_daily | city | City | city |
| 16 | vw_store_fill_rate | city | City | city |
| 17 | vw_daily_kpis | device_os | Device | device_os |
| 18 | vw_session_funnel | device_os | Device | device_os |
| 19 | vw_cohort_retention | device_os | Device | device_os |
| 20 | vw_user_churn | device_os | Device | device_os |
| 21 | vw_order_churn | device_os | Device | device_os |
| 22 | vw_daily_kpis | business_line | Business line | business_line |
| 23 | vw_city_monthly | business_line | Business line | business_line |
| 24 | vw_session_funnel | business_line | Business line | business_line |
| 25 | vw_order_churn | business_line | Business line | business_line |

**Why the dimensions and not the views' own columns:** every view has a `city` column, but a slicer on
`vw_daily_kpis[city]` filters only that view. A slicer on **City[city]** filters all 8 linked views at once. The
same goes for tier: use **City[tier_label]** for the tier slicer.

**Two links to know about:**
- `vw_city_monthly[month]` and `vw_order_churn[month]` hold the first day of each month, so a date filter that
  starts mid-month counts that month from its first day.
- `vw_user_churn[signup_date]` covers 2025 signups too; `Date` covers 2026 only, so with no date filter those users
  still count, and any date filter limits the page to 2026 signups.

**Hide the views' own filter columns** so nobody builds a slicer on them by mistake: in Model view, select
`city`, `city_tier`, `device_os`, `business_line` in each view (Ctrl+click) → right-click → **Hide in report view**.

## Part D. Add the Fix first table (5 minutes)

**Home → Enter data**, name it **Fix first**, and type these rows (from `docs/week_03_findings_log.md`):

| Rank | Fix | Owner | GOV at stake (₹ lakh a month) | Effort | Score |
| --- | --- | --- | --- | --- | --- |
| 1 | Fix the Android Tier-2 payment step | Checkout PM | 29.0 | Medium | 14.5 |
| 2 | Ship one-tap checkout, monitor cancellations | Checkout PM | 8.6 | Low | 8.6 |
| 3 | Move Instagram budget to referral and organic | Head of Growth | 7.4 | Low | 7.4 |
| 4 | Cut late deliveries: new-partner training, festive buffers | Delivery Ops | 13.8 | Medium | 6.9 |

It has no relationships: it is a fixed list, not filtered by the slicers.

## Part E. Paste the measures (20 minutes)

All the measures go in at once as a script, with their home tables and formats (37 in session 2; session 3 adds 8
for page 1, see `docs/week_04_report_pages_guide.md`):

1. Open **TMDL view** (the last icon on the left). Close the welcome tips.
2. Open `dashboard/week_04_measures.tmdl` in a text editor, copy all of it, and in TMDL view select all (Ctrl+A)
   and paste (Ctrl+V).
3. Ignore the "Cannot find name '[GOV (Rs)]'" problems: they name measures this same script creates.
4. Click **Apply**. The Output tab says "Successfully applied TMDL script" and the Data pane (Model tab) shows
   **Measures (37)** (45 once the session 3 measures are in). Save.

The script is generated from `docs/week_04_dax_measures.md` (`python dashboard/week_04_make_measures_tmdl.py`), so
the doc stays the one place to read or change a formula. A measure may not share a name with any column, case
ignored: that is why GOV and AOV are named **GOV (Rs)** and **AOV (Rs)** (otherwise Apply fails with "a column with
the same name already exists").

## Part F. Check the numbers against the BRD (15 minutes)

Before building any page, check the model. Add a **Card** visual per measure and set the filter it names; each
must show the value in the BRD's section 6 (the reference values, tested against the database):

| BRD check | Measure | Filter | Expected |
| --- | --- | --- | --- |
| 1 | Delivered orders | none | 577,610 |
| 2 | GOV (Rs) | none | 305,621,355 |
| 3 | AOV (Rs) | none | 529.1 |
| 4 | Ordering users | Date: 1-30 Nov 2026 | 12,790 |
| 7 | Payment conversion | none | 77.1% |
| 8 | Payment conversion | Device: Android; City tier: Tier 2; Date: 1 Jan-22 Nov | 55.0% |
| 9 | D30 retention | Acquisition channel: instagram; Date: 1 Jan-30 Nov | 29.6% |
| 16 | Primary lift (pts) | none | 3.05 |

If one differs, the usual cause is a missing or wrong relationship in Part C: open Model view and compare with the
table above. Then save the file as `dashboard/QuickBite.pbix`.

## If something goes wrong

| Problem | Fix |
| --- | --- |
| "Could not load the PostgreSQL provider" | Update Power BI Desktop (recent versions include the driver), or install the Npgsql driver it names |
| Encryption or certificate error | Untick **Encrypt connections** in the login box (Part A, step 4) |
| A view is missing in the Navigator | Rebuild the views: `psql -U postgres -h localhost -d quickbite -f sql/week_03/04_views.sql`, then click the refresh icon at the top of the Navigator. The Navigator lists only tables and plain views, never materialized ones: that is why the slow views (6 since 14 Dec) are stored as `mv_*` with a plain `vw_*` view on top (found 8 Dec) |
| A slicer does not filter a visual | That view has no link to the slicer's dimension (Part C), or the slicer was built on a view column instead of the dimension |
| Numbers changed after a data reload | Run `sql/week_02/solutions/01_cleaning_solution.sql`, then `sql/week_03/04_views.sql`, then **Home → Refresh** |

# QuickBite Product Analytics

**An end-to-end product analytics case study for a simulated Indian food-delivery and 10-minute grocery app:
PostgreSQL data model, SQL analysis of five growth hypotheses and an A/B test, a 5-page Power BI dashboard, and a
two-page recommendation memo for leadership.**

> The data is simulated: a year (2026) of a fictional app, a 10% sample of users (multiply ₹ and counts by 10 for
> real scale), calibrated to public industry benchmarks. Patterns were planted so the analysis has real findings
> to uncover, including one hypothesis that turns out to be wrong.

**Read first:** [the findings memo (PDF, 2 pages)](insights/findings_memo.pdf) ·
**Watch:** 3-minute walkthrough (link to be added) ·
**Dashboard:** [`dashboard/QuickBite.pbix`](dashboard/QuickBite.pbix) and [screenshots](#dashboard)

## The business problem

QuickBite delivered 5,77,610 orders worth ₹3,056 lakh in 2026. Quick commerce, launched in July, lifted revenue,
but growth has stalled since the festive peak: December GOV is 8.1% below November, and weekly ordering users
(the North Star metric) are 2.1% below four weeks earlier. Leadership asked: **is QuickBite growing, and what
should we fix first?**

## Headline findings

| # | Hypothesis | Verdict | Key number | Worth a month (sample) |
| --- | --- | --- | --- | --- |
| H1 | Instagram users stop ordering sooner | Confirmed | Still ordering after 30 days: Instagram 29.6% vs referral 67.2% | ₹7.4 lakh |
| H2 | Android users in Tier-2 cities drop off at payment | Confirmed | Checkout → payment: 55.0% vs about 85% for everyone else | ₹29.0 lakh |
| H3 | Late deliveries drive churn | Confirmed | After 2+ late deliveries, 4.87% of orders are the user's last, vs about 2% | ₹13.8 lakh |
| H4 | Coupon-heavy users churn more | **Rejected** | 56.9% vs 58.3%, not significant (p = 0.085) | none |
| H5 | Tier-2 dark stores are below break-even | Confirmed | All 4 run at 49-51 orders a day against a break-even of 100 | ₹42.6 lakh short |
| A/B | One-tap checkout lifts conversion | Ship it | +3.05 points (95% CI +1.79 to +4.32, p < 0.0001) | ₹8.6 lakh |

**What to fix first** (ranked by GOV at stake ÷ effort): 1. the Android Tier-2 payment step, 2. ship one-tap
checkout and watch cancellations, 3. move Instagram budget to referral and organic, 4. cut repeated lateness.
Together about ₹59 lakh a month (about ₹5.9 crore at real scale). Separately: pause new Tier-2 dark stores until
their stock-outs are fixed.

The A/B test is a good example of judgement over rules: the pre-set rule said "do not ship" because cancellations
rose past a 2% line, but that change was not significant (p = 0.44), so the recommendation is to ship and monitor.

## Dashboard

Five pages, one question each, built from a written BRD with acceptance criteria; all 19 reference values were
re-checked on the finished report.

| | |
| --- | --- |
| ![Page 1: Executive KPIs](dashboard/screenshots/page_1_executive_kpis.jpg) **1. Is QuickBite growing, and what should we fix first?** | ![Page 2: Funnel](dashboard/screenshots/page_2_funnel.jpg) **2. Where do sessions drop out, and for whom?** |
| ![Page 3: Retention](dashboard/screenshots/page_3_retention.jpg) **3. Which users keep ordering, and what makes them stop?** | ![Page 4: Dark stores](dashboard/screenshots/page_4_dark_stores.jpg) **4. Which dark stores are below break-even?** |
| ![Page 5: Experiment](dashboard/screenshots/page_5_experiment.jpg) **5. Should we ship one-tap checkout?** | |

## How it was built

| Step | What | Where |
| --- | --- | --- |
| 1. Data | Generated 12 related tables (50,000 users, about 5.1M app events, 5.95 lakh orders, 8 dark stores, an A/B test) with a fixed seed | `data_generation/` |
| 2. Model and load | PostgreSQL schema with keys and constraints, bulk load, validation checks; ER diagram and data dictionary | `sql/week_01/`, `docs/week_01_*`, `docs/week_02_*` |
| 3. Clean | Removed 50,601 duplicate events, fixed impossible delivery times (negative, or on cancelled orders), handled missing cities, and logged every check and fix in a data-quality table | `sql/week_02/` |
| 4. Analyse | Retention cohorts, funnels, churn, store economics and the A/B test (two-proportion z-tests, confidence intervals, sample-ratio check) in SQL; results in a findings log | `sql/week_03/`, `docs/week_03_findings_log.md` |
| 5. Dashboard | BRD with KPI definitions and acceptance criteria, 45 DAX measures, 5 pages with synced slicers | `docs/week_04_*`, `dashboard/` |
| 6. Recommend | Two-page memo: problem, answer, ranked fixes, evidence | `insights/` |

**Tested like production code:** every change was made on a branch, reviewed, and merged only when the full
`pytest` suite passed (about 300 tests). The tests re-run the SQL and check the dashboard's reference values, the
memo's numbers and the view response times against the database.

**Tech stack:** PostgreSQL 16 (CTEs, window functions, materialized views, percentiles), Power BI Desktop (DAX,
data model, synced slicers), Python 3.12 (pandas, NumPy, pytest, Jinja2).

## Run it

Requirements: Windows, Python 3.12, PostgreSQL 16 with `psql` on PATH and a database named `quickbite`, and
Power BI Desktop to open the report. Run everything from this folder.

```powershell
# 1. Python packages
python -m pip install -r requirements.txt

# 2. Generate the 12 CSV files into data/ (about 30 seconds, ~490 MB)
python data_generation/generate_data.py

# 3. Create the tables, load and validate (about 2-4 minutes)
psql -U postgres -h localhost -d quickbite -f sql/week_01/01_schema.sql
psql -U postgres -h localhost -d quickbite -f sql/week_01/02_load.sql
psql -U postgres -h localhost -d quickbite -f sql/week_01/03_validation.sql

# 4. Clean the data, then build the views the dashboard reads (about 1 minute)
psql -U postgres -h localhost -d quickbite -f sql/week_02/solutions/01_cleaning_solution.sql
psql -U postgres -h localhost -d quickbite -f sql/week_03/04_views.sql

# 5. Run the tests
python -m pytest
```

Then open `dashboard/QuickBite.pbix` and click **Home → Refresh**. The analysis queries behind each finding are
in `sql/week_03/01_*` to `03_*`; rebuild the memo with `python insights/week_05_make_memo.py`.

The database tests read the password from psql's own password file (`%APPDATA%\postgresql\pgpass.conf`), which
stays outside the repository.

## Folder structure

| Folder | Contents |
| --- | --- |
| `data_generation/` | Generator, config (every planted pattern) and a pandas pattern check |
| `data/` | Generated CSV files (not committed; rebuilt by the script) |
| `sql/week_NN/` | That week's SQL, numbered in order of use; reference answers in `solutions/` |
| `docs/` | ER diagram, data dictionary, findings log, dashboard BRD, DAX measures, build guides, acceptance record |
| `dashboard/` | Power BI report, DAX measures script, page screenshots |
| `insights/` | Findings memo (PDF) and the script that builds it |
| `tests/` | Automated tests, one group per week (`test_weekNN_*.py`) |

## Note for Windows with Smart App Control

pandas is pinned to 2.2.3 because Smart App Control blocked the compiled files of pandas 3.x. Leave Smart App
Control on and use the pinned version.

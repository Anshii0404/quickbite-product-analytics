# Week 4, Session 4: acceptance test of the finished report

Run on 14 Dec 2026 on `dashboard/QuickBite.pbix` (Power BI Desktop), against the 19 reference values in
`docs/week_04_dashboard_brd.md`, section 6. `tests/test_week04_dashboard_brd.py` checks those values against the
database; this page records what the finished report showed. `tests/test_week04_acceptance.py` checks that every
row below matches the BRD and that the screenshots and the report file exist.

## How the test was run

1. Clear every slicer (eraser icon on each slicer header) and check the Filters pane: no visual or page filters
   beyond the ones each page is built with (page 3: signups 1 Jan-30 Nov; page 4: last 90 days, from 3 Oct).
2. Read each value off the page with no filters, unless the Filter column below names one. Set that filter with
   the synced slicers, read the value, then clear it again.
3. Take one screenshot per page with no filters (below), then save the report with page 1 open and the slicers
   cleared.

Found while testing: the report had been saved with City = Bengaluru, City tier = Tier 1 and Business line =
Quick commerce still selected, so page 2 showed 5,00,046 sessions and 79.6% (the SQL figures for quick commerce
alone). The slicers were cleared before any check was read; the saved file now opens with nothing selected.

## Results: 19 of 19 pass

| Check | AC | Page | Filter | BRD value | Report shows | Result |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | AC1.1 | 1 | none | 577610 | 5,77,610 | Pass |
| 2 | AC1.1 | 1 | none | 305621355 | ₹3,056.2 lakh | Pass |
| 3 | AC1.1 | 1 | none | 529.1 | 529.1 | Pass |
| 4 | AC1.2 | 1 | Date 1-30 Nov 2026 (MTU, latest month card) | 12790 | 12,790 | Pass |
| 5 | AC1.2 | 1 | none (WOU, latest full week = week of 21 Dec) | 6525 | 6,525 | Pass |
| 6 | AC1.3 | 1 | none | Mumbai | Mumbai (902.6), first in the city ranking | Pass |
| 7 | AC2.1 | 2 | none | 77.1 | 77.1% | Pass |
| 8 | AC2.2 | 2 | Date 1 Jan-22 Nov 2026 (matrix, Android Tier 2) | 55.0 | 55.0%, the one red cell | Pass |
| 9 | AC3.1 | 3 | page filter: signups 1 Jan-30 Nov | 29.6 | 29.6% | Pass |
| 10 | AC3.1 | 3 | page filter: signups 1 Jan-30 Nov | 67.2 | 67.2% | Pass |
| 11 | AC4.1 | 4 | page filter: from 3 Oct | 48.6 | 48.6 | Pass |
| 12 | AC4.1 | 4 | page filter: from 3 Oct | 139.4 | 139.4 | Pass |
| 13 | AC4.2 | 4 | City tier = Tier 2 (Fill rate card) | 88.1 | 88.1% | Pass |
| 14 | AC4.2 | 4 | City tier = Tier 1 (Fill rate card) | 97.1 | 97.1% | Pass |
| 15 | AC4.3 | 4 | page filter: from 3 Oct | 105.9 | 105.9 | Pass |
| 16 | AC5.1 | 5 | none (fixed to the test window) | 3.05 | 3.05 | Pass |
| 17 | AC5.2 | 5 | none | SHIP, and monitor cancellations for 2 weeks | SHIP, and monitor cancellations for 2 weeks | Pass |
| 18 | AC3.3 | 3 | none | 1.94 | 1.98% (0 late) and 1.91% (1 late) | Pass |
| 19 | AC3.3 | 3 | none | 4.87 | 4.87% | Pass |

Check 18: the visual shows 0 and 1 late deliveries as separate bars; both are "about 2%" as AC3.3 asks, and
together they are the BRD's 1.94%.

## Criteria checked by eye

| AC | What was checked | Result |
| --- | --- | --- |
| AC1.2 | MTU and WOU stay correct with a city filter (Mumbai: MTU 2,581, WOU 1,490; checked in Session 3) | Pass |
| AC1.4 | Fix first table: 4 fixes in the findings log order, with the Tier-2 dark store note beneath | Pass |
| AC2.3 | Weekly trend: Android Tier 2 (red) is the lowest line in every week | Pass |
| AC3.2 | Heatmap colour scale fixed at 0-100% (named in the visual title) | Pass |
| AC4.1 | The 4 Tier-2 stores are red, below the break-even line at 100 | Pass |
| AC4.3 | Contribution title says "before rider and store costs" | Pass |
| AC5.1 | Interval card shows +1.79 to +4.32 pts | Pass |
| AC5.2 | "DO NOT SHIP" and "SHIP, and monitor cancellations for 2 weeks" side by side, with "Why they differ" | Pass |
| Section 4 | Five slicers synced on all pages (Session 3, Bengaluru test) | Pass |

## Screenshots

Taken with no filters on 14 Dec 2026, retaken the same day after the "So what" text went in:

| Page | File |
| --- | --- |
| 1. Executive KPIs | `dashboard/screenshots/page_1_executive_kpis.jpg` |
| 2. Funnel | `dashboard/screenshots/page_2_funnel.jpg` |
| 3. Retention | `dashboard/screenshots/page_3_retention.jpg` |
| 4. Dark stores | `dashboard/screenshots/page_4_dark_stores.jpg` |
| 5. Experiment | `dashboard/screenshots/page_5_experiment.jpg` |

## Still open (none, 15 Dec 2026)

- The "So what" boxes were filled on 14 Dec 2026 (text in `docs/week_04_report_pages_guide.md`, page 1,
  section 7) and the screenshots above were retaken with them.
- The "So what" column of `docs/week_03_findings_log.md` was filled on 15 Dec 2026.
- Week 4 was declared done by the project owner on 15 Dec 2026, which closes the reviewer test (exit check);
  its result was not recorded here.

# QuickBite Power BI: build the report pages (week 4, session 3)

This guide builds the 5 pages the BRD specifies (`docs/week_04_dashboard_brd.md`, section 5) on the model from
session 2 (`docs/week_04_power_bi_guide.md`). Open `dashboard/QuickBite.pbix` and go to **Report view** (the first
icon on the left).

## Before you start: the page 1 card measures

Session 3 adds 8 measures (`docs/week_04_dax_measures.md`): the 6 card measures ("WOU vs 4 weeks before
%" and "Latest month, for the page 1 cards"), **City GOV (Rs lakh)** for the city chart, and (page 4) **Store fill rate** for the dark-store scatter. Load them the same way as
in session 2, Part E: in **TMDL view**, select all, paste the whole of `dashboard/week_04_measures.tmdl`, **Apply**.
`createOrReplace` replaces the 37 measures already there and adds the new ones: the Data pane then shows
**Measures (45)**.

## Page layout rules (every page)

The canvas is **1920 × 1080** (Format page → Canvas settings: 16:9, the default in current Power BI Desktop). Set a
visual's exact place in **Format → General → Properties → Size** and **Position**; margins are 30 on each side.

| Band | Top (y) | Height | What goes there |
| --- | --- | --- | --- |
| Title | 15 | 75 | The page's question as a text box, 20 pt bold; units and notes in 10 pt beneath |
| Slicers | 100 | 110 (date), 70 (dropdowns) | Date, City, City tier, Business line, Device; 345 wide each, at x 30, 408, 786, 1164, 1542 |
| Cards | 225 | 160 | KPI cards |
| Detail | 400 | 330 | The two main charts: x 30, width 1140, and x 1185, width 705 |
| Bottom | 745 | 320 | Tables, notes and the "So what" box (same two columns) |

- **Slicers come from the dimension tables** (Date, City, Business line, Device), never from a view's own column,
  so one slicer filters every visual on the page.
- **Colours:** accent `#2F5597` (dark blue) for what the page is about, grey `#A6A6A6` for the rest, red `#C00000`
  only for "below break-even" and "significantly worse" (BRD section 4).
- **"So what" box:** a text box with a light grey border: **So what** in bold, then two sentences, what the numbers
  mean and what to do (owner, action, ₹ at stake), from `docs/week_03_findings_log.md`. Segoe UI 20 pt throughout.

## Page 1. Executive KPIs (about 45 minutes)

Rename the page (double-click its tab at the bottom) to **Executive KPIs**.

### 1. Title and note

**Insert → Text box** at x 30, y 15, width 1860, height 75. Click inside the box before typing:

- Line 1, 20 pt bold: **Is QuickBite growing, and what should we fix first?**
- Line 2, 10 pt grey: *2026, sampled data (10% of users): multiply ₹ and counts by 10 for real scale. Money in ₹
  lakh.*

The x10 note appears on this page only (BRD decision Q2).

### 2. Slicers

Five **Slicer** visuals in the slicer band. Build the City one first, then copy and paste it (Ctrl+C, Ctrl+V) for
the other dropdowns: in the copy, remove the field (✕ in the Field well), tick the new one, and move it.

| Slicer | Field | Style (Format → Visual → Slicer settings → Options) |
| --- | --- | --- |
| Date | Date[calendar_date] | **Between** (a new slicer starts as "Date Picker", which shows no dates) |
| City | City[city] | Dropdown |
| City tier | City[tier_label] | Dropdown |
| Business line | Business line[business_line_label] | Dropdown |
| Device | Device[device_label] | Dropdown |

Rename each slicer's heading by double-clicking the field in the **Field** well (calendar_date → Date, city →
City, tier_label → City tier, and so on); wait a second after each rename before the next click.

**Sync them to every page** (once pages 2-5 exist): a synced slicer is one slicer shared by several pages, so a city
or date picked on one page holds on every page (BRD section 4). In the **Sync slicers** pane each page has two boxes:
*Sync* (the page obeys the selection) and *Visible* (the slicer is shown there).

1. Pages 2-5 were duplicated from page 1, so their slicers are separate, unlinked copies. On each of those pages,
   click the five slicer headings (Ctrl+click after the first) and press Delete.
2. On page 1: **View → Sync slicers**. Click a slicer's heading, then **Add and sync with all pages** at the top of
   the pane: both boxes are ticked for every page and the slicer appears on each page in the same place. Repeat for
   all five slicers.
3. Test it: pick a city on page 1 and open page 2: the City slicer already shows it and the numbers change
   (Bengaluru: 2,85,758 sessions, 84.9% checkout to payment). Clear it on any page and it clears everywhere.

The device slicer does not reach the city ranking (vw_city_monthly has no device), and no slicer changes page 5
(the experiment view is fixed to its test window); each page's subtitle says so.

### 3. KPI cards (one Card visual, 5 callouts)

**Card** (the "123" icon, the new card) at x 30, y 225, width 1860, height 160. Tick these measures (search the Data
pane by name) so they land in **Value** in this order:

| Callout | Measure | Rename the field to (double-click it in the Data well) | Reference label: measure | Label title |
| --- | --- | --- | --- | --- |
| 1 | WOU (latest full week) | WOU, latest full week | WOU vs 4 weeks before % | vs 4 weeks before |
| 2 | GOV (Rs lakh) | GOV (₹ lakh) | GOV MoM % (latest month) | Latest month vs month before |
| 3 | Delivered orders | Delivered orders | Orders MoM % (latest month) | Latest month vs month before |
| 4 | AOV (Rs) | AOV (₹) | AOV MoM % (latest month) | Latest month vs month before |
| 5 | MTU (latest month) | MTU, latest month | MTU MoM % (latest month) | vs month before |

Reference labels: **Format → Visual → Reference labels**, pick the card under *Apply settings to → Cards*, then
**+ Add data** and search for the measure. The label shows the measure's name, which says what it compares.

Display units: **Format → Visual → Callout → Apply settings to → Cards**: pick one card at a time (the option is
hidden while "All" is selected), then **Value → Display units: None**, so 6,525 is not shown as 7K. Do it for WOU,
GOV, Delivered orders and MTU. With the Indian locale, Power BI groups digits the Indian way: 5,77,610.

With no filters the cards read **6,525 · 3,056.2 · 577,610 · 529.1 · 12,685**, and the labels **-2.1% · -8.1% ·
-8.9% · +0.9% · -0.8%** (December against November; the week of 21 Dec against 23 Nov). Power BI shows the
rise as 0.9%, without the plus sign.

### 4. GOV trend by week, by business line

**Line chart** at x 30, y 400, width 1140, height 330:

- **X-axis:** Date[week_start] (Date is marked as a date table, so there is no date hierarchy: one point a week).
- **Y-axis:** GOV (Rs lakh). **Legend:** Business line[business_line_label] (drag it from the Data pane into the
  Legend well; ticking it would put it on the axis).
- Title (General → Title → Text): **GOV by week (₹ lakh), by business line**; turn **Subtitle** off.
- Colours (Visual → Lines → Apply settings to → Series, then Color → More colors → Hex): Quick commerce
  `#2F5597`, Food delivery `#A6A6A6`. Quick commerce is the accent: it is the larger line (₹1,748 lakh against
  ₹1,308 lakh for the year) and steps up in July, when the 4 Tier-2 dark stores opened.

The first and last points are part weeks (the data runs Thursday 1 Jan to Thursday 31 Dec), so they dip.

### 5. City ranking by GOV

**Clustered bar chart** at x 1185, y 400, width 705, height 330:

- **Y-axis:** City[city]. **X-axis:** City GOV (Rs lakh). It sorts by the value, descending, on its own (check:
  **More options (…) → Sort axis**).
- Title: **GOV by city (₹ lakh)**; Subtitle off. Bars (Visual → Bars → Color) `#2F5597`; **Data labels** on.
- Small text box beneath (10 pt grey): *Device slicer does not apply (city figures have no device).*

Mumbai is first (check 6), just ahead of Bengaluru (902.6 against 896.2). "Unknown" is the few orders whose city was missing in the
raw data (week 2 cleaning).

### 6. Fix first table and the H5 note

**Table** at x 30, y 745, width 1140, height 275. Tick, in this order, from the **Fix first** table: Rank, Fix,
Owner, GOV at stake (₹ lakh a month), Effort. Power BI sums the two number columns ("Sum of Rank", plus a total
row): in the Columns well, open the arrow on each and choose **Don't summarize**. The rows then sort by Rank.
Format: General → Title **on**, text **Fix first: ranked by GOV at stake ÷ effort (₹ lakh a month, sample)**;
Visual → Values → font 14; Column headers → font Segoe UI Semibold, 13.

Text box beneath at x 30, y 1020, width 1140, height 55 (12 pt). Set the position before the width: a width that
would run past the page edge is cut back.

*Separate decision, not ranked: the 4 Tier-2 dark stores run at about half of break-even (₹42.6 lakh a month
short). Proposed: pause new Tier-2 openings and bring their fill rate to Tier-1 levels before deciding (Head of QC
Ops).*

### 7. "So what" box

Text box at x 1185, y 745, width 705, height 320, border on (Format → General → Effects → Visual border):
**So what** in bold, then the two sentences, all Segoe UI 20 pt. Written on 14 Dec 2026 (page 1 by you, pages 2-5
from Claude's draft); `tests/test_week04_acceptance.py` reads them from the saved report:

| Page | So what |
| --- | --- |
| 1 | Quick commerce lifted GOV from July, but growth has stalled since the festive peak: December GOV is 8.1% below November and weekly ordering users are 2.1% below four weeks ago. Fix the Android Tier-2 payment step first: at ₹29 lakh a month (about ₹2.9 crore real), it is worth more than the next two fixes combined. |
| 2 | Android users in Tier-2 cities complete only about 55% of checkouts, against about 85% for every other group, and they are normal at every earlier step, so the leak is the payment step itself, in every week of the year. The Checkout PM should fix that step for Android Tier-2 (one-tap checkout barely helps them): 5,274 more paid orders a month, about ₹29 lakh (₹2.9 crore real). |
| 3 | Instagram signups are far less likely to still be ordering after 30 days than referrals (29.6% vs 67.2%), yet Instagram has grown to about 46% of signups since late September; and after 2 or more late deliveries, a user's next order is their last 4.87% of the time, against about 2%. Move Instagram budget to referral and organic (₹7.4 lakh a month) and cut repeat lateness with new-partner training and festive buffers (₹13.8 lakh); coupons are not the cause. |
| 4 | All 4 Tier-2 dark stores take about 50 orders a day, half the 100 needed to break even, and are out of stock on about 12% of products against 3% in Tier 1. Pause new Tier-2 openings and bring their fill rate to Tier-1 levels before deciding their future: they are ₹42.6 lakh a month (about ₹4.3 crore real) short of break-even. |
| 5 | One-tap checkout lifts checkout-to-payment by 3.05 points (79.71% to 82.76%, p < 0.0001) and cuts payment failures, while the rise in cancellations is within noise. Ship it to everyone and watch cancellations for two weeks: about ₹8.6 lakh a month (₹86 lakh real), but it does not fix Android Tier-2, which still needs its own fix. |

### 8. Check page 1 against the BRD

| AC | How to check | Expected |
| --- | --- | --- |
| AC1.1 | No filters: Delivered orders, GOV and AOV cards | 577,610 · ₹3,056.2 lakh (305,621,355) · 529.1 |
| AC1.2 | Date slicer 1-30 Nov (type the dates, then Tab): MTU card | 12,790 (also 48,464 orders; WOU 6,666, the week of 23 Nov) |
| AC1.2 | No filters: WOU card | 6,525 |
| AC1.2 | Keep 1-30 Nov, add City = Mumbai: MTU and WOU are Mumbai's own distinct users, not a share of a sum | MTU 2,581, WOU 1,490; the 9 cities' MTU add up to exactly 12,790 (each user has one city) |
| AC1.3 | City ranking, no filters | Mumbai first |
| AC1.4 | Fix first table | Ranks 1-4 in the findings log order, the H5 note beneath |

Clear City, set the dates back to 01-01-2026 and 31-12-2026, and save (Ctrl+S): the report opens as it was saved.

**Slicer sync:** done once pages 2-5 exist (section 2 of page 1).

## Page 2. Funnel (about 45 minutes)

Right-click the **Executive KPIs** tab → **Duplicate**, and rename the copy **Funnel**. The title, the five slicers
and the "So what" box come with it; delete the trend chart, the city chart, the Fix first table and the H5 note
(click a text box once, press Esc so you are not editing its text, then Delete).

### 1. Title

Double-click the title text box and replace the two lines:

- **Where do sessions drop out, and for whom?**
- *2026, sampled data (10% of users): sessions from the app event log. Every slicer applies to this page.*

### 2. KPI cards

Keep the Card and swap its fields: remove the five page 1 measures (✕ in the Value well) and tick **Sessions
opened**, **View to cart**, **Cart to checkout**, **Payment conversion** (rename it **Checkout to payment**).
Callout → Apply settings to → Sessions opened → Value → **Display units: None**. No filters: **11,89,230 · 90.7% ·
94.9% · 77.1%** (check 7).

### 3. Funnel

**Funnel** visual at x 30, y 400, width 700, height 330. Values, in this order: Sessions opened, Items viewed, Added
to cart, Checkouts started, Payments. Title **Sessions reaching each step (% of sessions opened)**, subtitle off;
Visual → Data labels → Label contents **Percent of first**; Colors `#2F5597`. With no filters the steps read 100%,
75.43%, 68.43%, 64.95%, 50.07%.

### 4. Step conversion matrix (device × city tier)

**Matrix** at x 745, y 400, width 1145, height 330:

- **Rows:** Device[device_label], then City[tier_label] (ticking the tier puts it in Columns: drag it into Rows).
  Rename them **Device** and **City tier**. Click the **Expand all down one level** icon (the fork) on the visual.
- **Values:** View to cart, Cart to checkout, Payment conversion.
- Format: Layout → Matrix layout **Tabular**; Row subtotals **off**; Values, Column and Row headers font 13. Title
  **Step conversion by device and city tier (%): Android Tier 2 loses sessions at payment**.
- **Highlight the weak cell:** Cell elements → Series **Payment conversion** → Background color **on** → *fx* →
  Format style **Rules**: if value ≥ 0 **Number** and < 0.7 **Number** then `#F4B6B6` (light red). Only Android
  Tier 2 falls below 70%, so it is the one red cell (BRD rule: red only for "significantly worse").

The "Unknown" tier rows are the few sessions whose city was missing in the raw data.

### 5. Weekly trend, one line per device × tier

A legend takes one field, so first add a **calculated column** to the funnel view: in the Data pane right-click
**vw_session_funnel → New column** and enter

```dax
Device and tier = RELATED ( Device[device_label] ) & " " & RELATED ( City[tier_label] )
```

RELATED follows the many-to-one links from session_funnel to Device and City (Part C of the connection guide).

**Line chart** at x 30, y 745, width 1140, height 320:

- **X-axis:** Date[week_start]. **Y-axis:** Payment conversion. **Legend:** vw_session_funnel[Device and tier]
  (drag it into the Legend well).
- Filters pane → *Filters on this visual* → Device and tier: tick only **Android Tier 1, Android Tier 2, iOS Tier 1,
  iOS Tier 2** (the "Unknown" lines are a few hundred sessions a week and jump around).
- Title **Checkout to payment by week (%), by device and city tier**; subtitle off. Lines → Series: Android Tier 2
  `#C00000`, the other three `#A6A6A6`.

Android Tier 2 runs at about 55% every week, the other three at about 85%. In late November every line dips, and
iOS Tier 2 most (to about 73%), during the one-tap checkout test window; page 5 explains the test.

### 6. Check page 2 against the BRD

| AC | How to check | Expected |
| --- | --- | --- |
| AC2.1 | No filters: Checkout to payment card | 77.1% |
| AC2.2 | Device = Android, City tier = Tier 2, dates 01-01-2026 to 22-11-2026: Checkout to payment card, and the matrix cell | 55.0%, the one red cell |
| AC2.3 | No filters: weekly trend | The red Android Tier-2 line is the lowest in all 51 full weeks (5 Jan-21 Dec starts), at least 22.5 points below the next-lowest |

Clear the slicers, set the dates back to 01-01-2026 and 31-12-2026, and save.

## Page 3. Retention (about 45 minutes)

Duplicate the **Funnel** page, rename it **Retention**, and delete the funnel, the matrix and the trend chart.

### 1. Title and page filter

- **Which users keep ordering, and what makes them stop?**
- *Users who signed up 1 Jan-30 Nov 2026 (page filter: everyone has had 30 days to come back). Sampled data (10% of
  users).*

**Page filter:** Filters pane → drag vw_user_churn[signup_date] into *Filters on this page* → Filter type **Advanced
filtering** → *is on or after* 01-01-2026 **And** *is before* 01-12-2026 → Apply filter. Without it, D30 counts the
2025 signups and the December signups who have not had 30 days yet (Instagram D30 would read 19.2%, not 29.6%). The
filter only touches vw_user_churn: the cohort heatmap and the late-delivery chart keep every order.

### 2. KPI cards

Swap the Card's fields for **D7 retention, D30 retention, Churn rate, Chance an order is the last**. With the page
filter and no slicers: **60.1% · 46.6% · 44.0% · 3.21%**.

### 3. Cohort heatmap

**Matrix** at x 30, y 400, width 1140, height 470:

- **Rows:** vw_cohort_retention[signup_week]. **Columns:** vw_cohort_retention[week_number]. A number column
  does not drag into Columns from the Data pane: right-click it → *Add to field well* (it lands in Values), then
  drag the chip from Values up to Columns. **Values:** Cohort retention.
- Visual filter on week_number: Advanced, *is less than* 13 (weeks 0-12).
- Column subtotals and Row subtotals **off**. Title **Cohort retention: % of each signup week still ordering N
  weeks later (colour fixed 0-100%)**.
- Cell elements → Background color **on** → *fx* → Gradient; Minimum **Custom 0**, white; Maximum **Custom 1**,
  `#2F5597`. Fixed ends (not lowest and highest value) keep colours comparable under any filter (AC3.2).

Week 0 is about 51% in every cohort (the signup week itself), then about 25-30% from week 2 on.

### 4. D7 and D30 retention by channel

**Clustered bar chart** at x 1185, y 400, width 705, height 330: Y-axis vw_user_churn[acquisition_channel], X-axis
D7 retention and D30 retention. Title **D7 and D30 retention by acquisition channel (%)**, subtitle off, data labels
on; Bars → Series D7 `#A6A6A6`, D30 `#2F5597`. Set the size before the position (a position that would push the chart
off the page is cut back).

### 5. Chance an order is the last, by late deliveries

**Clustered bar chart** at x 30, y 885, width 1140, height 180: Y-axis vw_order_churn[late_so_far], X-axis Chance an
order is the last. More options (…) → Sort by → late_so_far, then Sort ascending (0, 1, 2+). Title **Chance an
order is the user's last (%), by late deliveries so far**, subtitle off, data labels on, bars `#2F5597`.

### 6. Check page 3 against the BRD

| AC | How to check | Expected |
| --- | --- | --- |
| AC3.1 | Channel chart, D30 bars (page filter on, no slicers) | referral 67.2%, instagram 29.6% |
| AC3.2 | Heatmap colour scale | Minimum 0 and maximum 1, not lowest/highest value |
| AC3.3 | Late-delivery chart | 0: 1.98%, 1: 1.91% (1.94% together), 2+: 4.87% |

## Page 4. Dark stores (about 45 minutes)

Duplicate the **Funnel** page, rename it **Dark stores**, and delete the funnel, the matrix and the trend chart.

### 1. Title and page filters

- **Which dark stores are below break-even?**
- *Last 90 days, 3 Oct-31 Dec 2026 (page filter). Quick commerce only. Sampled data: break-even 100 orders a day =
  1,000 real.*

**Page filters**, both Advanced filtering, *is on or after* 03-10-2026: vw_store_daily[order_date] and
vw_store_fill_rate[snapshot_date]. If dragging a field into *Filters on this page* does nothing, right-click the
field in the Data pane → **Add to filters → Page-level filters**.

### 2. KPI cards

Swap the Card's fields for **Contribution per order, Fill rate, Typical P50 minutes, Typical P90 minutes**. With the
page filters and no slicers: **105.9 · 92.6% · 13.0 · 19.5**.

### 3. Orders a day per store, with the break-even line

**Clustered bar chart** at x 30, y 400, width 1140, height 330: Y-axis vw_store_daily[store_name], X-axis Orders per
store per day; data labels on. Title **Orders a day per store; line = break-even (100 a day, 1,000 real)**.

- **Analytics pane** (magnifier icon) → X-Axis Constant Line → + Add line → Value **100**, colour black,
  transparency 0.
- Visual → Bars → Color → *fx* → Rules on **Orders per store per day**: ≥ 0 and < 100 (Number) → `#C00000`; ≥ 100
  and < 100000 → `#2F5597`. The 4 Tier-2 stores are the red bars left of the line.

### 4. Fill rate against orders a day (one dot per store)

Add the **Store fill rate** measure first (session 3; `docs/week_04_dax_measures.md`): the two store views share no
store table, so plain Fill rate would give every dot the same value.

**Scatter chart** at x 1185, y 400, width 705, height 330: Values vw_store_daily[store_name], X Axis Orders per store
per day, Y Axis Store fill rate. Markers → Size multiplier 10; Markers → Color → *fx* → the same two rules as the
bars. Title **Fill rate (%) vs orders a day, one dot per store**, subtitle off. Tier 2 sits bottom-left (about 50 a
day, 88%), Tier 1 top-right (about 138 a day, 97%).

### 5. Delivery minutes and contribution per order by store

- **Clustered bar chart** at x 30, y 745, width 560, height 320: Y-axis store_name, X-axis Typical P50 minutes and
  Typical P90 minutes; data labels on; P50 `#A6A6A6`, P90 `#2F5597`. Title **Delivery minutes on a typical day: P50
  and P90 by store**.
- **Clustered bar chart** at x 605, y 745, width 565, height 320: Y-axis store_name, X-axis Contribution per order;
  data labels on; bars `#2F5597`. Title **Contribution per order (₹), before rider and store costs** (AC4.3 note).

### 6. Check page 4 against the BRD

| AC | How to check | Expected |
| --- | --- | --- |
| AC4.1 | Orders-a-day chart | QB Malviya Nagar 48.6, QB Whitefield 139.4; the 4 Tier-2 stores red, left of the line at 100 |
| AC4.2 | City tier slicer Tier 2, then Tier 1: Fill rate card (then clear the slicer) | 88.1%, 97.1% |
| AC4.3 | No slicers: Contribution per order card, and the chart title | 105.9, "before rider and store costs" |

## Page 5. Experiment readout (about 40 minutes)

Duplicate the **Funnel** page, rename it **Experiment**, and delete the funnel, the matrix and the trend chart.
vw_experiment_results is fixed to the test window and has no link to the shared filters, so the slicers show but do
not change this page; the subtitle says so.

### 1. Title

- **Should we ship one-tap checkout?**
- *A/B test 23 Nov-6 Dec 2026, users randomized 50/50. Fixed to the test window: the slicers do not apply to this
  page.*

### 2. KPI cards

Swap the Card's fields for **Primary lift (pts)**, **Lift CI** and **Primary p-value**, renamed (double-click, type,
**Enter**) to *Lift, checkout to payment per user (points)*, *95% confidence interval of the lift* and *p-value
(0.0000 means p < 0.0001)*. They read **3.05 · +1.79 to +4.32 pts · 0.0000** (AC5.1).

### 3. Control vs treatment

**Clustered column chart** at x 30, y 400, width 560, height 330: Y-axis vw_experiment_results[control] and
[treatment], renamed *Control (current checkout)* and *Treatment (one-tap)*. Visual filter role = **primary** (right-
click role → Add to filters → Visual-level filters, tick primary). Data labels on, Values → decimal places 2;
control `#A6A6A6`. Title **Checkout to payment per user (%): control vs one-tap**. It shows 79.71 against 82.76.

### 4. Sample ratio, primary metric and guardrails

**Table** at x 605, y 400, width 1285, height 330: metric, control, treatment, change, p_value, status; each number
column set to **Don't summarize**; visual filter role: Select all, then untick **decision**. Values font 14, column
headers 13 bold. Title **Sample-ratio check, primary metric and guardrails (change: points for the primary, % for
guardrails)**. Five rows: AOV, cancellations, the primary, payment failures and *Users in the test* (5,659 against
5,626, p = 0.76: the 50/50 split held).

### 5. The two decisions, side by side

**Card** at x 30, y 745, width 1140, height 180 with **Decision by rule** (renamed *Decision by the pre-set rule*) and
**Recommendation**; Callout → Value → **Text wrap on**. It reads **DO NOT SHIP** next to **SHIP, and monitor
cancellations for 2 weeks** (BRD decision Q1).

Text box beneath at x 30, y 935, width 1140, height 130 (12 pt):

**Why they differ:** the pre-set rule compares point estimates, and cancellations rose 6.3% (2.96% to 3.14%), past
its 2% line. That change is not significant (p = 0.44, 95% interval -10% to +22%): a 3% rate on about 10,000 orders
per arm cannot detect a 2% change. No guardrail is significantly worse and payment failures are significantly
better, so ship and watch cancellations for two weeks.

### 6. Check page 5 against the BRD

| AC | How to check | Expected |
| --- | --- | --- |
| AC5.1 | Lift and interval cards | 3.05; +1.79 to +4.32 pts |
| AC5.2 | Decision card and the text beneath | DO NOT SHIP; SHIP, and monitor cancellations for 2 weeks; the "Why they differ" line |

## Session 4: acceptance test

With all five pages built, clear every slicer and re-check the 19 BRD reference values on the finished report,
take one screenshot per page and save the report with page 1 open. The results (19 of 19 pass), the method and
the screenshots are in `docs/week_04_acceptance.md`.

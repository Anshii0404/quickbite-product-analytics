# QuickBite findings log (week 3)

One row per hypothesis: the verdict, the numbers behind it, and what it is worth. Effort and rank
("Fix first") are below: effort was agreed with the stakeholder who owns each fix in a mock discussion on
7 Dec 2026 (all four proposals accepted), and the rank is impact ÷ effort. The "So what" column is one line on what QuickBite should do (filled on 15 Dec 2026; the report pages' "So what"
boxes expand these).

GOV at stake is per month. The data is sampled (one user or order stands for 10 real ones), so the real-scale
figure is 10 times the sample figure. ₹1 lakh = ₹100,000; ₹1 crore = ₹100 lakh.

| # | Hypothesis | Verdict | Evidence | GOV at stake a month | SQL | Effort | Rank | So what (yours) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| H1 | Users from paid social (Instagram) stop ordering sooner | **Confirmed** | D30 retention: Instagram 29.6% vs referral 67.2%, organic 52.2%, Google 45.6% (Jan-Nov 2026 signups). The gap has been steady all year; what changed is the mix: Instagram rose from about 25% to about 46% of signups from late September. | ₹7.4 lakh (sample), about ₹74 lakh real: 358 more users a month would still be ordering at the other channels' D30 rate | `sql/week_03/01_retention_funnel.sql`, H1a-H1c | Low | 3 | Move Instagram budget to referral and organic: Instagram users are less than half as likely as referrals to still be ordering after 30 days. |
| H2 | Android users in Tier-2 cities drop off at payment | **Confirmed** | Checkout → payment: Android Tier-2 55.0% vs 85.0% for Android Tier-1 and about 85% for iOS in both tiers. Every earlier funnel step is normal for them (93% view → cart, 96% cart → checkout), so the leak is the payment step itself. | ₹29 lakh (sample), about ₹2.9 crore real: 5,274 more paid orders a month at the others' conversion rate | `sql/week_03/01_retention_funnel.sql`, H2a-H2c | Medium | 1 | Fix the Android Tier-2 payment step first: it is the largest leak in the app (₹29 lakh a month). |
| H3 | Late deliveries drive churn | **Confirmed** | After 2+ late deliveries, 4.87% of a user's orders are their last, against about 2% after 0-1 late (orders 3+, before Dec). Lateness comes from new partners (joined under 90 days: quick commerce 17.7% late vs 7.6% for experienced) and the festive season (about +4 points). | ₹13.8 lakh (sample), about ₹1.4 crore real: 663 users a month stop ordering after repeated lateness | `sql/week_03/02_churn_coupons_stores.sql`, H3a-H3c | Medium | 4 | Stop repeat lateness: train new delivery partners and add festive-season buffers. |
| H4 | Coupon-heavy users churn more | **Rejected** | Churn 56.9% for coupon-heavy users vs 58.3% for the rest (users with 3+ orders): a 1.4-point gap in the other direction, p = 0.085 in a two-proportion z-test, so not significant. Order counts are alike (20.6 vs 21.8). Coupons are not the churn problem. | None: no action on coupons for retention | `sql/week_03/02_churn_coupons_stores.sql`, H4a-H4b | none | not ranked | Leave coupons alone: they are not why users leave. |
| H5 | Tier-2 dark stores are below break-even | **Confirmed** | Last 90 days: all 4 Tier-2 stores (Jaipur, Lucknow, opened Jun-Jul 2026) take 49-51 orders a day against a break-even of 100 (1,000 real) and use about 31% of capacity; all 4 Tier-1 stores take 136-139. Tier-2 stores are out of stock on about 12% of products against 3% in Tier 1. Whether stock-outs also drive churn could not be shown: users who hit more stock-outs also order far less, and orders are not tied to sessions (H5d, inconclusive). | ₹42.6 lakh (sample), about ₹4.3 crore real: the extra quick-commerce GOV a month the 4 stores need to reach break-even (6,012 orders a month short) | `sql/week_03/02_churn_coupons_stores.sql`, H5a-H5d | High | separate decision | Pause new Tier-2 dark stores until the 4 open ones fix stock-outs and approach break-even. |
| Exp | One-tap checkout lifts conversion | **Confirmed: ship, and monitor cancellations** | Per-user checkout → payment conversion 79.71% → 82.76%: +3.05 points (+3.8% relative), z = 4.73, p < 0.0001, 95% CI +1.8 to +4.3 points. Split passed (5,659 vs 5,626, p = 0.76). The lift held in week 2 (+2.2 then +2.8 points), so no novelty effect. Payment failures fell 12% (significant). The pre-set rule says "do not ship" because cancellations rose 2.96% → 3.14% (+6.3%), but that change is noise (p = 0.44; CI -10% to +22%). One-tap barely helps Android Tier-2 (66% → 68%), so H2 still needs its own fix. | ₹8.6 lakh gain (sample), about ₹86 lakh real: 1,573 more paid orders a month | `sql/week_03/03_experiment.sql`, E1-E6 | Low | 2 | Ship one-tap checkout to everyone and watch cancellations for two weeks. |

## Experiment readout: one-tap checkout

**Recommendation: ship to everyone, and watch cancellations for two weeks.** The pre-set decision rule, read
literally, says "do not ship": the cancellation guardrail moved by more than 2%. But that rule compares point
estimates, and a 3% rate measured on about 10,000 orders per arm cannot detect a 2% change: the 95% interval for
the change runs from -10% to +22%. No guardrail is significantly worse, and one (payment failures) is
significantly better.

| Check | Result | Status |
| --- | --- | --- |
| Sample ratio (50/50 split) | 5,659 control vs 5,626 treatment, chi-square p = 0.76 | Pass |
| Primary: conversion per user | 79.71% → 82.76%, +3.05 points (+3.8%), p < 0.0001, CI +1.8 to +4.3 | Significant win |
| Guardrail: AOV | ₹557.6 → ₹556.8 (-0.2%) | OK |
| Guardrail: payment failures | 20.5% → 18.0% of checkout sessions (-12%, p < 0.001) | Better |
| Guardrail: cancellations | 2.96% → 3.14% (+6.3%, p = 0.44) | Above the 2% line, but noise |
| Novelty | Lift +2.2 points in week 1, +2.8 in week 2 | No novelty effect |
| Android Tier-2 | 66.4% → 68.3% | Not fixed by one-tap (H2) |

**For next time:** write guardrails as "not significantly worse by more than 2%" (a non-inferiority test), and size
the test for the guardrails too, not only the primary metric.

**Method note:** users, not sessions, were randomized, so the primary metric is one number per user (the share of
their checkout sessions that ended in payment) and the arms' averages are compared. Testing 25,000 sessions as if
they were independent would overstate the certainty.

## Fix first

Ranked by monthly GOV at stake ÷ effort (Low = 1, Medium = 2, High = 3), sample figures. Efforts were agreed with
each owner in a mock discussion on 7 Dec 2026.

| Rank | Fix | Owner | GOV a month (sample) | Effort | Score | Why this effort |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Fix the payment step for Android users in Tier-2 cities (H2) | Checkout PM | ₹29.0 lakh | Medium | 14.5 | An engineering fix in one flow, likely the UPI app hand-off on lower-end Android phones; needs device testing and the payment partner, not a redesign |
| 2 | Ship one-tap checkout to everyone; watch cancellations for 2 weeks (experiment) | Checkout PM | ₹8.6 lakh | Low | 8.6 | Already built and tested; turning it on is a release switch |
| 3 | Move paid-social budget from Instagram towards referral and organic (H1) | Head of Growth | ₹7.4 lakh | Low | 7.4 | A budget decision, no build; referral users keep ordering at more than twice Instagram's rate |
| 4 | Cut late deliveries: shadow shifts for new partners, wider promises in the festive season (H3) | Delivery Ops | ₹13.8 lakh | Medium | 6.9 | Process change across cities: onboarding, rostering and promise times |

**Separate decision: Tier-2 dark stores (H5).** All four run at about half of break-even and are out of stock on
12% of products. The ₹42.6 lakh a month is the extra GOV they would need to break even, not GOV a fix would win
back, so it is not ranked with the others. Proposed: pause further Tier-2 openings, and bring the four stores'
fill rate to Tier-1 levels (about 97%) before deciding whether to keep them. Effort: High (supply chain and local
demand). Owner: Head of QC Ops.

**No action: coupons (H4).** Coupon-heavy users do not churn more.

## Drill-down: "Quick-commerce orders fell last week"

**Verdict: no incident; a broad weekday dip inside normal week-to-week movement.** In the latest full week
(21-27 Dec) delivered quick-commerce orders fell 6.0% (5,014 to 4,712), but the week before was a high one
(+5.1%), so against the 4-week average the drop is 4.0%.

- **Weekdays carry the loss:** weekdays fell 8.3% and hold 97% of the loss but 70% of orders; weekends were flat
  (-0.7%). The week contains Christmas.
- **No single store, device, tier or category explains it:** each slice's share of the loss is close to its share
  of orders (Android 67% of the loss and 67% of orders; Tier 2 31% and 27%).
- **Fewer people ordered, not smaller habits:** ordering users fell 4.4% (3,583 to 3,425); orders per user barely
  moved (1.40 to 1.38).
- **Stock-outs did not cause it:** unavailable-item events fell from 9.7 to 8.5 per 100 product views.
- **The bigger picture is the 18% drop in mid-November** (16-22 Nov against the 4 weeks before), when the festive
  season ended. Since then weekly orders have run at about 4,700-5,000, close to the pre-festive level of
  September and early October (about 4,900-5,100) and drifting slightly down. Watch the next two weeks before
  acting.

Source: `sql/week_03/02_churn_coupons_stores.sql`, D1-D4.

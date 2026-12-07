# QuickBite findings log (week 3)

One row per hypothesis: the verdict, the numbers behind it, and what it is worth. Effort and rank ("Fix first")
are set in session 4, once all five hypotheses and the experiment are in. The "So what" column is yours: one
line on what QuickBite should do.

GOV at stake is per month. The data is sampled (one user or order stands for 10 real ones), so the real-scale
figure is 10 times the sample figure. ₹1 lakh = ₹100,000; ₹1 crore = ₹100 lakh.

| # | Hypothesis | Verdict | Evidence | GOV at stake a month | SQL | Effort | Rank | So what (yours) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| H1 | Users from paid social (Instagram) stop ordering sooner | **Confirmed** | D30 retention: Instagram 29.6% vs referral 67.2%, organic 52.2%, Google 45.6% (Jan-Nov 2026 signups). The gap has been steady all year; what changed is the mix: Instagram rose from about 25% to about 46% of signups from late September. | ₹7.4 lakh (sample), about ₹74 lakh real: 358 more users a month would still be ordering at the other channels' D30 rate | `sql/week_03/01_retention_funnel.sql`, H1a-H1c | session 4 | session 4 | |
| H2 | Android users in Tier-2 cities drop off at payment | **Confirmed** | Checkout → payment: Android Tier-2 55.0% vs 85.0% for Android Tier-1 and about 85% for iOS in both tiers. Every earlier funnel step is normal for them (93% view → cart, 96% cart → checkout), so the leak is the payment step itself. | ₹29 lakh (sample), about ₹2.9 crore real: 5,274 more paid orders a month at the others' conversion rate | `sql/week_03/01_retention_funnel.sql`, H2a-H2c | session 4 | session 4 | |
| H3 | Late deliveries drive churn | session 2 | | | | | | |
| H4 | Coupon-heavy users churn more | session 2 | | | | | | |
| H5 | Tier-2 dark stores are below break-even | session 2 | | | | | | |
| Exp | One-tap checkout lifts conversion | session 3 | | | | | | |

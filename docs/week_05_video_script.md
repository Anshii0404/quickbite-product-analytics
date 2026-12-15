# Week 5, session 3: the 3-minute walkthrough video

> **Skipped on 15 Dec 2026** (not needed for now). Kept as a ready script: it doubles as the spoken 3-minute
> project story for interviews, and the video can be recorded later and linked from the README.

A screen recording of the Power BI report with your voice over it. It goes in the README so that a recruiter or
hiring manager can hear you explain the project without running anything. Aim for 2:45-3:00; about 420 words.

## Before you record (10 minutes)

1. Open `dashboard/QuickBite.pbix` in Power BI Desktop. Clear every slicer, collapse the Filters,
   Visualizations and Data panes (the `>>` arrows), and maximise the window.
2. Close other windows and turn on Do Not Disturb (Windows: Settings → System → Notifications), so no pop-up
   lands in the recording.
3. Read the script below aloud twice with a timer. Change any sentence that does not sound like you: you will be
   asked about every claim in an interview.
4. Use earphones with a microphone if you have them; record in a quiet room.

## Record

1. Press **Win + Shift + R** (Snipping Tool screen recorder), drag a box around the Power BI window, turn the
   microphone on (the mic icon), and press **Start**.
2. Follow the script, clicking each page tab as you reach it. Point at a number with the mouse while you say it.
3. Press **Stop**. Snipping Tool opens the video: **Save** it (it saves an .mp4), e.g. as
   `QuickBite_walkthrough.mp4`. Do not add it to the repository (video files are large).
4. Watch it once. Re-record if a number is wrong or the sound is poor; a small stumble is fine.

## Share

Upload to YouTube as **Unlisted** (only people with the link can see it) or to Loom, and copy the link. Send me
the link and I will add it to the README.

## Script

| Time | Screen | Say |
| --- | --- | --- |
| 0:00 | Page 1 | "Hi, I'm Anshika. This is QuickBite, a simulated Indian food-delivery and 10-minute grocery app. I analysed a year of its data, about 5 million app events and 5.8 lakh orders, to answer one question from leadership: is QuickBite growing, and what should we fix first?" |
| 0:20 | Page 1, cards and trend | "The short answer: growth has stalled. Quick commerce lifted revenue from July, but since the festive peak December revenue is 8% below November and weekly ordering users are down 2%. I modelled the data in PostgreSQL, tested five hypotheses in SQL, and built this five-page Power BI report on top." |
| 0:45 | Page 1, Fix first table | "This table ranks four fixes by revenue at stake divided by effort. Together they are worth about 59 lakh rupees a month in this sample, about 5.9 crore at real scale. Let me show the evidence." |
| 1:00 | Page 2 | "The biggest leak is payment. Android users in Tier-2 cities complete only 55% of checkouts, against about 85% for everyone else, and they are normal at every earlier step. So it is the payment step itself, in every week of the year. That is fix number one, worth 29 lakh a month." |
| 1:25 | Page 3 | "Retention. Users from Instagram are far less likely to still be ordering after 30 days than referrals, 30% against 67%, and Instagram has grown to almost half of signups. Late deliveries matter too: after two late orders, a user's next order is more than twice as likely to be their last. Coupons, which I expected to matter, did not: that hypothesis was rejected." |
| 1:55 | Page 4 | "Dark stores. All four Tier-2 stores run at about 50 orders a day, half of break-even, and are out of stock on about four times as many products as Tier 1. My recommendation is to pause new Tier-2 openings until the stock-outs are fixed." |
| 2:15 | Page 5 | "Finally, an A/B test of one-tap checkout. It lifted payment conversion by 3 points, clearly significant. The pre-set rule said do not ship, because cancellations crossed a 2% line, but that change was noise. So I recommend shipping it and watching cancellations for two weeks. Knowing when a rule and the evidence disagree is part of the job." |
| 2:40 | Page 1 | "Every number here is re-checked against the database by over 280 automated tests. The repository has the SQL, the dashboard and a two-page memo for leadership. Thanks for watching." |

## Checklist before you share it

- [ ] 3 minutes or less
- [ ] Every number you said matches the report (pause on page 1 and check)
- [ ] No notifications, personal tabs or file names in the frame
- [ ] Uploaded as Unlisted, link sent to Claude for the README

# Shipping & Delivery Performance — Results & Recommendations

**Data:** Brazilian E-Commerce Public Dataset by Olist (Kaggle
`olistbr/brazilian-ecommerce`), licence **CC BY-NC-SA 4.0** — attribute Olist;
non-commercial portfolio use. Real historical anonymised marketplace orders,
purchases 2016-09-04 → 2018-10-17. This is **not** a shipping company's
internal dataset and **not** any employer data. The carrier
is **not identified** in the data, so no carrier is named or blamed anywhere
in this project — "carrier transit" is a stage between timestamps.
All numbers are computed by `analysis.py` from `data/*.csv` and match
`outputs/summary.md` and the CSVs in `outputs/`. Nothing here is published.

**Base:** 96,470 delivered orders with a delivery date (of 99,441 orders;
2,963 non-delivered and 8 delivered-without-date orders are counted and
excluded from late KPIs, never silently dropped).
**Late** = delivered calendar date after the estimated delivery date.

---

## Findings

### 1. Headline: 6.77% late, and late means properly late
6,534 of 96,470 delivered orders were late (**6.77%**; on-time 93.23%).
Median delivery time is **10.22 days** (mean 12.56, P90 23.10, max 209.63).
Among late orders the median delay is **7.0 days** past the promise
(P90 22.0, max 188) — this is a severity problem, not a near-miss problem:
only 1,292 orders (1.34%) landed exactly on the promised day, while
1,555 (1.61%) were more than 14 days late.

### 2. Delay lives in carrier transit, secondarily in seller handling
Stage medians, late vs on-time: approval 0.02 vs 0.01 days, **seller
handling 3.05 vs 1.76 days**, **carrier transit 26.20 vs 6.95 days**.
Means tell the same story (transit 27.89 vs 7.98; handling 5.55 vs 2.60).

Attribution method (descriptive, not causal): for each late order, stage
excess = stage duration minus the on-time median for that stage, floored
at 0; shares are of total excess days across late orders. Result:
**transit 82.33%** of excess days (138,659.9 days; dominant stage in
5,418 late orders, 82.92%), **handling 15.73%** (26,493.7 days; dominant
in 1,041, 15.93%), approval 1.94% (dominant in 60, 0.92%).
Approval is a non-issue; transit is the main lever, handling the second.

### 3. Lateness is volatile by month — peak months break the system
By purchase month (delivered orders; months with ≥1,000 orders):
worst **2018-03 at 18.96% late** (1,328 of 7,003), then 2018-02 at 14.13%
(926 of 6,555) and 2017-11 at 12.40% (904 of 7,288). Best mature month is
2018-06 at 1.16% (71 of 6,096), but 2018-08 rebounds to 6.19% — the
improvement was not stable. In the worst months median transit stretches
to 9.88–11.02 days (vs 5.85 in 2018-06) and median buffer shrinks to
8–10 days (vs 19.0). The data does not say *why* (no carrier, weather, or
capacity fields), so no cause is claimed — but whatever breaks, breaks in
transit during specific months. (2016-11 has no delivered orders and
2018-09/10 purchases have none in this extract; the delivered trend
effectively ends 2018-08.)

### 4. Routes: SP→RJ alone is 17.6% of all late orders
Order grain, first item's seller; routes with ≥500 delivered orders.
Worst: **SP→RJ 14.12% late (1,152 of 8,158; +599.5 excess late orders vs
the overall rate)**, SP→CE 13.73% (133 of 969), SP→BA 12.87% (297 of
2,307), SP→ES 12.32% (180 of 1,461), PR→RJ 12.15% (117 of 963). Together
these five routes hold 1,879 late orders — 28.8% of all 6,534 late orders
on 13,858 orders. Best big routes: RS→SP 1.20%, MG→MG 2.49%, PR→PR 2.66%.
Smaller routes can be worse (SP→AL 23.92% on 255 orders — see
`outputs/route_lateness.csv`, routes ≥100 orders) but carry less volume.
**Same-state orders: 4.50% late** (1,563 of 34,701; median delivery 6.55
days) vs **cross-state 8.05%** (4,971 of 61,769; median 12.79 days) —
distance/state-crossing roughly doubles late risk and transit
(median transit 3.63 vs 9.17 days).

### 5. Sellers: repeat-late is concentrated, but not only a top-10 problem
Distinct (order, seller) grain, sellers with ≥50 delivered orders
(425 such sellers). The **top-10 repeat-late sellers account for 1,027 late
orders = 15.72% of all late orders**, yet their late rates are only
5.28–10.50% — they rank high largely through volume (930–1,819 delivered
orders each, all SP-based). It takes **98 sellers** to reach 50% of late
orders, so seller-by-seller action on a handful of names cannot fix the
headline rate. Handling outliers do exist inside the top 10: the #6 seller
by late orders has median handling of **10.98 days** (89 late of 973,
9.15%) vs 1.82 days overall — that profile is actionable in a way pure
volume is not. (Session 1's 17.7% top-10 share double-counted multi-item
orders; 15.72% is the distinct-pair figure — see summary reconciliation.)

### 6. Categories: furniture is slow; most categories cluster near average
Item grain, categories with ≥1,000 items. Highest late-item %:
**office_furniture 7.97%** (1,668 items; median delivery 19.02 days — by
far the slowest; mean freight BRL 40.20, freight share 20.47%), baby
7.68%, electronics 7.59% (freight share 35.85%, the highest of the big
categories), health_beauty 7.56%, watches_gifts 7.21%. Lowest:
luggage_accessories 4.18%, pet_shop 4.94%, housewares 5.00%. The spread
across big categories (4.18–7.97%) is real but narrower than the route
spread — category is a secondary lens, except bulky furniture.

### 7. Promises are heavily padded — and still missed
Median promise **23.23 days** vs median actual **10.22 days**; median
buffer **+12.0 days early** (P10 +2.0, P90 +22.0). 36.22% of orders
arrive more than 14 days early; 73.91% arrive 8+ days early. **Zero of the
27 routes with ≥500 orders has a median promise below its median actual
delivery** — the tightest, SP→ES, still pads by +10.53 days (SP→SP
+10.56, SP→RJ +11.57, SP→BA +11.61). So lateness is not caused by
systematically unrealistic promises at route level; it is caused by a
long transit tail (late median transit 26.20 days) bursting through a
generous buffer. Blanket promise extension would hide, not fix, that tail.

### 8. Freight signals difficulty; it does not buy punctuality here
Delivered-order freight totals BRL 2,198,145.90. Mean freight is higher
for late orders (BRL 25.25 vs 22.61 on-time; medians 18.23 vs 17.06),
and late % rises across freight quartiles: Q1 (cheapest) **4.40%** → Q2
7.00% → Q3 7.73% → Q4 (most expensive) **7.96%**, with median transit
rising 3.33 → 9.12 days. Spearman correlation of order freight with
transit is ρ = 0.407 (with delivery time 0.382). Read this as freight
pricing distance/difficulty (cross-state mean freight BRL 26.91 vs
same-state 15.45), not as evidence that spending more on freight causes
or prevents lateness — no service-level field exists in the data.

### 9. Late orders score far worse — association, not proven causation
99.33% of delivered orders have a review (earliest review per order;
551 duplicate review rows dropped). Late vs on-time: mean score
**2.27 vs 4.29** (difference −2.02, 95% CI −2.06 to −1.98), median 1 vs 5,
**1-star 53.71% vs 6.61%** (difference +47.10 pp, Newcombe 95% CI
+45.86 to +48.33), 5-star 16.58% vs 62.28% (−45.70 pp, CI −46.65 to
−44.72). Mann-Whitney U = 103,466,343, p < 0.001, Cliff's delta = −0.637
(a large effect). Denominators are reviewed orders (late 6,381; on-time
89,443) — Session 1 divided by all delivered orders, hence its 52.5%
1-star figure. This is a strong **association**; the data cannot prove
lateness alone caused the scores (product/seller quality may correlate),
so the project never claims causation.

### 10. Data-quality caveats that bound every claim
1,350 delivered orders have negative handling duration and 23 negative
transit (timestamp logic issues in the source); 14 delivered orders lack
an approval timestamp and 1 lacks carrier handover; 1,275 delivered
orders are multi-seller (route uses first item's seller); 775 orders
overall have no items. Stage medians are robust to these, but any
order-level operational use would need timestamp capture fixed first.

---

## Improvement scenarios (ESTIMATES — mechanical, assumptions stated)

From `outputs/scenarios.csv`. Each scenario re-dates deliveries or applies
expected values under its stated assumption; they **overlap and must not
be added together** (scenario E shows the combined effect is less than
the sum). These are estimates of mechanical headroom, not forecasts.

| Scenario | Assumption | Late % after (est.) | Late orders avoided (est.) |
|---|---|---|---|
| A. Transit capped at on-time P90 | Every transit capped at 15.26 days; delivery shifts earlier by the excess | **2.24%** | 4,369.0 |
| B. Seller handling SLA 2 days | Every handling capped at 2.0 days | **5.13%** | 1,581.0 |
| B′. Seller handling SLA 3 days | Every handling capped at 3.0 days | 5.38% | 1,346.0 |
| C. Top-5 worst big routes → overall rate | SP→RJ/CE/BA/ES, PR→RJ each improve to 6.77% | **5.80%** | 940.2 |
| D. Top-10 repeat-late sellers → overall rate | Each improves to 6.77% (pair grain) | 6.65% | 121.5 |
| E. A + B combined | Transit cap and 2-day handling SLA together | **0.70%** | 5,858.0 |

Reading: the transit tail (A) holds roughly 2.8× the headroom of a
2-day handling SLA (B) and 4.6× the top-5-route fix (C); fixing only the
top-10 sellers (D) barely moves the headline (−0.13 pp) because their
rates are near average — volume, not deviance.

---

## Recommendations (each carries its computed number)

1. **Attack the transit tail on SP→RJ first, then the other top-5 routes.**
   SP→RJ is 14.12% late on 8,158 orders (+599.5 excess late orders);
   bringing the top-5 big routes to the overall 6.77% is an estimated
   940.2 fewer late orders (late % 6.77 → 5.80, scenario C, estimate).
   Since the carrier is unidentified in this data, the operational form
   is route-level: capacity/service review for SP-origin cross-state
   lanes, especially into RJ (SP→RJ 14.12%, PR→RJ 12.15%, MG→RJ 8.29%).
2. **Set a transit-tail alert, not just a late-% target.** Transit is
   82.33% of late-order excess days and late median transit is 26.20 days
   vs 6.95 on-time; capping transit at the on-time P90 of 15.26 days is
   an estimated 4,369.0 fewer late orders (→ 2.24%, scenario A, estimate).
   Track P90 transit by route weekly; an order in transit past ~15 days
   is the intervention trigger, before it crosses the promise.
3. **Impose a 2-day seller handling SLA with outlier enforcement.**
   Handling is 15.73% of excess days; a 2.0-day cap is an estimated
   1,581.0 fewer late orders (→ 5.13%, scenario B, estimate). Enforce by
   handling distribution, not late count alone: e.g. the #7 repeat-late
   seller's median handling is 10.98 days vs 1.82 overall.
4. **Do not build the plan around the top-10 sellers.** They hold 15.72%
   of late orders but improving all ten to the overall rate is only an
   estimated 121.5 fewer late orders (−0.13 pp, scenario D, estimate),
   and 98 sellers are needed to cover 50% of lateness. Seller action
   should be systemic (SLA in #3, handling dashboards for the 425 sellers
   with ≥50 orders), with named follow-up only for handling outliers.
5. **Keep promises honest; recalibrate by route instead of padding more.**
   Median buffer is already +12.0 days and 0 of 27 big routes promise
   below their typical actual (tightest pad +10.53 days, SP→ES), while
   36.22% of orders arrive >14 days early. Test tighter, route-specific
   promises (e.g. toward SP→SP's actual median 6.55 days vs 17.11-day
   median promise) for conversion, and spend the saved buffer on
   proactive delay warnings for the transit tail in #2 — do not extend
   promises to mask the 6.77% late rate.
6. **Plan peak-month contingency around the observed break pattern.**
   Late % hit 18.96% in 2018-03, 14.13% in 2018-02 and 12.40% in 2017-11
   vs 1.16% in the best mature month, with median transit stretching to
   9.88–11.02 days in those months. Pre-book route capacity and seller
   handling cover for peak windows; trigger contingency when weekly P90
   transit approaches the 15.26-day on-time P90 benchmark. (Cause of the
   spikes is not in the data — investigate before attributing.)
7. **Treat bulky/slow categories as a separate fulfilment problem.**
   office_furniture is 7.97% late with 19.02-day median delivery and
   BRL 40.20 mean freight; baby (7.68%) and electronics (7.59%, freight
   share 35.85%) follow. Category-specific handling/promise rules for
   furniture-sized items beat a single marketplace-wide promise.
8. **Use freight as a risk flag, not a punctuality lever.** The most
   expensive freight quartile is 7.96% late vs 4.40% for the cheapest
   (ρ = 0.407 freight vs transit). Flag high-freight cross-state orders
   (cross-state 8.05% late, mean freight BRL 26.91) for earlier tracking
   checks; any premium-service spend should be A/B tested on SP→RJ-type
   lanes, since this data contains no service-level field to prove it
   would help.
9. **Run service recovery on orders that cross the promise date.**
   Late orders average 2.27 stars with 53.71% 1-star vs 4.29 and 6.61%
   on-time (+47.10 pp, 95% CI +45.86 to +48.33; association, not proven
   causation). A proactive message + remedy at promise-crossing targets
   the 6,534-order late population (6,381 reviewed) where dissatisfaction
   concentrates; measure score recovery before claiming impact.
10. **Fix timestamp capture before operationalising stage KPIs.**
    1,350 negative handling durations, 23 negative transit, 14 missing
    approvals and 1 missing carrier handover in the delivered base, plus
    1,275 multi-seller orders needing an explicit route rule. Stage
    medians (handling 1.82, transit 7.10 days overall) are safe for
    reporting; order-level SLA penalties are not, until capture is clean.

---

## Honesty & licence note
Real historical marketplace data by **Olist**, CC BY-NC-SA 4.0 (attribute
Olist; non-commercial use). Carrier not identified — no invented carrier
names, no blame assigned to any company. No employer or other
employer data. Review impact is association, not causation. Scenarios are
labelled estimates under stated mechanical assumptions, not forecasts,
and overlap. Seller IDs are the dataset's anonymised hashes. Nothing in
this project is published; GitHub/LinkedIn release needs Ahmed's approval
of the exact text and media first.

# Power BI Build Guide — Shipping & Delivery Performance (Olist real data)

> **Status: no `.pbix` was built in this session, and the Tabular Editor
> script (`create-measures-tabular-editor.cs`) was NOT executed in Power BI.**
> This guide + `dax-measures.csv` (46 measures) + the script are the build
> pack; Ahmed builds/reviews the file himself before anything is shared.
>
> Source: Brazilian E-Commerce Public Dataset by Olist
> (Kaggle `olistbr/brazilian-ecommerce`), **CC BY-NC-SA 4.0** — attribute
> Olist on every page (footer text in §6). Real historical anonymised
> marketplace data; the carrier is not identified — never label transit
> with a carrier name.

Definitions match `../analysis.py` exactly: base = delivered orders with a
customer-delivery date (96,470); late = delivered **calendar** date after
estimated date (6,534 = 6.77%); stages are fractional days
(approval / seller handling / carrier transit).

---

## 1. Star schema

### FactOrders — 1 row per order (all 99,441 orders, every status)
| Column | Type | Notes |
|---|---|---|
| OrderID | text (key) | degenerate, hide from report |
| CustomerID | text (FK → DimCustomer) | |
| SellerID_FirstItem | text (FK → DimSeller) | seller of lowest `order_item_id`; route grain |
| RouteKey | text (FK → DimRoute) | e.g. `SP->RJ`; blank if no items |
| PurchaseDateKey / EstimatedDateKey / DeliveredDateKey | date (FK → DimDate) | purchase = active relationship |
| OrderStatus | text | delivered / shipped / canceled / … |
| IsDeliveredStatus | 0/1 | status = delivered |
| IsDeliveredWithDate | 0/1 | delivered AND delivery date present — KPI base |
| IsLate | 0/1 | delivered date > estimated date (calendar); 0 if not in base |
| DelayDays / BufferDays | whole days | BufferDays = −DelayDays |
| DeliveryDays / ApprovalDays / HandlingDays / TransitDays / PromiseDays | decimal | fractional days from timestamps; blanks where a timestamp is missing; negatives kept as-is (source logic issues) |
| ItemCount / SellerCount | whole | from order items; blank/0 if no items |
| OrderPriceBRL / OrderFreightBRL | decimal | sums over the order's items |
| ReviewScore | whole, blank if none | earliest review per order |
| IsReviewed / IsOneStar / IsFiveStar | 0/1 | IsReviewed only within delivered base |

### FactOrderItems — 1 row per item (112,650 rows)
OrderID (degenerate), OrderItemID, ProductID, SellerID (FK → DimSeller),
CategoryKey (FK → DimCategory), PriceBRL, FreightBRL,
FreightSharePct = freight / (price + freight),
IsDeliveredItem (0/1), IsLateItem (0/1, inherits the order's late flag).
No fact-to-fact relationship to FactOrders — category pages use this fact
directly; do not enable bidirectional filtering to force a join.

### FactOrderSeller — 1 row per distinct (order, seller) pair, delivered base
OrderID, SellerID (FK → DimSeller), IsDeliveredWithDate (always 1 here),
IsLate. This fact exists so the seller Pareto page matches `analysis.py`
(distinct order–seller grain), instead of double-counting multi-item orders.

### Dimensions
- **DimDate** — one row per calendar date 2016-09-01 → 2018-10-31:
  DateKey, Date, Year, MonthNumber, YearMonth (`2018-03`), MonthName,
  Quarter. Mark as date table. For estimated/delivered-date analysis either
  use `USERELATIONSHIP` measures or duplicate as DimDateEstimated /
  DimDateDelivered (simpler for a portfolio build — recommended).
- **DimSeller** — SellerID, SellerState, SellerCity (3,095 sellers).
- **DimCustomer** — CustomerID, CustomerUniqueID, CustomerState, CustomerCity.
- **DimCategory** — CategoryKey (Portuguese name), CategoryEN (English
  translation; `unknown / not translated` where missing).
- **DimRoute** — RouteKey (`SP->RJ`), SellerState, CustomerState,
  SameState (TRUE/FALSE). Build from distinct FactOrders routes.

### Relationships (all single-direction, dimension → fact)
DimDate[DateKey] → FactOrders[PurchaseDateKey] (active);
DimDate copies → Estimated/Delivered keys (or inactive + USERELATIONSHIP);
DimCustomer → FactOrders; DimSeller → FactOrders[SellerID_FirstItem],
FactOrderItems, FactOrderSeller; DimRoute → FactOrders;
DimCategory → FactOrderItems.

## 2. Load steps (Power Query)
1. Get Data → Text/CSV for each file in `../data/` (orders, order_items,
   customers, sellers, products, order_reviews, category translation).
   If `data/` is empty: unzip `../session-1-data.zip` or run
   `python ../download_data.py` first. Geolocation is not used.
2. Set timestamp columns to DateTime; keep IDs as text.
3. Build FactOrders: start from orders; merge first-item seller
   (sort items by order_id, order_item_id → remove duplicates on order_id),
   item aggregates (count items, distinct sellers, sum price/freight),
   customer state, seller state → RouteKey; merge earliest review per order
   (sort reviews by order_id, review_creation_date → remove duplicates).
4. Add the flag/duration columns from §1 (custom columns; durations =
   `Duration.TotalDays(end - start)`; DelayDays from `Date.From(...)`
   difference so it is whole calendar days).
5. Build FactOrderItems (items + product category + translation + order
   late flag), FactOrderSeller (distinct order/seller among delivered
   base), and the dimensions; disable load on raw staging queries.
6. Create relationships (§1), mark DimDate as date table, hide keys and
   0/1 flag columns from report view (measures expose them).

## 3. Measures
`dax-measures.csv` holds 46 measures (name, display folder, DAX, format)
matching the analysis definitions. Two ways to create them:
- **Tabular Editor:** open the .pbix in Power BI Desktop → External Tools →
  Tabular Editor → Advanced Scripting → paste
  `create-measures-tabular-editor.cs` → run → save back. The script
  creates/updates measures on FactOrders; it is idempotent.
  *(Not executed in this session — first run is Ahmed's, with review.)*
- **Manual:** New measure per CSV row, set display folder + format string.

Note: median/P90 measures use `MEDIANX` / `PERCENTILEX.INC` over the
delivered base, so slicers (month, route, state) work; late/on-time splits
use `CALCULATE` on `IsLate`. Review 1-star/5-star % use **reviewed**
orders as denominator (late 1-star = 53.71%), matching `analysis.py`.

## 4. Page map
1. **Executive** — cards: Delivered Orders, Late %, On-Time %, Median/P90
   Delivery Days, Median Delay (Late Only); monthly Late % line
   (DimDate YearMonth, filter delivered ≥1,000/month note); late vs on-time
   donut. Slicers: YearMonth, CustomerState.
2. **Where delay sits (stages)** — median Approval/Handling/Transit for
   late vs on-time (clustered bars); stage means; textbox with the
   excess-attribution result from `outputs/summary.md`
   (transit 82.33% of excess days, handling 15.73%, approval 1.94% —
   descriptive, method stated on-page).
3. **Routes & promise** — route table (≥500 orders filter): Delivered,
   Late %, Median Transit, Median Buffer, Excess Late Orders vs Overall;
   Same-State vs Cross-State Late % cards; scatter Median Promise vs
   Median Delivery by route with equality line (all big routes sit above
   it — promises are padded, tightest SP->ES at +10.53 days).
4. **Sellers & categories** — seller Pareto table from FactOrderSeller
   (filter ≥50 delivered pairs): Seller Late Orders, Late %,
   Share of All Late Orders % (running total visual optional);
   category table from FactOrderItems (≥1,000 items): Late Item %,
   mean freight, freight share.
5. **Customer impact & freight** — Avg Review / 1-Star % / 5-Star % late
   vs on-time (labelled "association, not causation"); freight quartile
   late % (add a FreightQuartile column in Power Query or use bins);
   mean freight late vs on-time.
6. **Data quality & definitions** — status counts (All / Non-Delivered
   Orders), missing/negative timestamp counts from summary.md, grain and
   late definition, licence/attribution, scenario table pasted from
   `outputs/scenarios.csv` labelled **ESTIMATES**.

## 5. Validation checklist (must match `outputs/summary.md` exactly)
- Delivered Orders = 96,470 · Late Orders = 6,534 · Late % = 6.77%
- Median Delivery Days = 10.22 · P90 = 23.10 · Median Delay (Late) = 7.0
- Median Handling late/on-time = 3.05 / 1.76 · Median Transit = 26.20 / 6.95
- Median Promise = 23.23 · Median Buffer = 12.0
- Same-State Late % = 4.50% · Cross-State = 8.05%
- SP->RJ: 8,158 orders, 14.12% late, excess +599.5
- Avg Review late/on-time = 2.27 / 4.29 · 1-Star % late = 53.71%
- Total Freight (delivered) = BRL 2,198,145.90

## 6. Footer / honesty text for every page
"Real historical marketplace data: Brazilian E-Commerce Public Dataset by
Olist (CC BY-NC-SA 4.0). Carrier not identified in the data. Late =
delivered after estimated date, delivered orders only. Review gap is an
association, not proven causation. Scenarios are estimates."

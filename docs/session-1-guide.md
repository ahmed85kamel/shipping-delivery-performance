# Session 1 Guide — Shipping & Delivery Performance (Olist real data)

## Source & licence
- **Brazilian E-Commerce Public Dataset by Olist**, Kaggle `olistbr/brazilian-ecommerce`, licence **CC BY-NC-SA 4.0** (attribute Olist; non-commercial portfolio use).
- Downloaded 2026-12-29 from Kaggle's public endpoint: `https://www.kaggle.com/api/v1/datasets/download/olistbr/brazilian-ecommerce` (script: `download_data.py`).
- Real anonymised marketplace orders, purchases 2016-09-04 → 2018-10-17. Not a shipping company's internal data; the carrier is not identified.

## Tables (actual row counts)
| Table | Rows |
|---|---|
| orders | 99,441 |
| order_items | 112,650 |
| customers | 99,441 |
| sellers | 3,095 |
| products | 32,951 |
| order_payments | 103,886 |
| order_reviews | 99,224 |
| geolocation | 1,000,163 (excluded from zip; re-download via script) |
| product_category_name_translation | 71 |

## Audit findings (computed from the data, `data_audit.py`)
- Order status: delivered 96,478 (97.0%), shipped 1,107, canceled 625, unavailable 609, invoiced 314, processing 301, created 5, approved 2.
- Delivered with a customer-delivery date: **96,470**. **Late: 6,534 = 6.77%** (delivered after estimated date).
- Delivery time: median **10.2 days**, mean 12.6, P90 23.1, max 209.6 (outlier tail).
- Late severity: median delay **7 days**, P90 22 days, max 188.
- Stage split (means): approval 0.43d, **seller handling 2.80d** (median 1.82), **carrier transit 9.33d** (median 7.10).
- Late vs on-time medians: handling 3.05 vs 1.76 days; **transit 26.2 vs 6.9 days** — lateness lives mostly in transit.
- Promise: median promise 23.2 days vs median actual 10.2; median buffer **+12 days early** — promises are heavily padded, yet 6.77% still miss.
- Review impact (99.3% of delivered orders reviewed): late avg **2.27** vs on-time **4.29**; 1-star 52.5% vs 6.6%; 5-star 16.2% vs 61.9%. Association, not proven causation.
- Worst big routes (≥500 orders): SP→RJ 14.1% late (8,158 orders), SP→CE 13.7%, SP→BA 12.9%, SP→ES 12.3%. Same-state orders 4.5% late vs cross-state 8.0%.
- Seller concentration: top-10 repeat-late sellers (≥50 delivered orders) account for **17.7% of all late orders**.
- Quality issues: no duplicate order_ids; 775 orders have no items; 1,278 multi-seller orders; missing timestamps concentrate in non-delivered statuses (expected); date-logic violations are tiny but real — 166 carrier-handover before purchase, 23 customer-delivery before carrier-handover, 0 delivery before purchase. Geolocation has 261,831 duplicate rows.
- Freight: total BRL 2,251,910 on items; mean freight BRL 19.99/item.

## Load into PostgreSQL
```sql
CREATE TABLE orders (order_id text, customer_id text, order_status text,
  order_purchase_timestamp timestamp, order_approved_at timestamp,
  order_delivered_carrier_date timestamp, order_delivered_customer_date timestamp,
  order_estimated_delivery_date timestamp);
-- create the other tables the same way from CSV headers, then:
\copy orders FROM 'data/olist_orders_dataset.csv' CSV HEADER
\copy order_items FROM 'data/olist_order_items_dataset.csv' CSV HEADER
\copy customers FROM 'data/olist_customers_dataset.csv' CSV HEADER
\copy sellers FROM 'data/olist_sellers_dataset.csv' CSV HEADER
\copy order_reviews FROM 'data/olist_order_reviews_dataset.csv' CSV HEADER
```
Then run `analysis-queries.sql` (Q1 quality → Q7 reviews).

## Your 30–45 minute task
1. Run `python download_data.py` (or unzip `session-1-data.zip`) and confirm the row counts above.
2. Load orders/items/customers/sellers/reviews into PostgreSQL and run Q1–Q3; check late % = 6.77 and the handling/transit medians.
3. Run Q4 (routes) and Q7 (reviews). Write down: which stage would you fix first, and what number convinced you?

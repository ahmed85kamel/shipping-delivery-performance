# Shipping & Delivery Performance — Where Does Late Delivery Actually Happen?

A Data Analyst case study on **real public data**: the Brazilian E-Commerce Public Dataset by Olist (~100k anonymised marketplace orders, 2016–2018). Orders arrive late and customers blame "shipping" — this project decomposes delivery time stage by stage (approval → seller handling → carrier transit) and prices the customer impact.

![Dashboard fallback](assets/dashboard-preview.svg)

## Key findings (computed from the data)
- 96,470 delivered orders; **6.77% late** despite heavily padded promises (median promise 23.2d vs median actual 10.2d, buffer +12 days).
- Lateness lives in **carrier transit**: late vs on-time transit medians 26.2 vs 6.9 days; transit accounts for **82.33%** of excess delay days, seller handling 15.73%.
- Worst big route SP→RJ at **14.12%** late; same-state 4.50% vs cross-state 8.05%.
- Late orders average review **2.27 vs 4.29** on-time; 53.71% one-star vs 6.61% (association, not proven causation).
- Scenarios (estimates): capping transit at on-time P90 → 2.24% late; 2-day handling SLA → 5.13%; combined → 0.70%.

## How to run
```bash
pip install -r requirements.txt
python download_data.py   # fetches Olist CSVs into data/
python analysis.py        # writes outputs/
```
SQL: `analysis-queries.sql` (PostgreSQL). Power BI: `powerbi/` build guide, 46 DAX measures, Tabular Editor script (PBIX not included; script not executed in Power BI). Interactive dashboard: open `dashboard.html`.

## Data, licence & honesty
Source: Brazilian E-Commerce Public Dataset by **Olist** (Kaggle `olistbr/brazilian-ecommerce`), licence **CC BY-NC-SA 4.0** — attributed here, non-commercial portfolio use. This is real historical marketplace data, not a shipping company's internal dataset and not the author's employer data; the carrier is not identified in the data, so no carrier is named or blamed. Review-score impact is association; improvement scenarios are labelled estimates with stated assumptions.

## Skills demonstrated
SQL (PostgreSQL) · Python (pandas, scipy statistical testing) · data modelling (star schema) · Power BI / DAX · dashboard design · business recommendations with quantified impact.

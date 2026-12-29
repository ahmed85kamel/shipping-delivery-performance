# Shipping & Delivery Performance — Project Brief

## One-sentence problem
Orders arrive late and customers blame "shipping", but management does not know whether the delay sits with seller handling, carrier transit, distance, or an unrealistic delivery promise — this project decomposes real delivery time stage by stage and prices the customer impact.

## Data (real, public)
- Source: Brazilian E-Commerce Public Dataset by Olist (Kaggle: olistbr/brazilian-ecommerce), ~100k anonymised real orders, Sep 2016–Oct 2018.
- Licence: CC BY-NC-SA 4.0 — attribute Olist as source everywhere; non-commercial portfolio use.
- Tables: orders (purchase/approved/carrier handover/customer delivery/estimated delivery timestamps, status), order items (price, freight, seller, product), customers, sellers, products + category translation, payments, reviews, geolocation.
- Honesty: real historical marketplace data, not a shipping company internal dataset, not Ahmed's employer data. Label exactly that.

## Primary metrics
- On-time delivery % (delivered on/before estimated date) and late % — headline.
- Delivery time days (purchase → customer), split into:
  - Seller handling days (approved → carrier handover)
  - Carrier transit days (carrier handover → customer delivery)
- Promise buffer days (estimated − actual): how padded promises are.
- Late impact: review score for late vs on-time orders.
- Freight value and freight % of order value by route/category.

## Business questions
1. How late are we, and how severe (median/P90 delay days, not just %)?
2. Where does delay happen: seller handling or carrier transit? Share of late orders attributable to each stage.
3. Which routes (seller state → customer state) and distances drive lateness?
4. Which sellers/categories repeat-late, and are they volume-significant (Pareto)?
5. Are promises realistic? Buffer distribution; routes where promise < typical transit.
6. What does lateness cost in customer satisfaction (review score gap, 1-star share)?
7. What should operations fix first: seller SLA, carrier/route, or promise setting? Quantified expected late-% reduction per lever (scenario, labelled as estimate).

## Method / deliverables
- Session 1: download + data-quality audit (missing timestamps by status, duplicates, date logic, outliers) + SQL stage-decomposition queries.
- Session 2: Python analysis (distributions, route/seller Pareto, statistical test late vs review, distance effect).
- Session 3: star schema + Power BI build guide + DAX measures CSV + Tabular Editor script.
- Session 4: interactive dashboard (new visual identity, different from FMCG/Marketing/LahzaPay/Portfolio), results & recommendations, GitHub package + LinkedIn post draft for approval.
- English project (like Marketing) unless Ahmed says otherwise.

## Guardrails
- Delivered orders only for late/on-time; cancelled/unavailable analysed separately, never silently dropped without a count.
- Multi-item/multi-seller orders handled explicitly (order grain vs item grain stated).
- No invented carrier names; carrier is not identified in Olist data — say "carrier transit stage", never blame a named company.
- Review-score impact is association, not proven causation; wording stays honest.
- Nothing published before Ahmed reviews exact text/media.

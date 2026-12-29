-- Shipping & Delivery Performance — Olist real public data
-- Source: Brazilian E-Commerce Public Dataset by Olist (Kaggle olistbr/brazilian-ecommerce), CC BY-NC-SA 4.0.
-- Grain: orders = 1 row/order; order_items = 1 row/item (multi-item & multi-seller orders exist).
-- Late definition: delivered calendar date AFTER estimated delivery date. Delivered orders only for late KPIs.
-- Stage split: seller handling = approved -> carrier handover; carrier transit = carrier handover -> customer.
-- Carrier is not identified in the data: never attribute transit to a named company.

-- Q1: data-quality checks
SELECT order_status, COUNT(*) AS orders,
       COUNT(*) FILTER (WHERE order_approved_at IS NULL) AS missing_approved,
       COUNT(*) FILTER (WHERE order_delivered_carrier_date IS NULL) AS missing_carrier,
       COUNT(*) FILTER (WHERE order_delivered_customer_date IS NULL) AS missing_customer_delivery
FROM orders GROUP BY order_status ORDER BY orders DESC;

SELECT COUNT(*) AS orders,
       COUNT(*) FILTER (WHERE order_delivered_customer_date < order_purchase_timestamp) AS delivery_before_purchase,
       COUNT(*) FILTER (WHERE order_delivered_carrier_date < order_purchase_timestamp) AS carrier_before_purchase,
       COUNT(*) FILTER (WHERE order_delivered_customer_date < order_delivered_carrier_date) AS customer_before_carrier
FROM orders;

-- Q2: headline on-time / late KPIs (delivered orders with a delivery date)
WITH d AS (
  SELECT *, (order_delivered_customer_date::date - order_estimated_delivery_date::date) AS delay_days,
         EXTRACT(EPOCH FROM (order_delivered_customer_date - order_purchase_timestamp))/86400.0 AS delivery_days
  FROM orders WHERE order_status='delivered' AND order_delivered_customer_date IS NOT NULL)
SELECT COUNT(*) AS delivered_orders,
       COUNT(*) FILTER (WHERE delay_days > 0) AS late_orders,
       ROUND(100.0*AVG((delay_days > 0)::int),2) AS late_pct,
       ROUND(percentile_cont(0.5) WITHIN GROUP (ORDER BY delivery_days)::numeric,2) AS median_delivery_days,
       ROUND(percentile_cont(0.9) WITHIN GROUP (ORDER BY delivery_days)::numeric,2) AS p90_delivery_days,
       percentile_cont(0.5) WITHIN GROUP (ORDER BY delay_days) FILTER (WHERE delay_days > 0) AS median_delay_days_late_only
FROM d;

-- Q3: stage decomposition — where does time (and lateness) sit?
WITH d AS (
  SELECT (order_delivered_customer_date::date > order_estimated_delivery_date::date) AS is_late,
         EXTRACT(EPOCH FROM (order_approved_at - order_purchase_timestamp))/86400.0 AS approval_days,
         EXTRACT(EPOCH FROM (order_delivered_carrier_date - order_approved_at))/86400.0 AS handling_days,
         EXTRACT(EPOCH FROM (order_delivered_customer_date - order_delivered_carrier_date))/86400.0 AS transit_days
  FROM orders WHERE order_status='delivered' AND order_delivered_customer_date IS NOT NULL)
SELECT is_late, COUNT(*) AS orders,
       ROUND(AVG(approval_days)::numeric,2) AS avg_approval_days,
       ROUND(AVG(handling_days)::numeric,2) AS avg_handling_days,
       ROUND(AVG(transit_days)::numeric,2) AS avg_transit_days,
       ROUND(percentile_cont(0.5) WITHIN GROUP (ORDER BY handling_days)::numeric,2) AS median_handling_days,
       ROUND(percentile_cont(0.5) WITHIN GROUP (ORDER BY transit_days)::numeric,2) AS median_transit_days
FROM d GROUP BY is_late ORDER BY is_late;

-- Q4: route lateness (seller state -> customer state).
-- Order grain: first item's seller represents the order (1,278 multi-seller orders noted in audit).
WITH first_item AS (
  SELECT DISTINCT ON (order_id) order_id, seller_id FROM order_items ORDER BY order_id, order_item_id),
d AS (
  SELECT o.order_id, s.seller_state, c.customer_state,
         (o.order_delivered_customer_date::date > o.order_estimated_delivery_date::date) AS is_late,
         EXTRACT(EPOCH FROM (o.order_delivered_customer_date - o.order_purchase_timestamp))/86400.0 AS delivery_days
  FROM orders o
  JOIN first_item f ON f.order_id=o.order_id
  JOIN sellers s ON s.seller_id=f.seller_id
  JOIN customers c ON c.customer_id=o.customer_id
  WHERE o.order_status='delivered' AND o.order_delivered_customer_date IS NOT NULL)
SELECT seller_state, customer_state, COUNT(*) AS orders,
       ROUND(100.0*AVG(is_late::int),2) AS late_pct,
       ROUND(percentile_cont(0.5) WITHIN GROUP (ORDER BY delivery_days)::numeric,2) AS median_delivery_days
FROM d GROUP BY seller_state, customer_state
HAVING COUNT(*) >= 500 ORDER BY late_pct DESC;

-- Q5: seller repeat-late Pareto (sellers with >=50 delivered orders; item rows joined to order outcome)
WITH d AS (SELECT order_id, (order_delivered_customer_date::date > order_estimated_delivery_date::date) AS is_late
           FROM orders WHERE order_status='delivered' AND order_delivered_customer_date IS NOT NULL),
seller_orders AS (
  SELECT i.seller_id, COUNT(DISTINCT i.order_id) AS delivered_orders,
         COUNT(DISTINCT i.order_id) FILTER (WHERE d.is_late) AS late_orders
  FROM order_items i JOIN d ON d.order_id=i.order_id GROUP BY i.seller_id)
SELECT seller_id, delivered_orders, late_orders,
       ROUND(100.0*late_orders/delivered_orders,2) AS late_pct,
       SUM(late_orders) OVER (ORDER BY late_orders DESC) AS cumulative_late_orders,
       ROUND(100.0*SUM(late_orders) OVER (ORDER BY late_orders DESC)/SUM(late_orders) OVER (),2) AS cumulative_late_share_pct
FROM seller_orders WHERE delivered_orders >= 50 ORDER BY late_orders DESC LIMIT 25;

-- Q6: promise buffer — are promises padded or unrealistic?
WITH d AS (
  SELECT (order_estimated_delivery_date::date - order_delivered_customer_date::date) AS buffer_days,
         EXTRACT(EPOCH FROM (order_estimated_delivery_date - order_purchase_timestamp))/86400.0 AS promise_days
  FROM orders WHERE order_status='delivered' AND order_delivered_customer_date IS NOT NULL)
SELECT ROUND(percentile_cont(0.5) WITHIN GROUP (ORDER BY promise_days)::numeric,2) AS median_promise_days,
       percentile_cont(0.5) WITHIN GROUP (ORDER BY buffer_days) AS median_buffer_days,
       ROUND(100.0*AVG((buffer_days >= 7)::int),2) AS pct_delivered_7plus_days_early,
       ROUND(100.0*AVG((buffer_days < 0)::int),2) AS pct_late
FROM d;

-- Q7: late vs review score (association, not proven causation; 1 review/order, deduped)
WITH d AS (SELECT order_id, (order_delivered_customer_date::date > order_estimated_delivery_date::date) AS is_late
           FROM orders WHERE order_status='delivered' AND order_delivered_customer_date IS NOT NULL),
r AS (SELECT DISTINCT ON (order_id) order_id, review_score FROM order_reviews ORDER BY order_id, review_creation_date)
SELECT d.is_late, COUNT(*) AS reviewed_orders,
       ROUND(AVG(r.review_score)::numeric,2) AS avg_review_score,
       ROUND(100.0*AVG((r.review_score=1)::int),2) AS one_star_pct,
       ROUND(100.0*AVG((r.review_score=5)::int),2) AS five_star_pct
FROM d JOIN r ON r.order_id=d.order_id GROUP BY d.is_late ORDER BY d.is_late;

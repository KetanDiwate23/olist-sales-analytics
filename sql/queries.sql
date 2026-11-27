-- Tables (loaded from data/processed by src/run_sql.py):
--   fact_orders, fact_order_items, dim_customer, dim_product, dim_seller, dim_date
-- Revenue = SUM(price) for orders that are not canceled or unavailable.

-- name: 1. Monthly revenue with month-over-month growth (window function LAG)
WITH monthly AS (
    SELECT substr(o.purchase_date, 1, 7) AS year_month,
           ROUND(SUM(i.price), 0)        AS revenue,
           COUNT(DISTINCT o.order_id)    AS orders
    FROM fact_order_items i
    JOIN fact_orders o ON o.order_id = i.order_id
    WHERE o.order_status NOT IN ('canceled', 'unavailable')
    GROUP BY year_month
)
SELECT year_month, revenue, orders,
       ROUND((revenue * 1.0 / LAG(revenue) OVER (ORDER BY year_month) - 1) * 100, 1) AS mom_growth_pct
FROM monthly
WHERE year_month BETWEEN '2017-01' AND '2018-08'
ORDER BY year_month;

-- name: 2. Top 10 product categories with revenue share (RANK and SUM OVER)
WITH cat AS (
    SELECT p.category, SUM(i.price) AS revenue
    FROM fact_order_items i
    JOIN fact_orders  o ON o.order_id   = i.order_id
    JOIN dim_product  p ON p.product_id = i.product_id
    WHERE o.order_status NOT IN ('canceled', 'unavailable')
    GROUP BY p.category
)
SELECT RANK() OVER (ORDER BY revenue DESC)              AS rnk,
       category,
       ROUND(revenue, 0)                                AS revenue,
       ROUND(revenue * 100.0 / SUM(revenue) OVER (), 1) AS share_pct
FROM cat
ORDER BY rnk
LIMIT 10;

-- name: 3. Revenue and average delivery time by customer state (top 8 states)
-- Delivery time is averaged per order (orders table), revenue per item, so orders
-- with several items are not counted several times in the average.
WITH rev AS (
    SELECT c.state,
           SUM(i.price)               AS revenue,
           COUNT(DISTINCT o.order_id) AS orders
    FROM fact_order_items i
    JOIN fact_orders  o ON o.order_id    = i.order_id
    JOIN dim_customer c ON c.customer_id = o.customer_id
    WHERE o.is_valid_sale = 1
    GROUP BY c.state
),
dlv AS (
    SELECT c.state, ROUND(AVG(o.delivery_days), 1) AS avg_delivery_days
    FROM fact_orders o
    JOIN dim_customer c ON c.customer_id = o.customer_id
    WHERE o.is_delivered = 1
    GROUP BY c.state
)
SELECT rev.state, ROUND(rev.revenue, 0) AS revenue, rev.orders, dlv.avg_delivery_days
FROM rev JOIN dlv ON dlv.state = rev.state
ORDER BY rev.revenue DESC
LIMIT 8;

-- name: 4. On-time vs late deliveries: volume, average review and 1-star share
SELECT CASE WHEN is_late = 1 THEN 'Late' ELSE 'On time' END AS delivery,
       COUNT(*)                                              AS orders,
       ROUND(AVG(review_score), 2)                           AS avg_review,
       ROUND(AVG(CASE WHEN review_score <= 1.5 THEN 1.0 ELSE 0 END) * 100, 1) AS one_star_pct
FROM fact_orders
WHERE is_delivered = 1 AND is_late IS NOT NULL AND review_score IS NOT NULL
GROUP BY delivery;

-- name: 5. Review score by how early or late the order arrived (CASE buckets)
SELECT CASE WHEN delay_days <= -10 THEN '1) 10+ days early'
            WHEN delay_days <= -1  THEN '2) 1-9 days early'
            WHEN delay_days = 0    THEN '3) on the day'
            WHEN delay_days <= 5   THEN '4) 1-5 days late'
            ELSE                        '5) 6+ days late' END AS arrival,
       COUNT(*)                    AS orders,
       ROUND(AVG(review_score), 2) AS avg_review
FROM fact_orders
WHERE is_delivered = 1 AND delay_days IS NOT NULL AND review_score IS NOT NULL
GROUP BY arrival
ORDER BY arrival;

-- name: 6. Repeat customers (CTE with GROUP BY and HAVING)
WITH per_customer AS (
    SELECT c.customer_unique_id, COUNT(DISTINCT o.order_id) AS n_orders
    FROM fact_orders o
    JOIN dim_customer c ON c.customer_id = o.customer_id
    WHERE o.order_status NOT IN ('canceled', 'unavailable')
    GROUP BY c.customer_unique_id
)
SELECT COUNT(*)                                                  AS customers,
       SUM(CASE WHEN n_orders > 1 THEN 1 ELSE 0 END)             AS repeat_customers,
       ROUND(AVG(CASE WHEN n_orders > 1 THEN 1.0 ELSE 0 END) * 100, 1) AS repeat_pct
FROM per_customer;

-- name: 7. Seller concentration: how many sellers generate 80% of revenue (running total)
WITH seller_rev AS (
    SELECT i.seller_id, SUM(i.price) AS revenue
    FROM fact_order_items i
    JOIN fact_orders o ON o.order_id = i.order_id
    WHERE o.order_status NOT IN ('canceled', 'unavailable')
    GROUP BY i.seller_id
),
ranked AS (
    SELECT seller_id, revenue,
           SUM(revenue) OVER (ORDER BY revenue DESC) * 1.0 / SUM(revenue) OVER () AS cum_share
    FROM seller_rev
)
SELECT COUNT(*) AS sellers_for_80pct_revenue,
       (SELECT COUNT(*) FROM seller_rev) AS total_sellers,
       ROUND(COUNT(*) * 100.0 / (SELECT COUNT(*) FROM seller_rev), 1) AS pct_of_sellers
FROM ranked
WHERE cum_share <= 0.8;

-- name: 8. Payment type share of orders (SUM OVER for the percentage)
SELECT payment_type,
       COUNT(*) AS orders,
       ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (), 1) AS share_pct
FROM fact_orders
WHERE order_status NOT IN ('canceled', 'unavailable') AND payment_type IS NOT NULL
GROUP BY payment_type
ORDER BY orders DESC;

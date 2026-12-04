-- ============================================================================
-- Food Delivery Data Analysis - SQL queries (SQLite)
-- Table: orders (one row per order). Format: "-- Qn | title", then "-- Purpose:", then SQL.
-- These queries are executed by database/database.py and shown on the About page.
-- ============================================================================

-- Q1 | Total number of orders
-- Purpose: Overall size of the business in the dataset.
SELECT COUNT(*)                        AS total_orders,
       COUNT(DISTINCT customer_id)     AS total_customers,
       COUNT(DISTINCT restaurant_name) AS total_restaurants,
       ROUND(SUM(order_amount), 2)     AS total_revenue
FROM orders;

-- Q2 | Most popular cuisines
-- Purpose: Rank cuisines by number of orders and show each cuisine's share.
SELECT cuisine_type,
       COUNT(*) AS orders,
       ROUND(100.0 * COUNT(*) / (SELECT COUNT(*) FROM orders), 2) AS share_percent
FROM orders
GROUP BY cuisine_type
ORDER BY orders DESC;

-- Q3 | Average delivery time
-- Purpose: Overall delivery performance (minutes).
SELECT ROUND(AVG(delivery_time_minutes), 2) AS avg_delivery_min,
       MIN(delivery_time_minutes)           AS fastest_min,
       MAX(delivery_time_minutes)           AS slowest_min,
       ROUND(100.0 * SUM(delivery_time_minutes <= 30) / COUNT(*), 2) AS pct_within_30_min
FROM orders;

-- Q4 | Highest-rated restaurants
-- Purpose: Best restaurants by average rating (needs at least 10 ratings; NULL ratings ignored).
SELECT restaurant_name, cuisine_type,
       ROUND(AVG(restaurant_rating), 2) AS avg_rating,
       COUNT(restaurant_rating)         AS ratings_count
FROM orders
GROUP BY restaurant_name, cuisine_type
HAVING COUNT(restaurant_rating) >= 10
ORDER BY avg_rating DESC, ratings_count DESC
LIMIT 5;

-- Q5 | Customer ordering behaviour
-- Purpose: How many customers placed 1, 2, 3 ... orders (repeat-order pattern).
SELECT orders_placed, COUNT(*) AS customers
FROM (SELECT customer_id, COUNT(*) AS orders_placed FROM orders GROUP BY customer_id)
GROUP BY orders_placed
ORDER BY orders_placed;

-- Q6 | City-wise orders
-- Purpose: Order volume, revenue and delivery speed per city.
SELECT city,
       COUNT(*)                         AS orders,
       ROUND(SUM(order_amount), 2)      AS revenue,
       ROUND(AVG(delivery_time_minutes), 2) AS avg_delivery_min
FROM orders
GROUP BY city
ORDER BY orders DESC;

-- Q7 | Cuisine-wise revenue
-- Purpose: Which cuisines earn the most and their average order value.
SELECT cuisine_type,
       ROUND(SUM(order_amount), 2) AS revenue,
       ROUND(AVG(order_amount), 2) AS avg_order_value,
       COUNT(*)                    AS orders
FROM orders
GROUP BY cuisine_type
ORDER BY revenue DESC;

-- Q8 | Monthly order trends
-- Purpose: Orders and revenue per month.
SELECT order_month,
       COUNT(*)                    AS orders,
       ROUND(SUM(order_amount), 2) AS revenue
FROM orders
GROUP BY order_month
ORDER BY order_month;

-- Q9 | Restaurant performance comparison
-- Purpose: Compare busiest restaurants on volume, rating, speed and revenue.
SELECT restaurant_name, cuisine_type,
       COUNT(*)                             AS orders,
       ROUND(AVG(restaurant_rating), 2)     AS avg_rating,
       ROUND(AVG(delivery_time_minutes), 1) AS avg_delivery_min,
       ROUND(SUM(order_amount), 2)          AS revenue
FROM orders
GROUP BY restaurant_name, cuisine_type
ORDER BY orders DESC
LIMIT 10;

-- Q10 | Top customers by order count
-- Purpose: Most active customers and how much they spent.
SELECT customer_id,
       COUNT(*)                    AS orders,
       ROUND(SUM(order_amount), 2) AS total_spent,
       ROUND(AVG(order_amount), 2) AS avg_order_value
FROM orders
GROUP BY customer_id
ORDER BY orders DESC, total_spent DESC
LIMIT 10;

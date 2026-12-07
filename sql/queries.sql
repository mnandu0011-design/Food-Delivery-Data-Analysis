-- name: total_orders
-- title: Total orders, customers and restaurants
-- explain: COUNT(*) counts every order; COUNT(DISTINCT ...) counts each customer and restaurant only once.
SELECT COUNT(*) AS total_orders, COUNT(DISTINCT customer_id) AS unique_customers, COUNT(DISTINCT restaurant_name) AS restaurants, COUNT(DISTINCT cuisine_type) AS cuisines FROM orders;

-- name: popular_cuisines
-- title: Most popular cuisines
-- explain: GROUP BY cuisine, count the orders in each group and sort from the highest.
SELECT cuisine_type AS cuisine, COUNT(*) AS orders, ROUND(COUNT(*) * 100.0 / (SELECT COUNT(*) FROM orders), 1) AS share_percent, ROUND(AVG(cost_of_the_order), 2) AS avg_cost FROM orders GROUP BY cuisine_type ORDER BY orders DESC LIMIT 10;

-- name: avg_delivery_time
-- title: Delivery time summary
-- explain: AVG, MIN and MAX give the typical, fastest and slowest delivery in minutes.
SELECT ROUND(AVG(delivery_time), 2) AS avg_delivery_min, MIN(delivery_time) AS fastest_min, MAX(delivery_time) AS slowest_min, ROUND(AVG(total_time), 2) AS avg_total_min FROM orders;

-- name: restaurant_ratings
-- title: Best rated restaurants (rated orders only, at least 10 ratings)
-- explain: WHERE rating IS NOT NULL ignores "Not given" orders, so they are not counted as zero. HAVING keeps only restaurants with enough ratings.
SELECT restaurant_name AS restaurant, COUNT(rating) AS ratings_given, ROUND(AVG(rating), 2) AS avg_rating FROM orders WHERE rating IS NOT NULL GROUP BY restaurant_name HAVING COUNT(rating) >= 10 ORDER BY avg_rating DESC, ratings_given DESC LIMIT 10;

-- name: weekday_vs_weekend
-- title: Weekday versus weekend comparison
-- explain: Groups all orders into Weekday and Weekend and compares volume, cost and times.
SELECT day_of_the_week AS day_type, COUNT(*) AS orders, ROUND(AVG(cost_of_the_order), 2) AS avg_cost, ROUND(AVG(delivery_time), 2) AS avg_delivery_min, ROUND(AVG(food_preparation_time), 2) AS avg_prep_min FROM orders GROUP BY day_of_the_week;

-- name: avg_prep_time
-- title: Average food preparation time by cuisine
-- explain: Shows which cuisines take longest to prepare.
SELECT cuisine_type AS cuisine, ROUND(AVG(food_preparation_time), 2) AS avg_prep_min, COUNT(*) AS orders FROM orders GROUP BY cuisine_type ORDER BY avg_prep_min DESC;

-- name: top_customers
-- title: Most frequent customers
-- explain: Counts orders per customer_id and adds up what each customer spent.
SELECT customer_id, COUNT(*) AS orders, ROUND(SUM(cost_of_the_order), 2) AS total_spent FROM orders GROUP BY customer_id ORDER BY orders DESC, total_spent DESC LIMIT 10;

-- name: top_restaurants
-- title: Top restaurants by number of orders
-- explain: Ranks restaurants by orders and also shows their average cost and delivery time.
SELECT restaurant_name AS restaurant, COUNT(*) AS orders, ROUND(AVG(cost_of_the_order), 2) AS avg_cost, ROUND(AVG(delivery_time), 1) AS avg_delivery_min FROM orders GROUP BY restaurant_name ORDER BY orders DESC LIMIT 10;

-- name: delivery_speed_groups
-- title: Delivery speed groups
-- explain: delivery_speed was created during cleaning: Fast (24 min or less), Standard (25-30), Slow (over 30).
SELECT delivery_speed AS speed_group, COUNT(*) AS orders, ROUND(COUNT(*) * 100.0 / (SELECT COUNT(*) FROM orders), 1) AS share_percent FROM orders GROUP BY delivery_speed ORDER BY CASE delivery_speed WHEN 'Fast' THEN 1 WHEN 'Standard' THEN 2 ELSE 3 END;

-- name: rating_distribution
-- title: Rating distribution including missing ratings
-- explain: CASE labels NULL ratings as "Not given" so they appear as their own group instead of being treated as 0.
SELECT CASE WHEN rating IS NULL THEN 'Not given' ELSE CAST(rating AS TEXT) END AS rating, COUNT(*) AS orders FROM orders GROUP BY rating ORDER BY rating DESC;

-- name: repeat_customers
-- title: One-time versus repeat customers (subquery)
-- explain: The inner query counts orders per customer; the outer query groups customers into one-time and repeat.
SELECT CASE WHEN n = 1 THEN 'One-time' ELSE 'Repeat' END AS customer_type, COUNT(*) AS customers, SUM(n) AS orders FROM (SELECT customer_id, COUNT(*) AS n FROM orders GROUP BY customer_id) GROUP BY customer_type ORDER BY customers DESC;

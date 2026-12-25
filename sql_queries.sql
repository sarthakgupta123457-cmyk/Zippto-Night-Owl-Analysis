
-- Zippto Night Owl SQL (DuckDB/PostgreSQL-style)
-- Run prepare_data.py first. It creates clean_orders_all and clean_orders_launch CSVs.
-- Load CSVs as tables named clean_orders_all and clean_orders_launch.
-- The cleaned launch table has one row per delivered, non-test order and refund_gmv linked to its parent.

-- Q1. Delivered orders after cleaning, all 16 weeks
SELECT COUNT(*) AS delivered_orders
FROM clean_orders_all;

-- Q2. Net GMV by city since launch, ranked
SELECT city_clean AS city, SUM(gmv - refund_gmv) AS net_gmv_inr
FROM clean_orders_launch
GROUP BY city_clean
ORDER BY net_gmv_inr DESC;

-- Q3. Night share since launch
SELECT 100.0 * SUM(CASE WHEN EXTRACT(HOUR FROM CAST(created_ist AS TIMESTAMP)) BETWEEN 0 AND 3 THEN 1 ELSE 0 END)
       / COUNT(*) AS night_order_share_pct
FROM clean_orders_launch;

-- Q4. AOV of night and day orders
SELECT CASE WHEN EXTRACT(HOUR FROM CAST(created_ist AS TIMESTAMP)) BETWEEN 0 AND 3 THEN 'night' ELSE 'day' END AS band,
       AVG(gmv) AS aov_inr
FROM clean_orders_launch GROUP BY band;

-- Q5. On-time percentage by band
SELECT CASE WHEN EXTRACT(HOUR FROM CAST(created_ist AS TIMESTAMP)) BETWEEN 0 AND 3 THEN 'night' ELSE 'day' END AS band,
       100.0 * AVG(CASE WHEN delivered_minutes <= promised_minutes THEN 1.0 ELSE 0.0 END) AS on_time_pct
FROM clean_orders_launch GROUP BY band;

-- Q6. Contribution margin per order. fixed_store_cost_alloc is allocated at city-night level
SELECT CASE WHEN EXTRACT(HOUR FROM CAST(created_ist AS TIMESTAMP)) BETWEEN 0 AND 3 THEN 'night' ELSE 'day' END AS band,
       AVG(net_revenue - rider_cost_per_order - packaging_cost - fixed_cost_alloc) AS cm_per_order_inr
FROM clean_orders_launch GROUP BY band;

-- Q7. City with lowest night contribution margin per order
SELECT city_clean AS city,
       AVG(net_revenue - rider_cost_per_order - packaging_cost - fixed_cost_alloc) AS night_cm_per_order
FROM clean_orders_launch
WHERE EXTRACT(HOUR FROM CAST(created_ist AS TIMESTAMP)) BETWEEN 0 AND 3
GROUP BY city_clean ORDER BY night_cm_per_order ASC LIMIT 1;

-- Q8. Night repeat rate
WITH customer_nights AS (
  SELECT customer_id, COUNT(*) AS night_orders
  FROM clean_orders_launch
  WHERE EXTRACT(HOUR FROM CAST(created_ist AS TIMESTAMP)) BETWEEN 0 AND 3
  GROUP BY customer_id
)
SELECT 100.0 * SUM(CASE WHEN night_orders >= 2 THEN 1 ELSE 0 END) / COUNT(*) AS night_repeat_rate_pct
FROM customer_nights;

-- Q9. Refund rate by band
SELECT CASE WHEN EXTRACT(HOUR FROM CAST(created_ist AS TIMESTAMP)) BETWEEN 0 AND 3 THEN 'night' ELSE 'day' END AS band,
       100.0 * SUM(refund_gmv) / SUM(gmv) AS refund_rate_pct
FROM clean_orders_launch GROUP BY band;

-- Q10. Duplicate rows removed (raw table)
SELECT COUNT(*) - COUNT(DISTINCT order_id) AS duplicate_order_rows_removed
FROM raw_orders;

-- Q11. Raw UTC timestamp rows (Z-suffixed)
SELECT COUNT(*) AS utc_timestamp_rows
FROM raw_orders WHERE RIGHT(created_at, 1) = 'Z';

-- Q12. Experiment night orders per assigned user
WITH night_counts AS (
  SELECT a.experiment_group, COUNT(o.order_id) AS night_orders
  FROM experiment_assignment a
  LEFT JOIN clean_orders_launch o
    ON a.customer_id = o.customer_id
   AND EXTRACT(HOUR FROM CAST(o.created_ist AS TIMESTAMP)) BETWEEN 0 AND 3
  GROUP BY a.experiment_group
), users AS (
  SELECT experiment_group, COUNT(DISTINCT customer_id) AS assigned_users
  FROM experiment_assignment GROUP BY experiment_group
)
SELECT n.experiment_group, n.night_orders, u.assigned_users,
       1.0 * n.night_orders / u.assigned_users AS night_orders_per_user
FROM night_counts n JOIN users u USING (experiment_group);

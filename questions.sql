-- Q1 Delivered orders after cleaning (16 weeks)
SELECT count(*) AS delivered_orders FROM orders;

-- Q2 Net GMV by city since launch, ranked
SELECT city, round(sum(gmv-refund),2) AS net_gmv FROM orders WHERE post=1 GROUP BY city ORDER BY net_gmv DESC;

-- Q3 Night share of orders since launch (%)
SELECT round(100.0*sum(night)/count(*),2) AS night_share_pct FROM orders WHERE post=1;

-- Q4 AOV night vs day since launch
SELECT CASE night WHEN 1 THEN 'night' ELSE 'day' END AS band, round(avg(gmv),2) AS aov FROM orders WHERE post=1 GROUP BY night ORDER BY night DESC;

-- Q5 On-time % night vs day since launch
SELECT CASE night WHEN 1 THEN 'night' ELSE 'day' END AS band, round(100.0*avg(on_time),2) AS on_time_pct FROM orders WHERE post=1 GROUP BY night ORDER BY night DESC;

-- Q6 Contribution margin per order since launch, incl. cost of empty store-nights
WITH idle AS (SELECT coalesce(sum(cost),0) AS c FROM store_nights WHERE orders=0)
SELECT CASE night WHEN 1 THEN 'night' ELSE 'day' END AS band,
       round((sum(net_revenue-rider_cost-packaging-store_cost) - night*(SELECT c FROM idle))/count(*),2) AS cm_per_order
FROM order_margin WHERE post=1 GROUP BY night ORDER BY night DESC;

-- Q7 Night contribution margin per order by city (most negative first)
SELECT m.city, round((sum(net_revenue-rider_cost-packaging-store_cost)
        - coalesce((SELECT sum(cost) FROM store_nights s WHERE s.city=m.city AND s.orders=0),0))/count(*),2) AS cm_per_night_order
FROM order_margin m WHERE post=1 AND night=1 GROUP BY m.city ORDER BY cm_per_night_order;

-- Q8 Night repeat rate
WITH c AS (SELECT customer_id, count(*) n FROM orders WHERE post=1 AND night=1 GROUP BY customer_id)
SELECT count(*) AS night_customers, sum(n>=2) AS repeaters, round(100.0*sum(n>=2)/count(*),2) AS repeat_pct FROM c;

-- Q9 Refund rate night vs day since launch (refunds dated by the parent order)
SELECT CASE night WHEN 1 THEN 'night' ELSE 'day' END AS band, round(100.0*sum(refund)/sum(gmv),3) AS refund_pct FROM orders WHERE post=1 GROUP BY night ORDER BY night DESC;

-- Q10 Duplicate rows removed
SELECT rows_affected AS duplicates_removed FROM cleaning_log WHERE step='Duplicate rows removed';

-- Q11 Raw rows stamped in UTC
SELECT count(*) AS utc_rows FROM raw_stamps WHERE created_at LIKE '%Z';

-- Q12 Night orders per assigned user by experiment group, since launch
WITH g AS (
  SELECT a.experiment_group, count(DISTINCT a.customer_id) AS users, count(o.order_id) AS night_orders
  FROM assignment a LEFT JOIN orders o ON o.customer_id=a.customer_id AND o.night=1 AND o.post=1
  GROUP BY a.experiment_group)
SELECT experiment_group, users, night_orders, round(1.0*night_orders/users,4) AS per_user,
       round(100.0*((1.0*night_orders/users)/(SELECT 1.0*night_orders/users FROM g WHERE experiment_group='control')-1),2) AS lift_pct
FROM g;

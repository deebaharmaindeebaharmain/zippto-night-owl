-- One row per delivered order with its contribution margin.
-- Net revenue = 22% x (GMV - discount) + delivery fee. Night store cost is split over that store-night's orders.
DROP VIEW IF EXISTS order_margin;
DROP TABLE IF EXISTS store_nights;
CREATE TABLE store_nights AS
WITH RECURSIVE nights(d) AS (
  SELECT '2026-09-28' UNION ALL
  SELECT date(d,'+1 day') FROM nights WHERE d < (SELECT max(night_date) FROM orders))
SELECT s.store_id, s.city, n.d AS night_date,
       (SELECT count(*) FROM orders o WHERE o.store_id=s.store_id AND o.night_date=n.d AND o.night=1) AS orders,
       (SELECT night_store_cost_per_store_per_night_inr FROM cost) AS cost
FROM stores s CROSS JOIN nights n WHERE s.night_enabled=1;

CREATE VIEW order_margin AS
SELECT o.*,
       c.gross_margin_on_goods*(o.gmv-o.discount)+o.delivery_fee AS net_revenue,
       r.rider_cost_per_order AS rider_cost,
       c.packaging_cost_per_order AS packaging,
       CASE WHEN o.night=1 AND o.post=1 THEN sn.cost*1.0/sn.orders ELSE 0 END AS store_cost
FROM orders o
JOIN rider_cost r ON r.hour=o.hour
CROSS JOIN cost c
LEFT JOIN store_nights sn ON sn.store_id=o.store_id AND sn.night_date=o.night_date;

import sqlite3, pandas as pd
db=sqlite3.connect("zippto.db")
o=pd.read_sql("""select m.order_id,m.customer_id,m.city,m.store_id,m.night_date as date,m.hour,m.week,a.experiment_group as grp,
 m.gmv,m.refund,m.net_revenue,m.net_revenue-m.rider_cost-m.packaging-m.store_cost as cm,m.on_time
 from order_margin m join assignment a using(customer_id)""",db)
o["customer_id"]=o.customer_id.str[1:].astype(int)
o.round(2).to_csv("orders.csv.gz",index=False,compression="gzip")
pd.read_sql("select a.experiment_group as grp,c.city,count(*) users from assignment a join customers c using(customer_id) group by 1,2",db).to_csv("users.csv",index=False)

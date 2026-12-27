"""Independent recomputation in plain pandas, straight from raw files (no SQL, no clean.py)."""
import pandas as pd, numpy as np, json
o=pd.read_csv("data/orders.csv"); s=pd.read_csv("data/stores.csv"); e=pd.read_csv("data/experiment_assignment.csv")
rc=pd.read_csv("data/cost_rider_by_hour.csv").set_index("hour").rider_cost_per_order
u=o.source_system.eq("legacy_pos")
t=pd.to_datetime(o.created_at,format="mixed",utc=True).dt.tz_localize(None)
o["t"]=t+pd.to_timedelta(np.where(u,330,0),unit="m")
o=o.drop_duplicates(["order_id","status"]); o=o[o.customer_id!="C_TEST_QA"]
r=o[o.status=="REFUNDED"]; d=o[o.status=="DELIVERED"].copy()
d["refund"]=d.order_id.map(dict(zip(r.order_id.str[:-2],-r.gmv))).fillna(0)
d["city"]=d.store_id.map(s.set_index("store_id").city)   # city from the store, not the messy text
d["n"]=d.t.dt.hour<4; p=d[d.t>=pd.Timestamp("2026-09-28")].copy()
p["m"]=.22*(p.gmv-p.discount)+p.delivery_fee-p.t.dt.hour.map(rc)-7
store=16*56*2300
a=[len(d), (p.gmv-p.refund).groupby(p.city).sum().round(2).to_dict(), round(100*p.n.mean(),2),
   p.groupby("n").gmv.mean().round(2).to_dict(), (100*(p.delivered_minutes<=p.promised_minutes).groupby(p.n).mean()).round(2).to_dict(),
   {True:round((p[p.n].m.sum()-store)/p.n.sum(),2), False:round(p[~p.n].m.mean(),2)},
   {c:round((g.m.sum()-4*56*2300)/len(g),2) for c,g in p[p.n].groupby("city")},
   round(100*(p[p.n].customer_id.value_counts()>=2).mean(),2),
   (100*p.groupby("n").refund.sum()/p.groupby("n").gmv.sum()).round(3).to_dict(),
   int(u.sum()), (p[p.n].customer_id.map(e.set_index("customer_id").experiment_group).value_counts()/e.experiment_group.value_counts()).round(4).to_dict()]
for x in a: print(x)

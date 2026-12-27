"""Unit economics tables, pricing scenarios, day-behaviour and 4-week forecast."""
import sqlite3, numpy as np, pandas as pd
db=sqlite3.connect("zippto.db")
o=pd.read_sql("select * from order_margin",db); a=pd.read_sql("select * from assignment",db); c=pd.read_sql("select * from customers",db)
sn=pd.read_sql("select * from store_nights",db)
o["var_cm"]=o.net_revenue-o.rider_cost-o.packaging; o["cm"]=o.var_cm-o.store_cost
o["band"]=pd.cut(o.hour,[-1,3,5,11,16,21,23],labels=["00-04 night","04-06","06-12","12-17","17-22","22-24"]).astype(str)
p=o[o.post==1]
t=p.groupby(["city","band"]).agg(orders=("cm","size"),gmv=("gmv","mean"),discount=("discount","mean"),net_revenue=("net_revenue","mean"),
  rider=("rider_cost","mean"),packaging=("packaging","mean"),store=("store_cost","mean"),cm=("cm","mean"),refund=("refund","mean")).reset_index()
t["cm_after_refunds"]=t.cm-t.refund; t.to_csv("unit_economics_city_band.csv",index=False)
w=p[p.night==1]
al=w.groupby("band").size()
b=p.groupby("band").agg(orders=("cm","size"),gmv=("gmv","mean"),discount=("discount","mean"),net_revenue=("net_revenue","mean"),rider=("rider_cost","mean"),packaging=("packaging","mean"),store=("store_cost","mean"),cm=("cm","mean"),refund=("refund","mean")).reset_index()
b.to_csv("unit_economics_band.csv",index=False); print(b.round(2).to_string(index=False))
# scenarios: all customers get one arm's night behaviour; store cost fixed per store-night
users=a.merge(c,on="customer_id"); rows=[]
for window,weeks in [("8-week average",range(9,17)),("Last 4 weeks",range(13,17))]:
    nw=len(weeks)
    for city in ["Bengaluru","Mumbai","Gurugram","Hyderabad"]:
        fixed=4*7*nw*2300
        for g,name in [("control","Fee Rs 25"),("free_delivery","Free")]:
            ids=users[(users.city==city)&(users.experiment_group==g)].customer_id
            x=w[w.customer_id.isin(ids)&w.week.isin(weeks)]
            scale=(users.city==city).sum()/len(ids); n=len(x)*scale
            vc=x.var_cm.mean(); vr=vc-x.refund.mean(); wkly=(n*vc-fixed)/nw
            rows.append(dict(window=window,city=city,policy=name,orders_per_store_night=n/(4*7*nw),breakeven_orders_per_store_night=2300/vc,
              weekly_cm=wkly,cm_per_order=(n*vc-fixed)/n,weekly_cm_after_refunds=(n*vr-fixed)/nw))
s=pd.DataFrame(rows); s.to_csv("scenarios.csv",index=False); print(s.round(1).to_string(index=False))
# bonus 1: do night users order more in the day?
nu=set(w.customer_id); g=o[o.night==0].groupby(["customer_id","post"]).size().unstack(fill_value=0).reindex(c.customer_id,fill_value=0)
g["night_user"]=g.index.isin(nu); m=g.groupby("night_user")[[0,1]].mean(); m.columns=["day_orders_pre","day_orders_post"]
m["change"]=m.day_orders_post-m.day_orders_pre; m["users"]=g.night_user.value_counts(); m.reset_index().to_csv("bonus_day_behaviour.csv",index=False); print(m)
d=(g[1]-g[0]); x,y=d[g.night_user],d[~g.night_user]; se=np.sqrt(x.var()/len(x)+y.var()/len(y)); print("DiD",x.mean()-y.mean(),se)
open("bonus_did.txt","w").write(f"{x.mean()-y.mean():.3f},{x.mean()-y.mean()-1.96*se:.3f},{x.mean()-y.mean()+1.96*se:.3f}")
# bonus 2: 4-week forecast
dy=w.groupby("night_date").size(); dy.index=pd.to_datetime(dy.index)
def fc(train,idx,kind):
    dow=train.groupby(train.index.dayofweek).mean()/train.mean()
    base=train/dow.reindex(train.index.dayofweek).values
    if kind=="flat (last 28 nights)": lvl=np.repeat(base[-28:].mean(),len(idx))
    else:
        k=(base.index-train.index[0]).days; s1,s0=np.polyfit(k,base.values,1); lvl=s0+s1*(idx-train.index[0]).days.values
    return pd.Series(lvl*dow.reindex(idx.dayofweek).values,index=idx)
tr,te=dy[:-14],dy[-14:]; bt={k:float((abs(fc(tr,te.index,k)-te)/te).mean()*100) for k in ["flat (last 28 nights)","linear trend"]}
best=min(bt,key=bt.get); idx=pd.date_range(dy.index[-1]+pd.Timedelta("1D"),periods=28); f=fc(dy,idx,best)
sd=(fc(tr,te.index,best)-te).std()
out=pd.DataFrame(dict(night=idx.date,forecast=f.round().values,low=(f-1.96*sd).round().values,high=(f+1.96*sd).round().values)); out.to_csv("forecast.csv",index=False)
pd.DataFrame([dict(model=k,holdout_mape_pct=v,chosen=k==best) for k,v in bt.items()]).to_csv("forecast_backtest.csv",index=False)
print(bt,best,out.forecast.sum(),dy[-28:].sum(),f.mean())
print(p.groupby("night").delivered_minutes.mean(), 100*(p.delivered_minutes<=10).groupby(p.night).mean(),100*(p.delivered_minutes<=15).groupby(p.night).mean())

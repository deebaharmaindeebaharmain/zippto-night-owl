import sqlite3, numpy as np, pandas as pd, json
from scipy import stats
db=sqlite3.connect("zippto.db")
o=pd.read_sql("select * from order_margin",db); a=pd.read_sql("select * from assignment",db); c=pd.read_sql("select * from customers",db)
o["var_cm"]=o.net_revenue-o.rider_cost-o.packaging          # excludes fixed store cost
u=a.merge(c,on="customer_id").set_index("customer_id")
def agg(mask,col=None):
    g=o[mask].groupby("customer_id")
    return (g[col].sum() if col else g.size()).reindex(u.index,fill_value=0)
pre,post,night,day=o.post==0,o.post==1,(o.post==1)&(o.night==1),(o.post==1)&(o.night==0)
u["pre_orders"]=agg(pre); u["pre_gmv"]=agg(pre,"gmv"); u["pre_cm"]=agg(pre,"var_cm")
u["night_orders"]=agg(night); u["converted"]=(u.night_orders>0).astype(float)
u["night_gmv"]=agg(night,"gmv"); u["night_cm"]=agg(night,"var_cm"); u["day_orders"]=agg(day)
u["all_orders"]=agg(post); u["all_cm"]=agg(post,"var_cm"); u["all_cm_net_refunds"]=u.all_cm-agg(post,"refund")
F=u.experiment_group=="free_delivery"; C=~F
def diff(x,y):
    d=x.mean()-y.mean(); se=np.sqrt(x.var()/len(x)+y.var()/len(y))
    return dict(control=y.mean(),free=x.mean(),diff=d,ci_low=d-1.96*se,ci_high=d+1.96*se,lift_pct=100*d/y.mean() if y.mean() else np.nan,p=2*stats.norm.sf(abs(d/se)))
def ratio(num,den):   # per-order metric, delta method because orders cluster inside users
    r=[];v=[]
    for m in (C,F):
        n,d=u[m][num],u[m][den]; q=n.sum()/d.sum(); r.append(q); v.append((n-q*d).var()/len(n)/d.mean()**2)
    d=r[1]-r[0]; se=np.sqrt(sum(v))
    return dict(control=r[0],free=r[1],diff=d,ci_low=d-1.96*se,ci_high=d+1.96*se,lift_pct=100*d/abs(r[0]),p=2*stats.norm.sf(abs(d/se)))
# randomisation
bal=[]
ns=[C.sum(),F.sum()]; bal.append(dict(check="Sample ratio (50/50)",control=ns[0],free=ns[1],p=stats.chisquare(ns).pvalue))
bal.append(dict(check="City mix (chi-square)",control=np.nan,free=np.nan,p=stats.chi2_contingency(pd.crosstab(u.city,u.experiment_group))[1]))
u["signup_day"]=(pd.to_datetime(u.signup_date)-pd.Timestamp("2025-01-01")).dt.days
for k,n in [("signup_day","Signup date (days)"),("pre_orders","Pre-launch orders per user"),("pre_gmv","Pre-launch GMV per user"),("pre_cm","Pre-launch contribution per user")]:
    r=diff(u[F][k],u[C][k]); bal.append(dict(check=n,control=r["control"],free=r["free"],p=r["p"],smd=r["diff"]/u[k].std()))
pd.DataFrame(bal).to_csv("exp_balance.csv",index=False)
res={"Conversion: share with a night order":diff(u[F].converted,u[C].converted),
 "Frequency: night orders per assigned user":diff(u[F].night_orders,u[C].night_orders),
 "Night orders per night customer":ratio("night_orders","converted"),
 "Night AOV (Rs)":ratio("night_gmv","night_orders"),
 "Night contribution per night order, before store cost (Rs)":ratio("night_cm","night_orders"),
 "Night contribution per assigned user, before store cost (Rs)":diff(u[F].night_cm,u[C].night_cm),
 "Day orders per assigned user":diff(u[F].day_orders,u[C].day_orders),
 "All orders per assigned user":diff(u[F].all_orders,u[C].all_orders),
 "Total contribution per assigned user (Rs)":diff(u[F].all_cm,u[C].all_cm),
 "Total contribution net of refunds per user (Rs)":diff(u[F].all_cm_net_refunds,u[C].all_cm_net_refunds)}
# CUPED with pre-launch orders
th=np.cov(u.night_orders,u.pre_orders)[0,1]/u.pre_orders.var(); adj=u.night_orders-th*(u.pre_orders-u.pre_orders.mean())
res["Night orders per user, CUPED adjusted"]=diff(adj[F],adj[C])
r=pd.DataFrame(res).T.rename_axis("metric").reset_index(); r.to_csv("exp_results.csv",index=False)
# novelty
wk=o[night].groupby(["customer_id","week"]).size().unstack(fill_value=0).reindex(u.index,fill_value=0)
rows=[dict(week=w,week_since_launch=w-8,**diff(wk[F][w],wk[C][w])) for w in range(9,17)]
pd.DataFrame(rows).to_csv("exp_weekly.csv",index=False)
early=wk[[9,10]].mean(axis=1); late=wk[[13,14,15,16]].mean(axis=1)
nov={"Weeks 1-2 (per user per week)":diff(early[F],early[C]),"Weeks 5-8":diff(late[F],late[C]),
     "Change in lift, early to late":diff((late-early)[F],(late-early)[C])}
nov["Change in lift, early to late"]["lift_pct"]=np.nan
pd.DataFrame(nov).T.rename_axis("window").reset_index().to_csv("exp_novelty.csv",index=False)
for f in ["balance","results","novelty","weekly"]: print(pd.read_csv(f"exp_{f}.csv").round(4).to_string(index=False))

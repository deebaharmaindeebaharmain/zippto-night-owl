from pathlib import Path
import pandas as pd
import streamlit as st

st.set_page_config(page_title="Zippto Night Owl", layout="wide")
HERE = Path(__file__).parent
BANDS = ["00-04 night", "06-12", "12-17", "17-22", "22-24"]

@st.cache_data
def load():
    o = pd.read_csv(HERE / "orders.csv.gz")
    o["band"] = pd.cut(o.hour, [-1, 3, 11, 16, 21, 23], labels=BANDS).astype(str)
    return o, pd.read_csv(HERE / "users.csv")

o, users = load()
st.title("Zippto Night Owl: does night delivery pay?")
st.sidebar.header("Filters")
cities = st.sidebar.multiselect("City", sorted(o.city.unique()), default=sorted(o.city.unique()))
bands = st.sidebar.multiselect("Hour band (IST)", BANDS, default=BANDS)
weeks = st.sidebar.slider("Week (night delivery starts in week 9)", 1, 16, (9, 16))
groups = st.sidebar.multiselect("Experiment group", ["control", "free_delivery"], default=["control", "free_delivery"])
f = o[o.city.isin(cities) & o.band.isin(bands) & o.week.between(*weeks) & o.grp.isin(groups)]
if f.empty:
    st.warning("No orders match these filters.")
    st.stop()

def kpis(d):
    n = d.groupby("customer_id").size()
    return {"Orders": len(d), "GMV (Rs)": d.gmv.sum(), "AOV (Rs)": d.gmv.mean(), "Margin / order (Rs)": d.cm.mean(),
            "Repeat rate %": 100 * (n >= 2).mean(), "On-time %": 100 * d.on_time.mean()}

k = kpis(f)
for col, (name, v) in zip(st.columns(6), k.items()):
    col.metric(name, f"{v:,.0f}" if name in ("Orders", "GMV (Rs)") else f"{v:,.2f}")
st.caption("Margin = 22% of (GMV - discount) + delivery fee - rider - packaging - night store cost. Refunds are not deducted. "
           "Repeat rate = share of customers in the selection with 2+ orders. Night promise is 15 min, day is 10 min, "
           "so on-time % is not like-for-like.")

def table(d, by):
    return pd.DataFrame([{by: key, **kpis(g)} for key, g in d.groupby(by)]).set_index(by).round(2)

tab1, tab2, tab3, tab4 = st.tabs(["Breakdown", "Weekly trend", "Drill-down", "Experiment"])
with tab1:
    label = st.radio("Split by", ["city", "band", "grp", "store_id"], horizontal=True,
                     format_func={"city": "City", "band": "Hour band", "grp": "Experiment group", "store_id": "Store"}.get)
    t = table(f, label)
    st.dataframe(t, use_container_width=True)
    st.subheader("Margin per order (Rs)")
    st.bar_chart(t["Margin / order (Rs)"])
with tab2:
    w = table(f, "week")
    metric = st.selectbox("Metric", list(w.columns), index=3)
    st.line_chart(w[metric])
    st.dataframe(w, use_container_width=True)
with tab3:
    city = st.selectbox("1. City", sorted(f.city.unique()))
    c = f[f.city == city]
    st.dataframe(table(c, "store_id"), use_container_width=True)
    store = st.selectbox("2. Store", sorted(c.store_id.unique()))
    s = c[c.store_id == store]
    st.dataframe(table(s, "date"), use_container_width=True)
    date = st.selectbox("3. Date", sorted(s.date.unique(), reverse=True))
    st.dataframe(s[s.date == date][["order_id", "hour", "grp", "gmv", "refund", "net_revenue", "cm", "on_time"]].sort_values("hour"),
                 use_container_width=True, hide_index=True)
with tab4:
    st.write("Night orders per assigned user per week. Uses the City, Week and Group filters.")
    base = users[users.city.isin(cities)].groupby("grp").users.sum()
    n = o[o.city.isin(cities) & o.week.between(*weeks) & o.grp.isin(groups) & (o.hour < 4) & (o.week >= 9)]
    if n.empty:
        st.info("Pick weeks 9 to 16 to see night orders.")
    else:
        e = n.groupby(["week", "grp"]).size().unstack(fill_value=0)
        e = e / base.reindex(e.columns)
        st.line_chart(e)
        st.dataframe(e.round(4), use_container_width=True)

"""Clean raw files into zippto.db (SQLite). Run: python clean.py data/"""
import sys, sqlite3, json, pandas as pd
d = sys.argv[1] if len(sys.argv) > 1 else "data"
o = pd.read_csv(f"{d}/orders.csv")
log = []
def step(name, affected, before, after, fix):
    log.append(dict(step=name, rows_affected=int(affected), rows_before=int(before), rows_after=int(after), fix=fix))
n0 = len(o)

# 1. Timestamps: legacy_pos is UTC (ISO with Z), app is IST
utc = o.created_at.str.endswith("Z")
assert (utc == (o.source_system == "legacy_pos")).all()
t = pd.to_datetime(o.created_at.str.replace("T", " ").str.rstrip("Z"), format="%Y-%m-%d %H:%M:%S")
o["created_ist"] = t.where(~utc, t + pd.Timedelta(minutes=330))
step("UTC timestamps converted to IST", utc.sum(), n0, n0, "+5:30 on legacy_pos rows")

# 2. City spellings
cmap = {"bengaluru":"Bengaluru","bangalore":"Bengaluru","blr":"Bengaluru","mumbai":"Mumbai","bombay":"Mumbai",
        "gurugram":"Gurugram","gurgaon":"Gurugram","hyderabad":"Hyderabad","hyd":"Hyderabad"}
city = o.city.str.strip().str.lower().map(cmap)
assert city.notna().all()
step("City spellings standardised", (city != o.city).sum(), n0, n0, "13 spellings mapped to 4 cities")
o["city"] = city

# 3. Duplicates (same order_id and status). Must be identical once time and city are normalised.
key = ["order_id", "status"]
same = [c for c in o.columns if c not in ("created_at", "source_system")]
assert len(o.drop_duplicates(same)) == len(o.drop_duplicates(key))
exact = o.drop(columns="created_ist").assign(city=pd.read_csv(f"{d}/orders.csv", usecols=["city"]).city).duplicated().sum()
# keep the app copy when both exist
o = o.sort_values(["source_system"], kind="stable").drop_duplicates(key)
step("Duplicate rows removed", n0 - len(o), n0, len(o), f"{int(exact)} exact copies; the rest are the same order logged by both systems")

# 4. Test orders
n = len(o); o = o[~o.is_test]
step("Test orders removed", n - len(o), n, len(o), "is_test = True (customer C_TEST_QA, GMV 1)")

# 5. Refunds: separate negative rows, linked to the parent order
ref = o[o.status == "REFUNDED"].copy()
ref["order_id"] = ref.order_id.str.replace(r"-R$", "", regex=True)
ref = ref.groupby("order_id", as_index=False).gmv.sum().assign(refund=lambda x: -x.gmv)[["order_id","refund"]]
n = len(o); o = o[o.status != "REFUNDED"]
step("Refund rows folded into parent order", n - len(o), n, len(o), "refund column on the parent; dated by the ORDER time, not the refund time")

# 6. Cancelled
n = len(o); o = o[o.status == "DELIVERED"]
step("Cancelled orders excluded", n - len(o), n, len(o), "analysis is on delivered orders")

assert ref.order_id.isin(o.order_id).all()
o = o.merge(ref, on="order_id", how="left").fillna({"refund": 0})
o["night"] = (o.created_ist.dt.hour < 4).astype(int)
o["post"] = (o.created_ist >= "2026-09-28").astype(int)
o["hour"] = o.created_ist.dt.hour
o["week"] = (o.created_ist - pd.Timestamp("2026-08-03")).dt.days // 7 + 1
o["night_date"] = o.created_ist.dt.strftime("%Y-%m-%d")
o["on_time"] = (o.delivered_minutes <= o.promised_minutes).astype(int)
assert o.delivered_minutes.notna().all()
o["created_ist"] = o.created_ist.dt.strftime("%Y-%m-%d %H:%M:%S")

db = sqlite3.connect("zippto.db")
keep = ["order_id","customer_id","store_id","rider_id","city","created_ist","night_date","hour","week","night","post",
        "gmv","discount","delivery_fee","promo_code","promised_minutes","delivered_minutes","on_time","refund"]
o[keep].to_sql("orders", db, index=False, if_exists="replace")
for name, f in [("customers","customers"),("stores","stores"),("assignment","experiment_assignment"),("rider_cost","cost_rider_by_hour")]:
    pd.read_csv(f"{d}/{f}.csv").to_sql(name, db, index=False, if_exists="replace")
c = json.load(open(f"{d}/cost_sheet.json"))
pd.DataFrame([{k: v for k, v in c.items() if k != "notes"}]).to_sql("cost", db, index=False, if_exists="replace")
pd.DataFrame(log).to_sql("cleaning_log", db, index=False, if_exists="replace")
pd.read_csv(f"{d}/orders.csv", usecols=["source_system","created_at"]).to_sql("raw_stamps", db, index=False, if_exists="replace")
db.execute("create index ix on orders(store_id, night_date, night)")
db.executescript(open("views.sql").read()); db.commit()
pd.DataFrame(log).to_csv("cleaning_log.csv", index=False)
print(pd.DataFrame(log).to_string())

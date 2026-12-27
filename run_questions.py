import sqlite3, re, json, pandas as pd
db = sqlite3.connect("zippto.db"); out = {}
for block in open("questions.sql").read().split("\n\n"):
    q = re.match(r"-- (Q\d+) (.*)", block.strip()); 
    df = pd.read_sql(block, db); out[q[1]] = dict(title=q[2], sql=block.strip(), rows=df.to_dict("records"))
    print(q[1], q[2]); print(df.to_string(index=False))
json.dump(out, open("answers.json","w"), indent=1, default=float)

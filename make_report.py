import json, pandas as pd, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import *
S=getSampleStyleSheet(); S["BodyText"].fontSize=10; S["BodyText"].leading=13.5
S["Code"].fontSize=6.6; S["Code"].leading=8; S["Code"].leftIndent=0
H=lambda t:Paragraph(t,S["Heading1"]); h=lambda t:Paragraph(t,S["Heading2"]); P=lambda t:Paragraph(t,S["BodyText"])
B=lambda l:[Paragraph(x,S["BodyText"],bulletText="•") for x in l]
def T(rows,widths=None,size=8):
    st=S["BodyText"].clone("c",fontSize=size,leading=size+2)
    t=Table([[c if not isinstance(c,str) else Paragraph(c,st) for c in r] for r in rows],colWidths=widths,repeatRows=1)
    t.setStyle(TableStyle([("GRID",(0,0),(-1,-1),.4,colors.lightgrey),("BACKGROUND",(0,0),(-1,0),colors.HexColor("#e8eef6")),("VALIGN",(0,0),(-1,-1),"TOP")]))
    return t
rd=lambda f:pd.read_csv(""+f)
A=json.load(open("answers.json"))
story=[]
# ---- CFO memo (page 1)
story+=[H("CFO memo: night delivery (00:00-04:00)"),
 P("Data: 28 Sep to 22 Nov 2026 (8 weeks), delivered orders. Margin = contribution after rider, packaging and night store cost."),
 h("Decision"),
 P("<b>Nights lose money as run today. Do three things now.</b>"),
 *B(["<b>End free night delivery</b> and charge every night order Rs 25.",
     "<b>Close night delivery in Gurugram and Hyderabad.</b>",
     "<b>Keep Bengaluru and Mumbai on a 4-week probation</b> with the fee. Close them too unless they make money after refunds."]),
 h("Evidence"),
 P("<b>1. Night orders are margin-negative.</b> Rs -21.52 per night order against Rs +97.17 per day order, about Rs 6.3 lakh lost in 8 weeks. Rider cost is Rs 58 (day: mostly Rs 34) and the night store adds Rs 70 per order."),
 P("<b>2. The loss is concentrated, and volume is short of break-even.</b> Per night order: Hyderabad Rs -52.14, Gurugram Rs -50.65, Mumbai Rs -9.41, Bengaluru Rs -1.77. With a fee, a store needs about 36-38 orders a night to break even. Gurugram and Hyderabad stores get about 21; Bengaluru about 43; Mumbai about 37."),
 P("<b>3. Free delivery buys a short-lived lift.</b> Night orders per user rose 14.9% over 8 weeks (95% CI about 10% to 19%), but the weekly lift fell from 37% in week 1 to 0% in week 8. It did not raise conversion (p = 0.38). It cut total contribution per user by Rs 7.47 (95% CI Rs 1.16 to 13.77)."),
 h("What to expect"),
 P("Charging Rs 25 with only Bengaluru and Mumbai open models at about Rs +9,000 a week before refunds (last 4 weeks: about Rs +10,000), against a loss of about Rs 79,000 a week today. After deducting refunds in full it is still about Rs -22,000 a week, hence the probation."),
 h("Risks and what we do not know"),
 *B(["<b>Habit.</b> 85.7% of night customers ordered at night more than once, but we see no extra day ordering from them. Closing two cities could still lose customers; track their day orders for 4 weeks.",
     "<b>Scenario, not proof.</b> The city figures assume behaviour matches the experiment arm. Free-versus-fee was randomised; closing a city was not tested.",
     "<b>Short window.</b> 8 weeks, one season. The lift may differ for new users or a smaller fee.",
     "<b>Cost rules.</b> Store cost is treated as fully avoidable on closure. If leases or staff are committed, savings are smaller."]),
 PageBreak()]
# ---- answers
q=lambda i:A[f"Q{i}"]["rows"]
ans={1:f"{q(1)[0]['delivered_orders']:,}",
 2:"; ".join(f"{i+1}. {r['city']} Rs {r['net_gmv']:,.2f}" for i,r in enumerate(q(2))),
 3:f"{q(3)[0]['night_share_pct']}%", 4:"Night Rs 475.08; day Rs 575.30", 5:"Night 80.31%; day 66.58%",
 6:"Night Rs -21.52; day Rs 97.17", 7:"Hyderabad (Rs -52.14 per night order)", 8:"85.72% (7,687 of 8,968)",
 9:"Night 2.719%; day 1.810%", 10:"3,702", 11:"102,224",
 12:"Free 0.7467 (15,754 / 21,098); control 0.6501 (13,589 / 20,902); lift +14.85%"}
story+=[H("The 12 questions"),T([["#","Question","Answer"]]+[[str(i),A[f"Q{i}"]["title"],f"<b>{ans[i]}</b>"] for i in range(1,13)],[28,214,280],9),
 Spacer(1,8),h("Queries"),P("SQLite, run on the tables built by clean.py. The view order_margin and table store_nights are defined in views.sql.")]
for i in range(1,13): story+=[P(f"<b>Q{i}</b>"),Preformatted(A[f"Q{i}"]["sql"].split("\n",1)[1],S["Code"],maxLineLength=125,newLineChars="")]
story+=[h("Definitions that affect the numbers"),*B([
 "Refunds are dated by the parent order. Every refund row is stamped 6 hours after its order, which would otherwise move night refunds into day.",
 "Margin follows cost_sheet.json and does not deduct refunds. Deducting refunded GMV in full gives night Rs -34.44 and day about Rs 87.",
 "Duplicates were removed before test orders. The 3,702 includes duplicated test rows; removing tests first would give 3,685.",
 "All 896 store-nights had at least one order (minimum 10), so there is no idle store-night cost to add."])]
# ---- quality
log=rd("cleaning_log.csv")
story+=[PageBreak(),H("Data quality"),T([["Issue / step","Rows affected","Before","After","Fix"]]+[[r.step,f"{r.rows_affected:,}",f"{r.rows_before:,}",f"{r.rows_after:,}",r.fix] for r in log.itertuples()],[130,62,52,52,226]),
 Spacer(1,6),P("<b>Why time zones matter.</b> Among delivered orders kept from legacy_pos (95,320), reading the UTC stamp as IST would put 15,602 on the wrong side of the night/day line."),
 P("<b>Checks.</b> Every ISO 'Z' stamp is from legacy_pos and every other stamp from app. After converting time and city, repeated order_id and status rows are identical. All refunds link to a delivered order, with no order refunded twice. No delivered order lacks a delivery time. Store city matches order city after standardising.")]
# ---- unit economics
def ue(df,first):
    cols=["orders","gmv","discount","net_revenue","rider","packaging","store","cm","cm_after"]
    df=df.copy(); df["cm_after"]=df.cm-df.refund
    return [first+["Orders","GMV","Disc.","Net rev.","Rider","Pack","Store","CM","CM after refunds"]]+[[*[str(r[k.lower()]) for k in first],f"{r['orders']:,.0f}",*[f"{r[c]:.1f}" for c in cols[1:]]] for _,r in df.iterrows()]
story+=[PageBreak(),H("Unit economics (since launch, Rs per order)"),
 P("Net revenue = 22% x (GMV - discount) + delivery fee. CM = net revenue - rider - packaging - store. Night store cost (Rs 2,300 per store per night) is split over that store-night's orders."),
 h("By hour band"),T(ue(rd("unit_economics_band.csv"),["Band"])),h("By city and hour band"),T(ue(rd("unit_economics_city_band.csv"),["City","Band"]),size=7)]
s=rd("scenarios.csv")
story+=[PageBreak(),h("Night pricing scenarios by city"),
 P("All of a city's customers are assumed to behave like one experiment arm. Rider, packaging and store costs as above. Weekly figures in Rs."),
 T([["Window","City","Policy","Orders per store-night","Break-even","CM per week","CM per week after refunds"]]+[[r.window,r.city,r.policy,f"{r.orders_per_store_night:.1f}",f"{r.breakeven_orders_per_store_night:.1f}",f"{r.weekly_cm:,.0f}",f"{r.weekly_cm_after_refunds:,.0f}"] for r in s.itertuples()]),
 Spacer(1,6),P("<b>On-time caution.</b> Night shows 80.31% against 66.58% by day only because the night promise is 15 minutes and the day promise 10. Average delivery takes 12.5 minutes at night and 9.1 by day. Within 10 minutes, night is 28.4% and day 66.6%.")]
# ---- experiment
b=rd("exp_balance.csv"); r=rd("exp_results.csv"); w=rd("exp_weekly.csv"); n=rd("exp_novelty.csv")
fmt=lambda x:"" if pd.isna(x) else (f"{x:,.4f}" if abs(x)<10 else f"{x:,.2f}")
pv=lambda p:"<0.0001" if p<1e-4 else f"{p:.4f}"
story+=[PageBreak(),H("Experiment readout: free night delivery vs control"),
 P("Unit of randomisation: customer (42,000 assigned on 28 Sep). All assigned users are counted, including those who never ordered at night. Control paid Rs 25 per night order; free-delivery users paid Rs 0."),
 h("Randomisation"),T([["Check","Control","Free","p","Std. diff."]]+[[x.check,fmt(x.control),fmt(x.free),pv(x.p),fmt(x.smd)] for x in b.itertuples()],[200,80,80,60,60]),
 P("Group sizes, city mix and pre-launch behaviour are balanced. Signup date differs significantly (p = 0.009) but by about 3 days (standardised difference 0.03), which is too small to matter. Adjusting for pre-launch orders (CUPED) leaves the frequency effect unchanged."),
 h("Effects over 8 weeks"),T([["Metric","Control","Free","Difference","95% CI","p"]]+[[x.metric,fmt(x.control),fmt(x.free),fmt(x.diff),f"{fmt(x.ci_low)} to {fmt(x.ci_high)}",pv(x.p)] for x in r.itertuples()],[180,55,55,55,120,45]),
 P("Tests are two-sided normal approximations; per-order metrics use the delta method because orders cluster within users. The many metrics are not corrected for multiple testing, so read the p = 0.02 results with that in mind. Night AOV and contribution per night order compare different mixes of buyers, so they describe rather than isolate causes.")]
fig,ax=plt.subplots(figsize=(7,2.8))
ax.errorbar(w.week_since_launch,w["diff"],yerr=[w["diff"]-w.ci_low,w.ci_high-w["diff"]],marker="o",capsize=3); ax.axhline(0,color="grey",lw=.8)
ax.set_xlabel("Week since launch"); ax.set_ylabel("Free minus control\nnight orders per user"); plt.tight_layout(); plt.savefig("novelty.png",dpi=160)
story+=[h("Novelty effect"),Image("novelty.png",width=500,height=200),
 T([["Week","Control","Free","Lift %","p"]]+[[str(x.week_since_launch),f"{x.control:.4f}",f"{x.free:.4f}",f"{x.lift_pct:.1f}",pv(x.p)] for x in w.itertuples()],[50,80,80,60,60]),
 P(f"The absolute gap (per user per week) was {n['diff'][0]:.4f} in weeks 1-2 and {n['diff'][1]:.4f} in weeks 5-8; the change is {n['diff'][2]:.4f} (95% CI {n.ci_low[2]:.4f} to {n.ci_high[2]:.4f}). The lift fades as free users fall back towards control."),
 h("Could the result be wrong?"),*B([
 "The 8-week average (+14.9%) overstates what would persist. Week 8 alone shows no lift, but one week is noisy (CI about -7.5% to +7.5%); weeks 5-8 together still show +7.5%.",
 "Users share stores and riders, so one group's extra demand could affect the other's delivery times.",
 "Users may know others got free delivery. A NIGHT15 promo also ran at night in both groups.",
 "Eight weeks cannot show long-run retention."])]
# ---- bonus
d=rd("bonus_day_behaviour.csv"); f=rd("forecast.csv"); bt=rd("forecast_backtest.csv"); ci=open("bonus_did.txt").read().split(",")
story+=[PageBreak(),H("Bonus: do night users order more in the day?"),
 T([["Customer group","Users","Day orders per user, 8 weeks before","8 weeks after","Change"]]+[["Night users" if x.night_user else "Others",f"{x.users:,}",f"{x.day_orders_pre:.3f}",f"{x.day_orders_post:.3f}",f"{x.change:+.3f}"] for x in d.itertuples()]),
 P(f"No. The difference in changes is {ci[0]} day orders per user (95% CI {ci[1]} to {ci[2]}). This comparison is observational, since users chose to order at night. The randomised comparison also shows no significant day effect (+0.033, p = 0.28)."),
 h("Bonus: 4-week night demand forecast"),
 P("Day-of-week pattern times a level. Two candidates were tested on the last 14 days: "+"; ".join(f"{x.model}: MAPE {x.holdout_mape_pct:.1f}%" for x in bt.itertuples())+". The better one is used."),
 P(f"<b>Forecast for 23 Nov to 20 Dec: {f.forecast.sum():,.0f} night orders in total</b>, about {f.forecast.mean():.0f} a night. It assumes the current half-free policy, stores and no holiday effects; it does not apply if the memo's changes go ahead. Daily values with ranges are in forecast.csv."),
 h("Dashboard"),P("Streamlit app in app.py: filters for city, hour band, week and experiment group; orders, GMV, AOV, margin per order, repeat rate and on-time %; breakdowns, weekly trend, city to store to date to order drill-down, and weekly experiment view. Its headline night figures match Q4, Q5, Q6 and Q8."),
 h("AI judgment"),
 P("<b>Where AI helped.</b> Claude (Anthropic) profiled the raw files and wrote the cleaning code, SQL, statistics, dashboard and this report."),
 P("<b>How it was checked.</b> verify.py recomputes questions 1-9, 11 and 12 in plain pandas straight from the raw files, taking city from the store rather than the cleaned text. It matched. It was written by the same AI, so it catches coding mistakes but not a shared wrong definition."),
 P("<b>One place it was wrong.</b> An early exploratory script removed test orders before duplicates and got 3,685 duplicates instead of 3,702. The 17-row gap is duplicated test orders. The pipeline now removes duplicates first and the report states both figures."),]
SimpleDocTemplate("Zippto_Night_Owl_Report.pdf",pagesize=A4,leftMargin=36,rightMargin=36,topMargin=36,bottomMargin=36).build(story)

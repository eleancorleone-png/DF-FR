"""Program-only read model for frozen real-book native virtual policy runs; observed risk, not continuous."""
from fractions import Fraction as F
import json,hashlib
from pathlib import Path
P=Path(__file__).resolve().parent
raw=(P/"native-week-strategy-first-private.json").read_bytes();assert hashlib.sha256(raw).hexdigest()=="a2a9ebf09d1ddb1a99e62b0b2de26f753c7ab6c49c6840ffeb484ef6e0f0d8fd"
d=json.loads(raw);assert len(d["rows"])==16 and not d["errors"];out=[]
for r in d["rows"]:
 c=F(r["cap"]);nav=[c]+[F(x["marked_equity"]) for x in r["decisions"]]+[F(r["ending_sample_equity"])];peak=c;dd=F(0)
 for n in nav:
  peak=max(peak,n);dd=max(dd,(peak-n)/peak)
 fees=sum((F(f["fee"]) for f in r["fills"]),F(0));turnover=sum((F(f["qty"])*F(f["price"]) for f in r["fills"]),F(0));funding=sum((F(x["flow"]) for x in r["rates"]),F(0));assert abs(funding-F(r["funding"]))<F(".000001")
 base=F(r["base_wallet"]);native=F(r["native_wallet"]);assert abs(base-native)<F(".000001")
 pos=F(r["ending_position"]);assert pos==0
 gross=base-c+fees;net=nav[-1]-c;assert abs(net-(gross-fees+funding))<F(".000001")
 assert len(r["decisions"])==len(r["rates"])==168
 out.append(dict(policy=r["policy"],capital=c,net=net/c,gross=gross/c,fee=fees/c,funding=funding/c,turnover=turnover/c,dd=dd,orders=len(r["orders"]),fills=len(r["fills"]),partial=sum(o["status"]=="CANCELED" and F(o["filled"])>0 for o in r["orders"]),zero=sum(o["status"]=="CANCELED" and F(o["filled"])==0 for o in r["orders"])))
def avg(group,k):return float(sum(x[k] for x in group)/len(group))
summary=[]
for p in ("cash","hold","trend","reversion"):
 g=[x for x in out if x["policy"]==p]
 summary.append(dict(policy=p,scenarios=len(g),negative=sum(x["net"]<0 for x in g),positive=sum(x["net"]>0 for x in g),flat=sum(x["net"]==0 for x in g),mean_net_return_proxy=avg(g,"net"),mean_gross_realized_return_proxy=avg(g,"gross"),mean_fee_to_capital=avg(g,"fee"),mean_funding_to_capital=avg(g,"funding"),mean_turnover_to_capital=avg(g,"turnover"),mean_observed_sample_drawdown=avg(g,"dd"),range_observed_sample_drawdown=[float(min(x["dd"] for x in g)),float(max(x["dd"] for x in g))],orders=sum(x["orders"] for x in g),fills=sum(x["fills"] for x in g),partial_orders=sum(x["partial"] for x in g),zero_fill_orders=sum(x["zero"] for x in g)))
print(json.dumps(dict(status="L1_NATIVE_WEEK_PROGRAM_RISK_AND_ECONOMIC_DECOMPOSITION",scenarios=len(out),observed_equity_samples_per_scenario=170,continuous_drawdown="UNKNOWN",policy_results=summary,qualified_strategies=0,raw_rows_public=0,real_orders=0,scope="Observed sample risk and exact cash decomposition of virtual native fills, actual rates with prior-index settlement proxy, no live fill, account, fees history or continuous risk truth. Four capital groups are repeated same source, not independent evidence; no strategy qualification."),sort_keys=True,indent=2))

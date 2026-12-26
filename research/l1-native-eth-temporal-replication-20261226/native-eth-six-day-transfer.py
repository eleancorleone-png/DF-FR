"""Execute the unchanged ETH policy code on remaining six fixed days, independently reset.
Plan frozen before week book acquisition. One correlated provider week; not final OOS qualification.
"""
from pathlib import Path
from decimal import Decimal as D
from fractions import Fraction as F
import json,hashlib,datetime as dt,importlib.util,sys,collections,traceback
P=Path(__file__).resolve().parent
SRC=P/"native-eth-day-strategy-research.py"
assert hashlib.sha256(SRC.read_bytes()).hexdigest()=="bb7e19152fc431bebd89fad910aea89a0e32436b18bff2c260643e56bddf406e"
spec=importlib.util.spec_from_file_location("frozen_eth_day_policy",SRC);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
raw=(P/"native-eth-week-strategy-inputs-private.json").read_bytes()
pin=json.loads((P/"native-eth-week-input-summary.json").read_text())["private_sha256"];assert hashlib.sha256(raw).hexdigest()==pin
x=json.loads(raw);U=dt.timezone.utc
dates=["2026-12-03","2026-12-05","2026-12-06","2026-12-07","2026-12-08","2026-12-09"];out=[];errors=[];actual=0;days=[]
smoke="--smoke" in sys.argv
for date in dates[:1] if smoke else dates:
 t=int(dt.datetime.fromisoformat(date).replace(tzinfo=U).timestamp()*1e9);end=t+86400*10**9
 books=[b for b in x["books"] if t<=b["decision_ns"]<end];rates=[r for r in x["rates"] if t<=r["time_ns"]<end]
 if len(books)!=24 or len(rates)!=24:
  days.append(dict(day=date,status="INCOMPLETE_INPUT_DAY",books=len(books),rates=len(rates)));continue
 # No engine or policy modifications: bind this day's input and reset account per run.
 m.books=books;m.rates=rates;m.bookmap={b["decision_ns"]:b for b in books};m.ratemap={r["time_ns"]:r for r in rates}
 p={}
 for policy in ("cash","hold","trend","reversion"):
  for cap in ([D(1000)] if smoke else list(map(D,[1000,10000,100000,1000000]))):
   try:
    r=m.run(policy,cap);a=m.audit(r);actual+=1
    out.append(dict(day=date,case=r))
    p.setdefault(policy,[]).append(dict(result=a["ending_sample_equity"]/F(cap)-1,orders=len(r["orders"]),fills=len(r["fills"]),remaining=bool(a["remaining"])))
   except Exception as ex:
    errors.append(dict(day=date,policy=policy,cap=str(cap),error=type(ex).__name__,line=traceback.extract_tb(ex.__traceback__)[-1].lineno,detail=str(ex)[:200]))
 day=dict(day=date,status="COMPLETE" if all(len(p.get(k,[]))==(1 if smoke else 4) for k in ("cash","hold","trend","reversion")) else "PARTIAL")
 day["policies"]=[dict(policy=k,scenarios=len(g),mean_return_proxy=float(sum(v["result"] for v in g)/len(g)),positive=sum(v["result"]>0 for v in g),negative=sum(v["result"]<0 for v in g),flat=sum(v["result"]==0 for v in g),orders=sum(v["orders"] for v in g),fills=sum(v["fills"] for v in g),remaining_positions=sum(v["remaining"] for v in g)) for k,g in p.items()];days.append(day)
summary=[]
for p in ("cash","hold","trend","reversion"):
 g=[z for day in days if day["status"]=="COMPLETE" for z in day["policies"] if z["policy"]==p]
 summary.append(dict(policy=p,complete_days=len(g),positive_mean_days=sum(z["mean_return_proxy"]>0 for z in g),negative_mean_days=sum(z["mean_return_proxy"]<0 for z in g),flat_days=sum(z["mean_return_proxy"]==0 for z in g),mean_daily_return_proxy=sum(z["mean_return_proxy"] for z in g)/len(g) if g else None,account_positive=sum(z["positive"] for z in g),account_negative=sum(z["negative"] for z in g),account_flat=sum(z["flat"] for z in g)))
name="smoke" if smoke else "full";(P/f"native-eth-six-day-{name}-private.json").write_text(json.dumps(dict(rows=out,errors=errors),sort_keys=True))
print(json.dumps(dict(status="L1_ETH_SIX_DAY_FIXED_EXPLORATORY_REPLICATION" if not errors else "PARTIAL_OR_FAILED",source_sha256=pin,policy_source_sha256=hashlib.sha256(SRC.read_bytes()).hexdigest(),planned_days=1 if smoke else 6,completed_days=sum(z["status"]=="COMPLETE" for z in days),cases_run=actual,errors=len(errors),summary=summary,by_day=days,qualified_strategies=0,raw_rows_public=0,real_orders=0,scope="Six predetermined remaining days excluding first positive day; identical fixed policy and capital groups reset daily, actual prior observed hourly depth and official hourly rates; same source/week, correlated not formal independent OOS. All incomplete or failed days retained. No deployment or actual market fills."),sort_keys=True,indent=2))
if errors:sys.exit(2)

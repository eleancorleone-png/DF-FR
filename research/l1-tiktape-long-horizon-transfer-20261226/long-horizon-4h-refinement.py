"""Frozen retrospective BTC/ETH daily-reset price-proxy transfer on TikTape CC BY 4.0 sample.
No actual execution, no book/mark or fee-history truth; prices are trade OHLC proxy and hypothetical stress.
"""
import json,hashlib,datetime as dt,collections
from fractions import Fraction as F
from pathlib import Path
import pyarrow.parquet as pq
P=Path(__file__).resolve().parent
def load(name,sha):
 p=P/name;assert hashlib.sha256(p.read_bytes()).hexdigest()==sha;return pq.read_table(p).to_pylist()
C=load("ohlcv_1h.parquet","f5507a1ceb8bc00305d41e8294488c29bfa06566a9f0f2149399a7fedbed040c")
R=load("funding_1h.parquet","ab785aca3b60b565f8c4ed3d63c9e205d7a0b9dcab38695928105cfb3dc0f0ff")
U=dt.timezone.utc;H=3600000;DAY=24*H
start=int(dt.datetime(2025,11,1,tzinfo=U).timestamp()*1000);end=int(dt.datetime(2026,11,1,tzinfo=U).timestamp()*1000);boundary=int(dt.datetime(2026,5,1,tzinfo=U).timestamp()*1000);fee=F(".00045");stress=[F(0),F("4.260203779747465")/10000]
policies=["cash","hold","trend","reversion"]
def proxy(d,policy,shock,cand,rate):
 wallet=F(1);pos=avg=F(0);cashcheck=F(1);fund=fees=turnover=gross=F(0);peak=wallet;dd=F(0);orders=checks=0
 for j in range(24):
  t=d+j*H;price=cand[t][0];r=rate[t]
  if pos:
   if t-2*H not in cand:return dict(status="REJECT_MISSING_PRIOR_REFERENCE",executed_proxy_steps=orders,checks=checks)
   flow=-pos*cand[t-2*H][1]*r;wallet+=flow;cashcheck+=flow;fund+=flow
  assert wallet+pos*(price-avg)==cashcheck+pos*price
  equity=wallet+pos*(price-avg);peak=max(peak,equity);dd=max(dd,(peak-equity)/peak);checks+=1
  desired=pos>0
  if j==23:desired=False
  elif j>=3 and (j-3)%4==0:
   if policy=="trend":desired=cand[t-2*H][1]>cand[t-3*H][1]
   elif policy=="reversion":desired=cand[t-2*H][1]<cand[t-3*H][1]
  if desired and not pos:
   px=price*(1+shock);q=wallet*F(".50")/(px*(1+fee)) if wallet>0 else F(0)
   fc=q*px*fee;assert q*px+fc<=wallet*F(".50");wallet-=fc;cashcheck-=q*px+fc;fees+=fc;turnover+=q*px;pos=q;avg=px;orders+=int(q>0)
  elif not desired and pos:
   px=price*(1-shock);n=pos*px;fc=n*fee;profit=pos*(px-avg);wallet+=profit-fc;cashcheck+=n-fc;gross+=profit;fees+=fc;turnover+=n;pos=avg=F(0);orders+=1
  assert wallet+pos*(price-avg)==cashcheck+pos*price
  eq=wallet+pos*(price-avg);peak=max(peak,eq);dd=max(dd,(peak-eq)/peak);checks+=1
 assert pos==0 and wallet==cashcheck and wallet-1==gross-fees+fund
 return dict(status="COMPLETE",net=wallet-1,gross=gross,fee=fees,funding=fund,turnover=turnover,drawdown=dd,orders=orders,checks=checks)

prev=json.loads((P/"long-horizon-private-results.json").read_bytes())["results"];prev={(x["coin"],x["day_ms"],x["policy"],x["stress_arm"]):x for x in prev}
out=[]
for coin in ("BTC","ETH"):
 cand={r["open_time_ms"]:(F(str(r["open"])),F(str(r["close"]))) for r in C if r["coin"]==coin}
 rate={r["time_ms"]//H*H:F(str(r["funding_rate"])) for r in R if r["coin"]==coin}
 for day in range(start,end,DAY):
  for policy in ("trend","reversion"):
   for k,shock in enumerate(stress):
    x=proxy(day,policy,shock,cand,rate);assert x["status"]=="COMPLETE"
    old=prev[(coin,day,policy,k)]
    out.append(dict(coin=coin,day_ms=day,period="earlier" if day<boundary else "later",policy=policy,stress_arm=k,**x,hourly_net=F(old["net"]),hourly_fee=F(old["fee"]),hourly_turnover=F(old["turnover"]),hourly_drawdown=F(old["drawdown"])))
assert len(out)==2920
(P/"long-horizon-4h-private.json").write_text(json.dumps([{k:str(v) if isinstance(v,F) else v for k,v in x.items()} for x in out],sort_keys=True))
groups=[]
for coin in ("BTC","ETH"):
 for period in ("earlier","later","all"):
  for k in (0,1):
   for p in ("trend","reversion"):
    g=[x for x in out if x["coin"]==coin and x["policy"]==p and x["stress_arm"]==k and (period=="all" or x["period"]==period)]
    def a(v):return float(sum(x[v] for x in g)/len(g))
    groups.append(dict(coin=coin,period=period,stress_arm=k,policy=p,days=len(g),positive_days=sum(x["net"]>0 for x in g),mean_4h_net=a("net"),mean_hourly_net=a("hourly_net"),mean_4h_gross=a("gross"),mean_4h_fee=a("fee"),mean_hourly_fee=a("hourly_fee"),mean_4h_turnover=a("turnover"),mean_hourly_turnover=a("hourly_turnover"),mean_4h_observed_drawdown=a("drawdown"),better_than_hourly_days=sum(x["net"]>x["hourly_net"] for x in g)))
print(json.dumps(dict(status="L1_FIXED_4H_TURNOVER_REFINEMENT",attribution="Hyperliquid OHLCV sample by TikTape (tiktape.xyz); source market data Hyperliquid. CC BY 4.0",matched_cases=len(out),exact_account_checks=sum(x["checks"] for x in out),proxy_transactions=sum(x["orders"] for x in out),results=groups,qualified_strategies=0,raw_rows_public=0,real_orders=0,scope="Fixed 4h state update schedule compared with hourly on same already examined source and proxy semantics; economic exploratory result only, no independent OOS or actual execution."),sort_keys=True,indent=2))

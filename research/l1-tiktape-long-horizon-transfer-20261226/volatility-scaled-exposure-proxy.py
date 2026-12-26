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
def proxy(d,policy,shock,cand,rate,alloc):
 wallet=F(1);pos=avg=F(0);cashcheck=F(1);fund=fees=turnover=gross=F(0);peak=wallet;dd=F(0);orders=checks=0
 for j in range(24):
  t=d+j*H;price=cand[t][0];r=rate[t]
  if pos:
   if t-2*H not in cand:return dict(status="REJECT_MISSING_PRIOR_REFERENCE",executed_proxy_steps=orders,checks=checks)
   flow=-pos*cand[t-2*H][1]*r;wallet+=flow;cashcheck+=flow;fund+=flow
  assert wallet+pos*(price-avg)==cashcheck+pos*price
  equity=wallet+pos*(price-avg);peak=max(peak,equity);dd=max(dd,(peak-equity)/peak);checks+=1
  desired=False
  if j!=23:
   if policy=="hold":desired=True
   elif j>=3 and policy=="trend":desired=cand[t-2*H][1]>cand[t-3*H][1]
   elif j>=3 and policy=="reversion":desired=cand[t-2*H][1]<cand[t-3*H][1]
  if desired and not pos:
   px=price*(1+shock);q=wallet*alloc/(px*(1+fee)) if wallet>0 else F(0)
   fc=q*px*fee;assert q*px+fc<=wallet*alloc;wallet-=fc;cashcheck-=q*px+fc;fees+=fc;turnover+=q*px;pos=q;avg=px;orders+=int(q>0)
  elif not desired and pos:
   px=price*(1-shock);n=pos*px;fc=n*fee;profit=pos*(px-avg);wallet+=profit-fc;cashcheck+=n-fc;gross+=profit;fees+=fc;turnover+=n;pos=avg=F(0);orders+=1
  assert wallet+pos*(price-avg)==cashcheck+pos*price
  eq=wallet+pos*(price-avg);peak=max(peak,eq);dd=max(dd,(peak-eq)/peak);checks+=1
 assert pos==0 and wallet==cashcheck and wallet-1==gross-fees+fund
 return dict(status="COMPLETE",net=wallet-1,gross=gross,fee=fees,funding=fund,turnover=turnover,drawdown=dd,orders=orders,checks=checks)

import math,statistics
from decimal import Decimal as D,ROUND_DOWN
def floor8(v):return F(D(str(v)).quantize(D(".00000001"),rounding=ROUND_DOWN))
out=[];params=[]
for coin in ("BTC","ETH"):
 cand={r["open_time_ms"]:(F(str(r["open"])),F(str(r["close"]))) for r in C if r["coin"]==coin}
 rate={r["time_ms"]//H*H:F(str(r["funding_rate"])) for r in R if r["coin"]==coin}
 days=collections.defaultdict(list)
 for r in C:
  if r["coin"]==coin:days[r["open_time_ms"]//DAY].append(r)
 rv={}
 for t,rs in days.items():
  v=math.fsum(math.log(x["close"]/x["open"])**2 for x in rs)
  rv[t]=None if v<=0 or any(x["volume"]==0 for x in rs) else v
 first=min(rv);fore={}
 for t in sorted(rv):
  if t-first<15 or rv[t] is None:continue
  a=[rv[d] for d in range(first,t-1) if rv[d] is not None];b=[rv[d] for d in range(t-8,t-1)]
  if len(a)<14 or any(x is None for x in b):continue
  fore[t]=math.sqrt((math.fsum(a)/len(a))*(math.fsum(b)/7))
 earlier=[h for t,h in fore.items() if t*DAY<boundary];ref=statistics.median(earlier)
 def allocation(h):return floor8(.5*min(1.,math.sqrt(ref/h)))
 equal=F((sum(allocation(h) for h in earlier)/len(earlier)*100000000).__floor__(),100000000)
 params.append(dict(coin=coin,calibration_day_count=len(earlier),risk_reference=ref,fixed_earlier_matched_allocation=float(equal)))
 later={t:h for t,h in fore.items() if t*DAY>=boundary}
 for t,h in sorted(later.items()):
  for arm,alloc in [("fixed_half",F(".50")),("earlier_mean_constant",equal),("dynamic",allocation(h))]:
   assert 0<=alloc<=F(".50")
   for k,shock in enumerate(stress):
    r=proxy(t*DAY,"hold",shock,cand,rate,alloc);assert r["status"]=="COMPLETE";out.append(dict(coin=coin,day=t,arm=arm,stress_arm=k,allocation=alloc,**r))
assert len(out)==2208
summ=[]
for coin in ("BTC","ETH"):
 for k in (0,1):
  for arm in ("fixed_half","earlier_mean_constant","dynamic"):
   g=[x for x in out if x["coin"]==coin and x["arm"]==arm and x["stress_arm"]==k];r=[float(x["net"]) for x in g]
   summ.append(dict(coin=coin,stress_arm=k,arm=arm,n=len(g),mean_allocation=float(sum(x["allocation"] for x in g)/len(g)),mean_net_proxy=statistics.mean(r),daily_net_proxy_std=statistics.pstdev(r),daily_loss_days=sum(x<0 for x in r),mean_observed_drawdown=float(sum(x["drawdown"] for x in g)/len(g)),worst_day_proxy=min(r),mean_fee=float(sum(x["fee"] for x in g)/len(g))))
(P/"volatility-scaled-proxy-private.json").write_text(json.dumps([{k:str(v) if isinstance(v,F) else v for k,v in x.items()} for x in out],sort_keys=True))
print(json.dumps(dict(status="L1_PRIOR_RISK_SCALING_MATCHED_BASELINE",cases=len(out),exact_account_checks=sum(x["checks"] for x in out),calibration=params,results=summ,raw_rows_public=0,real_orders=0,qualified_strategies=0,scope="Capped daily allocation using prior forecast and earlier-only calibration, fixed earlier-mean matched exposure baseline. Later slice of previously examined source, no actual fills, no investment recommendation or independent OOS. Lower drawdown not necessarily edge; actual exposure may differ.",attribution="Hyperliquid OHLCV sample by TikTape (tiktape.xyz); CC BY 4.0."),sort_keys=True,indent=2))

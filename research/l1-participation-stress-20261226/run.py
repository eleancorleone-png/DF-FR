"""L1 bounded historical tape-participation stress; strictly fictional fills.
No account, live trading, actual execution liquidity or strategy claim.
"""
import argparse,csv,datetime as dt,hashlib,io,json,zipfile
from pathlib import Path
from decimal import Decimal as D,localcontext
PIN="0737ae1f13ec7f33177e711df06cc43cc64406c2a18929053aa29f248c33ea95"
BASE=int(dt.datetime(2026,12,20,tzinfo=dt.timezone.utc).timestamp())*1000000
DELAYS=(0,1,5,30);CAPS=(D(0),D(".001"),D(".01"));SCALES=(1000,10000,100000,1000000)
FEE=D(".001");HORIZON=10
def load_windows(source):
 raw=source.read_bytes();assert hashlib.sha256(raw).hexdigest()==PIN
 windows={(h,d):[] for h in range(24) for d in DELAYS};n=0;first=None;last=None
 with zipfile.ZipFile(io.BytesIO(raw)) as z:
  with z.open(z.namelist()[0]) as f:
   for row in csv.reader(io.TextIOWrapper(f,encoding="utf8")):
    t=int(row[5]);p=D(row[1]);q=D(row[2]);h=(t-BASE)//(3600*1000000);assert 0<=h<24 and p>0 and q>=0
    if first is None:first=p
    last=p;n+=1
    offset=(t-BASE-h*3600*1000000)
    for d in DELAYS:
     if d*1000000<=offset<(d+HORIZON)*1000000:windows[h,d].append((t,p,q))
 assert n==946860
 return windows,first,last,n
def one(windows,first,last,scale,delay,cap):
 cash=D(scale);pos=D(0);target_size=D(scale)*D(".1")/first
 full=partial=none=not_needed=0;fills=0;fees=D(0);turnover=D(0);requested=D(0);filled=D(0);rejected_cash=0
 for h in range(24):
  target=target_size if h%2==0 else D(0);order=target-pos
  if order==0:not_needed+=1;continue
  sign=1 if order>0 else -1;remaining=abs(order);requested+=remaining;posted=D(0)
  for t,p,q in windows[h,delay]:
   available=q*cap
   if available<=0:continue
   vol=min(remaining,available)
   if sign>0:
    affordable=cash/(p*(1+FEE));safe=min(vol,affordable)
    if safe<vol:rejected_cash+=1
    vol=safe
   else:vol=min(vol,pos)
   if vol<=0:continue
   notional=vol*p;fee=notional*FEE
   pos+=D(sign)*vol;cash-=D(sign)*notional+fee
   fees+=fee;turnover+=notional;posted+=vol;remaining-=vol;fills+=1
   assert cash>=D("-1e-38") and pos>=D("-1e-38")
   if remaining==0:break
  filled+=posted
  if posted==0:none+=1
  elif remaining==0:full+=1
  else:partial+=1
 nav=cash+pos*last
 # This is a proxy marked value, not actual P&L or risk capacity.
 fmt=lambda x:str(x.quantize(D(".00000001")))
 return {"virtual_scale":scale,"delay_s":delay,"hypothetical_participation_fraction":str(cap),"window_seconds":HORIZON,"fee_assumed_bps_per_side":10,
  "decisions":24,"full_targets":full,"partial_targets":partial,"none_targets":none,"no_target_change":not_needed,"hypothetical_fill_posts":fills,
  "cash_cap_events":rejected_cash,"target_completion_fraction":fmt(filled/requested) if requested else None,"remaining_base_position":fmt(pos),
  "marked_virtual_value":fmt(nav),"assumed_fees":fmt(fees),"hypothetical_turnover":fmt(turnover)}
def main(source):
 windows,first,last,n=load_windows(source)
 with localcontext() as ctx:
  ctx.prec=40
  scenarios=[one(windows,first,last,s,d,c) for s in SCALES for d in DELAYS for c in CAPS]
  assert all(x["full_targets"]+x["partial_targets"]+x["none_targets"]+x["no_target_change"]==24 for x in scenarios)
  zero=[x for x in scenarios if x["hypothetical_participation_fraction"]=="0"]
  assert all(x["hypothetical_fill_posts"]==0 and D(x["marked_virtual_value"])==x["virtual_scale"] and D(x["assumed_fees"])==0 for x in zero)
  return {"source_sha256":PIN,"actual_records":n,"windows":len(windows),"scenarios":scenarios,"zero_capacity_controls":len(zero),
    "raw_rows_public":0,"real_orders":0,"scope":"L1 counterfactual only; fraction of reported aggregate quantity within 10s is an assumed stress envelope, not book liquidity, fill probability, impact or capacity. Fixed hourly long/flat probes; no strategy qualification."}
if __name__=="__main__":
 a=argparse.ArgumentParser();a.add_argument("source");p=a.parse_args()
 print(json.dumps(main(Path(p.source)),indent=2,sort_keys=True))

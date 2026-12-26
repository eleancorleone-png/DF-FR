"""L1 exploratory matching of actual historical funding events to hourly mark candle opens.
Private data only, not a real order, not exact settlement reconstruction.
"""
from pathlib import Path
from decimal import Decimal,localcontext
import argparse,csv,datetime as dt,hashlib,io,json,zipfile
PINS={"um-BTC-funding-Nov":"984610400ab023b5f275c6cb8fcc748270d56738524f70809111349d462fe6d2","um-BTC-mark-1h-Nov":"d70aa5a282b213d105f073af96a99369a88b53c756c5acd790872acd139876d9"}
def read(root,name):
 p=root/(name+".zip");b=p.read_bytes();d=hashlib.sha256(b).hexdigest();assert d==PINS[name]==(root/(name+".CHECKSUM")).read_text().split()[0]
 with zipfile.ZipFile(io.BytesIO(b)) as z:
  assert len(z.namelist())==1 and z.testzip() is None
  with z.open(z.namelist()[0]) as f:return list(csv.DictReader(io.TextIOWrapper(f,encoding="utf-8-sig")))
def run(root):
 fr=read(root,"um-BTC-funding-Nov");mr=read(root,"um-BTC-mark-1h-Nov")
 base=int(dt.datetime(2026,11,1,tzinfo=dt.timezone.utc).timestamp())*1000
 end=base+30*86400000
 mark={}
 for r in mr:
  t=int(r["open_time"]);assert int(r["close_time"])==t+3600000-1 and t not in mark
  o,h,l,c=map(Decimal,[r[k] for k in ("open","high","low","close")]);assert all(x.is_finite() for x in (o,h,l,c)) and 0<l<=min(o,c)<=max(o,c)<=h
  mark[t]=o
 assert sorted(mark)==list(range(base,end,3600000))
 events=[]
 for r in fr:
  t=int(r["calc_time"]);h=int(r["funding_interval_hours"]);rate=Decimal(r["last_funding_rate"]);assert rate.is_finite() and h>0 and base<=t<end
  events.append((t,h,rate))
 assert len({t for t,_,_ in events})==len(events);events.sort()
 # Match exact timestamp, no nearest-neighbor substitution.
 matched=[(t,h,r,mark[t]) for t,h,r in events if t in mark]
 with localcontext() as ctx:
  ctx.prec=40
  rate_sum=sum((r for _,_,r in events),Decimal(0))
  # Hypothetical fixed 1 base-unit notional at hourly opening mark proxy.
  proxy_long=sum((-price*r for _,_,r,price in matched),Decimal(0))
  proxy_short=-proxy_long
  fmt=lambda x:str(x.quantize(Decimal("0.00000001")))
  return {"id":"BINANCE-FUNDING-MARK-EXPLORATION","event_count":len(events),"mark_rows":len(mark),"exact_time_matches":len(matched),
    "unmatched_events":len(events)-len(matched),"reported_intervals_hours":sorted({h for _,h,_ in events}),
    "positive_rate_events":sum(r>0 for _,_,r in events),"negative_rate_events":sum(r<0 for _,_,r in events),"zero_rate_events":sum(r==0 for _,_,r in events),
    "simple_rate_sum":fmt(rate_sum),"proxy_long_funding_per_one_base_unit_quote":fmt(proxy_long),"proxy_short_funding_per_one_base_unit_quote":fmt(proxy_short),
    "virtual_symmetric_cancellation":proxy_long+proxy_short==0,"source_sha256":PINS,
    "interpretation":"hourly mark OPEN as exploratory timestamp proxy, not authenticated exact settlement mark, no evidence of historical publication time or actual cash flow","scope":"L1 only, no real positions/orders","raw_rows_public":0}
if __name__=="__main__":
 ap=argparse.ArgumentParser();ap.add_argument("directory");a=ap.parse_args();print(json.dumps(run(Path(a.directory)),indent=2,sort_keys=True))

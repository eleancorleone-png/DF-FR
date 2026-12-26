"""L1 real price-level snapshot diagnostics; static book walking only (not fills).
Hydromancer Reservoir CC BY 4.0, venue Hyperliquid perps; private source.
"""
from pathlib import Path
import argparse,datetime as dt,hashlib,json,statistics,collections
from decimal import Decimal as D,localcontext
import pyarrow.dataset as ds
import pyarrow.parquet as pq
PIN="8262f885e2fb5119b5c6857563167da7ed3899366a377eb41e92166764374173"
DAY=dt.datetime(2026,12,20)
SCALES=(1000,10000,100000,1000000)
def levels(a,ascending):
 assert a and len(a)<=20
 out=[(D(x["px"]),D(x["sz"]),x["n"]) for x in a]
 assert all(p.is_finite() and q.is_finite() and p>0 and q>0 and type(n)is int and n>0 for p,q,n in out)
 assert all((b[0]>a[0] if ascending else b[0]<a[0]) for a,b in zip(out,out[1:]))
 return out
def quant(values):
 if not values:return None
 a=sorted(values);n=len(a);v=statistics.median(a);p95=a[min(n-1, int(.95*n))]
 return {"median":str(D(v).quantize(D(".000001"))),"p95_order_stat":str(D(p95).quantize(D(".000001")))}
def one(table,coin):
 rows=table.to_pylist();expected={DAY+dt.timedelta(minutes=n) for n in range(1440)}
 times=[r["time"] for r in rows];minute_buckets=[t.replace(second=0,microsecond=0) for t in times];offset_us=[t.second*1000000+t.microsecond for t in times];invalid=0;crossed=0;spread=[];offset=[];blocks=0
 stats={(s,side):{"full":0,"partial":0,"zero":0,"full_costs":[],"fractions":[]} for s in SCALES for side in ("buy","sell")}
 for row in rows:
  try:
   bids=levels(row["bids"],False);asks=levels(row["asks"],True)
   if bids[0][0]>=asks[0][0]:
    crossed+=1;continue
  except (AssertionError,TypeError,ValueError,KeyError,ArithmeticError):invalid+=1;continue
  mid=(bids[0][0]+asks[0][0])/2
  spread.append((asks[0][0]-bids[0][0])/mid*10000)
  # Snapshot time from published field is timezone-naive, documented UTC.
  tms=int(row["time"].replace(tzinfo=dt.timezone.utc).timestamp()*1000)
  offset.append(D(row["block_time_ms"]-tms));blocks+=1
  for scale in SCALES:
   for side,lv in (("buy",asks),("sell",bids)):
    target=D(scale)/mid;remaining=target;notional=D(0)
    for px,sz,_ in lv:
     got=min(remaining,sz);notional+=got*px;remaining-=got
     if remaining<=0:break
    got=target-remaining
    s=stats[scale,side];s["fractions"].append(got/target)
    if got==0:s["zero"]+=1
    elif remaining==0:
     s["full"]+=1
     avg=notional/got;cost=(avg/mid-1)*10000*(1 if side=="buy" else -1)
     s["full_costs"].append(cost)
    else:s["partial"]+=1
 reports=[]
 for (s,side),v in stats.items():
  reports.append({"virtual_notional":s,"side":side,"static_full_count":v["full"],"static_partial_count":v["partial"],"static_zero_count":v["zero"],
      "median_static_completion_fraction":str(statistics.median(v["fractions"]).quantize(D(".000001"))) if v["fractions"] else None,
      "full_static_book_walk_cost_bps":quant(v["full_costs"])})
 return {"asset":coin,"rows":len(rows),"exact_timestamp_duplicates":len(times)-len(set(times)),"duplicate_minute_buckets":len(minute_buckets)-len(set(minute_buckets)),"missing_minutes":len(expected-set(minute_buckets)),"outside_utc_day":sum(t.date()!=DAY.date() for t in times),"nonaligned_exact_timestamps":sum(x!=0 for x in offset_us),"snapshot_offset_within_minute_us":{"min":min(offset_us),"max":max(offset_us)},"valid_uncrossed_snapshots":blocks,"invalid_rows":invalid,"crossed_or_locked":crossed,"quoted_spread_bps":quant(spread),
  "block_time_minus_snapshot_ms":{"min":int(min(offset)),"max":int(max(offset)),"positive_count":sum(v>0 for v in offset),"negative_count":sum(v<0 for v in offset)} if offset else None,"static_walk":reports}
def run(path):
 p=Path(path);assert hashlib.sha256(p.read_bytes()).hexdigest()==PIN 
 meta=pq.ParquetFile(p)
 dset=ds.dataset(str(p),format="parquet")
 with localcontext() as ctx:
  ctx.prec=40
  v=[one(dset.to_table(filter=(ds.field("coin")==coin)&(ds.field("dex")=="hyperliquid")),coin) for coin in ("BTC","ETH")]
 return {"source_sha256":PIN,"full_parquet_rows":meta.metadata.num_rows,"assets":v,"raw_rows_public":0,"orders_real":0,"status":"L1_STATIC_PRICE_LEVEL_EXPLORATION","scope":"Historical top-20 annotated snapshots, no order submission, execution fills, queue, replenishment, market impact, fees/funding, historical availability or executable capacity. Static book walk on named venue only; not Binance calibration."}
if __name__=="__main__":
 ap=argparse.ArgumentParser();ap.add_argument("path");a=ap.parse_args();print(json.dumps(run(a.path),indent=2,sort_keys=True))

"""Rebuild minute OHLCV from private official aggregate trades, compare official candles.
Streaming compute, Decimal, no raw trade output, no actual orders.
"""
import argparse,csv,datetime as dt,hashlib,io,json,zipfile,collections
from pathlib import Path
from decimal import Decimal,localcontext
PINS={"agg":"0737ae1f13ec7f33177e711df06cc43cc64406c2a18929053aa29f248c33ea95","kline":"272e8a94ed31485f561a5f17e2b449def29e9902ed2d1eaa7f04b9d6d14740da"}
def checked(p,pin):
 raw=p.read_bytes();assert hashlib.sha256(raw).hexdigest()==pin
 return zipfile.ZipFile(io.BytesIO(raw))
def main(root):
 base=int(dt.datetime(2026,12,20,tzinfo=dt.timezone.utc).timestamp())*10**6;step=60*10**6
 with checked(root/"BTCUSDT-1m-2026-12-20.zip",PINS["kline"]) as z:
  with z.open(z.namelist()[0]) as f:kl={int(r[0]):r for r in csv.reader(io.TextIOWrapper(f,encoding="utf8"))}
 b={};events=0;earlier=0;id_noninc=0;id_gaps=0;last_id=None;last_t=None
 with localcontext() as ctx:
  ctx.prec=48
  with checked(root/"BTCUSDT-aggTrades-2026-12-20.zip",PINS["agg"]) as z:
   assert len(z.namelist())==1 and z.getinfo(z.namelist()[0]).file_size<128*1024*1024
   with z.open(z.namelist()[0]) as f:
    for row in csv.reader(io.TextIOWrapper(f,encoding="utf8")):
     assert len(row)==8
     agg,price,qty,first,last,t,maker,best=row
     agg=int(agg);p=Decimal(price);q=Decimal(qty);first=int(first);last=int(last);t=int(t)
     assert p.is_finite() and q.is_finite() and p>0 and q>=0 and first<=last and base<=t<base+1440*step
     assert maker.lower() in ("true","false")
     if last_id is not None:
      id_noninc+=agg<=last_id
      id_gaps+=agg>last_id+1
      earlier+=t<last_t
     last_id=agg;last_t=t;events+=1
     bucket=t//step*step
     if bucket not in b:b[bucket]=[p,p,p,p,Decimal(0),Decimal(0),0,Decimal(0),Decimal(0)]
     x=b[bucket];x[1]=max(x[1],p);x[2]=min(x[2],p);x[3]=p;x[4]+=q;x[5]+=p*q;x[6]+=last-first+1
     if maker.lower()=="false":x[7]+=q;x[8]+=p*q
  keys=set(b)&set(kl);fields=[("open",0,1),("high",1,2),("low",2,3),("close",3,4),("base_volume",4,5),("quote_volume",5,7),("trade_count",6,8),("taker_buy_base",7,9),("taker_buy_quote",8,10)]
  comp={}
  for name,i,j in fields:
   errors=[abs(Decimal(b[k][i])-Decimal(kl[k][j])) for k in keys]
   comp[name]={"exact_minutes":sum(x==0 for x in errors),"different_minutes":sum(x!=0 for x in errors),"max_abs_difference":str(max(errors,default=0))}
  return {"status":"L1_ACTUAL_AGGTRADE_KLINE_RECONCILIATION","source_pins":PINS,"aggregate_trade_rows":events,"aggregate_ids_nonincreasing":id_noninc,"aggregate_id_gap_transitions":id_gaps,"timestamps_regressions":earlier,"minute_bars_reconstructed":len(b),"official_bars":len(kl),"matched_minutes":len(keys),"missing_minutes":len(set(kl)-set(b)),"unexpected_minutes":len(set(b)-set(kl)),"field_comparison":comp,"raw_rows_returned":0,"real_orders":0,"scope":"aggregate trades not individual maker/taker fills or full depth, exact source sample only; no live availability/execution claim"}
if __name__=="__main__":
 a=argparse.ArgumentParser();a.add_argument("directory");p=a.parse_args();print(json.dumps(main(Path(p.directory)),indent=2,sort_keys=True))

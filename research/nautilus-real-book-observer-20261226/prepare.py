"""Private exact representation bridge of actual top20 snapshot levels.
Preparation only, no pricing/qty values emitted. Source CC BY 4.0.
"""
import argparse,datetime as dt,hashlib,json
from pathlib import Path
from decimal import Decimal
import pyarrow.dataset as ds
PIN="8262f885e2fb5119b5c6857563167da7ed3899366a377eb41e92166764374173"
def digits(x): return max(0,-Decimal(x).normalize().as_tuple().exponent)
def main(path,out):
 assert hashlib.sha256(path.read_bytes()).hexdigest()==PIN
 D=ds.dataset(str(path),format="parquet")
 r={}
 for asset in ("BTC","ETH"):
  t=D.to_table(filter=(ds.field("coin")==asset)&(ds.field("dex")=="hyperliquid")).to_pylist()
  assert len(t)==1440;t.sort(key=lambda x:x["time"])
  outrows=[];prec_p=prec_q=0
  for a in t:
   ns=a["block_time_ms"]*1000000;actual=a["time"].replace(tzinfo=dt.timezone.utc)
   assert int(actual.timestamp()*1000)==a["block_time_ms"]
   b=[]
   for field in ("bids","asks"):
    rows=[]
    for x in a[field]:
     px,sz,n=x["px"],x["sz"],x["n"];assert Decimal(px)>0 and Decimal(sz)>0
     prec_p=max(prec_p,digits(px));prec_q=max(prec_q,digits(sz))
     rows.append([px,sz,n])
    b.append(rows)
   outrows.append({"ts_ns":ns,"bids":b[0],"asks":b[1]})
  r[asset]={"encoding_price_decimals":prec_p,"encoding_qty_decimals":prec_q,"rows":outrows}
 out.write_text(json.dumps({"source_sha256":PIN,"assets":r},separators=(",",":"))+"\n")
 print(json.dumps({"source_sha256":PIN,"bridge_sha256":hashlib.sha256(out.read_bytes()).hexdigest(),"assets":[{"asset":k,"rows":len(v["rows"]),"encoding_price_decimals":v["encoding_price_decimals"],"encoding_qty_decimals":v["encoding_qty_decimals"],"min_levels":min(min(len(x["bids"]),len(x["asks"])) for x in v["rows"]),"max_levels":max(max(len(x["bids"]),len(x["asks"])) for x in v["rows"])} for k,v in r.items()],"raw_rows_public":0}))
if __name__=="__main__":
 a=argparse.ArgumentParser();a.add_argument("source");a.add_argument("output");p=a.parse_args();main(Path(p.source),Path(p.output))

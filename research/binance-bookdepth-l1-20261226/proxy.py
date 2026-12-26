"""L1 reported-band notional size comparisons: not book-level fill capacity."""
import argparse,csv,io,zipfile,hashlib,collections,json
from pathlib import Path
from decimal import Decimal
PIN="ac7b8ee00f10875d15bce0f5ae020283ee7c46c1fa8680b40122ccded129018a"
SCALES=(1000,10000,100000,1000000)
BANDS={Decimal(x) for x in ("-.2",".2","-1","1","-5","5")}
def run(path):
 b=Path(path).read_bytes();assert hashlib.sha256(b).hexdigest()==PIN
 selected=collections.defaultdict(list)
 with zipfile.ZipFile(io.BytesIO(b)) as z:
  with z.open(z.namelist()[0]) as f:
   for x in csv.DictReader(io.TextIOWrapper(f,encoding="utf8")):
    band=Decimal(x["percentage"]);n=Decimal(x["notional"])
    if band in BANDS:
     assert n.is_finite() and n>=0;selected[band].append(n)
 result=[]
 for band,values in sorted(selected.items()):
  assert len(values)==2880
  result.append({"reported_percentage_band":str(band),"snapshots":len(values),
      "snapshot_counts_reported_notional_ge_virtual_scale":{str(size):sum(n>=size for n in values) for size in SCALES}})
 return {"status":"L1_EXPLORATORY_NOTIONAL_PROXY","source_sha256":PIN,"bands":result,"virtual_scales":SCALES,
   "scope":"counts of reported notional fields above hypothetical size only; no proof of available executable liquidity, units or historical arrival-time availability; not a market fill or actual size recommendation","raw_rows_public":0,"real_orders":0}
if __name__=="__main__":
 a=argparse.ArgumentParser();a.add_argument("path");p=a.parse_args();print(json.dumps(run(p.path),indent=2,sort_keys=True))

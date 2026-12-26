"""Qualify two asset rows of CC BY Hydromancer fixed daily parquet.
No row values, addresses, trades, or real orders are exported.
"""
from pathlib import Path
import argparse, collections, datetime as dt, hashlib, json
import pyarrow.parquet as pq
import pyarrow.dataset as ds
import pyarrow.compute as pc
from decimal import Decimal
PIN="b71d1e7b664ea4667b87e95169471aba32fd67aa2376cd13f64a99e0c8861422"
DAY=dt.datetime(2025,11,18,tzinfo=dt.timezone.utc)
def run(path):
    p=Path(path); assert hashlib.sha256(p.read_bytes()).hexdigest()==PIN
    meta=pq.ParquetFile(p)
    expected={DAY+dt.timedelta(minutes=i) for i in range(1440)}
    reports=[]
    dset=ds.dataset(str(p),format="parquet")
    for coin in ("BTC","ETH"):
        tab=dset.to_table(filter=(ds.field("coin")==coin)&(ds.field("dex")=="hyperliquid")&(ds.field("asset_class")=="perp"))
        rows=tab.to_pylist();times=[r["minute"] for r in rows];seen=set(times)
        invalid=0;zero=0
        for r in rows:
            o,h,l,c,v=(r[k] for k in ("open","high","low","close","volume"))
            if any(x is None or not isinstance(x,Decimal) or not x.is_finite() for x in (o,h,l,c,v)) or not (0<l<=min(o,c)<=max(o,c)<=h and v>=0): invalid+=1
            elif v==0: zero+=1
        reports.append({"asset":coin,"rows":len(rows),"distinct_minutes":len(seen),"duplicate_minutes":len(rows)-len(seen),"missing_minutes":len(expected-seen),"outside_utc_day":len(seen-expected),"invalid_ohlcv":invalid,"zero_volume_minutes":zero,"ordered":times==sorted(times)})
    return {"source_sha256":PIN,"full_file_rows":meta.metadata.num_rows,"row_groups":meta.metadata.num_row_groups,
        "qualified_subset":reports,"raw_rows_public":0,"actual_orders":0,"scope":"historical minute perpetual candles; no funding/mark/queue verification",
        "status":"PASS_SCOPED" if all(x["rows"]==1440 and not any(x[k] for k in ("duplicate_minutes","missing_minutes","outside_utc_day","invalid_ohlcv")) for x in reports) else "HOLD_DATA_QUALITY"}
if __name__=="__main__":
    ap=argparse.ArgumentParser();ap.add_argument("source");a=ap.parse_args()
    print(json.dumps(run(a.source),indent=2,sort_keys=True))

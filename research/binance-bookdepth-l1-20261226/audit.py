"""L1 official futures percentage-band depth quality diagnostics (not price-level L2)."""
from pathlib import Path
from decimal import Decimal, localcontext
import argparse,hashlib,zipfile,csv,io,json,datetime as dt,collections
PIN="ac7b8ee00f10875d15bce0f5ae020283ee7c46c1fa8680b40122ccded129018a"
def run(path,checksum):
 raw=Path(path).read_bytes();assert hashlib.sha256(raw).hexdigest()==PIN==Path(checksum).read_text().split()[0]
 with zipfile.ZipFile(io.BytesIO(raw)) as z:
  assert z.testzip() is None and len(z.namelist())==1
  with z.open(z.namelist()[0]) as f: rows=list(csv.DictReader(io.TextIOWrapper(f,encoding="utf-8-sig")))
 expected={Decimal(x) for x in ("-5","-4","-3","-2","-1","-.2",".2","1","2","3","4","5")}
 bytime=collections.defaultdict(dict);byband=collections.defaultdict(list)
 with localcontext() as ctx:
  ctx.prec=40
  for x in rows:
   t=dt.datetime.fromisoformat(x["timestamp"]);p,d,n=map(Decimal,(x["percentage"],x["depth"],x["notional"]))
   assert t.date()==dt.date(2026,12,20) and p in expected and p not in bytime[t]
   assert d.is_finite() and n.is_finite() and d>=0 and n>=0
   bytime[t][p]=(d,n);byband[p].append((d,n))
  times=sorted(bytime);assert len(times)==2880 and all(set(v)==expected for v in bytime.values())
  gaps=[(b-a).total_seconds() for a,b in zip(times,times[1:])]
  bands=[]
  for p,v in sorted(byband.items()):
   ratios={n/d for d,n in v if d>0}
   bands.append({"band_pct":str(p),"snapshots":len(v),"distinct_depth":len({d for d,n in v}),"distinct_notional":len({n for d,n in v}),"distinct_notional_over_depth":len(ratios),"zero_depth":sum(d==0 for d,n in v)})
  violations=0
  for vals in bytime.values():
   for direction in (-1,1):
    seq=[vals[Decimal(direction)*i] for i in map(Decimal,(".2","1","2","3","4","5"))]
    violations+=any(b[0]<a[0] or b[1]<a[1] for a,b in zip(seq,seq[1:]))
  return {"source_sha256":PIN,"rows":len(rows),"snapshots":len(times),"bands_per_snapshot":len(expected),"min_gap_seconds":min(gaps),"max_gap_seconds":max(gaps),"bands":bands,"side_snapshots_nonmonotonic_cumulative_depth_or_notional":violations,"raw_rows_public":0,"real_orders":0,"status":"L1_DATA_DIAGNOSTIC","scope":"percentage band snapshot data; no price levels, spread, queue or fills; monotonicity tested as cumulative-depth hypothesis, not proof of field semantics"}
if __name__=="__main__":
 a=argparse.ArgumentParser();a.add_argument("path");a.add_argument("checksum");p=a.parse_args();print(json.dumps(run(p.path,p.checksum),indent=2,sort_keys=True))

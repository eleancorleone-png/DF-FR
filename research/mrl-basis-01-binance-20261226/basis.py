"""One-day descriptive spot/perp basis: no order execution or raw rows exported."""
import argparse,csv,io,json,hashlib,zipfile
from pathlib import Path
from decimal import Decimal,localcontext
PINS={"spot":"272e8a94ed31485f561a5f17e2b449def29e9902ed2d1eaa7f04b9d6d14740da","perp":"b4a2a8a12fcbeaf1b2c9789c93a8d91ed76acf103b0c39c258be58e9eee8888e"}
def rows(path,kind,unit):
 raw=path.read_bytes();assert hashlib.sha256(raw).hexdigest()==PINS[kind]
 with zipfile.ZipFile(io.BytesIO(raw)) as z:
  with z.open(z.namelist()[0]) as f:r=list(csv.reader(io.TextIOWrapper(f,encoding="utf-8")))
 if not r[0][0].isdigit():r=r[1:]
 d={}
 for x in r:
  op,cl=int(x[0]),int(x[6]);assert op%unit==0 and cl==op+60*unit-1
  t=op//unit;assert t not in d;d[t]=Decimal(x[4])
 assert len(d)==1440
 return d
def q(s,p):
 h=Decimal(len(s)-1)*p;i=int(h);return s[i]+(h-i)*(s[min(i+1,len(s)-1)]-s[i])
def run(root):
 a=rows(root/"BTCUSDT-1m-2026-12-20.zip","spot",10**6)
 b=rows(root/"um-BTC-1m-Dec20.zip","perp",10**3)
 assert a.keys()==b.keys()
 ts=sorted(a);assert all(y-x==60 for x,y in zip(ts,ts[1:]))
 with localcontext() as ctx:
  ctx.prec=40
  v=[Decimal(10000)*(b[t]/a[t]-1) for t in ts];s=sorted(v);n=len(v)
  fmt=lambda x:str(x.quantize(Decimal("0.000001")))
  result={"id":"MRL-BASIS-01","n":n,"mean_bps":fmt(sum(v)/n),"median_bps":fmt(q(s,Decimal(".5"))),"p05_bps":fmt(q(s,Decimal(".05"))),"p95_bps":fmt(q(s,Decimal(".95"))),"min_bps":fmt(s[0]),"max_bps":fmt(s[-1]),"negative_count":sum(x<0 for x in v),"zero_count":sum(x==0 for x in v),"positive_count":sum(x>0 for x in v),"raw_rows_returned":0,"real_orders":0,"scope":"retrospective close-to-close spot/perp comparison; not executable spread, funding or trade costs"}
  hour_means=[sum(v[i:i+60])/60 for i in range(0,n,60)]
  result["hours_negative_mean"]=sum(x<0 for x in hour_means)
  result["hours_nonnegative_mean"]=sum(x>=0 for x in hour_means)
 return result
if __name__=="__main__":
 a=argparse.ArgumentParser();a.add_argument("directory");p=a.parse_args()
 print(json.dumps(run(Path(p.directory)),indent=2,sort_keys=True))

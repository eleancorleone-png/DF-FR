"""Frozen MRL-01E official Binance venue-hours retrospective test, private input."""
import argparse,csv,io,hashlib,json,math,random,statistics,zipfile
from pathlib import Path
PINS={"BTC":"685950d060b6a819c8831d4f3064c7517237901d1e9190940031319c1228f9cc","ETH":"78558bba89323c271cf621ae3105d0649cf25416f7ebea7425d4928714c20f8e"}
def quantile(x,p):
 x=sorted(x);h=(len(x)-1)*p;k=int(h);return x[k]+(h-k)*(x[min(k+1,len(x)-1)]-x[k])
def one(path,asset):
 raw=Path(path).read_bytes();assert hashlib.sha256(raw).hexdigest()==PINS[asset]
 with zipfile.ZipFile(io.BytesIO(raw)) as z:
  assert len(z.namelist())==1
  with z.open(z.namelist()[0]) as f:rows=list(csv.reader(io.TextIOWrapper(f,encoding="utf-8")))
 assert len(rows)==720 and all(int(b[0])-int(a[0])==3600*10**6 for a,b in zip(rows,rows[1:]))
 c=[float(x[4]) for x in rows];assert all(math.isfinite(x) and x>0 for x in c)
 y=[None]+[abs(math.log(c[i]/c[i-1])) for i in range(1,len(c))]
 a=[];b=[]
 for t in range(240,720):
  x=y[1:t-1];assert len(x)==t-2
  a.append(abs(y[t]-statistics.median(x)));b.append(abs(y[t]-statistics.median(x[-20:])))
 d=[i-j for i,j in zip(a,b)];n=len(d);rng=random.Random(20261226);boot=[]
 for _ in range(2000):
  draw=[]
  for _ in range(math.ceil(n/24)):
   start=rng.randrange(n);draw.extend(d[(start+j)%n] for j in range(24))
  boot.append(statistics.fmean(draw[:n]))
 lo,hi=quantile(boot,.025),quantile(boot,.975)
 return {"asset":asset,"input_sha256":PINS[asset],"n":n,"baseline_mae":statistics.fmean(a),"rolling_mae":statistics.fmean(b),"delta":statistics.fmean(d),"ci":[lo,hi],"decision":"IMPROVEMENT_SCOPED" if lo>0 else "DEGRADATION_SCOPED" if hi<0 else "UNRESOLVED"}
if __name__=="__main__":
 p=argparse.ArgumentParser();p.add_argument("path");a=p.parse_args();root=Path(a.path)
 print(json.dumps({"id":"MRL-01E-BINANCE-HOURLY","series":[one(root/"spot-BTC-1h-Nov.zip","BTC"),one(root/"spot-ETH-1h-Nov.zip","ETH")],"scope":"retrospective forecast only; no real orders, no strategy qualification","raw_rows_public":0},indent=2,sort_keys=True))

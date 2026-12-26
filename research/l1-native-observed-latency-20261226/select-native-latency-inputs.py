"""24 fixed hourly decision windows; actual original source events during 0/1/5s simulated arrival delays.
Subminute depth is execution calibration only, not strategy decisions. CC BY-NC 4.0.
"""
import json,hashlib,datetime as dt
from pathlib import Path
from decimal import Decimal as D
import numpy as np,pyarrow.parquet as pq
P=Path(__file__).resolve().parent;f=P/"BTC-orderbook.parquet";assert hashlib.sha256(f.read_bytes()).hexdigest()=="7ee0b005ae7e66832d1822513e61928af537e00e2d8e6c216854c23a9b99db22"
tab=pq.read_table(f,columns=["received_time","event_time","side","price","quantity"]);r=tab["received_time"].to_numpy();e=tab["event_time"].to_numpy()*10**6
starts=np.r_[0,np.flatnonzero((np.diff(r)!=0)|(np.diff(e)!=0))+1];ends=np.r_[starts[1:],len(r)]
valid=np.flatnonzero(ends-starts==40);order=valid[np.argsort(r[starts[valid]],kind="stable")];T=r[starts[order]];E=e[starts[order]]
N=10**9;H=3600*N;first=int(dt.datetime(2026,12,4,tzinfo=dt.timezone.utc).timestamp()*N);out=[]
for t in range(first+H//2,first+24*H,H):
 lo=int(np.searchsorted(T,t-3*N,side="left"));hi=int(np.searchsorted(T,t+8*N,side="right"));j=int(np.searchsorted(T,t,side="left")-1)
 assert lo<=j<hi and T[j]<t and E[j]<t and max(t-int(T[j]),t-int(E[j]))<=5*N and T[hi-1]>t+5*N
 snaps=[]
 for k in range(lo,hi):
  g=int(order[k]);z=tab.select(["side","price","quantity"]).slice(int(starts[g]),40).to_pydict()
  lev=list(zip(z["side"],z["price"],z["quantity"]));b=sorted([(D(p),D(q)) for s,p,q in lev if s=="bid"],reverse=True);a=sorted([(D(p),D(q)) for s,p,q in lev if s=="ask"])
  assert len(b)==len(a)==20 and all(p>0 and q>0 for p,q in a+b) and b[0][0]<a[0][0]
  snaps.append(dict(id=k,received_ns=int(T[k]),event_ns=int(E[k]),bids=[[str(p),str(q)] for p,q in b],asks=[[str(p),str(q)] for p,q in a]))
 out.append(dict(decision_ns=t,initial_book_idx=j,snapshots=snaps))
raw=json.dumps(out,sort_keys=True,separators=(",",":")).encode();(P/"native-latency-inputs-private.json").write_bytes(raw)
print(json.dumps(dict(status="L1_NATIVE_LATENCY_OBSERVED_WINDOWS",decision_windows=len(out),actual_book_snapshots=sum(len(w["snapshots"]) for w in out),private_sha256=hashlib.sha256(raw).hexdigest(),raw_rows_public=0,real_orders=0,scope="24 fixed hourly decisions, depth observation windows around each; original source receipt and event timestamps, later book frames available only at native replay time. No actual fill or strategy signal."),sort_keys=True,indent=2))

"""Known provider gap date: derive all stale/missing minute cases and adjacent valid controls.
Actual original receive/exchange times; no synthetic depth; diagnostic selection (not representative).
"""
import json,hashlib,datetime as dt,bisect
from pathlib import Path
from decimal import Decimal as D
import numpy as np,pyarrow.parquet as pq
P=Path(__file__).resolve().parent
def sha(p):
 h=hashlib.sha256()
 with p.open("rb") as f:
  for b in iter(lambda:f.read(1024*1024),b""):h.update(b)
 return h.hexdigest()
f=P/"week-BTC-orderbook.parquet";assert sha(f)=="27adcb4bf7f61ef955badd1f3b7516c3b600dc4b47a8e1e1aa80179d1dd58cf7"
mf=P/"week-BTC-mark_price.parquet";assert sha(mf)=="7463fbeb1fde550733d25487f4adb9922fab2641fccc761e87f0afd6fc5f9b7a"
m=pq.read_table(mf,columns=["received_time","mark_price"]).to_pydict();MT=m["received_time"]
N=10**9;MIN=60*N;DAY=1440*MIN;start=int(dt.datetime(2026,12,5,tzinfo=dt.timezone.utc).timestamp()*N);end=start+DAY
pf=pq.ParquetFile(f);idx=pf.schema_arrow.names.index("received_time");gs=[]
for i in range(pf.num_row_groups):
 st=pf.metadata.row_group(i).column(idx).statistics
 if st is None or not st.has_min_max or (st.max>=start-600*N and st.min<=end+MIN):gs.append(i)
tab=pf.read_row_groups(gs,columns=["received_time","event_time","side","price","quantity"]);r=tab["received_time"].to_numpy();e=tab["event_time"].to_numpy()*10**6
starts=np.r_[0,np.flatnonzero((np.diff(r)!=0)|(np.diff(e)!=0))+1];ends=np.r_[starts[1:],len(r)]
valid=np.flatnonzero(ends-starts==40);order=valid[np.argsort(r[starts[valid]],kind="stable")];T=r[starts[order]];E=e[starts[order]]
rows={}
for t in range(start+MIN,end+1,MIN):
 j=int(np.searchsorted(T,t,side="left")-1);k=bisect.bisect_left(MT,t)-1;assert j>=0
 fresh=E[j]<t and max(t-int(T[j]),t-int(E[j]))<=5*N
 mark=k>=0 and t-MT[k]<=120*N
 rows[t]=dict(decision_ns=t,book_idx=j,book_fresh=bool(fresh),mark_available=bool(mark),mark_received_ns=MT[k] if mark else None)
bad=[t for t,x in rows.items() if not(x["book_fresh"] and x["mark_available"])]
controls=set()
for t in bad:
 for z in (t-MIN,t+MIN):
  if z in rows and rows[z]["book_fresh"] and rows[z]["mark_available"]:controls.add(z)
chosen=sorted(set(bad)|controls);assert bad and controls
all_idx={rows[t]["book_idx"] for t in chosen}
# Use original observed book snapshot after last selected timer as market data clock anchor.
tail=int(np.searchsorted(T,chosen[-1],side="right"));assert tail<len(T);all_idx.add(tail)
snap=[]
for j in sorted(all_idx):
 g=int(order[j]);z=tab.select(["side","price","quantity"]).slice(int(starts[g]),40).to_pydict()
 levels=list(zip(z["side"],z["price"],z["quantity"]));b=sorted([(D(p),D(q)) for s,p,q in levels if s=="bid"],reverse=True);a=sorted([(D(p),D(q)) for s,p,q in levels if s=="ask"])
 assert len(b)==len(a)==20 and all(p>0 and q>0 for p,q in a+b) and b[0][0]<a[0][0]
 snap.append(dict(id=j,received_ns=int(T[j]),event_ns=int(E[j]),bids=[[str(p),str(q)] for p,q in b],asks=[[str(p),str(q)] for p,q in a]))
raw=json.dumps(dict(snapshots=snap,decisions=[rows[t] for t in chosen]),sort_keys=True,separators=(",",":")).encode();(P/"native-gap-timer-inputs-private.json").write_bytes(raw)
print(json.dumps(dict(status="L1_ACTUAL_GAP_MINUTE_INPUTS",full_day_decisions=len(rows),stale_book_total=sum(not x["book_fresh"] for x in rows.values()),missing_mark_total=sum(not x["mark_available"] for x in rows.values()),bad_selected=len(bad),valid_adjacent_controls=len(controls),actual_book_events=len(snap),private_sha256=hashlib.sha256(raw).hexdigest(),raw_rows_public=0,real_orders=0,scope="Known provider gap day, collect every invalid fixed minute and immediately adjacent fresh controls; actual prior collector/exchange time, no book recreation. Selected rare cases not representative."),sort_keys=True,indent=2))

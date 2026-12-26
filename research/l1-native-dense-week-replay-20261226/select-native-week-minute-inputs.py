"""Rebuild week research input at fixed half-hour decisions, no lookahead, source sample CC BY-NC 4.0."""
import json,hashlib,datetime as dt,gc,bisect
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
m=pq.read_table(mf,columns=["received_time","mark_price","index_price"]).to_pydict();T=m["received_time"];assert T==sorted(T)
def prior(t):
 j=bisect.bisect_left(T,t)-1
 if j<0 or t-T[j]>120*10**9:return None
 return dict(received_ns=T[j],mark=m["mark_price"][j],index=m["index_price"][j])
pf=pq.ParquetFile(f);idx=pf.schema_arrow.names.index("received_time");H=3600*10**9;MIN=60*10**9;DAY=24*H
start=int(dt.datetime(2026,12,3,tzinfo=dt.timezone.utc).timestamp()*1e9);end=start+7*DAY
books=[];missing=[]
for s in range(start,end,DAY):
 gs=[]
 for i in range(pf.num_row_groups):
  st=pf.metadata.row_group(i).column(idx).statistics
  if st is None or not st.has_min_max or (st.max>=s-600*10**9 and st.min<=s+DAY):gs.append(i)
 tab=pf.read_row_groups(gs,columns=["received_time","event_time","side","price","quantity"])
 r=tab["received_time"].to_numpy();e=tab["event_time"].to_numpy()*10**6
 starts=np.r_[0,np.flatnonzero((np.diff(r)!=0)|(np.diff(e)!=0))+1];ends=np.r_[starts[1:],len(r)]
 valid=np.flatnonzero(ends-starts==40);order=valid[np.argsort(r[starts[valid]],kind="stable")];BR=r[starts[order]];BE=e[starts[order]]
 for t in range(s+MIN,s+DAY+1,MIN):
  j=int(np.searchsorted(BR,t,side="left")-1);p=prior(t)
  if j<0 or BE[j]>=t or max(t-int(BR[j]),t-int(BE[j]))>5*10**9 or p is None:
   missing.append(dict(decision_ns=t,mark_available=p is not None));continue
  g=order[j];z=tab.select(["side","price","quantity"]).slice(int(starts[g]),40).to_pydict()
  lev=list(zip(z["side"],z["price"],z["quantity"]));b=sorted([(D(p),D(q)) for st,p,q in lev if st=="bid"],reverse=True);a=sorted([(D(p),D(q)) for st,p,q in lev if st=="ask"])
  assert len(b)==len(a)==20 and all(p>0 and q>0 for p,q in a+b) and b[0][0]<a[0][0]
  books.append(dict(decision_ns=t,received_ns=int(BR[j]),event_ns=int(BE[j]),bids=[[str(p),str(q)] for p,q in b],asks=[[str(p),str(q)] for p,q in a],ref=p))
 del tab,r,e,starts,ends,valid,order,BR,BE;gc.collect()
assert len(books)+len(missing)==10080
fund=P/"official-funding-BTC-week.json";assert sha(fund)=="7fc7654d6d00fd176cb64a7bcb86d9d66d05e65eb41bfca535667e5663c02366"
rates=[dict(time_ns=int(x["time"])*10**6,rate=x["fundingRate"],ref=prior(int(x["time"])*10**6)) for x in json.loads(fund.read_bytes())]
assert len(rates)==168
raw=json.dumps(dict(books=books,rates=rates,missing_book_decisions=missing),sort_keys=True,separators=(",",":")).encode();(P/"native-week-minute-inputs-private.json").write_bytes(raw)
pp=max(-D(p).normalize().as_tuple().exponent for x in books for side in ("bids","asks") for p,q in x[side]);qp=max(-D(q).normalize().as_tuple().exponent for x in books for side in ("bids","asks") for p,q in x[side])
print(json.dumps(dict(status="L1_NATIVE_WEEK_DENSE_MINUTE_INPUTS",planned_book_decisions=10080,available_book_decisions=len(books),unavailable_book_decisions=len(missing),paid_funding_events=len(rates),missing_funding_reference=sum(r["ref"] is None for r in rates),observed_price_precision=pp,observed_quantity_precision=qp,private_sha256=hashlib.sha256(raw).hexdigest(),raw_rows_public=0,real_orders=0,scope="Entire supplied week including gap days; 10080 fixed minute observation times (hourly strategy decisions remain unchanged), prior received and source event <=5s, reference <=120s; missing explicit and not fabricated. Includes prior explored day, no independent holdout."),sort_keys=True,indent=2))

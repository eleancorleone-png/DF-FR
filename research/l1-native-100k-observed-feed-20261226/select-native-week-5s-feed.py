"""Dense observed feed for performance/semantics only; strategy clock still hourly.
Actual prior source book snapshots every fixed 5s sampling point, no below-minute decisions.
CryptoHFTData CC BY-NC 4.0 pinned source.
"""
from pathlib import Path
import hashlib,json,datetime as dt,gzip,gc
from decimal import Decimal as D
import numpy as np,pyarrow as pa,pyarrow.parquet as pq
P=Path(__file__).resolve().parent
def sha(p):
 h=hashlib.sha256()
 with p.open("rb") as f:
  for b in iter(lambda:f.read(1024*1024),b""):h.update(b)
 return h.hexdigest()
f=P/"week-BTC-orderbook.parquet";assert sha(f)=="27adcb4bf7f61ef955badd1f3b7516c3b600dc4b47a8e1e1aa80179d1dd58cf7"
mf=P/"week-BTC-mark_price.parquet";assert sha(mf)=="7463fbeb1fde550733d25487f4adb9922fab2641fccc761e87f0afd6fc5f9b7a"
old=(P/"native-week-strategy-inputs-private.json").read_bytes();assert hashlib.sha256(old).hexdigest()=="9bc95d2e082df40dcfd9f26d31ae32132a78063dc1bf029b06cc8cbf45b80f7d";hourly={x["decision_ns"]:x for x in json.loads(old)["books"]}
m=pq.read_table(mf,columns=["received_time","mark_price","index_price"]).to_pydict();MT=np.array(m["received_time"],dtype=np.int64)
pf=pq.ParquetFile(f);ix=pf.schema_arrow.names.index("received_time");N=10**9;STEP=5*N;DAY=86400*N
start=int(dt.datetime(2026,12,3,tzinfo=dt.timezone.utc).timestamp()*N);end=start+7*DAY
p=P/"native-week-5s-feed-private.ndjson.gz";total=missing=hourmatches=stale_book=stale_mark=0;last_recv=None;h=hashlib.sha256()
with p.open("xb") as fw,gzip.GzipFile(fileobj=fw,mode="wb",mtime=0) as out:
 for s in range(start,end,DAY):
  gs=[]
  for i in range(pf.num_row_groups):
   st=pf.metadata.row_group(i).column(ix).statistics
   if st is None or not st.has_min_max or (st.max>=s-600*N and st.min<=s+DAY):gs.append(i)
  tab=pf.read_row_groups(gs,columns=["received_time","event_time","side","price","quantity"])
  r=tab["received_time"].to_numpy();e=tab["event_time"].to_numpy()*10**6
  st=np.r_[0,np.flatnonzero((np.diff(r)!=0)|(np.diff(e)!=0))+1];en=np.r_[st[1:],len(r)];valid=np.flatnonzero(en-st==40);order=valid[np.argsort(r[st[valid]],kind="stable")];T=r[st[order]];E=e[st[order]]
  ts=np.arange(s+STEP,s+DAY+1,STEP,dtype=np.int64);j=np.searchsorted(T,ts,side="left")-1;k=np.searchsorted(MT,ts,side="left")-1
  sb=(j>=0)&(E[np.maximum(j,0)]<ts)&(ts-T[np.maximum(j,0)]<=STEP)&(ts-E[np.maximum(j,0)]<=STEP)
  sm=(k>=0)&(ts-MT[np.maximum(k,0)]<=120*N);ok=sb&sm
  stale_book+=int((~sb).sum());stale_mark+=int((~sm).sum());missing+=int((~ok).sum())
  ts,j,k=ts[ok],j[ok],k[ok];g=order[j]
  idx=(st[g,None]+np.arange(40)).reshape(-1)
  z=tab.select(["side","price","quantity"]).take(pa.array(idx)).to_pydict();sides=z["side"];prices=z["price"];qtys=z["quantity"]
  for i,(t,a,b) in enumerate(zip(ts,j,k)):
   t=int(t);a=int(a);b=int(b);recv=int(T[a]);assert last_recv is None or recv>last_recv;last_recv=recv
   levels=list(zip(sides[i*40:(i+1)*40],prices[i*40:(i+1)*40],qtys[i*40:(i+1)*40]))
   bids=sorted([(D(p),D(q)) for side,p,q in levels if side=="bid"],reverse=True);asks=sorted([(D(p),D(q)) for side,p,q in levels if side=="ask"])
   assert len(bids)==len(asks)==20 and all(p>0 and q>0 for p,q in bids+asks) and bids[0][0]<asks[0][0]
   x=dict(decision_ns=t,received_ns=recv,event_ns=int(E[a]),bids=[[str(p),str(q)] for p,q in bids],asks=[[str(p),str(q)] for p,q in asks],ref=dict(received_ns=int(MT[b]),mark=m["mark_price"][b],index=m["index_price"][b]))
   if t in hourly:assert x==hourly[t];hourmatches+=1
   line=(json.dumps(x,sort_keys=True,separators=(",",":"))+"\n").encode();out.write(line);h.update(line);total+=1
  del tab,r,e,st,en,valid,order,T,E,ts,j,k,g,idx,z,sides,prices,qtys;gc.collect()
assert total+missing==120960 and hourmatches==168 and total>=100000
print(json.dumps(dict(status="L1_REAL_DENSE_OBSERVED_BOOK_FEED",planned_fixed_feed_samples=120960,actual_distinct_book_snapshots=total,invalid_skipped=missing,stale_book=stale_book,stale_mark=stale_mark,hourly_decisions_exact_subset=hourmatches,gzip_sha256=sha(p),uncompressed_ndjson_sha256=h.hexdigest(),compressed_bytes=p.stat().st_size,raw_rows_public=0,real_orders=0,scope="Distinct source snapshots, strict prior receive and source event <=5 seconds, reference <=120 seconds; 5s replay is market-data sampling only, not subminute decision strategy. One provided week with known gaps; no exact exchange feed completeness."),sort_keys=True,indent=2))

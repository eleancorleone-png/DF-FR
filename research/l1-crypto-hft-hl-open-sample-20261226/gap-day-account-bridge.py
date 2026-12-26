"""Actual gap-day minute schedule with explicit unavailable book/mark outcomes."""
import json,hashlib,datetime as dt
from pathlib import Path
import numpy as np
import pyarrow as pa
import pyarrow.parquet as pq
from decimal import Decimal as D
P=Path(__file__).resolve().parent
meta=json.loads((P/"week-BTC-orderbook-acquisition.json").read_text());f=P/"week-BTC-orderbook.parquet"
h=hashlib.sha256()
with f.open("rb") as src:
    for b in iter(lambda:src.read(1024*1024),b""):h.update(b)
assert h.hexdigest()==meta["sha256"]
pin={x["kind"]:x for x in json.loads((P/"gap-day-reference-acquisition.json").read_bytes())}
mf=P/"week-BTC-mark_price.parquet";assert hashlib.sha256(mf.read_bytes()).hexdigest()==pin["week_mark"]["sha256"]
m=pq.read_table(mf,columns=["received_time","mark_price","index_price"]).to_pydict();MR=np.array(m["received_time"],dtype=np.int64);assert (np.diff(MR)>=0).all()
def mark_before(t):
    j=int(np.searchsorted(MR,t,side="left")-1)
    if j<0 or t-int(MR[j])>120*10**9:return None
    return dict(received_ns=int(MR[j]),mark=m["mark_price"][j],oracle=m["index_price"][j])
H=3600*10**9;MIN=60*10**9;DAY=24*H
start=int(dt.datetime(2026,12,5,tzinfo=dt.timezone.utc).timestamp()*1e9);end=start+DAY
pf=pq.ParquetFile(f);name_idx=pf.schema_arrow.names.index("received_time");groups=[]
for i in range(pf.num_row_groups):
    st=pf.metadata.row_group(i).column(name_idx).statistics
    if st is None or not st.has_min_max or (st.max>=start-600*10**9 and st.min<=end):groups.append(i)
tab=pf.read_row_groups(groups,columns=["received_time","event_time","side","price","quantity"])
R=tab["received_time"].to_numpy();E=tab["event_time"].to_numpy()*10**6
starts=np.r_[0,np.flatnonzero((np.diff(R)!=0)|(np.diff(E)!=0))+1];ends=np.r_[starts[1:],len(R)]
SR=R[starts];SE=E[starts];valid=np.flatnonzero(ends-starts==40);order=valid[np.argsort(SR[valid],kind="stable")];T=SR[order];EV=SE[order]
selected={};schedule=[]
for t in range(start+MIN,end+1,MIN):
    j=int(np.searchsorted(T,t,side="left")-1);g=None
    if j>=0 and EV[j]<t and max(t-int(T[j]),t-int(EV[j]))<=5*10**9:g=int(order[j]);selected[t]=g
    schedule.append(dict(decision_ns=t,book_available=g is not None,mark=mark_before(t)))
need=sorted(set(selected.values()));loc=np.concatenate([np.arange(starts[g],ends[g],dtype=np.int64) for g in need])
v=tab.select(["side","price","quantity"]).take(pa.array(loc)).to_pydict()
books={}
for i,g in enumerate(need):
    levels=list(zip(v["side"][i*40:i*40+40],v["price"][i*40:i*40+40],v["quantity"][i*40:i*40+40]))
    b=sorted([(D(p),D(q)) for s,p,q in levels if s=="bid"],reverse=True);a=sorted([(D(p),D(q)) for s,p,q in levels if s=="ask"])
    assert len(b)==len(a)==20 and all(p>0 and q>0 for p,q in a+b) and b[0][0]<a[0][0]
    books[g]=dict(received_ns=int(SR[g]),event_ns=int(SE[g]),bids=[[str(p),str(q)] for p,q in b],asks=[[str(p),str(q)] for p,q in a])
for x in schedule:
    if x["book_available"]:x["book"]=books[selected[x["decision_ns"]]]
raw=(P/"official-funding-BTC-gap-day.json").read_bytes();assert hashlib.sha256(raw).hexdigest()==pin["funding"]["sha256"]
fund=[dict(time_ns=int(x["time"])*10**6,rate=x["fundingRate"],reference=mark_before(int(x["time"])*10**6)) for x in json.loads(raw)]
assert len(fund)==24
craw=(P/"official-candle-BTC-gap-day.json").read_bytes();assert hashlib.sha256(craw).hexdigest()==pin["candle"]["sha256"]
c={int(x["t"])*10**6:x["c"] for x in json.loads(craw)};assert set(c)==set(range(start,end,H))
for x in schedule:
    t=x["decision_ns"]//H*H
    x["prior_trade_close"]=c.get(t-2*H);x["lag_state_up"]=D(c[t-2*H])>D(c[t-3*H]) if t-3*H in c and t-2*H in c else None
payload=dict(schedule=schedule,funding=fund)
raw=json.dumps(payload,separators=(",",":"),sort_keys=True).encode();(P/"gap-day-account-bridge-private.json").write_bytes(raw)
print(json.dumps(dict(status="L1_REAL_GAP_DAY_ACCOUNT_INPUT",scheduled_minutes=len(schedule),valid_book=sum(x["book_available"] for x in schedule),missing_or_stale_book=sum(not x["book_available"] for x in schedule),missing_or_stale_mark=sum(x["mark"] is None for x in schedule),actual_funding_events=len(fund),funding_prior_oracle_missing=sum(x["reference"] is None for x in fund),bridge_sha256=hashlib.sha256(raw).hexdigest(),raw_rows_public=0,real_orders=0,scope="Actual reconnect-gap day, strict prior receipt/event 5-second book diagnostic and 120-second mark/oracle sample gate. No exact fills or actual settlement oracle."),sort_keys=True,indent=2))

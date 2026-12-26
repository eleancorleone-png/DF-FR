"""Select 24 fixed half-hour UTC minute book observations from pinned provider clean day.
CryptoHFTData CC BY-NC 4.0, https://huggingface.co/datasets/cryptohftdata/hyperliquid-perps-top10 .
Strictly earlier receipt AND source event, <=5s freshness. Raw levels stay private.
"""
import hashlib,json,datetime as dt
from pathlib import Path
from decimal import Decimal as D
import numpy as np,pyarrow as pa,pyarrow.parquet as pq
P=Path(__file__).resolve().parent;f=P/"BTC-orderbook.parquet"
assert hashlib.sha256(f.read_bytes()).hexdigest()=="7ee0b005ae7e66832d1822513e61928af537e00e2d8e6c216854c23a9b99db22"
tab=pq.read_table(f,columns=["received_time","event_time","side","price","quantity"])
r=tab["received_time"].to_numpy();e=tab["event_time"].to_numpy()*10**6
starts=np.r_[0,np.flatnonzero((np.diff(r)!=0)|(np.diff(e)!=0))+1];ends=np.r_[starts[1:],len(r)]
valid=np.flatnonzero(ends-starts==40);assert len(valid)==159689
order=valid[np.argsort(r[starts[valid]],kind="stable")];T=r[starts[order]];E=e[starts[order]]
H=3600*10**9;start=int(dt.datetime(2026,12,4,tzinfo=dt.timezone.utc).timestamp()*1e9);obs=[]
for t in range(start+H//2,start+24*H,H):
    j=int(np.searchsorted(T,t,side="left")-1);assert j>=0 and E[j]<t and max(t-int(T[j]),t-int(E[j]))<=5*10**9
    g=order[j];z=tab.select(["side","price","quantity"]).slice(int(starts[g]),40).to_pydict()
    levels=list(zip(z["side"],z["price"],z["quantity"]));b=sorted([(D(p),D(q)) for s,p,q in levels if s=="bid"],reverse=True);a=sorted([(D(p),D(q)) for s,p,q in levels if s=="ask"])
    assert len(a)==len(b)==20 and all(p>0 and q>0 for p,q in b+a) and b[0][0]<a[0][0]
    obs.append(dict(decision_ns=t,received_ns=int(T[j]),event_ns=int(E[j]),bids=[[str(p),str(q)] for p,q in b],asks=[[str(p),str(q)] for p,q in a]))
raw=json.dumps(obs,sort_keys=True,separators=(",",":")).encode()
(P/"native-observation-inputs-private.json").write_bytes(raw)
pp=max(-D(p).normalize().as_tuple().exponent for x in obs for side in ("bids","asks") for p,q in x[side]);qp=max(-D(q).normalize().as_tuple().exponent for x in obs for side in ("bids","asks") for p,q in x[side])
print(json.dumps(dict(status="L1_REAL_OBSERVED_BOOK_INPUTS",snapshots=len(obs),depth_levels_per_side=20,sample_sha256=hashlib.sha256(raw).hexdigest(),observed_price_precision=pp,observed_quantity_precision=qp,raw_rows_public=0,real_orders=0,scope="Exact pinned source book snapshot selection, no exchange or live orders. Unknown historical order counts; no reconstructed queue."),sort_keys=True,indent=2))

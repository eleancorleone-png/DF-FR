"""Bounded 1-minute observation schedule, strictly prior collector receive/event time.
Preserves raw evidence; no claim of actual fill capacity or exact settlement oracle."""
import json,hashlib,math,datetime as dt
from pathlib import Path
import numpy as np
import pyarrow as pa
import pyarrow.parquet as pq
from decimal import Decimal as D
P=Path(__file__).resolve().parent
meta={x["kind"]:x for x in json.loads((P/"one-day-acquisition.json").read_bytes())}
def checked(kind):
    p=P/f"BTC-{kind}.parquet";assert hashlib.sha256(p.read_bytes()).hexdigest()==meta[kind]["sha256"];return p
bfile=checked("orderbook");mfile=checked("mark_price")
b=pq.read_table(bfile,columns=["received_time","event_time"]);recv=b["received_time"].to_numpy();event=b["event_time"].to_numpy()
assert len(recv)==6387560 and len(event)==len(recv)
# Snapshot grouping by both exchange event timestamp and collector receipt timestamp.
starts=np.r_[0,np.flatnonzero((np.diff(recv)!=0)|(np.diff(event)!=0))+1]
ends=np.r_[starts[1:],len(recv)];sizes=ends-starts
complete=np.flatnonzero(sizes==40);assert len(complete)>0
sr=recv[starts];se=event[starts]*10**6
order=np.argsort(sr[complete],kind="stable");ids=complete[order];sorted_r=sr[ids]
day=dt.datetime(2026,12,4,tzinfo=dt.timezone.utc);t0=int(day.timestamp()*10**9);H=3600*10**9;M=60*10**9;end=t0+24*H
selected={};stale=missing=0
for t in range(t0+M,end+1,M):
    idx=np.searchsorted(sorted_r,t,side="left")-1
    if idx<0:missing+=1;continue
    g=int(ids[idx]);age=t-int(sr[g])
    # Actual exchange and collector time must both precede decision.
    if age>5*10**9 or se[g]>=t:stale+=1;continue
    selected[t]=g
# Extract only the selected price/size rows; order counts not needed for level totals.
table=pq.read_table(bfile,columns=["side","price","quantity","order_count"])
take=np.concatenate([np.arange(starts[g],ends[g],dtype=np.int64) for g in selected.values()])
v=table.take(pa.array(take)).to_pydict()
bridge=[];missing_counts=0
for i,(target,g) in enumerate(selected.items()):
    offs=i*40;levels=list(zip(v["side"][offs:offs+40],v["price"][offs:offs+40],v["quantity"][offs:offs+40],v["order_count"][offs:offs+40]))
    sides={}
    for side in ("bid","ask"):
        one=sorted([(D(p),D(q),n) for s,p,q,n in levels if s==side],reverse=side=="bid")
        assert len(one)==20 and len({p for p,q,n in one})==20 and all(p>0 and q>0 for p,q,n in one)
        sides[side]=[[str(p),str(q),n] for p,q,n in one]
        missing_counts+=sum(n is None for p,q,n in one)
    assert D(sides["bid"][0][0])<D(sides["ask"][0][0])
    bridge.append(dict(decision_ns=target,received_ns=int(sr[g]),event_ns=int(se[g]),bids=sides["bid"],asks=sides["ask"]))
(P/"minute-book-bridge-private.json").write_text(json.dumps(bridge,separators=(",",":")))
# Mark/oracle has collector timestamp rather than exchange timestamp, never pretend publication time.
m=pq.read_table(mfile,columns=["received_time","mark_price","index_price","funding_rate"]).to_pydict()
rec=np.array(m["received_time"],dtype=np.int64);assert np.all(np.diff(rec)>=0)
official_raw=(P/"official-funding-BTC-day.json").read_bytes()
assert hashlib.sha256(official_raw).hexdigest()==json.loads((P/"official-funding-acquisition.json").read_bytes())["sha256"]
fund=json.loads(official_raw);assert len(fund)==24
pairs=[];missf=0
for f in fund:
    t=int(f["time"])*10**6;i=int(np.searchsorted(rec,t,side="left")-1);k=int(np.searchsorted(sorted_r,t,side="left")-1)
    if i<0 or k<0 or t-int(rec[i])>120*10**9 or t-int(sorted_r[k])>5*10**9:missf+=1;continue
    assert rec[i]<t and sorted_r[k]<t
    oracle=D(m["index_price"][i]);mark=D(m["mark_price"][i]);pred=D(m["funding_rate"][i]);rate=D(f["fundingRate"])
    assert oracle>0 and mark>0 and rate.is_finite() and pred.is_finite()
    pairs.append(dict(settlement_ns=t,official_rate=str(rate),oracle_preceding=str(oracle),mark_preceding=str(mark),forecast_rate_preceding=str(pred),collector_age_ms=(t-int(rec[i]))//10**6,book_collector_age_ms=(t-int(sorted_r[k]))//10**6))
(P/"funding-oracle-proxy-private.json").write_text(json.dumps(pairs,separators=(",",":")))
print(json.dumps(dict(status="L1_CAUSAL_MARK_BOOK_PROXY_BRIDGE",raw_book_rows=len(recv),snapshot_groups=len(starts),forty_level_groups=len(complete),collector_time_regressions=int(np.sum(np.diff(sr)<0)),scheduled_minute_decisions=1440,selected_strict_prior_complete_snapshots=len(bridge),stale_or_future_rejected=stale,missing_rejected=missing,unknown_order_count_levels=missing_counts,mark_observations=len(rec),official_funding_events=len(fund),strict_prior_oracle_funding_pairs=len(pairs),unmatched_funding_events=missf,maximum_oracle_age_ms=max((x["collector_age_ms"] for x in pairs),default=None),funding_predictions_within_five_percent_of_nonzero_actual=sum(abs(D(x["official_rate"]))>0 and abs(D(x["forecast_rate_preceding"])-D(x["official_rate"]))<=abs(D(x["official_rate"]))*D(".05") for x in pairs),bridge_sha256=hashlib.sha256((P/"minute-book-bridge-private.json").read_bytes()).hexdigest(),real_orders=0,raw_rows_public=0,scope="Provider-selected sample; strict past receipt and exchange snapshot gating, collector mark timestamp not exchange publication, oracle proxy before settlement not exact actual settlement oracle; no real fill or trading. CryptoHFTData CC BY-NC 4.0."),sort_keys=True,indent=2))

"""Gap-day versus clean-day exact source timestamp freshness diagnostic, no orders."""
import hashlib,json,datetime as dt
from pathlib import Path
import numpy as np
import pyarrow.parquet as pq
P=Path(__file__).resolve().parent
f=P/"week-BTC-orderbook.parquet";m=json.loads((P/"week-BTC-orderbook-acquisition.json").read_bytes())
h=hashlib.sha256()
with f.open("rb") as r:
    for b in iter(lambda:r.read(1024*1024),b""):h.update(b)
assert h.hexdigest()==m["sha256"]
pf=pq.ParquetFile(f);name_idx=pf.schema_arrow.names.index("received_time");MIN=60*10**9;DAY=86400*10**9
out=[]
for day in ("2026-12-04","2026-12-05"):
    start=int(dt.datetime.fromisoformat(day).replace(tzinfo=dt.timezone.utc).timestamp()*1e9);end=start+DAY
    groups=[]
    for i in range(pf.num_row_groups):
        col=pf.metadata.row_group(i).column(name_idx);stats=col.statistics
        if stats is None or not stats.has_min_max or (stats.max>=start-600*10**9 and stats.min<=end):groups.append(i)
    t=pf.read_row_groups(groups,columns=["received_time","event_time"])
    r=t["received_time"].to_numpy();e=t["event_time"].to_numpy()
    z=(r>=start-600*10**9)&(r<=end);r=r[z];e=e[z]
    starts=np.r_[0,np.flatnonzero((np.diff(r)!=0)|(np.diff(e)!=0))+1];ends=np.r_[starts[1:],len(r)]
    sr=r[starts];se=e[starts]*10**6;valid=np.flatnonzero(ends-starts==40)
    order=valid[np.argsort(sr[valid],kind="stable")];T=sr[order];E=se[order]
    in_day=T[(T>=start)&(T<end)]
    gaps=np.diff(in_day);longest=float(gaps.max()/1e9) if len(gaps) else None
    fresh={str(x):0 for x in (5,30,60,180)};missing=0;receipt_only_false_fresh=0
    for target in range(start+MIN,end+1,MIN):
        idx=int(np.searchsorted(T,target,side="left")-1)
        if idx<0 or E[idx]>=target:missing+=1;continue
        age=(target-T[idx])/1e9;event_age=(target-E[idx])/1e9
        assert age>0 and event_age>0
        receipt_only_false_fresh+=int(age<=5<event_age)
        for threshold in (5,30,60,180):fresh[str(threshold)]+=int(max(age,event_age)<=threshold)
    out.append(dict(day=day,complete_snapshots_in_day=len(in_day),longest_observed_receipt_gap_seconds=longest,scheduled_minutes=1440,accepted_under_joint_age_seconds=fresh,unavailable_or_future_source=missing,receipt_only_false_fresh_5s=receipt_only_false_fresh))
print(json.dumps(dict(status="L1_REAL_GAP_DAY_FRESHNESS_COUNTEREXAMPLE",source_sha256=m["sha256"],days=out,raw_rows_public=0,real_orders=0,scope="Provider-selected clean day and separately declared reconnect gap day; strict prior receive and event time gates, fixed freshness thresholds diagnostic only, no actual fills or strategy. CryptoHFTData CC BY-NC 4.0."),sort_keys=True,indent=2))

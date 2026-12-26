import pathlib,hashlib,json,datetime as dt,bisect,re,sys
from decimal import Decimal
import pyarrow.parquet as pq
p=pathlib.Path(sys.argv[1]);h="10786dab45241a1cdf185b9edd390d8618d01c72ffb43d99141eed8c26f380bc"
assert p.stat().st_size==98300
with p.open("rb") as f:assert hashlib.file_digest(f,"sha256").hexdigest()==h
f=pq.ParquetFile(p)
fields=["received_time","event_time","symbol","mark_price","index_price","estimated_settle_price","funding_rate","next_funding_time"]
assert set(f.schema_arrow.names)==set(fields)
assert f.metadata.num_rows<=100000
data=f.read(columns=fields).to_pylist()
assert len(data)==f.metadata.num_rows and len(data)>0
base=int(dt.datetime.fromisoformat("2026-09-02T12:00:00+00:00").timestamp())*10**9
minute=60*10**9;times=[];events=[];nexts=[];rates=[];nulls={x:0 for x in fields}
for r in data:
    assert r["symbol"]=="BTCUSDT"
    for x in fields:nulls[x]+=int(r[x] is None)
    obs=r["received_time"];ev=r["event_time"];n=r["next_funding_time"]
    assert all(type(v)is int for v in (obs,ev,n))
    assert base<=obs<base+60*minute
    times.append(obs);events.append(ev*10**6);nexts.append(n*10**6)
    for key in ["mark_price","index_price","estimated_settle_price","funding_rate"]:
        v=r[key];assert isinstance(v,str) and re.fullmatch(r"-?[0-9]+(?:\.[0-9]+)?",v)
        d=Decimal(v);assert d.is_finite()
        if key in ["mark_price","index_price"]:assert d>0
    rates.append(Decimal(r["funding_rate"]))
assert all(a<=b for a,b in zip(times,times[1:]))
cuts=[base+k*minute for k in range(1,60)]
stale=0;seen=0;naive_diff=0;premature=0;max_age=0
for t in cuts:
    k=bisect.bisect_left(times,t)-1
    if k<0:continue
    seen+=1
    age=t-times[k];max_age=max(max_age,age);stale+=age>5*10**9
    eligible_by_event=[i for i,z in enumerate(events) if z<t]
    if eligible_by_event:
        naive=max(eligible_by_event);naive_diff+=int(naive!=k);premature+=int(times[naive]>=t)
    assert times[k]<t and (k+1==len(times) or times[k+1]>=t)
out={"status":"SCOPED_MARK_PRICE_PREDICTED_FUNDING_ONLY","source_sha256":h,"source_bytes":p.stat().st_size,"rows":len(data),"row_groups":f.metadata.num_row_groups,"null_counts":nulls,"receive_regressions":0,"event_regressions":sum(b<a for a,b in zip(events,events[1:])),"event_ahead_of_receive_rows":sum(ev>obs for ev,obs in zip(events,times)),"distinct_predicted_rates":len(set(rates)),"distinct_next_funding_timestamps":len(set(nexts)),"next_funding_not_future_at_receive_rows":sum(n<=obs for n,obs in zip(nexts,times)),"minute_cutoffs":len(cuts),"minute_cutoffs_with_prior_observation":seen,"stale_over_5s":int(stale),"max_receive_age_ns":max_age,"exchange_event_only_selection_differs":naive_diff,"exchange_event_only_future_receive":premature,"settled_funding_events_established":0,"formal_m4":"HOLD","raw_values_exported":False}
print(json.dumps(out,indent=2,sort_keys=True))

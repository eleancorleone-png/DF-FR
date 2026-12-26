import pathlib,hashlib,json,datetime as dt,sys
import numpy as np,pyarrow.parquet as pq
p=pathlib.Path(sys.argv[1]);result=json.loads(pathlib.Path(sys.argv[2]).read_text())
with p.open("rb") as f:assert hashlib.file_digest(f,"sha256").hexdigest()==result["source_sha256"]
f=pq.ParquetFile(p)
batch=f.read(columns=["received_time","event_time","next_funding_time"])
obs=batch["received_time"].to_numpy();ev=batch["event_time"].to_numpy()*10**6;nf=batch["next_funding_time"].to_numpy()*10**6
assert len(obs)==result["rows"]
base=int(dt.datetime.fromisoformat("2026-09-02T12:00:00+00:00").timestamp())*10**9
count=diff=future=stale=0;age=0
for x in range(1,60):
    t=base+x*60*10**9
    by_obs=np.flatnonzero(obs<t);by_event=np.flatnonzero(ev<t)
    if by_obs.size:
        i=by_obs[-1];count+=1;this_age=int(t-obs[i]);age=max(age,this_age);stale+=this_age>5*10**9
        if by_event.size:
            j=by_event[-1];diff+=int(j!=i);future+=int(obs[j]>=t)
assert count==result["minute_cutoffs_with_prior_observation"] and age==result["max_receive_age_ns"] and stale==result["stale_over_5s"]
assert diff==result["exchange_event_only_selection_differs"] and future==result["exchange_event_only_future_receive"]
assert len(np.unique(nf))==result["distinct_next_funding_timestamps"] and int(np.count_nonzero(nf<=obs))==result["next_funding_not_future_at_receive_rows"]
assert result["settled_funding_events_established"]==0
print(json.dumps({"status":"PASS_SECOND_OBSERVATION_CUTOFF_AUDIT","rows":len(obs),"cutoffs":59,"future_receive_counterexamples":future,"raw_exported":False},sort_keys=True))

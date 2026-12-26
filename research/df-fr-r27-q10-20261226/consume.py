import sys, pathlib, json, datetime as dt
from decimal import Decimal as D
from pyarrow import parquet as pq
import pyarrow.fs as fs
from adapter import MarkObservation, MarkObservationSeries
from store import restore, path_for, EXPECTED
root=pathlib.Path(sys.argv[1])
receipt=restore(root);p=path_for(root,EXPECTED)
with fs.LocalFileSystem().open_input_file(str(p)) as source:
    rows=pq.read_table(source,columns=["received_time","event_time","symbol","mark_price","index_price","funding_rate","next_funding_time"]).to_pylist()
assert len(rows)==receipt["rows"]==3600
obs=[MarkObservation(x["received_time"],x["event_time"],x["symbol"],D(x["mark_price"]),D(x["index_price"]),D(x["funding_rate"]),x["next_funding_time"]) for x in rows]
base=int(dt.datetime.fromisoformat("2026-12-04T23:00:00+00:00").timestamp())*10**9
assert all(base<=x.received_ns<base+3600*10**9 for x in obs)
s=MarkObservationSeries("BTCUSDT",obs)
counts={};agree=early=denied=0
for min_ in range(1,60):
    cut=base+min_*60*10**9
    dec=s.asof(cut,5*10**9);counts[dec.status]=counts.get(dec.status,0)+1
    prior=[x for x in obs if x.received_ns<cut]
    if not prior:
        assert dec.observation is None and dec.status=="NO_PRIOR_OBSERVATION"
    else:
        last=prior[-1]
        fresh=cut-last.received_ns<=5*10**9
        horizon=cut<last.next_funding_ms*10**6
        assert dec.observation==(last if fresh and horizon else None)
        naive=[x for x in obs if x.event_ms*10**6<cut]
        early+=int(bool(naive) and naive[-1].received_ns>=cut)
    agree+=1
    try:s.settled_funding_input(dec.observation)
    except ValueError as e:assert str(e)=="PROJECTED_RATE_IS_NOT_SETTLED_FUNDING";denied+=1
    else:raise ValueError("FORECAST_WRONGLY_ACCEPTED")
print(json.dumps({"status":"PASS_SECOND_REAL_HOUR_CROSS_PROCESS_CONSUMPTION","manifest_sha256":receipt["catalog_sha256"],"rows":len(obs),"cutoffs":59,"linear_oracle_agreements":agree,"decision_status_counts":counts,"naive_event_future_receive":early,"settlement_refusals":denied,"new_downloads_in_consumer":0,"raw_exported":False},sort_keys=True))

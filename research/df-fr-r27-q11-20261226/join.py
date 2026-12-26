"""Two-source qualified observations, never a strategy authorization."""
from decimal import Decimal as D
import sys,json,hashlib,pathlib,datetime as dt,bisect
import pyarrow.parquet as pq
import pyarrow.fs as fs
from adapter import MarkObservation,MarkObservationSeries
from store import restore,path_for,EXPECTED
PREFIX_SHA="49b0986f87650e3cac8e37a353565cc5094a7c396347a1809294bffd18b1f7e1"
BOOK_SHA="e795ba56fd4166b5f351fabeaa4f5d357fcb800731c8f2c33d7d81d7e0f59f7d"
def identity_gate(book_symbol,mark_symbol,book_hour,mark_hour):
    if book_symbol!=mark_symbol or book_hour!=mark_hour:raise ValueError("CROSS_SCOPE")
def read(path):
    with open(path,"rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
prefix=pathlib.Path(sys.argv[1]);book_file=pathlib.Path(sys.argv[2]);mark_root=pathlib.Path(sys.argv[3]);native=pathlib.Path(sys.argv[4]);audit=pathlib.Path(sys.argv[5])
assert read(prefix)==PREFIX_SHA and read(book_file)==BOOK_SHA
r=json.loads(native.read_text());a=json.loads(audit.read_text())
assert r["status"]=="PASS_SCOPED_STRICT_OBSERVED_MINUTE_PARITY" and a["status"]=="PASS_SECOND_STRICT_TIME_STATE_RECONSTRUCTION" and a["private_fingerprint_match"] is True
m=restore(mark_root)
with fs.LocalFileSystem().open_input_file(str(path_for(mark_root,EXPECTED))) as source:
    rows=pq.read_table(source,columns=["received_time","event_time","symbol","mark_price","index_price","funding_rate","next_funding_time"]).to_pylist()
obs=[MarkObservation(x["received_time"],x["event_time"],x["symbol"],D(x["mark_price"]),D(x["index_price"]),D(x["funding_rate"]),x["next_funding_time"]) for x in rows]
assert len(obs)==m["rows"]==3600
series=MarkObservationSeries("BTCUSDT",obs)
events=json.loads(prefix.read_bytes());times=[x["header"]["received_time"] for x in events]
base=int(dt.datetime.fromisoformat("2026-12-04T23:00:00+00:00").timestamp())*10**9;hour=3600*10**9
assert all(base<=x<base+hour for x in times) and all(x["header"]["symbol"]=="BTCUSDT" for x in events)
assert all(base<=o.received_ns<base+hour for o in obs)
identity_gate("BTCUSDT","BTCUSDT",times[0]//hour,obs[0].received_ns//hour)
cuts=[k*60*10**9 for k in range(times[0]//(60*10**9)+1,times[-1]//(60*10**9)+1)]
assert cuts==[base+60*10**9,base+120*10**9]
out=[]
for cut,state in zip(cuts,r["boundary_results"]):
    k=bisect.bisect_left(times,cut)
    assert k==state["included_groups"]==sum(x<cut for x in times) and times[k-1]<cut<=times[k] and state["native_decimal_exact"]
    dec=series.asof(cut,5*10**9)
    last=[x for x in obs if x.received_ns<cut][-1]
    assert dec.observation==last and dec.status=="OBSERVED_PROJECTED_RATE_ONLY"
    assert times[k-1]<cut and last.received_ns<cut
    try:series.settled_funding_input(last)
    except ValueError as e:assert str(e)=="PROJECTED_RATE_IS_NOT_SETTLED_FUNDING"
    else:raise AssertionError("FAIL_OPEN")
    out.append({"minute_index":int((cut-base)//(60*10**9)),"book_complete_groups":k,"book_exact_native_decimal":True,"mark_prior_observation":True,"book_and_mark_before_cut":True,"funding":"PROJECTED_ONLY_NOT_SETTLEMENT","qualification":"PROVISIONAL_SAMPLE_ONLY","virtual_strategy_decision":"ABSTAIN","execution_eligible":False,"reason":"SOURCE_FORMAL_QUALIFICATION_AND_SETTLED_FUNDING_NOT_ESTABLISHED","orders":0})
controls=0
for s,h in [("ETHUSDT",base//hour),("BTCUSDT",base//hour-1)]:
    try:identity_gate("BTCUSDT",s,base//hour,h)
    except ValueError as e:assert str(e)=="CROSS_SCOPE";controls+=1
    else:raise AssertionError("SCOPE_FAIL_OPEN")
assert MarkObservationSeries("BTCUSDT",[]).asof(cuts[0],5*10**9).status=="NO_PRIOR_OBSERVATION";controls+=1
assert len(out)==2
print(json.dumps({"status":"PASS_SCOPED_TWO_STREAM_OBSERVATION_JOIN","book_source_sha256":BOOK_SHA,"mark_source_sha256":m["sha256"],"book_prefix_sha256":PREFIX_SHA,"native_book_audit":a["status"],"mark_rows":len(obs),"decisions":out,"negative_controls":controls,"orders":0,"formal_stage_A":"HOLD","raw_exported":False},sort_keys=True))

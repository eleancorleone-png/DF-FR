"""Bind official paid rate and prior recorded mark/index reference for each half-hour window."""
from pathlib import Path
import hashlib,json,bisect
from decimal import Decimal as D
import pyarrow.parquet as pq
P=Path(__file__).resolve().parent
raw=(P/"native-observation-inputs-private.json").read_bytes();assert hashlib.sha256(raw).hexdigest()=="2977a66e3252566da38b0c4bc68217515e49240b7be82cba1169922086b83003"
a=json.loads(raw)
fr=(P/"official-funding-BTC-day.json").read_bytes();assert hashlib.sha256(fr).hexdigest()=="ea7ee6d8f7d7f56662c722b5cc98b6d5bdb45507a2d94a2c9522a9c3876a598e"
f=json.loads(fr);mfile=P/"BTC-mark_price.parquet";assert hashlib.sha256(mfile.read_bytes()).hexdigest()=="cf4b3b103c9a09cf260b8a4375e42d453d365f3a7624126cf733fefd4647a496"
m=pq.read_table(mfile,columns=["received_time","mark_price","index_price"]).to_pydict();T=m["received_time"];out=[]
for i in range(0,len(a),2):
 x,y=a[i:i+2];t0=x["decision_ns"];t1=y["decision_ns"];keepers=[r for r in f if t0<int(r["time"])*10**6<t1];assert len(keepers)==1
 r=keepers[0];t=int(r["time"])*10**6;j=bisect.bisect_left(T,t)-1;assert t0<T[j]<t and t-T[j]<=120*10**9
 out.append(dict(entry=x,exit=y,funding=dict(time_ns=t,rate=r["fundingRate"],reference_received_ns=T[j],mark=m["mark_price"][j],index=m["index_price"][j])))
b=json.dumps(out,sort_keys=True,separators=(",",":")).encode();(P/"native-lifecycle-input-private.json").write_bytes(b)
print(json.dumps(dict(status="L1_ACTUAL_OBSERVED_LIFECYCLE_BOUND_INPUTS",pairs=len(out),official_funding_events=len(out),prior_reference_count=len(out),reference_disagreement_count=sum(D(x["funding"]["mark"])!=D(x["funding"]["index"]) for x in out),private_sha256=hashlib.sha256(b).hexdigest(),raw_rows_public=0,real_orders=0,scope="12 one-hour disjoint observed book pairs, recorded actual official hourly rates at paid event, earlier observed mark and index proxy; no exact settlement price or live availability guarantee, data source CC BY-NC 4.0."),sort_keys=True,indent=2))

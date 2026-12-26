"""Bind chronological native strategy research inputs, one selected source day."""
import bisect,hashlib,json
from pathlib import Path
import pyarrow.parquet as pq
P=Path(__file__).resolve().parent
def pinned(name,sha):
 b=(P/name).read_bytes();assert hashlib.sha256(b).hexdigest()==sha;return b
books=json.loads(pinned("native-observation-inputs-private.json","2977a66e3252566da38b0c4bc68217515e49240b7be82cba1169922086b83003"))
fund=json.loads(pinned("official-funding-BTC-day.json","ea7ee6d8f7d7f56662c722b5cc98b6d5bdb45507a2d94a2c9522a9c3876a598e"))
pinned("BTC-mark_price.parquet","cf4b3b103c9a09cf260b8a4375e42d453d365f3a7624126cf733fefd4647a496")
m=pq.read_table(P/"BTC-mark_price.parquet",columns=["received_time","mark_price","index_price"]).to_pydict();T=m["received_time"]
def prior(t):
 j=bisect.bisect_left(T,t)-1
 if j<0 or t-T[j]>120*10**9:return None
 return dict(received_ns=T[j],mark=m["mark_price"][j],index=m["index_price"][j])
for b in books:b["ref"]=prior(b["decision_ns"])
assert len(books)==24 and all(b["ref"] is not None for b in books)
rates=[dict(time_ns=int(f["time"])*10**6,rate=f["fundingRate"],ref=prior(int(f["time"])*10**6)) for f in fund]
assert len(rates)==24 and rates[0]["ref"] is None and all(r["ref"] is not None for r in rates[1:])
raw=json.dumps(dict(books=books,rates=rates),sort_keys=True,separators=(",",":")).encode();(P/"native-day-strategy-inputs-private.json").write_bytes(raw)
print(json.dumps(dict(status="L1_CHRONOLOGICAL_NATIVE_RESEARCH_DAY_INPUTS",book_minutes=len(books),paid_funding_events=len(rates),missing_prior_funding_reference=1,private_sha256=hashlib.sha256(raw).hexdigest(),raw_rows_public=0,real_orders=0,scope="24 hourly observed book decisions on provider-selected day, 24 official funding rates, indexes strictly prior collector timestamps; first reference missing, never fabricated. No independent OOS or exchange execution."),sort_keys=True,indent=2))

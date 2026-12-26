"""Observed tape vs prior visible quote benchmark, no order identity or hypothetical fill guarantee.
CryptoHFTData, Hyperliquid Perpetuals 2026-12-03..09, CC BY-NC 4.0.
One first provider trade after each minute; no lookahead in selected book. Subminute data used only to check observation error, never strategy decisions.
"""
from pathlib import Path
from decimal import Decimal as D
import hashlib,json,datetime as dt,bisect,collections
import pyarrow.parquet as pq
P=Path(__file__).resolve().parent;N=10**9;MIN=60*N
bridge=(P/"week-account-bridge-private.json").read_bytes();assert hashlib.sha256(bridge).hexdigest()=="df2198bf3ac3a1e43714855dc7decb2bc55f6ffac92440da887ab44b6efb1c81"
rows=json.loads(bridge)["schedule"];assert len(rows)==10080
times={r["decision_ns"]:r for r in rows};first=min(times);last=max(times)
f=P/"week-BTC-trades.parquet";h=hashlib.sha256()
with f.open("rb") as r:
    for b in iter(lambda:r.read(1024*1024),b""):h.update(b)
assert h.hexdigest()=="c2f0cdd8f1f1b62b2b6ea671cf6c4565663d99d03475830ca7f87acb40f38b86"
samples={};prev=None;n=0
for batch in pq.ParquetFile(f).iter_batches(columns=["trade_time","received_time","price","quantity","is_buyer_maker"],batch_size=131072):
    a=batch.to_pydict()
    for t,rr,p,q,bm in zip(a["trade_time"],a["received_time"],a["price"],a["quantity"],a["is_buyer_maker"]):
        t*=10**6;n+=1;assert prev is None or prev<=t;prev=t
        assert rr>=t
        # Strictly later exchange time, with no same-ms ambiguity.
        minute=(t-1)//MIN*MIN
        if first<=minute<=last and minute not in samples and t-minute<=5*N:
            samples[minute]=(t,rr,p,q,bm)
assert n==7646841
obs=[];missing=collections.Counter()
for minute,x in times.items():
    if not x["book_available"]:missing["book_unavailable"]+=1;continue
    if minute not in samples:missing["no_later_trade_within_5s"]+=1;continue
    t,rr,p,q,bm=samples[minute];b=x["book"];assert b["received_ns"]<minute<t and b["event_ns"]<minute
    bids=[(D(p),D(q)) for p,q in b["bids"]];asks=[(D(p),D(q)) for p,q in b["asks"]]
    p,q=D(p),D(q);mid=(bids[0][0]+asks[0][0])/2;levels=bids if bm else asks;sign=-1 if bm else 1
    quote=levels[0][0];signed=(p-quote)*sign/mid*10000
    remaining=q;cost=D(0)
    for price,qty in levels:
        filled=min(remaining,qty);remaining-=filled;cost+=price*filled
        if not remaining:break
    static_signed=(p-cost/q)*sign/mid*10000 if not remaining else None
    age=max(t-b["received_ns"],t-b["event_ns"])/N
    obs.append(dict(day=dt.datetime.fromtimestamp(minute/N,dt.timezone.utc).date().isoformat(),side="sell" if bm else "buy",quote_age_s=age,tape_minus_quote_signed_bp=float(signed),tape_minus_static_vwap_signed_bp=float(static_signed) if static_signed is not None else None,quantity_covered=remaining==0,trade_receipt_after_minute_s=(rr-minute)/N))
assert len(obs)+sum(missing.values())==10080
def quantiles(a):
    a=sorted(a)
    return {str(p):a[int((len(a)-1)*p/100)] for p in (0,5,25,50,75,95,100)} if a else None
def agg(g):
    a=[r["tape_minus_quote_signed_bp"] for r in g];v=[r["tape_minus_static_vwap_signed_bp"] for r in g if r["quantity_covered"]]
    return dict(n=len(g),quote_exact=sum(x==0 for x in a),tape_worse_than_quote=sum(x>0 for x in a),tape_better_than_quote=sum(x<0 for x in a),quote_error_bp=quantiles(a),quote_abs_error_bp=quantiles([abs(x) for x in a]),snapshot_quantity_covered=len(v),vwap_error_bp=quantiles(v),quote_age_seconds=quantiles([r["quote_age_s"] for r in g]))
(P/"week-observed-trade-quote-calibration-private.json").write_text(json.dumps(obs,sort_keys=True))
print(json.dumps(dict(status="L1_PRIOR_VISIBLE_QUOTE_VS_FUTURE_OBSERVED_TAPE_DIAGNOSTIC",source_trade_count=n,scheduled_minute_samples=10080,missing=dict(missing),overall=agg(obs),by_side=[dict(side=s,**agg([r for r in obs if r["side"]==s])) for s in ("buy","sell")],by_day=[dict(day=d,**agg([r for r in obs if r["day"]==d])) for d in sorted({r["day"] for r in obs})],raw_rows_public=0,real_orders=0,scope="Actual first source trade strictly after each sampled minute up to 5s, vs prior received and exchange-time book. Price/side/quantity are actual source print (possibly one fragment), not same order or complete taker order. Static VWAP of printed quantity is an observational benchmark only, no causal fill truth, no queue or market response. Source week known trade and book gaps; CryptoHFTData CC BY-NC 4.0."),sort_keys=True,indent=2))

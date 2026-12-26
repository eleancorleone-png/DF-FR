"""Join historical virtual ledger amount to reported prior depth snapshot for diagnostics.
Not a simulated execution, real fill, or advice about position capacity."""
from pathlib import Path
import sqlite3,zipfile,csv,io,json,hashlib,bisect,datetime as dt
from decimal import Decimal as D
from collections import defaultdict
P=Path(__file__).resolve().parent
samples=json.loads((P/"depth-panel-private.json").read_text())
db=sqlite3.connect((P/"btc-year-virtual-account.sqlite").resolve().as_uri()+"?mode=ro",uri=True)
out=[];unmatched=0;checked=0
for s in samples:
    if s["status"]!="VERIFIED_REPORTED_DEPTH" or s["symbol"]!="BTCUSDT":continue
    raw=(P/f'BTCUSDT-bookDepth-{s["date"]}.zip').read_bytes();assert hashlib.sha256(raw).hexdigest()==s["sha256"]
    by=defaultdict(dict)
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        for r in csv.DictReader(io.TextIOWrapper(z.open(z.namelist()[0]),encoding="utf-8-sig")):
            x=D(r["percentage"]);t=dt.datetime.fromisoformat(r["timestamp"])
            if t.tzinfo is None:t=t.replace(tzinfo=dt.timezone.utc)
            assert t.utcoffset()==dt.timedelta(0)
            ns=int(t.timestamp()*1000)
            if x in (D("-.2"),D(".2"),D("-1"),D("1")):by[ns][x]=D(r["notional"])
    times=sorted(by)
    start=int(dt.datetime.fromisoformat(s["date"]).replace(tzinfo=dt.timezone.utc).timestamp())*1000
    for key,t,notional in db.execute("select scenario,ts,notional from event where kind=1 and ts>=? and ts<? order by ts,scenario",(start,start+86400000)):
        size=abs(D(notional))
        if size==0:continue
        i=bisect.bisect_left(times,t)-1 # strict prior, never same/future timestamp
        if i<0 or t-times[i]>120000 or len(by[times[i]])!=4:unmatched+=1;continue
        n=by[times[i]];assert times[i]<t
        out.append(dict(scenario=key,date=s["date"],ts=t,age_ms=t-times[i],within_both_02pct=size<=min(n[D("-.2")],n[D(".2")]),within_both_1pct=size<=min(n[D("-1")],n[D("1")])))
        checked+=1
db.close()
(P/"annual-depth-join-private.json").write_text(json.dumps(out,sort_keys=True,indent=2))
caps={}
for cap in ("1000","10000","100000","1000000"):
    r=[x for x in out if x["scenario"].split(":")[0]==cap]
    caps[cap]=dict(matched=len(r),exceeds_at_least_one_reported_02pct_side=sum(not x["within_both_02pct"] for x in r),exceeds_at_least_one_reported_1pct_side=sum(not x["within_both_1pct"] for x in r))
print(json.dumps(dict(status="L1_PRIOR_REPORTED_DEPTH_DIAGNOSTIC",matched_virtual_nonzero_events=checked,unmatched=unmatched,capital_arms=caps,real_orders=0,raw_rows_public=0,snapshot_time_assumption="UTC dates in official daily archives; publication/arrival times unknown",scope="Minimum reported notional of both sides compared with previous virtual proxy amount, without inferring executable capacity, spreads, partial fills, or order pricing. Two bounded calendar dates. Binance Vision CC BY-NC-SA 4.0."),sort_keys=True,indent=2))

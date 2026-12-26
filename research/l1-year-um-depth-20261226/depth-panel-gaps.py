"""Calendar coverage and cross-symbol gap overlap, not appeal to executable liquidity."""
import json,csv,io,zipfile,hashlib,datetime as dt
from pathlib import Path
P=Path(__file__).resolve().parent
r=json.loads((P/"depth-panel-private.json").read_text());groups={}
for s in r:
    if s["status"]!="VERIFIED_REPORTED_DEPTH":continue
    raw=(P/f'{s["symbol"]}-bookDepth-{s["date"]}.zip').read_bytes()
    assert hashlib.sha256(raw).hexdigest()==s["sha256"]
    ts=set()
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        for row in csv.DictReader(io.TextIOWrapper(z.open(z.namelist()[0]),encoding="utf-8-sig")):
            d=dt.datetime.fromisoformat(row["timestamp"]);ts.add(int(d.replace(tzinfo=dt.timezone.utc).timestamp()*1000))
    start=int(dt.datetime.fromisoformat(s["date"]).replace(tzinfo=dt.timezone.utc).timestamp())
    expected=set(range(start,start+86400,30))
    buckets={t//30000*30 for t in ts};assert buckets<=expected
    groups[s["date"],s["symbol"]]=(buckets,len(ts),sum(t%30000!=0 for t in ts),max(t%30000 for t in ts))
counts=[]
for d in sorted({d for d,a in groups}):
    a,an,ao,am=groups[d,"BTCUSDT"];b,bn,bo,bm=groups[d,"ETHUSDT"]
    start=int(dt.datetime.fromisoformat(d).replace(tzinfo=dt.timezone.utc).timestamp())
    expected=set(range(start,start+86400,30))
    counts.append(dict(date=d,expected_per_symbol=len(expected),btc_observed_buckets=len(a),eth_observed_buckets=len(b),btc_distinct_timestamps=an,eth_distinct_timestamps=bn,btc_off_grid=ao,eth_off_grid=bo,maximum_offset_ms=max(am,bm),missing_both=len(expected-(a|b)),missing_btc_only=len(b-a),missing_eth_only=len(a-b)))
print(json.dumps(dict(status="L1_REPORTED_DEPTH_TIMESTAMP_GAP_PANEL",dates=counts,raw_rows_public=0,real_orders=0,scope="Thirty-second coverage buckets, preserving observed timestamps and off-grid offsets; common missing buckets do not identify market outage vs archive omission. Binance Vision CC BY-NC-SA 4.0."),sort_keys=True,indent=2))

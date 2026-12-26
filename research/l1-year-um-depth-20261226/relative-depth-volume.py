"""Two-calendar-date matched market-wide reported depth and prior hourly quote volume.
Descriptive research only; never equates volume or reported notional with executable capacity."""
import json,hashlib,csv,zipfile,io,datetime as dt,sqlite3
from pathlib import Path
from decimal import Decimal as D
from collections import defaultdict
import numpy as np
P=Path(__file__).resolve().parent;H=3600000
r=json.loads((P/"depth-panel-private.json").read_text());book={}
for s in r:
    if s["status"]!="VERIFIED_REPORTED_DEPTH":continue
    raw=(P/f'{s["symbol"]}-bookDepth-{s["date"]}.zip').read_bytes();assert hashlib.sha256(raw).hexdigest()==s["sha256"]
    by=defaultdict(dict)
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        for row in csv.DictReader(io.TextIOWrapper(z.open(z.namelist()[0]),encoding="utf-8-sig")):
            b=D(row["percentage"])
            if b not in (D("-.2"),D(".2")):continue
            t=dt.datetime.fromisoformat(row["timestamp"]).replace(tzinfo=dt.timezone.utc)
            ts=int(t.timestamp()*1000);by[ts][b]=D(row["notional"])
    book[s["date"],s["symbol"]]={t:min(x.values()) for t,x in by.items() if len(x)==2}
db=sqlite3.connect((P/"year-private.sqlite").resolve().as_uri()+"?mode=ro",uri=True)
volume={(a,t):D(v) for a,t,v in db.execute("select symbol,ts_ms,quote_volume from bar")};db.close()
hour=defaultdict(list);skips=0
for day in sorted({d for d,a in book}):
    B,E=book[day,"BTCUSDT"],book[day,"ETHUSDT"]
    for t in sorted(set(B)&set(E)):
        h=(t//H)*H-H
        v1,v2=volume.get(("BTCUSDT",h)),volume.get(("ETHUSDT",h))
        if not v1 or not v2 or min(B[t],E[t])<=0:skips+=1;continue
        hour[day,h].append((float(B[t]/E[t]),float(v1/v2)))
blocks=[]
for key,a in sorted(hour.items()):
    depth=float(np.median([x[0] for x in a]));volume_ratio=float(a[0][1]);assert all(x[1]==volume_ratio for x in a)
    blocks.append(dict(date=key[0],prev_volume_bucket=key[1],samples=len(a),median_depth_ratio=depth,previous_quote_volume_ratio=volume_ratio))
(P/"relative-depth-volume-private.json").write_text(json.dumps(blocks,sort_keys=True,indent=2))
x=np.log([a["previous_quote_volume_ratio"] for a in blocks]);y=np.log([a["median_depth_ratio"] for a in blocks])
print(json.dumps(dict(status="L1_REPORTED_DEPTH_VOLUME_RELATION",paired_snapshot_observations=sum(r["samples"] for r in blocks),prior_hour_blocks=len(blocks),skipped=skips,agreement_higher_reported_depth_vs_higher_quote_volume=sum((r["median_depth_ratio"]>1)==(r["previous_quote_volume_ratio"]>1) for r in blocks),btc_reported_depth_gt_2x_eth_blocks=sum(r["median_depth_ratio"]>2 for r in blocks),btc_prior_quote_volume_gt_2x_eth_blocks=sum(r["previous_quote_volume_ratio"]>2 for r in blocks),log_ratio_correlation=float(np.corrcoef(x,y)[0,1]),real_orders=0,raw_rows_public=0,scope="Two bounded dates, same timestamp paired reported bands, strict prior completed hourly quote volume. Not actual executable liquidity or formal tier acceptance, hours serially dependent; market-state diagnostic only. Binance Vision CC BY-NC-SA 4.0."),sort_keys=True,indent=2))

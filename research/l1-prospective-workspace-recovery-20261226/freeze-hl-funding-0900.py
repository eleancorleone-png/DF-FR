"""One read-only official public asset context observation before fixed UTC funding boundary."""
from pathlib import Path
from decimal import Decimal as D
import datetime as dt,json,urllib.request,hashlib
P=Path(__file__).resolve().parent;U=dt.timezone.utc
target=dt.datetime(2026,12,26,9,tzinfo=U)
url="https://api.hyperliquid.xyz/info";req={"type":"metaAndAssetCtxs"}
start=dt.datetime.now(U);assert target-dt.timedelta(hours=1)<start<target
with urllib.request.urlopen(urllib.request.Request(url,data=json.dumps(req).encode(),headers={"Content-Type":"application/json"}),timeout=20) as r:
    assert r.status==200;raw=r.read(2_000_001)
received=dt.datetime.now(U);assert start<=received<target and len(raw)<2_000_001
meta,ctx=json.loads(raw);universe=meta["universe"];assert len(universe)==len(ctx)
symbols=["BTC","ETH"];markers={}
for symbol in symbols:
    indices=[i for i,x in enumerate(universe) if x["name"]==symbol];assert len(indices)==1
    x=ctx[indices[0]];v=D(x["funding"]);assert v.is_finite()
    markers[symbol]=str(v)
private=dict(target_utc=target.isoformat(),started_utc=start.isoformat(),received_utc=received.isoformat(),source=url,request=req,context_sha256=hashlib.sha256(raw).hexdigest(),recorded_current_funding=markers,scope="One actual public snapshot, not explicit next-payment field or price forecast.")
b=json.dumps(private,sort_keys=True,indent=2).encode()
with (P/"hl-funding-20261226-0900-private.json").open("xb") as f:f.write(b)
receipt=dict(status="FROZEN_WAITING_FOR_UTC_PAYMENT",target_utc=target.isoformat(),started_utc=start.isoformat(),received_utc=received.isoformat(),lead_seconds=(target-received).total_seconds(),assets=symbols,forecast_sha256=hashlib.sha256(b).hexdigest(),source=url,source_document="https://hyperliquid.gitbook.io/hyperliquid-docs/for-developers/api/info-endpoint/perpetuals",scope="Recorded official current funding used as hypothesis for next paid hourly rate, not verified publication target; no account info, trades or price projection",raw_rows_public=0,real_orders=0)
(P/"hl-funding-20261226-0900-receipt.json").write_text(json.dumps(receipt,sort_keys=True,indent=2))
print(json.dumps(receipt,sort_keys=True,indent=2))


"""Fixed-source coverage and independent official one-day reconciliation; attribute TikTape CC BY 4.0."""
import json,hashlib,datetime as dt,math
from decimal import Decimal as D
from pathlib import Path
import pyarrow.parquet as pq
P=Path(__file__).resolve().parent;pin={x["name"]:x for x in json.loads((P/"acquisition.json").read_text())}
def verified(name):
 b=(P/name).read_bytes();assert hashlib.sha256(b).hexdigest()==pin[name]["sha256"];return b
verified("ohlcv_1h.parquet");verified("funding_1h.parquet")
c=pq.read_table(P/"ohlcv_1h.parquet").to_pylist();f=pq.read_table(P/"funding_1h.parquet").to_pylist()
H=3600000;U=dt.timezone.utc;start=int(dt.datetime(2025,11,1,tzinfo=U).timestamp()*1000);end=int(dt.datetime(2026,11,1,tzinfo=U).timestamp()*1000);day=int(dt.datetime(2026,10,15,tzinfo=U).timestamp()*1000)
coverage=[]
for coin in ("BTC","ETH"):
 a={r["open_time_ms"]:r for r in c if r["coin"]==coin};b={r["time_ms"]//H*H:r for r in f if r["coin"]==coin}
 assert len(a)==sum(r["coin"]==coin for r in c)==8760 and len(b)==sum(r["coin"]==coin for r in f)==8760
 assert sorted(a)==sorted(b)==list(range(start,end,H))
 for r in a.values():
  assert all(math.isfinite(r[k]) for k in ("open","high","low","close","volume")) and min(r[k] for k in ("open","high","low","close"))>0 and r["volume"]>=0 and r["low"]<=min(r["open"],r["close"])<=max(r["open"],r["close"])<=r["high"]
 assert all(math.isfinite(r["funding_rate"]) for r in b.values())
 oc=json.loads(verified(f"official-{coin}-candle-20261015.json"));of=json.loads(verified(f"official-{coin}-funding-20261015.json"));assert len(oc)==len(of)==24
 cf={r["t"]:r for r in oc};rf={r["time"]//H*H:r for r in of};assert sorted(cf)==sorted(rf)==list(range(day,day+24*H,H))
 counts={k:sum(D(str(a[t][k]))==D(cf[t][v]) for t in cf) for k,v in [("open","o"),("high","h"),("low","l"),("close","c"),("volume","v")]}
 rates=sum(D(str(b[t]["funding_rate"]))==D(rf[t]["fundingRate"]) for t in rf)
 max_close_bps=max(abs(D(str(a[t]["close"]))-D(cf[t]["c"]))/D(cf[t]["c"])*10000 for t in cf)
 coverage.append(dict(coin=coin,candle_hour_count=len(a),funding_hour_count=len(b),funding_offgrid_max_ms=max(r["time_ms"]%H for r in b.values()),fixed_official_hours=24,exact_candle_fields=counts,official_funding_exact=rates,max_close_error_bp=float(max_close_bps)))
print(json.dumps(dict(status="L1_TIKTAPE_SOURCE_COVERAGE_AND_FIXED_OFFICIAL_CHECK",attribution="Hyperliquid OHLCV sample by TikTape (tiktape.xyz); source market data Hyperliquid, CC BY 4.0",coverage=coverage,raw_rows_public=0,real_orders=0,scope="Complete sample chronology for BTC/ETH, independent official one fixed day cross-check only; no claim official year-wide exactness, funding settlement oracle, fees, order book, publication availability or executable fills."),sort_keys=True,indent=2))

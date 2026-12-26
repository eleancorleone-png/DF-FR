"""Prepare private lagged candle signal inputs for native virtual quote simulation.
No model training, raw values or external orders.
"""
from pathlib import Path
import pyarrow.dataset as ds,datetime as dt,json,hashlib
PIN="3df14f7bc58969715353a263b331c8e83a32a9c60b112082ba7f4905d43a1e05"
p=Path("df-fr-hydromancer-book-private/candles_1m_2026-12-20.parquet")
assert hashlib.sha256(p.read_bytes()).hexdigest()==PIN
D=ds.dataset(str(p),format="parquet");day=dt.datetime(2026,12,20,tzinfo=dt.timezone.utc);out={}
for asset in ("BTC","ETH"):
 t=D.to_table(filter=(ds.field("coin")==asset)&(ds.field("dex")=="hyperliquid")&(ds.field("asset_class")=="perp")).to_pylist()
 c={x["minute"]:x["close"] for x in t};assert len(c)==1440
 out[asset]=[]
 for h in range(2,24):
  d=day+dt.timedelta(hours=h);prior=c[d-dt.timedelta(minutes=2)];old=c[d-dt.timedelta(minutes=62)]
  assert prior>0 and old>0
  out[asset].append({"decision_ns":int(d.timestamp())*10**9,"state_up":prior>old,"previous_closed_price":str(prior),"feature_cutoff_ns":int((d-dt.timedelta(minutes=2)).timestamp())*10**9})
q=Path("df-fr-hydromancer-book-private/private-signal-bridge.json");q.write_text(json.dumps({"source_sha256":PIN,"assets":out},separators=(",",":"))+"\n")
print(json.dumps({"source_sha256":PIN,"bridge_sha256":hashlib.sha256(q.read_bytes()).hexdigest(),"total_decisions":sum(len(v) for v in out.values()),"raw_rows_public":0}))

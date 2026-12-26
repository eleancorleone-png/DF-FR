"""Test installed rc11 native Parquet depth roundtrip with actual full 20-level public snapshots."""
from pathlib import Path
from decimal import Decimal as D
import json,hashlib,inspect
from nautilus_trader.persistence import ParquetDataCatalog
from nautilus_trader.model import InstrumentId,OrderBookDepth,BookOrder,Price,Quantity,OrderSide,RecordFlag
P=Path(__file__).resolve().parent
raw=(P/"native-observation-inputs-private.json").read_bytes();assert hashlib.sha256(raw).hexdigest()=="2977a66e3252566da38b0c4bc68217515e49240b7be82cba1169922086b83003"
rows=json.loads(raw);iid=InstrumentId.from_str("BTC-OBS.HLSIM")
def build(b,i):
 bids=[BookOrder(OrderSide.BUY,Price.from_str(f"{D(p):.1f}"),Quantity.from_str(f"{D(q):.5f}"),j+1) for j,(p,q) in enumerate(b["bids"])]
 asks=[BookOrder(OrderSide.SELL,Price.from_str(f"{D(p):.1f}"),Quantity.from_str(f"{D(q):.5f}"),j+21) for j,(p,q) in enumerate(b["asks"])]
 t=b["decision_ns"];return OrderBookDepth(iid,bids,asks,[1]*20,[1]*20,RecordFlag.F_SNAPSHOT.value|RecordFlag.F_LAST.value,i,t,t)
def canon(b):
 return (str(b.instrument_id),int(b.sequence),int(b.ts_event),int(b.ts_init),[(str(x.price),str(x.size)) for x in b.bids],[(str(x.price),str(x.size)) for x in b.asks])
root=P/"native-catalog-24-probe";root.mkdir(mode=0o700)
source=[build(b,i+1) for i,b in enumerate(rows)];c=ParquetDataCatalog(str(root));c.write_order_book_depths(source)
back=c.query_order_book_depths(identifiers=[str(iid)])
exact=len(back)==len(source) and all(canon(a)==canon(b) for a,b in zip(source,back))
print(json.dumps(dict(status="L1_NATIVE_CATALOG_20_LEVEL_EXACT" if exact else "NATIVE_CATALOG_ROUNDTRIP_HOLD",source_count=len(source),read_count=len(back),exact=exact,source_depths=[len(source[0].bids),len(source[0].asks)],roundtrip_depths=[len(back[0].bids),len(back[0].asks)] if back else None,raw_rows_public=0,real_orders=0,scope="Actual native rc11 storage roundtrip of observed private full-depth snapshots; no actual trading/queue inference."),sort_keys=True,indent=2))
if not exact:raise SystemExit(2)

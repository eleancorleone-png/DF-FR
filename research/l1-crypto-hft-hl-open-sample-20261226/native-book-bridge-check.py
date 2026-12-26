"""Reuse proven mature native capped-visible-quantity query on new observed L2 sample.
Order count absent in source, placeholder only; never treated as actual execution."""
import hashlib,json,importlib.util
from pathlib import Path
from decimal import Decimal as D,localcontext
P=Path(__file__).resolve().parent
raw=(P/"minute-book-bridge-private.json").read_bytes()
assert hashlib.sha256(raw).hexdigest()==json.loads((P/"causal-book-mark-bridge-summary.json").read_bytes())["bridge_sha256"]
source=json.loads(raw);assert len(source)==1440
prior=P.parent/"df-fr-hydromancer-book-private/native-walk-v2.py"
spec=importlib.util.spec_from_file_location("prior_native",prior);n=importlib.util.module_from_spec(spec);spec.loader.exec_module(n)
pp=max(-D(p).normalize().as_tuple().exponent for x in source for side in ("bids","asks") for p,q,c in x[side])
qp=max(-D(q).normalize().as_tuple().exponent for x in source for side in ("bids","asks") for p,q,c in x[side])
rows=[]
for x in source:
    assert x["received_ns"]<x["decision_ns"] and x["event_ns"]<x["decision_ns"]
    rows.append(dict(ts_ns=x["received_ns"],bids=[[p,q,c if c is not None else 1] for p,q,c in x["bids"]],asks=[[p,q,c if c is not None else 1] for p,q,c in x["asks"]]))
with localcontext() as ctx:
    ctx.prec=45;out=n.one("BTC",dict(encoding_price_decimals=pp,encoding_qty_decimals=qp,rows=rows))
assert out["queries"]==1440*8 and out["native_covered_quantity_mismatch"]==out["native_nonfinite"]==0
print(json.dumps(dict(status="L1_NATIVE_CAUSAL_BOOK_BRIDGE",native=out,source_bridge_sha256=hashlib.sha256(raw).hexdigest(),prior_native_code_sha256=hashlib.sha256(prior.read_bytes()).hexdigest(),unknown_source_order_count_used_only_as_encoding_placeholder=True,real_orders=0,raw_rows_public=0,scope="Same-market new public source; static native price queries limited to visible quantity and strict prior receipt, no actual fills or trading; provider selected sample. CryptoHFTData CC BY-NC 4.0."),sort_keys=True,indent=2))

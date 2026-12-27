"""Join fixed virtual proxy orders to already available official same-hour aggregate buckets.
Diagnostic only; no future data or order re-execution."""
from pathlib import Path
from fractions import Fraction as F
from decimal import Decimal as D
import collections,hashlib,json,sqlite3
P=Path(__file__).resolve().parent;BASE=P.parent/'stage-a-convergence-20261226'
def sha(b):return hashlib.sha256(b).hexdigest()
dbp=BASE/'integrated-cost-ledger-private.sqlite'
assert sha(dbp.read_bytes())=='5a335a2dfa117b5f8ff04b0099d99ebfeb0c7219506bc8f0f903d16c06cb0065'
raw=(BASE/'analytics-calibration-fixed.json').read_bytes();assert sha(raw)=='9e1cab3b2a128573f9cfcf40e6888cbf148051b24e8e7681d44a3d72a84c33f2'
threshold={(x['asset'],x['side'],x['usd_size']):F(x['p95_cost_envelope_bps']) for x in json.loads(raw)['calibration_arms']}
pins={'PF_XBTUSD':'c49855e387e917366d3fb03ba08e2a442a81a6a7ddcdc8ea851d4417c9c563ad','PF_ETHUSD':'4c90fd03ad30143301aa9ec757ba6f62c6c338b90202d0a54b2d8faa12f4d365'}
books={}
for a,h in pins.items():
 b=(BASE/f'kraken-{a}-analytics-validation-private.json').read_bytes()
 # Actual pins from fixed prior source list.
 j=json.loads(b,parse_float=D)['result']
 actual=sha(b)
 assert actual==h
 ts=j['timestamp'];assert len(ts)==336 and len(set(ts))==336
 books[a]=({t*1000:i for i,t in enumerate(ts)},j['data'])
d=sqlite3.connect(f'file:{dbp}?mode=ro',uri=True)
G=collections.defaultdict(collections.Counter);max_abs=F(0);max_adverse_delta=F(0);checks=0
try:
 for case,t,body in d.execute("select c,t,body from e where k='PRICE_PROXY' order by c,t"):
  a=case.split('-')[0];x=json.loads(body);q=F(x['qty']);op=F(x['arrival_trade_open']);px=F(x['proxy_price']);side='ask' if q>0 else 'bid';sign=1 if q>0 else -1;size=x['bucket']
  i,book=books[a];k=i[t];bp=book['bid']['bestPrice'][k];ap=book['ask']['bestPrice'][k];vw=book[side]['slippage'+size][k]
  key=(a,size);g=G[key];g['proxy_orders']+=1
  if bp is None or ap is None or vw is None or not 0<F(bp)<=F(ap) or F(vw)<=0:g['unknown_bucket']+=1;continue
  mid=(F(bp)+F(ap))/2;v=F(vw)
  relative_mid=sign*(v-mid)/mid*10000
  mid_vs_open=sign*(mid-op)/op*10000
  total=sign*(v-op)/op*10000
  modeled=sign*(px-op)/op*10000
  assert total==mid_vs_open+relative_mid*mid/op
  assert modeled>=threshold[a,side,size]
  checks+=2;g['observed_buckets']+=1
  g['own_mid_envelope_inside']+=relative_mid<=threshold[a,side,size]
  g['aggregate_relative_to_open_inside_modeled_proxy']+=total<=modeled
  g['inside_depth_but_aggregate_open_exceeds_proxy']+=relative_mid<=threshold[a,side,size] and total>modeled
  max_abs=max(max_abs,abs(total-modeled));max_adverse_delta=max(max_adverse_delta,total-modeled)
finally:d.close()
out={'status':'SCOPED_FIXED_HISTORICAL_PROXY_ORDER_COST_BINDING_DIAGNOSTIC','proxy_orders_total':sum(x['proxy_orders'] for x in G.values()),'independent_fraction_checks':checks,'aggregates':[{'asset':a,'size':s,**dict(v)} for (a,s),v in sorted(G.items())],'max_abs_aggregate_open_difference_bps':float(max_abs),'max_adverse_aggregate_open_minus_modeled_bps':float(max_adverse_delta),'scope':'Same-hour official aggregate best bid/ask/VWAP matched retrospectively to original proxy order and trade-open reference. Aggregate within the hour may be after order; not executable contemporaneous price or new input to strategy. Exact identity separates mid drift and depth. No inference that open vs aggregate is real slippage, no tuning, no historical fill or formal qualification. Existing earlier depth-envelope validation retained.','raw_rows_public':0,'real_orders':0,'qualified_strategies':0}
(P/'historical-cost-binding-summary.json').write_text(json.dumps(out,sort_keys=True,indent=2))
print(json.dumps(out,indent=2))

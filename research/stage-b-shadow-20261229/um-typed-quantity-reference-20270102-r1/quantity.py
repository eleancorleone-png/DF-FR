"""Reference-only market quantity binding. No exchange access.
Use existing typed feasibility semantics and its exact pure delta diagnostic;
never identify a modeled aggregate bound with a native position limit."""
from fractions import Fraction as Q
def need(x,c):
 if not x:raise ValueError(c)
def bind(A,cfg,current,anchor,envelope):
 need(all(current[k]==cfg[k] for k in ('identity','market_id','source')),'QUANTITY_CURRENT_PRODUCT_BIND')
 md=current['metadata'];x=current['identity']
 need(all(md.get(k)==v for k,v in {'symbol':x['symbol'],'pair':x['symbol'],'contractType':'PERPETUAL','baseAsset':x['base_asset'],'quoteAsset':'USDT','marginAsset':'USDT','underlyingType':'COIN','status':'TRADING'}.items()),'QUANTITY_CURRENT_PRODUCT')
 fs=md['filters'];need(type(fs)is list and all(type(r)is dict and type(r.get('filterType'))is str for r in fs),'QUANTITY_FILTER_SCHEMA')
 by={r['filterType']:r for r in fs};need(len(by)==len(fs),'QUANTITY_DUPLICATE_FILTER')
 def band(k,names):
  need(k in by,'QUANTITY_MISSING_FILTER')
  a,b,s=map(A.q,(by[k].get(n) for n in names));need(0<a<=b and 0<s<=b,'QUANTITY_FILTER_DOMAIN')
  return tuple(map(str,(a,b,s)))
 price=band('PRICE_FILTER',('minPrice','maxPrice','tickSize'));lot=band('LOT_SIZE',('minQty','maxQty','stepSize'));market=band('MARKET_LOT_SIZE',('minQty','maxQty','stepSize'))
 need('MIN_NOTIONAL' in by and 'NOTIONAL' not in by,'QUANTITY_MIN_NOTIONAL_UNKNOWN')
 mn=A.q(by['MIN_NOTIONAL'].get('notional'));need(mn>0,'QUANTITY_MIN_NOTIONAL_DOMAIN')
 # construct only scope/digest-bound pure filter diagnostic, no PIT fact
 # or native account authority. Host validates current directory witness.
 c={'scope':A.SCOPE,'venue':'BINANCE','product':'USDM_PERPETUAL','symbol':x['symbol'],'quote':'USDT','settle':'USDT','quantity_unit':'SIGNED_BASE','multiplier':'1','actual_trading_eligibility':'UNKNOWN','price_filter':price,'lot_filter':lot,'market_lot_filter':market,'min_notional':str(mn)}
 c['contract_id']=A.dig(c);A.contract_ok(c)
 step=Q(market[2]);cap=(Q(anchor)*Q(envelope)/Q(price[0])//step)*step
 # This is a finite virtual book domain from fixed reference capital and
 # notional search envelope, not per-order maxQty or native position cap.
 need(cap>=step,'QUANTITY_VIRTUAL_DOMAIN_EMPTY');A.q(str(cap))
 return c,str(step),str(cap)
def check(A,c,old,new,px):
 px=Q(px);need(Q(c['price_filter'][0])<=px<=Q(c['price_filter'][1]),'HOLD_QUANTITY_REFERENCE_DOMAIN')
 # Pure helper tests MARKET delta, without imposing price tick; no-op
 # exempt from min/max/step/minNotional checks, including flat cash.
 try:
  return A.hypothetical_order_delta(c,old_quantity=str(old),new_quantity=str(new),reference_price=str(px),order_type='MARKET_MODEL_ONLY')
 except ValueError as e:
  if str(e)=='ORDER_DELTA_FILTER_HOLD':raise ValueError('ORDER_QTY_FILTER')
  if str(e)=='MODEL_MIN_NOTIONAL_HOLD':raise ValueError('MIN_NOTIONAL')
  raise

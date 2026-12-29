import snapshot as m,json,copy
from pathlib import Path
def info(product):
 def q(a,status='TRADING',quote='USDT'):
  return {'symbol':a+quote,'baseAsset':a,'quoteAsset':quote,'status':status,'isSpotTradingAllowed':True,'contractType':'PERPETUAL','marginAsset':quote,'underlyingType':'COIN'}
 return {'symbols':[q('AAA'),q('BBB'),q('SOL'),q('BTC'),q('ETH'),q('HALTED','HALT'),q('QQQ',quote='USDC')]}
def ticks(product):
 return [{'symbol':a+'USDT','quoteVolume':str(v),'volume':'99999999','openTime':1,'closeTime':86400000} for a,v in [('AAA',100),('BBB',10),('SOL',999999),('BTC',999999),('ETH',999999),('HALTED',999999)]]
def run(product,meta=None,ticker=None,error=None,budget=1,stale=False):
 calls=[]
 def get(url):
  calls.append(url)
  if error and len(calls)==error[0]:raise m.Stop(error[1])
  o=(info(product) if meta is None else meta) if len(calls)==1 else (ticks(product) if ticker is None else ticker)
  raw=o if type(o)is bytes else json.dumps(o).encode()
  return raw,100 if len(calls)==1 else (m.AGE_NS+102 if stale else 101)
 a,b=m.product_run(product,budget,get,'MOCK',False);return a,b,calls
n=0
for product in m.ENDPOINTS:
 a,p,c=run(product);assert a['status'].startswith('PASS_') and a['selected']==1 and c==list(m.ENDPOINTS[product]) and a['excluded_existing_sol']==1;n+=3
 ix={r['identity']['symbol']:r for r in p['rows']}
 assert ix['BTCUSDT']['disposition']==ix['ETHUSDT']['disposition']=='EXCLUDED_FROZEN_RESEARCH_SCOPE' and ix['HALTEDUSDT']['disposition']=='HOLD_MARKET_STATUS';n+=3
 picked=[r for r in p['rows'] if r['market_id'] in p['selected_market_ids']]
 assert picked[0]['identity']['symbol']=='AAAUSDT' and len(picked[0]['compatible_material_ids'])==(12 if product=='SPOT' else 0);n+=2
 for reason in ('HTTP_403','HTTP_451','HTTP_429','TIMEOUT','PUBLIC_NETWORK_OR_TLS','HTTP_REJECTED'):
  a,p,c=run(product,error=(1,reason));assert a['status']=='HOLD' and a['reason']==reason and p is None and c==[m.ENDPOINTS[product][0]];n+=1
  a,p,c=run(product,error=(2,reason));assert a['status']=='HOLD' and a['reason']==reason and p is None and c==list(m.ENDPOINTS[product]);n+=1
 a,p,c=run(product,budget=0);assert a['status']=='SKIPPED_RESOURCE_BUDGET' and not c;n+=1
 a,p,c=run(product,meta=b'{"symbols":[],"symbols":[]}');assert a['reason']=='DUPLICATE_JSON' and len(c)==1;n+=1
 a,p,c=run(product,meta=b'{');assert a['reason']=='INVALID_JSON' and len(c)==1;n+=1
 z=info(product);z['symbols'].append(z['symbols'][0]);a,p,c=run(product,meta=z);assert a['reason']=='METADATA_IDENTITY_CONFLICT' and len(c)==1;n+=1
 z=ticks(product);z.append(z[0]);a,p,c=run(product,ticker=z);assert a['reason']=='TICKER_IDENTITY_CONFLICT' and len(c)==2;n+=1
 a,p,c=run(product,stale=True);assert a['reason']=='SNAPSHOT_STALE' and len(c)==2;n+=1
 z=info(product);z['symbols']=[q for q in z['symbols'] if q['baseAsset'] in ('SOL','BTC','ETH')];a,p,c=run(product,meta=z);assert a['status']=='PASS_NO_ELIGIBLE_METADATA_MARKETS' and len(c)==1;n+=1
 z=ticks(product);z[0].pop('quoteVolume');a,p,c=run(product,ticker=z);assert a['selected']==1 and all(r['identity']['symbol']!='AAAUSDT' for r in p['rows'] if r['market_id'] in p['selected_market_ids']);n+=1
# A bad Spot lane does not force the independent U lane to fail.
a,_,_=run('SPOT',error=(1,'HTTP_403'));b,_,_=run('USDM_PERPETUAL');assert a['status']=='HOLD' and b['status'].startswith('PASS_');n+=1
assert not Path('authorization.json').exists() and not Path('attempt-reservation.json').exists();n+=1
out={'status':'PASS_MOCK_ONLY','checks':n,'market_requests':0,'new_ws_connections':0,'real_orders':0,'source_scope':'PUBLIC_METADATA_TICKER_PROPOSALS_ONLY'}
m.save('mock-technical.json',out);print(json.dumps(out))

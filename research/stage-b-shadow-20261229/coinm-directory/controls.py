"""Mock controls for bounded directory path. No network."""
import importlib.util,json
from pathlib import Path
r=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('cm_directory',r/'cm-directory.py');M=importlib.util.module_from_spec(s);s.loader.exec_module(M)
N=0;NOW=1800000000000
def ck(x):
 global N;assert x;N+=1
def md(base,typ='PERPETUAL',**kw):
 return {'symbol':base+'USD'+('_PERP' if typ=='PERPETUAL' else '_270326'),'pair':base+'USD','baseAsset':base,'quoteAsset':'USD','marginAsset':base,'underlyingType':'COIN','contractType':typ,'contractStatus':'TRADING','contractSize':10,'onboardDate':NOW-100*M.DAY,'deliveryDate':NOW+90*M.DAY,**kw}
def enc(z):return json.dumps(z).encode()
fixture={'symbols':[md('BTC'),md('ETH'),md('SOL'),md('AAA'),md('CCC'),md('AAA','CURRENT_QUARTER'),md('BBB','CURRENT_QUARTER'),md('DDD','CURRENT_QUARTER',deliveryDate=NOW+1),md('EEE',contractStatus='SETTLING'),md('FFF',quoteAsset='USDT')]}
# keyword override for dict helper (merged below)
def fit(f):
 calls=[]
 def get(u):
  calls.append(u)
  if u==M.META:return enc(f),1
  base='AAA' if len(calls)==2 else 'BBB'
  return enc([{'symbol':base+'USD'+('_PERP' if base=='AAA' else '_270326'),'pair':base+'USD','bidPrice':'99','askPrice':'101','bidQty':'1','askQty':'2','time':NOW}]),len(calls)
 return get,calls
g,c=fit(fixture);a,p=M.run(g,now_ms=NOW)
ck(a['status']=='PASS_LOCAL_CM_METADATA_BBO_PROPOSALS_ONLY' and a['requests']==len(c)==3 and a['selected']==2)
ck(c==[M.META,M.BOOK+'?symbol=AAAUSD_PERP',M.BOOK+'?symbol=BBBUSD_270326'])
ck(a['excluded']=={'frozen_or_existing':3,'nonmatching':1,'not_trading':1,'expiry_near_or_unknown':1})
ck(a['eligible_product_counts']=={'COINM_PERPETUAL':2,'COINM_DELIVERY':2})
ck([q['terms']['delivery_ms'] is None for q in p['terms']]==[True,False])
ck(all(q['identity']['settle_asset']==q['identity']['base_asset'] and q['identity']['contract_family']=='INVERSE' and q['terms']['contract_size_quote']==10 for q in p['terms']))
ck(all(q['metric_status']=={'quote_turnover':'UNKNOWN','market_cap':'UNKNOWN','oi_notional':'UNKNOWN','spread_bp':'KNOWN'} and q['compatible_material_ids']==[] and q['execution_authorized'] is False for q in p['plan']['rows']))
g,c=fit({'symbols':list(reversed(fixture['symbols']))});b,pp=M.run(g,now_ms=NOW);ck(c==[M.META,M.BOOK+'?symbol=AAAUSD_PERP',M.BOOK+'?symbol=BBBUSD_270326'])
g,c=fit({'symbols':[md('BTC'),md('ETH')]});a,p=M.run(g,now_ms=NOW);ck(a['status']=='PASS_NO_ELIGIBLE_METADATA_MARKETS' and len(c)==1 and p is None)
g,c=fit({'symbols':[md('AAA'),md('AAA')]});a,p=M.run(g,now_ms=NOW);ck(a['reason']=='META_DUPLICATE' and len(c)==1)
g,c=fit({'symbols':[md('AAA',contractSize=0)]});a,p=M.run(g,now_ms=NOW);ck(a['reason']=='META_CONTRACT_TERMS' and len(c)==1)
g,c=fit({'symbols':[md('AAA',pair='OTHER')]});a,p=M.run(g,now_ms=NOW);ck(a['reason']=='META_PAIR' and len(c)==1)
calls=[]
def get(u):
 calls.append(u)
 if u==M.META:return enc(fixture),1
 raise M.Stop('HTTP_451')
a,p=M.run(get,now_ms=NOW);ck(a['reason']=='HTTP_451' and len(calls)==2 and p is None)
calls=[]
def get_bad(u):
 calls.append(u)
 if u==M.META:return enc(fixture),1
 return enc([{'symbol':'WRONG','pair':'WRONG','bidPrice':'99','askPrice':'101','bidQty':'1','askQty':'1','time':NOW}]),2
a,p=M.run(get_bad,now_ms=NOW);ck(a['reason']=='BBO_IDENTITY' and len(calls)==2 and p is None)
rows,_=M.normalize(fixture,NOW);q=M.shortlist(rows)[0]
m=M.bbo({'symbol':'AAAUSD_PERP','pair':'AAAUSD','bidPrice':'99','askPrice':'101','bidQty':'1','askQty':'1','time':NOW},q,2,'C')
ck(M.Decimal(m['value'])==200)
ck(m['unit']=='BBO_SPREAD_BP' and m['currency']=='BP')
ck(not (r/'authorization.json').exists() and not (r/'attempt-reservation.json').exists())
print(json.dumps({'status':'PASS_CM_BOUNDED_DIRECTORY_MOCK_ONLY','checks':N,'max_actual_requests':3,'market_requests':0,'external_connections':0,'account_calls':0,'real_orders':0,'economic_values_output':0,'market_values_output':0,'actual_service_consumption':'NOT_CONNECTED','quote_turnover':'UNKNOWN'},sort_keys=True))


import importlib.util,json,urllib.parse,copy
from pathlib import Path
s=importlib.util.spec_from_file_location('spot_narrow',Path('spot-narrow.py'));m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
def ticker(a,v=10,**kw):return {'symbol':a+'USDT','quoteVolume':str(v),'volume':'99999999','openTime':1,'closeTime':86400001,'count':1,**kw}
def meta(a,**kw):return {'symbol':a+'USDT','baseAsset':a,'quoteAsset':'USDT','status':'TRADING','isSpotTradingAllowed':True,'filters':[{'filterType':'PRICE_FILTER','tickSize':'0.001'},{'filterType':'LOT_SIZE','stepSize':'0.01','minQty':'0.01','maxQty':'100'},{'filterType':'MIN_NOTIONAL','minNotional':'1'}],**kw}
ticks=[ticker('AAA',100),ticker('BBB',80),ticker('CCC',30),ticker('BTC',100000),ticker('ETH',99999),ticker('SOL',88888),ticker('BAD',200,closeTime=2),ticker('ZERO',0)]
info={'symbols':[meta('AAA'),meta('BBB',status='HALT'),meta('CCC',baseAsset='OTHER')]}
def run(t=None,i=None,err=None,stale=False):
 calls=[]
 def get(url,expected):
  assert url==expected;calls.append(url)
  if err and len(calls)==err[0]:raise m.Stop(err[1])
  o=(ticks if t is None else t) if len(calls)==1 else (info if i is None else i)
  return o if type(o)is bytes else json.dumps(o).encode(),100 if len(calls)==1 else (m.AGE_NS+102 if stale else 101)
 a,b=m.run(get);return a,b,calls
a,p,c=run();assert a['status'].startswith('PASS_') and a['selected']==1 and a['shortlisted']==3 and a['metadata_verified']==1 and a['metadata_rejected']==2;n=5
assert c[0]==m.TICKER and len(c)==2;n+=2
q=urllib.parse.parse_qs(urllib.parse.urlparse(c[1]).query);assert json.loads(q['symbols'][0])==['AAAUSDT','BBBUSDT','CCCUSDT'] and q['showPermissionSets']==['false'];n+=2
sel=[x for x in p['rows'] if x['market_id'] in p['selected_market_ids']];assert sel[0]['identity']['symbol']=='AAAUSDT' and len(sel[0]['compatible_material_ids'])==12;n+=2
z=[ticker('A'+str(i),i+1) for i in range(20)];r,ex=m.shortlist(z);assert len(r)==8 and ex['not_shortlisted']==12 and r[0]['symbol']=='A19USDT';n+=3
try:m.metadata_url(['BTCUSDT'])
except m.Stop:n+=1
else:raise AssertionError
for code in ('HTTP_403','HTTP_451','HTTP_429','TIMEOUT','RESPONSE_SIZE','PUBLIC_NETWORK_OR_TLS'):
 a,p,c=run(err=(1,code));assert a['reason']==code and not p and len(c)==1;n+=1
 a,p,c=run(err=(2,code));assert a['reason']==code and not p and len(c)==2;n+=1
a,p,c=run(t=[ticker('BTC'),ticker('SOL')]);assert a['status']=='PASS_NO_PROVISIONAL_SHORTLIST' and len(c)==1;n+=1
a,p,c=run(t=ticks+[ticks[0]]);assert a['reason']=='TICKER_IDENTITY_CONFLICT' and len(c)==1;n+=1
a,p,c=run(t=b'{"a":1,"a":2}');assert a['reason']=='DUPLICATE_JSON' and len(c)==1;n+=1
a,p,c=run(i={'symbols':[meta('UNKNOWN')]});assert a['reason']=='METADATA_IDENTITY_CONFLICT' and len(c)==2;n+=1
a,p,c=run(i={'symbols':[meta('AAA',filters=[])]});assert a['selected']==0 and a['metadata_rejected']==1;n+=2
a,p,c=run(stale=True);assert a['reason']=='SNAPSHOT_STALE' and len(c)==2;n+=1
assert not Path('authorization.json').exists() and not Path('attempt-reservation.json').exists();n+=1
out={'status':'PASS_MOCK_NARROW_SPOT_ONLY','checks':n,'market_requests':0,'new_ws_connections':0,'real_orders':0}
m.save('mock-technical.json',out);print(json.dumps(out))

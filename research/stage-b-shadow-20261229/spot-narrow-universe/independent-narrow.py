import sys,importlib.util,json,urllib.parse
from pathlib import Path
sys.dont_write_bytecode=True
R=Path(__file__).parent
s=importlib.util.spec_from_file_location('narrow',R/'spot-narrow.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
n=0
def ck(v):
 global n
 assert v
 n+=1
l=json.loads((R/'lock.json').read_bytes())
ck(l['code_sha256']==m.h(R/'spot-narrow.py') and l['protocol_sha256']==m.h(R/'protocol.json') and l['mock_sha256']==m.h(R/'mock-technical.json'))
ck(l['prior_resource_sha256']==m.h(m.OLD/'resource-technical.json'))
ck(not (R/'authorization.json').exists() and not (R/'attempt-reservation.json').exists())
ck(m.MAX_BYTES==16*1024**2 and m.MAX_SHORTLIST==8)
def tick(name,v=10,**kw):
 return {'symbol':name+'USDT','quoteVolume':str(v),'openTime':1,'closeTime':86400000,'count':1,**kw}
ts=[tick('BTC',100000),tick('ETH',100000),tick('SOL',100000)]+[tick('Z'+str(i),i+1) for i in range(15)]
t,e=m.shortlist(ts)
ck(len(t)==8 and e['frozen_or_existing']==3 and e['not_shortlisted']==7)
ck(t==m.shortlist(list(reversed(ts)))[0])
names=[x['symbol'] for x in t]
u=urllib.parse.urlparse(m.metadata_url(names))
ck(u.hostname=='data-api.binance.vision' and u.path=='/api/v3/exchangeInfo')
ck(json.loads(urllib.parse.parse_qs(u.query)['symbols'][0])==names)
f=[{'filterType':'PRICE_FILTER','tickSize':'0.1'},{'filterType':'LOT_SIZE','minQty':'1','maxQty':'5','stepSize':'1'},{'filterType':'MIN_NOTIONAL','minNotional':'1'}]
def meta(name,**kw):
 return dict(symbol=name,baseAsset=name[:-4],quoteAsset='USDT',status='TRADING',isSpotTradingAllowed=True,filters=f)|kw
a,b,c=m.metadata_filter({'symbols':[meta(names[0]),meta(names[1],status='HALT'),meta(names[2],baseAsset='OTHER'),meta(names[3],filters=[])]},names)
ck(len(a['symbols'])==1 and b==3 and c==4)
for bad in ('BTCUSDT','ETHUSDT','SOLUSDT','OTHER?USDT'):
 try:m.metadata_url([bad])
 except m.Stop:ck(True)
 else:ck(False)
calls=[]
def getter(url,expected):
 calls.append(url)
 if len(calls)==1:return json.dumps(ts).encode(),100
 raise m.Stop('HTTP_451')
a,b=m.run(getter);ck(a['reason']=='HTTP_451' and len(calls)==2 and b is None)
out=dict(status='PASS_NARROW_PREFLIGHT_PROPOSAL_ONLY',checks=n,market_requests=0,actual_authorization_present=False,attempt_present=False,qualification='NOT_EVALUATED')
(R/'independent-narrow-receipt.json').write_text(json.dumps(out,sort_keys=True)+'\n')
print(json.dumps(out,sort_keys=True))

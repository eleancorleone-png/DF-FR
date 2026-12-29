import os,sys,json,importlib.util,time
from pathlib import Path
B=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('usdm_live_candidate',B/'usdm-live.py');D=importlib.util.module_from_spec(s);s.loader.exec_module(D)
def fixture():
 return {'symbols':[{'symbol':'SOLUSDT','pair':'SOLUSDT','contractType':'PERPETUAL','baseAsset':'SOL','quoteAsset':'USDT','marginAsset':'USDT','status':'TRADING','filters':[{'filterType':'PRICE_FILTER','minPrice':'1','maxPrice':'10','tickSize':'0.1'},{'filterType':'LOT_SIZE','minQty':'0.1','maxQty':'100','stepSize':'0.1'},{'filterType':'MIN_NOTIONAL','notional':'1'}]},{'symbol':'NOT_RELEVANT'}]}
N=0
def check(v):
 global N
 assert v;N+=1
def bad(f):
 try:f()
 except Exception:check(True)
 else:raise AssertionError('EXPECTED_REFUSAL')
os.umask(0o077)
p=B/'synthetic-live-entry-controls';p.mkdir(mode=0o700)
q=D.prepare(p);pin=q['prelock_sha256'];check(q['market_requests']==0)
bad(lambda:D.prepare(p));bad(lambda:D.market_binding(p,pin))
bad(lambda:D.metadata(p,'0'*64,fixture))
check(not (p/'metadata-reservation.json').exists())
r=D.metadata(p,pin,fixture);check(r['status']=='PASS_METADATA_IDENTITY_ONLY' and r['metadata_attempts']==1 and r['identity_matches']==1)
check(set(r)=={'status','metadata_attempts','identity_matches','raw_market_values_output','economic_values_output','real_orders','ws_connections'})
bad(lambda:D.metadata(p,pin,fixture));check(D.market_binding(p,pin)['prelock_sha256']==pin)
D.reserve(p,'ws-reservation.json',pin);bad(lambda:D.reserve(p,'ws-reservation.json',pin))
for k,v in [('status','HALT'),('marginAsset','SOL'),('contractType','CURRENT_QUARTER'),('baseAsset','NOT_SOL')]:
 x=fixture();x['symbols'][0][k]=v;bad(lambda:D.select_meta(x))
x=fixture();x['symbols'].append(x['symbols'][0]);bad(lambda:D.select_meta(x))
x=fixture();x['symbols'][0]['filters'].pop();bad(lambda:D.select_meta(x))
x=fixture();x['symbols'][0]['filters'][0]['tickSize']='0';bad(lambda:D.select_meta(x))
bad(lambda:D.safe_json('{"x":1,"x":2}'))
P=D.load('cold_common_parser',D.PARSER)
t=1700000040000
raw={'e':'kline','s':'SOLUSDT','E':t+60000,'k':{'s':'SOLUSDT','i':'1m','x':True,'t':t,'T':t+59999,'o':'1','h':'2','l':'1','c':'2','v':'1','q':'1'}}
a=(int((t+60001)*1e6),200,int(t*1e6),100,1,int((t-1)*1e6))
check(D.validate_frame(P,json.dumps(raw),*a)[0] is not None)
raw['st']=1;check(D.validate_frame(P,json.dumps(raw),*a)[0] is not None)
raw['st']=2;bad(lambda:D.validate_frame(P,json.dumps(raw),*a))
raw['st']=True;bad(lambda:D.validate_frame(P,json.dumps(raw),*a))
out={'status':'PASS_SYNTHETIC_ENTRY_PRELOCK_RESERVATION_METADATA_ONLY','checks':N,'market_requests':0,'ws_connections':0,'raw_market_values_output':0,'economic_values_output':0,'real_orders':0}
D.save(B/'live-entry-controls-technical.json',out);print(json.dumps(out))


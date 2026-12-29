import os,sys,json,time,importlib.util
from pathlib import Path
import service as G
R=Path(__file__).resolve().parent
S=G.load('test_usdm_service',G.OLD)
os.umask(0o077);N=0;T=1700000040000
def ck(v):
 global N
 assert v;N+=1
def fixture(base='TESTX',status='TRADING',contract='PERPETUAL'):
 sy=base+'USDT';x={'venue':'BINANCE','product':'USDM_PERPETUAL','symbol':sy,'base_asset':base,'quote_asset':'USDT','settle_asset':'USDT','contract_family':'LINEAR','source_id':'BINANCE.USDM.PUBLIC','asset_key':None}
 mid=G.digest({k:x[k] for k in sorted(set(x)-{'source_id','asset_key'})})
 z={'market_id':mid,'identity':x,'disposition':'RESEARCH_OBSERVATION_PROPOSAL_ONLY','execution_authorized':False,'formal_qualification':'NOT_EVALUATED','compatible_material_ids':[]}
 a={'USDM_PERPETUAL':{'schema':'df-fr/research-universe-proposals/v1','selected_market_ids':[mid],'rows':[z]}}
 b={'symbols':[{'symbol':sy,'pair':sy,'contractType':contract,'baseAsset':base,'quoteAsset':'USDT','marginAsset':'USDT','underlyingType':'COIN','status':status,'filters':[{'filterType':'PRICE_FILTER','minPrice':'1','maxPrice':'10','tickSize':'0.1'},{'filterType':'LOT_SIZE','minQty':'0.1','maxQty':'100','stepSize':'0.1'},{'filterType':'MIN_NOTIONAL','notional':'1'}]}]}
 return a,b
def bad(a,b):
 try:G.source_config(a,b,S.D.positive)
 except Exception:ck(True)
 else:raise AssertionError('BAD_META')
a,b=fixture();c=G.source_config(a,b,S.D.positive);ck(c['source'].endswith('/testxusdt@kline_1m'))
for x in ('SOL','BTC','ETH'):bad(*fixture(x))
bad(*fixture(status='HALT'));bad(*fixture(contract='CURRENT_QUARTER'))
a,b=fixture();b['symbols'][0]['marginAsset']='TESTX';bad(a,b)
a,b=fixture();b['symbols'].append(b['symbols'][0]);bad(a,b)
a,b=fixture();b['symbols'][0]['filters'].pop();bad(a,b)
a,b=fixture();a['USDM_PERPETUAL']['rows'][0]['execution_authorized']=True;bad(a,b)
p=R/'synthetic-source';p.mkdir(mode=0o700);S=G.bind_runtime(S,p,c);D=p/'fixture.sqlite';S.J.init(D,'SYNTHETIC_CONTROL',10)
def wire(n,symbol='TESTXUSDT',extra=0):
 t=T+n*60000
 return json.dumps({'e':'kline','s':symbol,'E':t+60000+extra,'k':{'s':symbol,'i':'1m','x':True,'t':t,'T':t+59999,'o':'1','h':'2','l':'1','c':'2','v':'1','q':'2'}})
class Feed:
 def __init__(self,x):self.items=iter(x)
 def recv(self,_):
  v=next(self.items)
  if isinstance(v,Exception):raise v
  return v
def session(x):
 n=time.monotonic_ns();return S.consume_session(p,D,Feed(x),S.technical_consumer,n,time.time_ns(),n+10**10)
ck(session([wire(0),wire(1),wire(1,extra=1),wire(2),TimeoutError()])=='TRANSPORT_TIMEOUT')
ck(session([wire(2),wire(3),ConnectionResetError()])=='TRANSPORT_RESET')
with S.J.opened(D,'ro') as db:
 ck(db.execute('SELECT COUNT(*),COUNT(witness_mono) FROM observations').fetchone()==(3,3))
 ck(db.execute('SELECT last_index FROM segments ORDER BY segment').fetchall()==[(2,),(1,)])
 ck(db.execute('SELECT source FROM meta').fetchone()==(c['source'],))
ck(session([wire(3),wire(4,'SOLUSDT')])=='SOURCE_CONTRACT')
ck(S.persist_permanent(p,'SOURCE_CONTRACT')==78 and not S.guarded(p,D,'SYNTHETIC_CONTROL'))
out={'status':'PASS_SYNTHETIC_PARAMETERIZED_USDM_SOURCE_ONLY','checks':N,'market_requests':0,'network_connections':0,'market_values_output':0,'economic_calculations':0,'real_orders':0,'formal_qualification':'NOT_EVALUATED'}
S.marker(R,'controls-technical.json',out);print(json.dumps(out))


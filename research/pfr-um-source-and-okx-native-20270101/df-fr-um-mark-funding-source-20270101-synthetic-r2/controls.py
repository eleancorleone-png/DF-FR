import json,hashlib,tempfile,os,copy,sqlite3
from pathlib import Path
import source as A
U,S,strict,sync,save=A.existing();n=0
def ck(x):
 global n
 assert x;n+=1
def reject(f):
 try:f()
 except (ValueError,KeyError,TypeError,FileExistsError,AssertionError,RuntimeError):ck(True)
 else:raise AssertionError('EXPECTED_HOLD')
def row(symbol,base,cm=False):
 d={'symbol':symbol,'pair':symbol,'baseAsset':base,'quoteAsset':'USDT','marginAsset':'USDT','contractType':'PERPETUAL','underlyingType':'COIN','status':'TRADING','onboardDate':1700000000000,'deliveryDate':9999999999999,'filters':[{'filterType':'PRICE_FILTER','minPrice':'0.1','maxPrice':'10000','tickSize':'0.1'},{'filterType':'LOT_SIZE','minQty':'0.01','maxQty':'100','stepSize':'0.01'},{'filterType':'MARKET_LOT_SIZE','minQty':'0.02','maxQty':'50','stepSize':'0.02'},{'filterType':'MIN_NOTIONAL','notional':'5'}]}
 if cm:d.pop('status');d.update(contractStatus='HALT',contractSize=100,marginAsset=base,quoteAsset='USD')
 return d
def pair(collision=False):
 u=json.dumps({'symbols':[row('FIXAUSDT','FIXA'),row('FIXBUSDT','FIXB')]}).encode();v=json.dumps({'symbols':[row('FIXAUSDT' if collision else 'CMONLYUSD','CMONLY',True)]}).encode()
 a=U.Stamp('UM',U.UM_GET,'clock','boot',1,2,10,11,200,True,'SYNTHETIC_CONTRACT_ONLY',hashlib.sha256(u).hexdigest())
 b=U.Stamp('CM',U.CM_GET,'clock','boot',3,4,12,13,200,True,'SYNTHETIC_CONTRACT_ONLY',hashlib.sha256(v).hexdigest())
 return U.bind_pair(S,u,a,v,b)
p=pair();symbols=('FIXAUSDT','FIXBUSDT');t=1700028800000
plan=A.plan(U,S,p,symbols,mono=100,wall=100,boot='boot',clock='clock')
ck(len(plan['streams'])==2 and plan['url'].count('@markPrice')==2)
reject(lambda:A.plan(U,S,pair(True),symbols,mono=100,wall=100,boot='boot',clock='clock'))
reject(lambda:A.plan(U,S,p,('FIXAUSDT','FIXAUSDT'),mono=100,wall=100,boot='boot',clock='clock'))
reject(lambda:A.plan(U,S,p,symbols,mono=601000000000,wall=601000000000,boot='boot',clock='clock'))
def wire(symbol,event,price='100',st=1,t=t):
 return json.dumps({'stream':symbol.lower()+'@markPrice','data':{'e':'markPriceUpdate','E':event,'s':symbol,'p':price,'i':'99','r':'0.002','T':t,'st':st}},sort_keys=True,indent=1)
class Clock:
 def __init__(self):self.i=100
 def __call__(self):self.i+=10;return self.i
def shard(td,clock,selection=symbols,auth=None,suffix='0'):
 parent=Path(td)
 auth=auth or A.SourceAuthority(parent,U,S,p,symbols,'boot','clock',100,100,strict=strict,sync=sync,save=save)
 root=parent/('synthetic-mark-shard-'+suffix);root.mkdir(mode=0o700)
 return A.MarkShard(root,auth,selection,100,100,mono=clock,wall=clock)
with tempfile.TemporaryDirectory(prefix='synthetic-mark-') as td:
 c=Clock();s=shard(td,c);calls=[]
 def receive(w):calls.append(1);return w
 w=wire(symbols[0],1700000003000);ck(s.receive_once(lambda:receive(w))['witness_persisted'])
 ck(s.receive_once(lambda:receive(wire(symbols[1],1700000003000)))['witness_persisted'])
 ck(s.receive_once(lambda:receive(w))['status']=='REPLAY_NO_EFFECT')
 ck(s.receive_once(lambda:receive(wire(symbols[0],1700000003000,price='101')))['status']=='LOCAL_LANE_HOLD')
 ck(s.receive_once(lambda:receive(wire(symbols[1],1700000006000)))['witness_persisted'])
 ck(s.receive_once(lambda:receive(wire(symbols[0],1700000006000)))['status']=='SKIP_BLOCKED_LANE')
 ck(len(calls)==6);ck(s.finish()['blocked_lanes']==1)
 for i in (0,1):
  with sqlite3.connect(s.root/f'lane-{i:03d}'/'events.sqlite') as db:
   z=db.execute('SELECT raw,canonical,received_mono,witness_mono FROM observations ORDER BY seq').fetchall()
   ck(len(z)==i+1 and all(x[2]<x[3] for x in z));ck(all(strict(x[0])['data']==strict(x[1]) for x in z))
   ck(db.execute('SELECT state FROM sessions').fetchone()==(('HOLD',) if i==0 else ('CLOSED',)))
 ck(z[0][0]==wire(symbols[1],1700000003000))
 reject(lambda:shard(td,Clock()))
 # same authorized scope cannot claim same symbol on a different shard root
 reject(lambda:shard(td,Clock(),('FIXAUSDT',),s.authority,'other'))
with tempfile.TemporaryDirectory(prefix='synthetic-mark-') as td:
 c=Clock();s=shard(td,c)
 ck(s.receive_once(lambda:wire(symbols[0],1700000003000,st=2))['status']=='LOCAL_LANE_HOLD')
 ck(s.receive_once(lambda:wire(symbols[1],1699999999000))['status']=='LOCAL_LANE_HOLD');ck(s.finish()['blocked_lanes']==2)
with tempfile.TemporaryDirectory(prefix='synthetic-mark-') as td:
 c=Clock();s=shard(td,c)
 ck(s.receive_once(lambda:wire('OTHERUSDT',1700000003000))['status']=='SHARD_UNBOUND_FRAME')
 ck(s.receive_once(lambda:wire(symbols[0],1700000003000))['status']=='SHARD_ALREADY_HELD');ck(s.finish()['shard_hold'])
with tempfile.TemporaryDirectory(prefix='synthetic-mark-') as td:
 c=Clock();s=shard(td,c);values=iter((110,110,110));s.mono=lambda:next(values);s.wall=lambda:120
 ck(s.receive_once(lambda:wire(symbols[0],1700000003000))['status']=='SHARD_DURABILITY_UNKNOWN')
 with sqlite3.connect(s.root/'lane-000'/'events.sqlite') as db:ck(db.execute('SELECT count(*) FROM observations WHERE witness_mono IS NULL').fetchone()==(1,))
 ck(s.finish()['shard_hold'])
def populate(s,missing=False,changed=False):
 labels=list(range(t-9000,t+15001,3000))
 if missing:labels.remove(t-3000)
 for ev in labels:
  next_t=t if ev<t else t+28800000
  if changed and ev==t-3000:next_t=t+60000
  ck(s.receive_once(lambda ev=ev,next_t=next_t:wire(symbols[0],ev,t=next_t))['status']=='COMMITTED_WITNESSED')
def exact_plan(s,start=t-9000):
 return A.history_plan_from_journal(s,s.cfg['streams'][0],start,t+15000)
for missing,changed in ((False,False),(True,False),(False,True)):
 with tempfile.TemporaryDirectory(prefix='synthetic-mark-') as td:
  s=shard(td,Clock());populate(s,missing,changed)
  if missing or changed:reject(lambda:exact_plan(s))
  else:
   b=exact_plan(s);ck(b['boundary_ms']==t and b['earliest_local_request_ns']>100 and b['requests_reserved']==1)
   ck(b['contract_id']==s.authority.contract(symbols[0])['contract_id'])
  ck(s.finish()['shard_hold'] is False)
raw=json.dumps([{'symbol':symbols[0],'fundingTime':t,'fundingRate':'0.001','markPrice':'103','rateType':'Regular'}]).encode()
calls=[]
def capture(s,hp,b=raw,status=200,complete=True,final=None):
 base=hp['earliest_local_request_ns'];vals=iter((base+1,base+10,base+11))
 return A.capture_history(s,hp['stream'],hp,lambda u:(calls.append(u) or (b,status,final or u,complete)),mono=lambda:next(vals))
with tempfile.TemporaryDirectory(prefix='synthetic-mark-') as td:
 s=shard(td,Clock());populate(s);hp=exact_plan(s)
 ck('limit=2' in hp['url'] and hp['requests_reserved']==1)
 # Both prior R1 cold counterexamples: no arbitrary contract id, no arbitrary root.
 bad=copy.deepcopy(hp);bad['contract_id']='WRONG';bad['plan_id']=A.digest({k:v for k,v in bad.items() if k!='plan_id'})
 reject(lambda:capture(s,bad));ck(len(calls)==0)
 with tempfile.TemporaryDirectory(prefix='synthetic-mark-') as other:
  reject(lambda:A.capture_history(Path(other),hp['stream'],hp,lambda u:calls.append(u),mono=lambda:99999));ck(len(calls)==0)
  other_shard=shard(other,Clock());populate(other_shard)
  reject(lambda:capture(other_shard,hp));ck(len(calls)==0)
 # Alternative exact start event still same boundary reservation key.
 alt=exact_plan(s,t-6000);ck(alt['plan_id']!=hp['plan_id'] and alt['boundary_ms']==hp['boundary_ms'])
 out=capture(s,hp);ck(out['kind']=='FINAL_REGULAR_HISTORY_SOURCE_ONLY' and out['actual_funding_payment']=='UNKNOWN')
 ck(len(calls)==1);reject(lambda:capture(s,hp));reject(lambda:capture(s,alt));ck(len(calls)==1)
 d=s.authority.history_root;ck(len(list(d.glob('*.attempt.json')))==len(list(d.glob('*.terminal.safe.json')))==1)
 ck(next(d.glob('*.response.private.bin')).read_bytes()==raw)
 ck(json.loads(next(d.glob('*.terminal.safe.json')).read_bytes())['status']=='PASS_SYNTHETIC_FINAL_HISTORY_SOURCE_ONLY')
for payload in (b'[]',json.dumps(strict(raw)+strict(raw)).encode(),json.dumps([{**strict(raw)[0],'rateType':'Special'}]).encode(),json.dumps([{**strict(raw)[0],'symbol':'WRONG'}]).encode(),json.dumps([{**strict(raw)[0],'markPrice':None}]).encode(),b'[{"symbol":"X","symbol":"Y"}]'):
 with tempfile.TemporaryDirectory(prefix='synthetic-mark-') as td:
  s=shard(td,Clock());populate(s);hp=exact_plan(s);reject(lambda:capture(s,hp,payload))
  d=s.authority.history_root;ck(len(list(d.glob('*.attempt.json')))==1 and json.loads(next(d.glob('*.terminal.safe.json')).read_bytes())['status']=='HOLD_SYNTHETIC_FINAL_HISTORY_ATTEMPT')
  prior=len(calls);reject(lambda:capture(s,hp));ck(len(calls)==prior)
for kw in ({'status':403},{'complete':False},{'final':'https://other.invalid'}):
 with tempfile.TemporaryDirectory(prefix='synthetic-mark-') as td:
  s=shard(td,Clock());populate(s);hp=exact_plan(s);reject(lambda:capture(s,hp,**kw))
with tempfile.TemporaryDirectory(prefix='synthetic-mark-') as td:
 s=shard(td,Clock());populate(s);hp=exact_plan(s)
 b=copy.deepcopy(hp);b['url']='https://other.invalid';b['plan_id']=A.digest({k:v for k,v in b.items() if k!='plan_id'})
 count=len(calls);reject(lambda:capture(s,b));ck(len(calls)==count and not list(s.authority.history_root.glob('*.attempt.json')))
 base=hp['earliest_local_request_ns']
 def crash(url):raise RuntimeError('MOCK_TRANSPORT')
 reject(lambda:A.capture_history(s,hp['stream'],hp,crash,mono=lambda:base+1))
 ck(len(list(s.authority.history_root.glob('*.attempt.json')))==1 and len(list(s.authority.history_root.glob('*.terminal.safe.json')))==1)
 reject(lambda:capture(s,hp));ck(len(calls)==count)
print(json.dumps({'status':'PASS_R2_SYNTHETIC_SOURCE_SCOPE_CUSTODY','checks':n,'actual_requests':0,'actual_reads':0,'account_endpoints':0,'actual_deployments':0,'real_orders':0,'economic_values_output':0},sort_keys=True))

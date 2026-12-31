import json,hashlib,tempfile,os,copy,sqlite3
from pathlib import Path
import source as A
U,S,strict,sync,save=A.existing();n=0
def ck(x):
 global n
 assert x;n+=1
def reject(f):
 try:f()
 except (ValueError,KeyError,TypeError,FileExistsError,AssertionError):ck(True)
 else:raise AssertionError('EXPECTED_HOLD')
def row(symbol,base,cm=False):
 d={'symbol':symbol,'pair':symbol,'baseAsset':base,'quoteAsset':'USDT','marginAsset':'USDT','contractType':'PERPETUAL','status':'TRADING','onboardDate':1700000000000}
 if cm:d.pop('status');d.update(contractStatus='HALT',contractSize=100,marginAsset=base,quoteAsset='USD')
 return d
def pair(collision=False):
 u=json.dumps({'symbols':[row('FIXAUSDT','FIXA'),row('FIXBUSDT','FIXB')]}).encode();v=json.dumps({'symbols':[row('FIXAUSDT' if collision else 'CMONLYUSD','CMONLY',True)]}).encode()
 a=U.Stamp('UM',U.UM_GET,'clock','boot',1,2,10,11,200,True,'SYNTHETIC_CONTRACT_ONLY',hashlib.sha256(u).hexdigest())
 b=U.Stamp('CM',U.CM_GET,'clock','boot',3,4,12,13,200,True,'SYNTHETIC_CONTRACT_ONLY',hashlib.sha256(v).hexdigest())
 return U.bind_pair(S,u,a,v,b)
p=pair();symbols=('FIXAUSDT','FIXBUSDT')
plan=A.plan(U,S,p,symbols,mono=100,wall=100,boot='boot',clock='clock')
ck(len(plan['streams'])==2 and plan['url'].count('@markPrice')==2)
reject(lambda:A.plan(U,S,pair(True),symbols,mono=100,wall=100,boot='boot',clock='clock'))
reject(lambda:A.plan(U,S,p,('FIXAUSDT','FIXAUSDT'),mono=100,wall=100,boot='boot',clock='clock'))
reject(lambda:A.plan(U,S,p,symbols,mono=601000000000,wall=601000000000,boot='boot',clock='clock'))
def wire(symbol,event,price='100',st=1,t=1700028800000):
 return json.dumps({'stream':symbol.lower()+'@markPrice','data':{'e':'markPriceUpdate','E':event,'s':symbol,'p':price,'i':'99','r':'0.002','T':t,'st':st}},sort_keys=True,indent=1)
class Clock:
 def __init__(self):self.i=100
 def __call__(self):self.i+=10;return self.i
def shard(td,clock):
 return A.MarkShard(Path(td),U,S,p,symbols,'boot','clock',100,100,mono=clock,wall=clock,strict=strict,sync=sync)
with tempfile.TemporaryDirectory(prefix='synthetic-mark-') as td:
 c=Clock();s=shard(td,c);calls=[]
 def receive(w):calls.append(1);return w
 w=wire(symbols[0],1700000003000);ck(s.receive_once(lambda:receive(w))['witness_persisted'])
 ck(s.receive_once(lambda:receive(wire(symbols[1],1700000003000)))['witness_persisted'])
 ck(s.receive_once(lambda:receive(w))['status']=='REPLAY_NO_EFFECT')
 # Conflicting same event local only; other lane still progresses.
 ck(s.receive_once(lambda:receive(wire(symbols[0],1700000003000,price='101')))['status']=='LOCAL_LANE_HOLD')
 ck(s.receive_once(lambda:receive(wire(symbols[1],1700000006000)))['witness_persisted'])
 ck(s.receive_once(lambda:receive(wire(symbols[0],1700000006000)))['status']=='SKIP_BLOCKED_LANE')
 ck(len(calls)==6)
 ck(s.finish()['blocked_lanes']==1)
 for i in (0,1):
  with sqlite3.connect(Path(td)/f'lane-{i:03d}'/'events.sqlite') as db:
   z=db.execute('SELECT raw,canonical,received_mono,witness_mono FROM observations ORDER BY seq').fetchall()
   ck(len(z)==i+1 and all(x[2]<x[3] for x in z));ck(all(strict(x[0])['data']==strict(x[1]) for x in z))
   ck(db.execute('SELECT state FROM sessions').fetchone()==(('HOLD',) if i==0 else ('CLOSED',)))
 ck(z[0][0]==wire(symbols[1],1700000003000))
 reject(lambda:shard(td,Clock()))
with tempfile.TemporaryDirectory(prefix='synthetic-mark-') as td:
 c=Clock();s=shard(td,c)
 # Same-symbol CM flag or prelisting event refused locally.
 ck(s.receive_once(lambda:wire(symbols[0],1700000003000,st=2))['status']=='LOCAL_LANE_HOLD')
 ck(s.receive_once(lambda:wire(symbols[1],1699999999000))['status']=='LOCAL_LANE_HOLD')
 ck(s.finish()['blocked_lanes']==2)
with tempfile.TemporaryDirectory(prefix='synthetic-mark-') as td:
 c=Clock();s=shard(td,c)
 ck(s.receive_once(lambda:wire('OTHERUSDT',1700000003000))['status']=='SHARD_UNBOUND_FRAME')
 ck(s.receive_once(lambda:wire(symbols[0],1700000003000))['status']=='SHARD_ALREADY_HELD')
 ck(s.finish()['shard_hold'])
with tempfile.TemporaryDirectory(prefix='synthetic-mark-') as td:
 c=Clock();s=shard(td,c)
 # Force witness clock to equal receive only after first raw DB commit.
 values=iter((110,110,110))
 s.mono=lambda:next(values);s.wall=lambda:120
 ck(s.receive_once(lambda:wire(symbols[0],1700000003000))['status']=='SHARD_DURABILITY_UNKNOWN')
 with sqlite3.connect(Path(td)/'lane-000'/'events.sqlite') as db:ck(db.execute('SELECT count(*) FROM observations WHERE witness_mono IS NULL').fetchone()==(1,))
 ck(s.finish()['shard_hold'])
# Program-side schedule coverage derived from existing witnessed mark journal;
# a 6s event-label gap is still same legacy segment but cannot authorize history.
t0=1700028800000
for missing,changed in ((False,False),(True,False),(False,True)):
 with tempfile.TemporaryDirectory(prefix='synthetic-mark-') as td:
  c=Clock();s=shard(td,c)
  labels=list(range(t0-9000,t0+15001,3000))
  if missing:labels.remove(t0-3000)
  for ev in labels:
   next_t=t0 if ev<t0 else t0+28800000
   if changed and ev==t0-3000:next_t=t0+60000
   ck(s.receive_once(lambda ev=ev,next_t=next_t:wire(symbols[0],ev,t=next_t))['status']=='COMMITTED_WITNESSED')
  if missing or changed:reject(lambda:A.history_plan_from_journal(s,s.cfg['streams'][0],'C',t0-9000,t0+15000))
  else:
   bound=A.history_plan_from_journal(s,s.cfg['streams'][0],'C',t0-9000,t0+15000)
   ck(bound['boundary_ms']==t0 and bound['earliest_local_request_ns']>100 and bound['requests_reserved']==1)
  ck(s.finish()['shard_hold'] is False)
# Funding history synthetic plan/receipt: complete exact inclusive boundary,
# limit2 prevents silent hiding of a second type.
t=1700028800000
sched={'scope':A.SCOPE,'symbol':symbols[0],'contract_id':'C','boot':'boot','clock':'clock','segment':'SEG','event_ms':t-3000,'next_boundary_ms':t,'witness_ns':100,'fact_id':'S'}
post={**sched,'event_ms':t+15000,'next_boundary_ms':t+28800000,'witness_ns':200,'fact_id':'P'}
hp=A.history_plan(symbols[0],'C','boot','clock',sched,post)
ck('limit=2' in hp['url'] and hp['requests_reserved']==1)
reject(lambda:A.history_plan(symbols[0],'C','boot','clock',sched,{**post,'event_ms':t+14999}))
reject(lambda:A.history_plan(symbols[0],'C','boot','clock',sched,{**post,'segment':'GAP'}))
raw=json.dumps([{'symbol':symbols[0],'fundingTime':t,'fundingRate':'0.001','markPrice':'103','rateType':'Regular'}]).encode()
calls=[]
def capture(td,b=raw,status=200,complete=True,final=None):
 vals=iter((201,300,301))
 return A.capture_history(Path(td),hp,lambda u:(calls.append(u) or (b,status,final or u,complete)),strict=strict,save=save,mono=lambda:next(vals))
with tempfile.TemporaryDirectory(prefix='synthetic-mark-') as td:
 out=capture(td);ck(out['kind']=='FINAL_REGULAR_HISTORY_SOURCE_ONLY' and out['actual_funding_payment']=='UNKNOWN')
 ck(len(calls)==1);reject(lambda:capture(td));ck(len(calls)==1)
 ck((Path(td)/'response.private.bin').read_bytes()==raw)
for payload in (b'[]',json.dumps(strict(raw)+strict(raw)).encode(),json.dumps([{**strict(raw)[0],'rateType':'Special'}]).encode(),json.dumps([{**strict(raw)[0],'symbol':'WRONG'}]).encode(),json.dumps([{**strict(raw)[0],'markPrice':None}]).encode(),b'[{"symbol":"X","symbol":"Y"}]'):
 with tempfile.TemporaryDirectory(prefix='synthetic-mark-') as td:
  reject(lambda:capture(td,payload));ck((Path(td)/'attempt.json').is_file())
for kw in ({'status':403},{'complete':False},{'final':'https://other.invalid'}):
 with tempfile.TemporaryDirectory(prefix='synthetic-mark-') as td:reject(lambda:capture(td,**kw))
b=copy.deepcopy(hp);b['url']='https://other.invalid';b['plan_id']=A.digest({k:v for k,v in b.items() if k!='plan_id'})
with tempfile.TemporaryDirectory(prefix='synthetic-mark-') as td:
 count=len(calls);reject(lambda:A.capture_history(Path(td),b,lambda u:calls.append(u),strict=strict,save=save,mono=lambda:201));ck(len(calls)==count and not (Path(td)/'attempt.json').exists())
print(json.dumps({'status':'PASS_SYNTHETIC_GENERALIZED_MARK_FUNDING_SOURCE_ONLY','checks':n,'actual_requests':0,'actual_reads':0,'account_endpoints':0,'actual_deployments':0,'real_orders':0,'economic_values_output':0},sort_keys=True))

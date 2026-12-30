import persistent as p, json, types, sys
from pathlib import Path
import os
os.umask(0o077)
c=p.original();n=0
def ck(x):
 global n
 assert x
 n+=1
def rejects(fn,ex):
 try:fn()
 except ex:return True
 return False
class Feed:
 def __init__(self):self.calls=[]
 def recv(self,budget):self.calls.append(budget);return '{"stream":"fixa@kline_1m","data":{}}'
def clock(values):
 q=iter(values);return lambda:next(q)
def meta(values):
 q=iter(values);return lambda:next(q)
f=Feed();ck(p.bounded_receive(f,100,meta([100,100]),clock([90,99]))=='{"stream":"fixa@kline_1m","data":{}}');ck(f.calls==[1e-8])
f=Feed();ck(rejects(lambda:p.bounded_receive(f,100,lambda:100,clock([100])),p.NominalDeadline) and not f.calls)
f=Feed();ck(rejects(lambda:p.bounded_receive(f,100,lambda:100,clock([90,100])),p.NominalDeadline) and len(f.calls)==1)
f=Feed();ck(rejects(lambda:p.bounded_receive(f,100,lambda:100,clock([90,101])),p.NominalDeadline) and len(f.calls)==1)
f=Feed();ck(rejects(lambda:p.bounded_receive(f,100,meta([100,0]),clock([90,91])),ValueError))
f=Feed();ck(rejects(lambda:p.bounded_receive(f,100,meta([0]),clock([90])),ValueError) and not f.calls)
ck(p.receive_budget(100,90,1)==1e-9)
# R1 permits the late bar when metadata is still fresh; R2 rejects it before
# exact R1 SharedReceiveBridge can call Writer. No journal or network.
P,T,S,J,B,M=c.modules()
safe=P.P.safe_json
route=B.BoundRoute('SYNTH-SHARD',('SPOT','FIXA'),'fixture:FIXA','FIXA','fixa@kline_1m',P.validate,safe,lambda raw:True)
seen=[]
def observe(*args):seen.append(1);return {'status':'COMMITTED_SHARED_OBSERVATION_AND_CONSUMER','consumer_called':True,'witness_persisted':True}
w=types.SimpleNamespace(source=route.source,valid=route.validate,fd=1,generation=1,cn=1,cw=3,lw=0,path=Path('/fixture-only'),observe=observe)
br=B.SharedReceiveBridge([B.Lane(route,w,lambda *_:None)],safe,mono=clock([2,3]),wall=lambda:10)
f=Feed();ck(rejects(lambda:br.receive_once(lambda:p.bounded_receive(f,100,lambda:100,clock([90,110]))),p.NominalDeadline))
ck(not seen and br.stopped and len(f.calls)==1)
ck(br.receive_once(lambda:f.recv(1))['status']=='SHARD_ALREADY_HELD' and len(f.calls)==1)
br=B.SharedReceiveBridge([B.Lane(route,w,lambda *_:None)],safe,mono=clock([2,3]),wall=lambda:10)
f=Feed();ck(br.receive_once(lambda:p.bounded_receive(f,100,lambda:100,clock([90,99])))['status']=='COMMITTED_SHARED_OBSERVATION_AND_CONSUMER' and seen==[1])
ck(not any((p.R/x).exists() for x in ('binding.private.json','start-authorized.json','epochs','lanes','service.writerlock')))
v={'status':'PASS_R2_NOMINAL_DEADLINE_DELTA_ONLY','checks':n,'late_frame_writer_calls':0,'timely_frame_writer_calls':1,'metadata_guard_retained':True,'actual_market_requests':0,'actual_connection_requests':0,'real_orders':0,'service_sha256':p.sha(p.R/'persistent.py'),'unit_sha256':p.sha(p.R/'df-fr-spot-combined-r1.service')}
c.save(p.R/'delta-technical.json',v);print(json.dumps(v,sort_keys=True))

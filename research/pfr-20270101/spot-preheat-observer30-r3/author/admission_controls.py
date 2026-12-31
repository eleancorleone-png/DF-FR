"""Actual synthetic source journal admission; no actual source metadata/data reads."""
from pathlib import Path
from unittest.mock import patch
import json,os,time,types
import observer as O
ROOT=Path(__file__).resolve().parent
os.umask(0o077)
A=O.load_adapter();c,r=A.modules();p,t,s,j,b,m=c.modules()
d=ROOT/'synthetic-admission';d.mkdir(mode=0o700);lane=d/'lane-000';lane.mkdir(mode=0o700);j.R=d
sym='PFRADMITFIXUSDT';url=c.WS+sym.lower()+'@kline_1m#lane='+sym
route=b.BoundRoute('SPOT_COMBINED_BOUNDED',('SPOT',sym),url,sym,sym.lower()+'@kline_1m',p.validate,p.P.safe_json,lambda raw:raw.get('s')==sym)
db=lane/'live.sqlite';j.init(db,c.SCOPE,512,source=url)
checks=[];lease=A.MIN_RUNWAY_NS+10**9;required=[]
def ck(x,v):
 assert v,x;checks.append(x)
def denied(fn):
 try:fn()
 except Exception:return True
 return False
def proof(cfg,minimum):
 required.append(minimum)
 if lease<minimum:raise ValueError('METADATA_STALE_OR_LEASE')
fc=types.SimpleNamespace(host_guard=lambda:None,directory_proof=proof,remaining=lambda _:lease,load=lambda *a:j,N=c.N,DURATION=5400)
# compressed synthetic source is still within a 33+minute future runway.
cn=time.monotonic_ns()-(5400-1980-10)*10**9;cw=time.time_ns()
epoch={'boot':'SYNTHETIC','pid':1,'invocation':'SYNTHETIC','start_mono_ns':cn-1,'fragment':'SYNTHETIC'}
with route.writer(j,db,cn,cw,cw) as w:
 bridge=b.SharedReceiveBridge([b.Lane(route,w,c.technical_consumer)],p.P.safe_json)
 def send(i):
  x=1700000040000+i*60000
  raw=json.dumps({'stream':sym.lower()+'@kline_1m','data':{'e':'kline','E':x+60000,'s':sym,'k':{'s':sym,'t':x,'T':x+59999,'i':'1m','x':True,'o':'1','h':'2','l':'1','c':'2','v':'3','q':'4'}}})
  assert bridge.receive_once(lambda:raw)['status']=='COMMITTED_SHARED_OBSERVATION_AND_CONSUMER'
 for i in range(49):send(i)
 a=A.SourceAuthority.__new__(A.SourceAuthority)
 a.c=fc;a.ready=r;a.b={'scope':c.SCOPE,'source':url,'identity':{'symbol':sym},'lane_index':0};a.cfg={'boot':'SYNTHETIC'};a.epoch=None;a.deadline=None;a.seals={}
 with patch.object(A,'SOURCE',d),patch.object(A,'LANE',lane),patch.object(A,'service_witness',lambda:epoch),patch.object(A,'COMBINED',ROOT/'observer.py'),patch.object(A,'SOURCE_PIN',O.h(ROOT/'observer.py')):
  ck('49 witnessed insufficient',denied(a.admit))
  send(49)
  ck('50 witnessed and whole-run lease/runway admit',a.admit()==(epoch,1,1))
  ck('admission required exactly 1980 seconds',all(x==1980*10**9 for x in required))
  lease=A.MIN_RUNWAY_NS-1
  ck('lease one nanosecond short denied',denied(a.admit))
  lease=A.MIN_RUNWAY_NS+10**9
  deadline=time.monotonic_ns()+O.MAX_OBSERVATION_SECONDS*10**9
  a.recheck_full_window(epoch,deadline,1,1);ck('same generation segment recheck',True)
  ck('wrong preheat segment denied',denied(lambda:a.recheck_full_window(epoch,deadline,1,2)))
  ck('guard current finite deadline',a.guard(epoch,deadline) is None)
  ck('past deadline denied',denied(lambda:a.guard(epoch,time.monotonic_ns()-1)))
  with patch.object(A,'service_witness',lambda:{**epoch,'invocation':'CHANGED'}):
   ck('source invocation change denied',denied(lambda:a.guard(epoch,deadline)))
  # A terminal receipt appears in fixture while writer lock remains held.
  c.save(d/'run-technical.json',{'status':'SYNTHETIC_TERMINAL'})
  ck('terminal source denied even with lock',denied(lambda:a.guard(epoch,deadline)))
out={'status':'PASS_SYNTHETIC_SOURCE_ADMISSION_ONLY','checks':len(checks),'names':checks,'actual_source_reads':0,'actual_market_requests':0,'actual_authorizations':0,'actual_deployment':False}
O.source_module().store(ROOT,'admission-technical.json',out);print(json.dumps(out,sort_keys=True))

"""Actual synthetic journal readiness checks; no actual source reads or network."""
from pathlib import Path
import os,json,time
import combined as c, readiness as ready
from controls import fake_row
R=Path(__file__).resolve().parent
os.umask(0o077)
p,t,s,j,b,m=c.modules();j.R=R
d=R/'synthetic-readiness';d.mkdir(mode=0o700)
db=d/'live.sqlite';sym='PFRTIMEFIXUSDT';source=c.WS+sym.lower()+'@kline_1m#lane='+sym
route=b.BoundRoute('SPOT_COMBINED_BOUNDED',('SPOT',sym),source,sym,sym.lower()+'@kline_1m',p.validate,p.P.safe_json,lambda raw:raw.get('s')==sym)
j.init(db,c.SCOPE,512,source=source)
checks=[]
def ck(label,condition):
 assert condition,label
 checks.append(label)
cn,cw=time.monotonic_ns(),time.time_ns()
with route.writer(j,db,cn,cw,cw) as w:
 bridge=b.SharedReceiveBridge([b.Lane(route,w,c.technical_consumer)],p.P.safe_json)
 def send(i):
  x=1700000040000+i*60000
  raw=json.dumps({'stream':sym.lower()+'@kline_1m','data':{'e':'kline','E':x+60000,'s':sym,'k':{'s':sym,'t':x,'T':x+59999,'i':'1m','x':True,'o':'1','h':'2','l':'1','c':'2','v':'3','q':'4'}}})
  out=bridge.receive_once(lambda:raw);assert out['status']=='COMMITTED_SHARED_OBSERVATION_AND_CONSUMER'
 for i in range(49):send(i)
 ck('49 immature',ready.lane(j,db,source)=='IMMATURE_50')
 send(49)
 ck('50 contiguous active',ready.lane(j,db,source)=='READY_50_PREHEAT_ONLY')
 send(50)
 ck('sliding latest 50',ready.lane(j,db,source)=='READY_50_PREHEAT_ONLY')
 with j.opened(db,source=source) as q:
  old=q.execute('SELECT witness_mono FROM observations WHERE record_index=51').fetchone()[0]
  q.execute('UPDATE observations SET witness_mono=NULL WHERE record_index=51')
  ck('pending newest witness not ready',ready.lane(j,db,source)=='WITNESS_PENDING_OR_UNCERTAIN')
  q.execute('UPDATE observations SET witness_mono=? WHERE record_index=51',(old,))
  ck('after-cut witness blocked',ready.lane(j,db,source,lambda:old-1)=='WITNESS_PENDING_OR_UNCERTAIN')
  ck('stale arrival blocked',ready.lane(j,db,source,lambda:old+121*10**9)=='NO_RECENT_WITNESS')
  ck('inadequate future window separate',ready.lane(j,db,source,lambda:cn+c.DURATION*10**9-599*10**9)=='INSUFFICIENT_FUTURE_WINDOW')
  original=q.execute('SELECT event_ms FROM observations WHERE record_index=27').fetchone()[0]
  q.execute('UPDATE observations SET event_ms=event_ms-60001 WHERE record_index=27')
  ck('strict source ordering required',ready.lane(j,db,source)=='CONTINUITY_UNKNOWN')
  q.execute('UPDATE observations SET event_ms=? WHERE record_index=27',(original,))
  ck('restored continuity in fixture',ready.lane(j,db,source)=='READY_50_PREHEAT_ONLY')
ck('closed is not live-ready',ready.lane(j,db,source)=='NOT_ACTIVE')
out={'status':'PASS_SYNTHETIC_50_PREHEAT_READINESS_ONLY','checks':len(checks),'names':checks,'witnesses':51,'actual_market_requests':0,'actual_socket_connections':0,'actual_market_source_reads':0,'actual_strategy_locks':0,'economic_values_output':0}
with (R/'readiness-technical.json').open('x') as f:json.dump(out,f,sort_keys=True);f.flush();os.fsync(f.fileno())
print(json.dumps(out,sort_keys=True))

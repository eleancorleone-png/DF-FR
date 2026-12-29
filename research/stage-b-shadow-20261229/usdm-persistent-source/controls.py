import os,json,time,ssl,importlib.util
from pathlib import Path
B=Path(__file__).resolve().parent
sp=importlib.util.spec_from_file_location('usdm_service',B/'service.py');S=importlib.util.module_from_spec(sp);sp.loader.exec_module(S)
os.umask(0o077);T=1700000040000;N=0
def ck(v):
 global N
 assert v;N+=1
def frame(n,closed=True,change=False,extra=0,st=None):
 t=T+n*60000
 r={'e':'kline','s':'SOLUSDT','E':t+60000+extra,'k':{'s':'SOLUSDT','i':'1m','x':closed,'t':t,'T':t+59999,'o':'100','h':'103','l':'99','c':'102' if change else '101','v':'1','q':'101'}}
 if st is not None:r['st']=st
 return json.dumps(r)
class Feed:
 def __init__(self,x):self.items=iter(x)
 def recv(self,_):
  e=next(self.items)
  if isinstance(e,Exception):raise e
  return e
def session(root,db,frames):
 cn=time.monotonic_ns();cw=time.time_ns()
 return S.consume_session(root,db,Feed(frames),S.technical_consumer,cn,cw,cn+10**10)
p=B/'synthetic-runtime';p.mkdir(mode=0o700);db=p/'journal.sqlite';S.J.init(db,'SYNTHETIC_CONTROL',100)
fd=S.lock(p)
try:
 try:S.lock(p)
 except BlockingIOError:ck(True)
 else:raise AssertionError('DUPLICATE_LOCK')
finally:os.close(fd)
ck(session(p,db,[frame(0,False),frame(0,True,extra=1),frame(1),frame(1,extra=1),frame(2),TimeoutError()])=='TRANSPORT_TIMEOUT')
ck(S.guarded(p,db,'SYNTHETIC_CONTROL'))
ck(session(p,db,[frame(2),frame(3),frame(4),ConnectionResetError()])=='TRANSPORT_RESET')
ck(S.guarded(p,db,'SYNTHETIC_CONTROL'))
with S.J.opened(db,'ro') as d:
 ck(d.execute('SELECT COUNT(*),COUNT(witness_mono) FROM observations').fetchone()==(4,4))
 ck(d.execute('SELECT last_index FROM segments ORDER BY segment').fetchall()==[(2,),(2,)])
 ck(d.execute('SELECT state FROM sessions ORDER BY generation').fetchall()==[('CLOSED',),('CLOSED',)])
 ck(d.execute('SELECT COUNT(DISTINCT generation) FROM observations').fetchone()==(2,))
 ck(d.execute("SELECT n FROM quality WHERE name='duplicate'").fetchone()==(1,))
ck(session(p,db,[frame(4),frame(5),frame(5,change=True,extra=1)])=='JOURNAL_HOLD')
ck(not S.guarded(p,db,'SYNTHETIC_CONTROL'))
ck(S.persist_permanent(p,'JOURNAL_HOLD')==78)
ck(not S.guarded(p,db,'SYNTHETIC_CONTROL'))
q=B/'synthetic-contract';q.mkdir(mode=0o700);b=q/'journal.sqlite';S.J.init(b,'SYNTHETIC_CONTROL',100)
ck(session(q,b,[frame(0),frame(1,st=2)])=='SOURCE_CONTRACT')
ck(S.persist_permanent(q,'SOURCE_CONTRACT')==78)
ck(not S.guarded(q,b,'SYNTHETIC_CONTROL'))
r=B/'synthetic-http';r.mkdir(mode=0o700)
for status in (403,451,429):
 exc=S.websocket.WebSocketBadStatusException('synthetic',status_code=status)
 ck(S.classify(exc)=='HTTP_REJECTED')
ck(S.persist_permanent(r,'HTTP_REJECTED')==78)
ck(not S.guarded(r,r/'missing.sqlite','SYNTHETIC_CONTROL'))
ck(S.classify(ssl.SSLError())=='TLS_OR_PROTOCOL')
ck(S.classify(ValueError())=='UNKNOWN_TRANSPORT')
ck(S.classify(S.websocket.WebSocketConnectionClosedException())=='UNKNOWN_TRANSPORT')
ck(S.TRANSIENT=={'TRANSPORT_TIMEOUT','TRANSPORT_RESET','NORMAL_CONNECTION_ROTATION'})
# Missing witness is a durable HOLD, not a reconnect.
m=B/'synthetic-witness';m.mkdir(mode=0o700);md=m/'journal.sqlite';S.J.init(md,'SYNTHETIC_CONTROL',100)
ck(session(m,md,[frame(0),frame(1),TimeoutError()])=='TRANSPORT_TIMEOUT')
with S.J.opened(md,'rw') as d:d.execute('UPDATE observations SET witness_mono=NULL')
ck(not S.guarded(m,md,'SYNTHETIC_CONTROL'))
out={'status':'PASS_SYNTHETIC_USDM_PERSISTENT_SOURCE_ONLY','checks':N,'market_requests':0,'network_connections':0,'economic_calculations':0,'economic_values_output':0,'raw_market_values_output':0,'real_orders':0,'system_service_installed':False,'real_service_started':False,'source_identity':'SOLUSDT_USDM','actual_rule_freshness':'NOT_PROVEN','absolute_clock':'HOLD'}
S.marker(B,'controls-technical.json',out);print(json.dumps(out))


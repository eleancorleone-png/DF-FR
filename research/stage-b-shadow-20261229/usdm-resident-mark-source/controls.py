import json,time,os,ssl
from pathlib import Path
import service as S
os.umask(0o077)
N=0
def ck(v):
 global N;assert v;N+=1
B=1700000000000
def frame(t=B,**kw):
 d={'e':'markPriceUpdate','E':t,'s':'SOLUSDT','p':'1050','i':'900','r':'0.002','T':B+100000,'st':1,'P':'0','ap':'1040'};d.update(kw);return json.dumps(d)
def root(name):
 r=S.ROOT/name;r.mkdir(mode=0o700)
 with S.connect(r,S.SYNTH,create=True):pass
 return r
class Clock:
 def __init__(self):self.t=100
 def __call__(self):self.t+=10;return self.t
class Feed:
 def __init__(self,items):self.items=iter(items)
 def recv(self,remaining):
  x=next(self.items)
  if isinstance(x,Exception):raise x
  return x
def session(r,items,rotate=10000):
 c=Clock();return S.session(r,S.SYNTH,Feed(items),c(),1000,rotate,c,lambda:2000)
S.preflight();ck(not (S.ROOT/'start-authorized.json').exists())
r=root('synthetic-reconnect')
ck(session(r,[frame(),frame(),frame(B+3000),TimeoutError()])=='TRANSPORT_TIMEOUT')
ck(S.guard(r,S.SYNTH))
ck(session(r,[frame(B+3000),frame(B+6000),frame(B+18000),ConnectionResetError()])=='TRANSPORT_RESET')
with S.connect(r,S.SYNTH) as db:
 ck(db.execute('SELECT count(*),count(witness_mono),count(distinct segment) FROM observations').fetchone()==(4,4,3))
 ck(db.execute("SELECT n FROM quality WHERE key='duplicate'").fetchone()==(2,))
 ck(db.execute("SELECT n FROM quality WHERE key='gap'").fetchone()==(1,))
 ck(db.execute("SELECT count(*) FROM observations WHERE absolute_clock='HOLD_ABSOLUTE_CLOCK_UNVERIFIED'").fetchone()==(4,))
 ck(db.execute('PRAGMA quick_check').fetchall()==[('ok',)])
ck(session(r,[frame(B+18000,p='1051')])=='JOURNAL_HOLD')
ck(not S.guard(r,S.SYNTH))
for name,err,expected in [('http403',S.G.websocket.WebSocketBadStatusException('synthetic',403),'HTTP_REJECTED'),('http451',S.G.websocket.WebSocketBadStatusException('synthetic',451),'HTTP_REJECTED'),('http429',S.G.websocket.WebSocketBadStatusException('synthetic',429),'HTTP_REJECTED'),('tls',ssl.SSLError(),'TLS_OR_PROTOCOL'),('unknown',RuntimeError(),'UNKNOWN_TRANSPORT'),('close','', 'SOURCE_UNKNOWN_CLOSE')]:
 z=root('synthetic-'+name);ck(session(z,[err])==expected);ck(not S.guard(z,S.SYNTH));ck(S.G.persist_permanent(z,expected)==78);ck((z/'permanent-hold.json').is_file())
for name,wire in [('cm',frame(st=2)),('identity',frame(s='OTHER')),('schema',frame(x=0)),('duplicate-key',frame()[:-1]+',"E":1700000000000}'),('number',frame(p='NaN'))]:
 z=root('synthetic-'+name);ck(session(z,[wire])=='SOURCE_CONTRACT');ck(not S.guard(z,S.SYNTH))
# Existing old missing witness is permanently unknown, new segment can collect.
z=root('synthetic-witness');g=S.begin(z,S.SYNTH,1000,100)
try:S.capture(z,S.SYNTH,g,frame(),2000,120,lambda:120)
except ValueError as e:ck(str(e)=='DURABILITY_UNKNOWN')
else:raise AssertionError()
ck(S.guard(z,S.SYNTH))
ck(session(z,[frame(),frame(B+3000,T=0),TimeoutError()])=='TRANSPORT_TIMEOUT')
with S.connect(z,S.SYNTH) as db:
 ck(db.execute('SELECT g,segment,witness_mono IS NULL,schedule_pre_event FROM observations ORDER BY seq').fetchall()==[(1,1,1,1),(2,2,0,0)])
 ck(db.execute("SELECT n FROM quality WHERE key='prior_missing_witness'").fetchone()==(1,))
 ck(db.execute("SELECT n FROM quality WHERE key='unknown_schedule'").fetchone()==(1,))
 ck(db.execute("SELECT count(*) FROM sessions WHERE state='INTERRUPTED'").fetchone()==(2,))
z=root('synthetic-rotation');ck(session(z,[],rotate=115)=='NORMAL_CONNECTION_ROTATION');ck(S.guard(z,S.SYNTH))
z=root('synthetic-lock');fd=S.G.lock(z)
try:
 try:S.G.lock(z)
 except BlockingIOError:ck(True)
 else:raise AssertionError()
finally:os.close(fd)
# Bounded storage test with smaller synthetic-only cap.
old=S.CAP;S.CAP=1
z=root('synthetic-capacity');ck(session(z,[frame(),frame(B+3000)])=='CAPACITY_HOLD');ck(not S.guard(z,S.SYNTH))
S.CAP=old
out={'status':'PASS_SYNTHETIC_MARK_SOURCE_SERVICE_ONLY','checks':N,'preflight':'PASS_NO_NETWORK_META_IDENTITY_LOCAL_ONLY','source':S.SOURCE,'actual_market_requests':0,'account_calls':0,'real_orders':0,'virtual_fills':0,'raw_market_values_output':0,'economic_values_output':0,'live_authorization':'ABSENT','live_db':'ABSENT','source_only':'MARK_INDEX_INDICATIVE_FUNDING','absolute_clock':'HOLD','history':'NOT_RUN'}
print(json.dumps(out,sort_keys=True,indent=2))


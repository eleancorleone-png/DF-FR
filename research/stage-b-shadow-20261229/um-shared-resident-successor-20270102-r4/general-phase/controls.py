import os, tempfile, sys, importlib.util, sqlite3, json
from pathlib import Path
from types import SimpleNamespace
import resident as R
import stage_driver as core
H=Path.home()
spec=importlib.util.spec_from_file_location("T",H/'df-fr-shared-transport-r2-20261229-private/transport_r2.py');T=importlib.util.module_from_spec(spec);spec.loader.exec_module(T)
A=T.ABNF
class Clock:
 def __init__(self):self.n=10**9;self.sleeps=[]
 def monotonic_ns(self):return self.n
 def time_ns(self):return self.n+1700000000000000000
 def sleep(self,s):self.sleeps.append(s);self.n+=int(s*10**9)
class Fake(T.ObservedWebSocket):
 def __init__(self,c,frames):
  super().__init__();self.c=c;self.frames=iter(frames);self.connected=True;self.sock=SimpleNamespace(settimeout=lambda t:None,gettimeout=lambda:None);self.closed=False;self.timeout=None;self.controls=[]
 def getstatus(self):return 101
 def settimeout(self,t):self.timeout=t
 def recv_data_frame(self,control_frame=False):
  assert control_frame
  try:d,op,data=next(self.frames)
  except StopIteration:d,op,data=(self.timeout,'timeout',None)
  self.c.n+=int(d*1e9)
  if op=='timeout':raise T.websocket.WebSocketTimeoutException('synthetic')
  if op=='tls':raise __import__('ssl').SSLError('synthetic')
  if op=='reset':raise ConnectionResetError('synthetic')
  if op==A.OPCODE_CLOSE:self.close_frame_observed=True
  return op,SimpleNamespace(data=data)
 def shutdown(self):assert not self.closed;self.closed=True;self.sock=None;self.connected=False
class W:
 def __init__(self,ctx):self.ctx=ctx;self.n=0
 def __enter__(self):assert not self.ctx['open'];self.ctx['open']=True;return self
 def observe(self,wire,wall,mono,advance):
  self.n+=1
  return {'status':'COMMITTED_SHARED_OBSERVATION_AND_CONSUMER','witness_persisted':True,'segment_started':self.n==1 or wire=='GAP'}
 def __exit__(self,et,ev,tb):
  assert self.ctx['open'];self.ctx['open']=False;self.ctx['closures'].append(et)
def run_case(frames,expected,*,failguard=False,handshake=None,max_attempts=3,max_streak=3):
 c=Clock();ws=[];ctx={'open':False,'closures':[]};guards=0
 def connector():
  assert not ctx['open'] and all(x.closed for x in ws)
  if handshake:raise handshake
  try:w=Fake(c,frames)
  except Exception as e:print(type(e).__name__,str(e));raise
  ws.append(w);return w
 def guard():
  nonlocal guards
  guards+=1;assert not ctx['open']
  if failguard and guards==2:raise ValueError()
 with tempfile.TemporaryDirectory() as p:
  p=Path(p)
  result=R.run(root=p,G=SimpleNamespace(ROTATE_SECONDS=2000,RECV_TIMEOUT=60,shutdown_message=lambda s:s=='SHUTDOWN',C=SimpleNamespace(advance=lambda a,b:None)),T=T,connector=connector,writer_factory=lambda a,b:W(ctx),clock=c,guard=guard,pre_connect=lambda:None,scope='SOURCE_ONLY_SYNTHETIC',max_attempts=max_attempts,max_seconds=2000,max_streak=max_streak,rng=SimpleNamespace(random=lambda:0))
  assert result==expected,(result,expected,[x.read_text() for x in p.glob('attempt-*-terminal.json')])
  out=[json.loads(x.read_text()) for x in sorted(p.glob('attempt-*-terminal.json'))]
  assert all(r['raw_market_values_output']==r['economic_values_output']==0 for r in out)
  assert all(x.closed for x in ws) and not ctx['open']
  return out,c.sleeps,ctx['closures']
out,delays,cl=run_case([(1,A.OPCODE_TEXT,'x'),(1,'timeout',None)],'FAILURE_STREAK_EXHAUSTED')
assert len(out)==3 and delays==[30,60] and cl==[InterruptedError]*3
assert out[0]['receive_detail']=='RECEIVE_TIMEOUT'
out,delays,cl=run_case([(20,A.OPCODE_PING,b'a'),(20,A.OPCODE_PING,b'b'),(20,A.OPCODE_PING,b'c')],'FAILURE_STREAK_EXHAUSTED')
assert out[0]['server_pings']>=2 and out[0]['receive_detail'] in ('RECEIVE_TIMEOUT','DATA_STALE')
out,delays,cl=run_case([(1,A.OPCODE_CLOSE,b'\x03\xe8')],'PERMANENT_OR_UNKNOWN_HOLD');assert len(out)==1 and delays==[]
out,delays,cl=run_case([(1,'tls',None)],'PERMANENT_OR_UNKNOWN_HOLD');assert len(out)==1 and delays==[]
out,delays,cl=run_case([(1,'reset',None)],'FAILURE_STREAK_EXHAUSTED');assert len(out)==3
out,delays,cl=run_case([], 'PERMANENT_OR_UNKNOWN_HOLD',handshake=TimeoutError());assert len(out)==1 and not out[0]['verified_101']
out,delays,cl=run_case([(1,'timeout',None)],'DURABILITY_UNKNOWN',failguard=True);assert len(out)==1 and not delays
# 60 genuinely witnessed closed observations across >300s with server pings.
frames=[]
for i in range(60):
 frames += [(1,A.OPCODE_PING,b'x'),(5,A.OPCODE_TEXT,'x')]
frames += [(1,'timeout',None)]
out,delays,cl=run_case(frames,'ATTEMPT_BUDGET_EXHAUSTED')
assert all(x['healthy_reset'] for x in out) and delays==[30,30]
# Gap at the last observation resets health; no cross-gap reset.
frames[-2]=(5,A.OPCODE_TEXT,'GAP')
out,delays,cl=run_case(frames,'FAILURE_STREAK_EXHAUSTED')
assert all(not x['healthy_reset'] for x in out) and delays==[30,60]
print("PASS synthetic transport/recovery controls; 9 cases; actual connections=0")

# Real local socketpair: pinned websocket-client receives unmasked synthetic
# server PING and sends a masked, identical payload PONG exactly once.
import socket,time
a,b=socket.socketpair()
try:
 ws=T.ObservedWebSocket();ws.sock=a;ws.connected=True
 a.settimeout(1);b.settimeout(1)
 b.sendall(bytes([0x89,3])+b'abc'+bytes([0x81,1])+b'x')
 hf=R.HeartbeatFeed(ws,T,time);assert hf.recv(1)=='x' and hf.pings==1
 header=b.recv(2);assert header==bytes([0x8a,0x83])
 mask=b.recv(4);payload=b.recv(3);assert bytes(x^mask[i%4] for i,x in enumerate(payload))==b'abc'
 b.settimeout(.05)
 try: b.recv(1)
 except TimeoutError:pass
 else:raise AssertionError("duplicate pong")
 ws.shutdown()
finally:a.close();b.close()
# Actual pinned journal exclusively synthetic fixture, with controlled parser
# stub; no raw real market reads; generation and gap reset economic state.
spec=importlib.util.spec_from_file_location("J",H/'df-fr-shared-arrival-journal-20261229-private/journal.py');J=importlib.util.module_from_spec(spec);spec.loader.exec_module(J)
with tempfile.TemporaryDirectory(prefix='resident-fixture-',dir=Path(__file__).parent) as tmp:
 d=Path(tmp);J.R=d
 J.validator=lambda:lambda wire,*args: ({'payload':{'k':{'o':'1','c':'1'}},'open_ms':int(wire),'event_ms':int(wire)+60000},True)
 db=d/'synthetic.sqlite';J.init(db,'SYNTHETIC_CONTROL',100)
 starts=[]
 def advance(state,e):
  starts.append(state is None)
  return {'state':{'n':1 if state is None else state['n']+1},'receipt':{}}
 with J.Writer(db,time.monotonic_ns(),time.time_ns(),time.time_ns()) as w:
  for label in (60000,120000):assert w.observe(str(label),time.time_ns(),time.monotonic_ns(),advance)['witness_persisted']
  try:R.metadata_gate(db)
  except ValueError:pass
  else:raise AssertionError('active accepted')
 assert R.metadata_gate(db)==2
 with J.Writer(db,time.monotonic_ns(),time.time_ns(),time.time_ns()) as w:
  for label in (180000,300000):assert w.observe(str(label),time.time_ns(),time.monotonic_ns(),advance)['witness_persisted']
 assert starts==[True,False,True,True] and R.metadata_gate(db)==4
 with J.opened(db,'ro') as q:
  assert q.execute('SELECT last_index FROM segments ORDER BY segment').fetchall()==[(2,),(1,),(1,)]
  assert q.execute('SELECT state FROM segments ORDER BY segment').fetchall()==[('CLOSED',),('GAP',),('CLOSED',)]
 # This intentionally invalidates only the synthetic database witness.
 with J.opened(db,'rw') as q:q.execute('UPDATE observations SET witness_mono=NULL WHERE seq=4')
 try:R.metadata_gate(db)
 except ValueError:pass
 else:raise AssertionError('unknown witness accepted')
print("PASS local socketpair exact one PONG + pinned synthetic journal 2 generations/3 segments, gap and missing witness refusal")

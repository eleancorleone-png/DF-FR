import tempfile,time,sqlite3,json,os,hashlib
from pathlib import Path
from types import SimpleNamespace
import shared_um as U
import resident as S
T=U.pinload(U.H/'df-fr-shared-transport-r2-20261229-private/transport_r2.py','d345c7dab19f90685f274426e3f5be8264357b13c8cfd4e375854c43c2daedc3','um_transport_control')
A=T.ABNF
class Clock:
 def __init__(self):self.n=1
 def monotonic_ns(self):return self.n
class Fake(T.ObservedWebSocket):
 def __init__(self,c,ops):
  super().__init__();self.c=c;self.ops=iter(ops);self.connected=True;self.sock=SimpleNamespace(settimeout=lambda _:None)
 def settimeout(self,_):pass
 def recv_data_frame(self,control_frame=False):
  assert control_frame
  wait,opcode,data=next(self.ops);self.c.n+=wait*10**9;return opcode,SimpleNamespace(data=data)
c=Clock();ops=[(20,A.OPCODE_TEXT,b'x')]*8+[(20,A.OPCODE_PING,b'p'),(1,A.OPCODE_TEXT,b'x')]+[(20,A.OPCODE_TEXT,b'x')]*18
f=S.HeartbeatFeed(Fake(c,ops),T,c)
for _ in range(9):assert f.recv(60)=='x'
assert f.pings==1
# No false Spot-style 60s heartbeat stale while UM nominal ping is 180s.
try:
 for _ in range(19):f.recv(60)
except T.ReceiveOutcome as e:assert e.category=='TRANSPORT_TIMEOUT' and f.detail=='HEARTBEAT_STALE'
else:raise AssertionError('heartbeat stale missed')
assert U.verified_source_pins()
J=U.pinload(U.JOURNAL,U.JOURNAL_PIN,'native_synthetic_shared_journal')
def refuse(fn):
 try:fn()
 except ValueError:return
 raise AssertionError('false accept')
# Real existing native writer/SQLite synthetic only. Bar payload is synthetic.
with tempfile.TemporaryDirectory(prefix='fixture-',dir=U.R) as tmp:
 d=Path(tmp);J.R=d;db=d/'live.sqlite'
 src='wss://fstream.binance.com/market/ws/syntheticusdt@kline_1m'
 J.init(db,'SYNTHETIC_CONTROL',U.CAP,source=src)
 def parser(wire,*args):
  label=int(wire);return {'payload':{'k':{'o':'1','c':'2'}},'open_ms':label,'event_ms':label+59999},True
 descriptor={'scope':'SYNTHETIC_CONTROL','namespace':'a'*64,'path':str(db),'db_identity':U.inode(db),'source':src,'symbol':'SYNTHETICUSDT','boot':'synthetic','lease_end_ns':time.monotonic_ns()+10**12,'capacity':U.CAP}
 with J.Writer(db,time.monotonic_ns(),time.time_ns(),time.time_ns(),source=src,validator_fn=parser) as w:
  assert w.observe('60000',time.time_ns(),time.monotonic_ns(),U.observation_only)['witness_persisted']
  cur=U.open_cursor(descriptor,time.monotonic_ns(),'synthetic')
  assert U.read_next(descriptor,cur,time.monotonic_ns(),'synthetic') is None
  assert w.observe('120000',time.time_ns(),time.monotonic_ns(),U.observation_only)['witness_persisted']
  r=U.read_next(descriptor,cur,time.monotonic_ns(),'synthetic')
  assert r['event']['record_index']==2 and r['event']['close']=='2' and r['witness_mono_ns']>r['event']['received_mono_ns']
  refuse(lambda:U.read_next(descriptor,r['cursor'],time.monotonic_ns(),'synthetic'))
  refuse(lambda:U.advance_after_lock(r,r['witness_mono_ns']))
  cur=U.advance_after_lock(r,time.monotonic_ns())
  assert w.observe('240000',time.time_ns(),time.monotonic_ns(),U.observation_only)['segment_started']
  refuse(lambda:U.read_next(descriptor,cur,time.monotonic_ns(),'synthetic'))
  new=U.open_cursor(descriptor,time.monotonic_ns(),'synthetic')
  assert new['generation']==cur['generation'] and new['segment']!=cur['segment'] and new['last_index']==1
  refuse(lambda:U.open_cursor(dict(descriptor,db_identity=[1,2]),time.monotonic_ns(),'synthetic'))
  refuse(lambda:U.open_cursor(dict(descriptor,scope=U.SCOPE),time.monotonic_ns(),'synthetic'))
 assert S.metadata_gate(db)==3
print("PASS product heartbeat, exact native shared synthetic journal, durable fresh cursor lock, gap seal, forged identity and live-scope refusal; actual connections=0")

import os,time,tempfile,json,sqlite3
from pathlib import Path
from types import SimpleNamespace
import admission as A
U=A.U
def write(p,d):
 p.write_bytes(d if type(d)is bytes else json.dumps(d).encode());p.chmod(0o600)
def refuse(f):
 try:f()
 except (ValueError,BlockingIOError,FileExistsError):return
 raise AssertionError('false accept')
assert A.actual()==78
refuse(A.historical_route if False else lambda:A.historical_route({}))
# Old exact terminal predicate with synthetic non-market values.
r={n:{} for n in A.OLD_MARKERS}
r['resident-reserved.json']={'scope':'INDEPENDENTLY_ADMITTED_REFERENCE_ONLY','attempts':24,'seconds':86400}
r['resident-terminal.json']={'reason':'PERMANENT_OR_UNKNOWN_HOLD','raw_market_values_output':0,'economic_values_output':0}
for i in (1,2):r[f'attempt-{i:03d}-reserved.json']={'attempt':i,'state':'RESERVED_SUBMISSION_UNKNOWN'}
r['attempt-001-terminal.json']={'attempt':1,'attempt_count':1,'verified_101':True,'category':'TRANSPORT_TIMEOUT','receive_detail':'DATA_STALE','durable_contiguous_progress':25,'events':[{'stage':'ESTABLISHED_RECEIVE','category':'TRANSPORT_TIMEOUT','exception_class':'WebSocketTimeoutException'}],'raw_market_values_output':0,'economic_values_output':0}
r['attempt-002-terminal.json']={'attempt':2,'attempt_count':1,'verified_101':False,'category':'UNKNOWN_TRANSPORT','durable_contiguous_progress':0,'events':[{'stage':'CONNECT_ESTABLISHMENT','category':'UNKNOWN_TRANSPORT','exception_class':'TimeoutError'}],'raw_market_values_output':0,'economic_values_output':0}
A.pure_terminal(r);bad=dict(r);bad['attempt-002-terminal.json']=dict(r['attempt-002-terminal.json'],verified_101=True);refuse(lambda:A.pure_terminal(bad))
with tempfile.TemporaryDirectory(prefix='fixture-',dir=U.R) as z:
 root=Path(z);froot=root/'source-fences';froot.mkdir(mode=0o700);P=SimpleNamespace(ROOT=root)
 a=root/'auth';write(a,{});time.sleep(.002)
 f=froot/'SYNTHETICUSDT.lock';write(f,b'');time.sleep(.002)
 identity=root/'identity';write(identity,{})
 path,stat=A.fence_stat(P,'SYNTHETICUSDT',a,identity);assert path==f
 fd=A.acquire_existing(path,stat)
 try:
  A.verify_existing(path,stat,fd);refuse(lambda:A.acquire_existing(path,stat));assert f.read_bytes()==b''
 finally:os.close(fd)
 # A later replacement cannot be adopted using original chronology or inode.
 f.rename(froot/'old.fixture');time.sleep(.002);write(f,b'')
 refuse(lambda:A.fence_stat(P,'SYNTHETICUSDT',a,identity));refuse(lambda:A.acquire_existing(path,stat))
 # Actual native fixture journal, exactly 25 interrupted/witnessed records.
 J=U.pinload(U.JOURNAL,U.JOURNAL_PIN,'successor_native_fixture');J.R=root;db=root/'synthetic.sqlite';src='wss://fstream.binance.com/market/ws/syntheticusdt@kline_1m';J.init(db,U.SCOPE,U.CAP,source=src)
 def parser(wire,*args):label=int(wire);return {'payload':{'k':{'o':'1','c':'2'}},'open_ms':label,'event_ms':label+59999},True
 try:
  with J.Writer(db,time.monotonic_ns(),time.time_ns(),time.time_ns(),source=src,validator_fn=parser) as w:
   for i in range(1,26):assert w.observe(str(i*60000),time.time_ns(),time.monotonic_ns(),U.observation_only)['witness_persisted']
   raise InterruptedError()
 except InterruptedError:pass
 assert A.old_metadata(db,{'scope':U.SCOPE,'source':src,'capacity':U.CAP})['durable_witnesses']==25
print("PASS exact old sealed 25 witness predicate, existing fence chronology/readonly exclusive custody, replacement/duplicate refusal; no external requests")

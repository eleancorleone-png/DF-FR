"""Single-source long-lived USD-M source-only service candidate; no live launch here.
systemd owns restart; permanent source failures survive service/host restart.
"""
import os,sys,stat,json,time,ssl,fcntl,signal,hashlib,urllib.request
from pathlib import Path
R=Path('/home/northstarlab/df-fr-usdm-arrival-synthetic-20261229-private/usdm-service-r1')
import importlib.util,websocket
D_PATH=Path('/home/northstarlab/df-fr-usdm-arrival-synthetic-20261229-private/usdm-live-r2.py')
D_HASH='ce9f99a320f3150971e130255c1d07679f32a492afdfb3a60c7be5b1876e73f1'
def pinned_entry():
 if hashlib.sha256(D_PATH.read_bytes()).hexdigest()!=D_HASH:raise ValueError('SOURCE_PIN')
 spec=importlib.util.spec_from_file_location('pinned_usdm_r2_entry',D_PATH);d=importlib.util.module_from_spec(spec);spec.loader.exec_module(d);return d
D=pinned_entry()
J=D.load('isolated_usdm_service_journal',D.JOURNAL)
P=D.load('isolated_usdm_service_parser',D.PARSER)
SOURCE=D.WS;SCOPE=D.SCOPE
J.R=R;J.SOURCE=SOURCE;J.SCOPES=(SCOPE,'SYNTHETIC_CONTROL')
J.validator=lambda:lambda wire,*args:D.validate_frame(P,wire,*args)
META_ROOT=Path('/home/northstarlab/df-fr-usdm-arrival-synthetic-20261229-private/one-shot-live-r2-001')
META_PRELOCK='9dc11acfeec46d214bcd128bb2a35a7bff6aee356f6a674dc078763039504710'
CAPACITY=100000;ROTATE_SECONDS=23*3600;RECV_TIMEOUT=60
EXIT_TRANSIENT=75;EXIT_PERMANENT=78
PINS={Path(J.__file__):'0480500ca1190c976b0e72642b1afaf8bca41170059ba1e9d91793211d2465bc',D_PATH:D_HASH}
TRANSIENT={'TRANSPORT_TIMEOUT','TRANSPORT_RESET','NORMAL_CONNECTION_ROTATION'}
PERMANENT={'HTTP_REJECTED','TLS_OR_PROTOCOL','UNKNOWN_TRANSPORT','SOURCE_CONTRACT','JOURNAL_HOLD','CAPACITY_HOLD','DURABILITY_UNKNOWN','LOCAL_PREPARATION','SOURCE_UNKNOWN_CLOSE'}
def need(x):
 if not x:raise ValueError('LOCAL_PREPARATION')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def sync_dir(p):
 fd=os.open(p,os.O_DIRECTORY)
 try:os.fsync(fd)
 finally:os.close(fd)
def marker(root,name,obj):
 p=root/name
 with p.open('x') as f:json.dump(obj,f,sort_keys=True,allow_nan=False);f.write('\n');f.flush();os.fsync(f.fileno())
 sync_dir(root);need(stat.S_IMODE(p.stat().st_mode)==0o600)
def persist_permanent(root,reason):
 need(reason in PERMANENT)
 # Even a partially written marker blocks all future starts.
 if not (root/'permanent-hold.json').exists():marker(root,'permanent-hold.json',{'status':'PERMANENT_HOLD_NO_AUTOMATIC_START','reason':reason,'market_values_output':0,'economic_values_output':0})
 return EXIT_PERMANENT
def guarded(root,db,scope):
 if (root/'permanent-hold.json').exists():return False
 if not db.exists():return True
 with J.opened(db,'ro') as q:
  if q.execute('SELECT scope FROM meta').fetchone()!=(scope,):return False
  if q.execute("SELECT COUNT(*) FROM sessions WHERE state='HOLD'").fetchone()[0]:return False
  if q.execute("SELECT COUNT(*) FROM segments WHERE state='HOLD'").fetchone()[0]:return False
  if q.execute('SELECT COUNT(*) FROM observations').fetchone()[0]>=CAPACITY:return False
  if q.execute("SELECT COUNT(*) FROM observations WHERE witness_mono IS NULL").fetchone()[0]:return False
  # Any missing commit witness is never cleared; interrupted session evidence
  # may be retained with a new warmup, but no uncertain decision is resumed.
 return True
def classify(e):
 if isinstance(e,websocket.WebSocketBadStatusException):return 'HTTP_REJECTED'
 if isinstance(e,(ssl.SSLError,websocket.WebSocketProtocolException,websocket.WebSocketPayloadException)):return 'TLS_OR_PROTOCOL'
 if isinstance(e,(TimeoutError,websocket.WebSocketTimeoutException)):return 'TRANSPORT_TIMEOUT'
 if isinstance(e,(ConnectionResetError,BrokenPipeError)):return 'TRANSPORT_RESET'
 return 'UNKNOWN_TRANSPORT'
def lock(root):
 p=root/'source-service.lock';fd=os.open(p,os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW,0o600)
 try:need(stat.S_IMODE(os.fstat(fd).st_mode)==0o600 and stat.S_ISREG(os.fstat(fd).st_mode));fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
 except Exception:os.close(fd);raise
 return fd
def consume_session(root,db,feed,advance,connected_mono,connected_wall,rotate_ns):
 anchor=D.Anchor()
 with J.Writer(db,connected_mono,connected_wall,connected_wall) as w:
  while time.monotonic_ns()<rotate_ns:
   try:
    wire=feed.recv(min(RECV_TIMEOUT,max(.01,(rotate_ns-time.monotonic_ns())/1e9)))
   except Exception as e:
    return classify(e)
   rx=time.monotonic_ns();wall=time.time_ns()
   if rx>=rotate_ns:return 'NORMAL_CONNECTION_ROTATION'
   if wire=='':return 'SOURCE_UNKNOWN_CLOSE'
   try:
    D.validate_frame(P,wire,wall,rx,connected_wall,connected_mono,1,connected_wall)
    if not anchor.accept(P.safe_json(wire)):continue
   except Exception:return 'SOURCE_CONTRACT'
   z=w.observe(wire,wall,rx,advance)
   if z['status'] in ('UNCLOSED_NOT_STORED','REPLAY_NO_RECOMPUTE'):continue
   if z['status']=='COMMITTED_SHARED_OBSERVATION_AND_CONSUMER':
    need(z['witness_persisted']);continue
   return 'CAPACITY_HOLD' if z['status']=='HOLD_CAPACITY_NO_PRUNE' else 'JOURNAL_HOLD'
 return 'NORMAL_CONNECTION_ROTATION'
class Feed:
 def __init__(self,ws):self.ws=ws
 def recv(self,remaining):self.ws.settimeout(remaining);return self.ws.recv()
 def close(self):self.ws.shutdown()
def technical_consumer(state,event):
 i=event['record_index'];sid=event['session_id']
 need((state is None and i==1) or (state['index']==i-1 and state['session']==sid))
 return {'state':{'index':i,'session':sid},'receipt':{'record_index':i,'scope':'USDM_SOURCE_ONLY_NO_ECONOMICS'}}
def preflight():
 need(R.is_dir() and not R.is_symlink() and stat.S_IMODE(R.stat().st_mode)==0o700)
 need(J.SOURCE==SOURCE and websocket.__version__=='1.9.2' and not urllib.request.getproxies())
 need(all(p.is_file() and not p.is_symlink() and sha(p)==h for p,h in PINS.items()))
 need(sha(D_PATH)==D_HASH)
 D.market_binding(META_ROOT,META_PRELOCK) # validated local metadata only; no new GET
def run_live():
 os.umask(0o077)
 try:preflight()
 except Exception:return persist_permanent(R,'LOCAL_PREPARATION')
 # Explicit owner/parent cutover marker must be separately provisioned once
 # old overlapping standalone run is confirmed terminated. No marker now.
 a=R/'cutover-authorized.json'
 need(a.is_file() and not a.is_symlink() and stat.S_IMODE(a.stat().st_mode)==0o600)
 q=json.loads(a.read_bytes())
 need(q=={'status':'OWNER_AUTHORIZED_USDM_SOURCE_ONLY_CUTOVER','source':SOURCE,'service_code_sha256':sha(Path(__file__)),'prior_bounded_process_ended':True})
 # Old standalone source cannot be overlapped: check its exact watchdog PID
 # only (a reused unrelated PID also safely blocks rather than killing).
 need(not Path('/proc/1481').exists())
 need((META_ROOT/'ws-technical.json').is_file())
 fd=lock(R);db=R/'live.sqlite';ws=None
 try:
  if not guarded(R,db,SCOPE):return persist_permanent(R,'JOURNAL_HOLD')
  if not db.exists():J.init(db,SCOPE,CAPACITY)
  websocket.enableTrace(False)
  try:
   ws=websocket.create_connection(SOURCE,timeout=10,redirect_limit=0,sslopt={'cert_reqs':ssl.CERT_REQUIRED,'check_hostname':True})
   need(ws.connected and ws.getstatus()==101)
   cn=time.monotonic_ns();cw=time.time_ns()
   reason=consume_session(R,db,Feed(ws),technical_consumer,cn,cw,cn+ROTATE_SECONDS*1000000000)
  except Exception as e:reason=classify(e)
  if ws is not None:
   try:ws.shutdown()
   except Exception:reason='DURABILITY_UNKNOWN'
  if reason in TRANSIENT:return EXIT_TRANSIENT
  return persist_permanent(R,reason if reason in PERMANENT else 'LOCAL_PREPARATION')
 finally:os.close(fd)
if __name__=='__main__':
 try:sys.exit(run_live())
 except Exception:sys.exit(EXIT_PERMANENT)

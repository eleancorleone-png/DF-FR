"""Single-source long-lived spot research service candidate; no live launch here.
systemd owns restart; permanent source failures survive service/host restart.
"""
import os,sys,stat,json,time,ssl,fcntl,signal,hashlib,urllib.request
from pathlib import Path
R=Path('/home/northstarlab/df-fr-shared-arrival-journal-20261229-private/spot-service-r1')
sys.path.insert(0,str(R.parent))
import journal as J
sys.path.insert(0,'/home/northstarlab/df-fr-shared-arrival-decimal-r1-20261229-private')
import consumer_decimal as C
import websocket
SOURCE='wss://data-stream.binance.vision:443/ws/solusdt@kline_1m';SCOPE='ARRIVAL_REFERENCE_LOCAL_SOURCE_ONLY'
CAPACITY=100000;ROTATE_SECONDS=23*3600;RECV_TIMEOUT=60
EXIT_TRANSIENT=75;EXIT_PERMANENT=78
PINS={Path(J.__file__):'0480500ca1190c976b0e72642b1afaf8bca41170059ba1e9d91793211d2465bc',Path(C.__file__):'88b22f172202031356043350cfe54424fc926652b84435523a25773744dab37a'}
TRANSIENT={'TRANSPORT_TIMEOUT','TRANSPORT_RESET','SOURCE_SHUTDOWN','NORMAL_CONNECTION_ROTATION'}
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
  # Any missing commit witness is never cleared; interrupted session evidence
  # may be retained with a new warmup, but no uncertain decision is resumed.
 return True
def classify(e):
 if isinstance(e,websocket.WebSocketBadStatusException):return 'HTTP_REJECTED'
 if isinstance(e,(ssl.SSLError,websocket.WebSocketProtocolException,websocket.WebSocketPayloadException)):return 'TLS_OR_PROTOCOL'
 if isinstance(e,(TimeoutError,websocket.WebSocketTimeoutException)):return 'TRANSPORT_TIMEOUT'
 if isinstance(e,(ConnectionResetError,BrokenPipeError)):return 'TRANSPORT_RESET'
 return 'UNKNOWN_TRANSPORT'
def shutdown_message(wire):
 if type(wire) is not str or len(wire)>65536:return False
 try:
  def pairs(xs):
   d=dict(xs);need(len(xs)==len(d));return d
  q=json.loads(wire,object_pairs_hook=pairs)
  return type(q) is dict and set(q)=={'e','E','T'} and q['e']=='serverShutdown' and type(q['E']) is int and type(q['T']) is int and 0<q['E']<=q['T']
 except Exception:return False
def lock(root):
 p=root/'source-service.lock';fd=os.open(p,os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW,0o600)
 try:need(stat.S_IMODE(os.fstat(fd).st_mode)==0o600 and stat.S_ISREG(os.fstat(fd).st_mode));fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
 except Exception:os.close(fd);raise
 return fd
def consume_session(root,db,feed,advance,connected_mono,connected_wall,rotate_ns):
 with J.Writer(db,connected_mono,connected_wall,connected_wall) as w:
  while time.monotonic_ns()<rotate_ns:
   try:
    wire=feed.recv(min(RECV_TIMEOUT,max(.01,(rotate_ns-time.monotonic_ns())/1e9)))
   except Exception as e:
    return classify(e)
   rx=time.monotonic_ns();wall=time.time_ns()
   if rx>=rotate_ns:return 'NORMAL_CONNECTION_ROTATION'
   if wire=='':return 'SOURCE_UNKNOWN_CLOSE'
   if shutdown_message(wire):return 'SOURCE_SHUTDOWN'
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
def preflight():
 need(R.is_dir() and not R.is_symlink() and stat.S_IMODE(R.stat().st_mode)==0o700)
 need(J.SOURCE==SOURCE and websocket.__version__=='1.9.2' and not urllib.request.getproxies())
 need(all(p.is_file() and not p.is_symlink() and sha(p)==h for p,h in PINS.items()))
 need(len(C.candidates())==12)
def run_live():
 os.umask(0o077)
 try:preflight()
 except Exception:return persist_permanent(R,'LOCAL_PREPARATION')
 # Explicit owner/parent cutover marker must be separately provisioned once
 # old overlapping standalone run is confirmed terminated. No marker now.
 a=R/'cutover-authorized.json'
 need(a.is_file() and not a.is_symlink() and stat.S_IMODE(a.stat().st_mode)==0o600)
 q=json.loads(a.read_bytes())
 need(q=={'status':'OWNER_AUTHORIZED_SPOT_CUTOVER','source':SOURCE,'service_code_sha256':sha(Path(__file__)),'prior_bounded_process_ended':True})
 # Old standalone source cannot be overlapped: check its exact watchdog PID
 # only (a reused unrelated PID also safely blocks rather than killing).
 need(not Path('/proc/367').exists())
 fd=lock(R);db=R/'live.sqlite';ws=None
 try:
  if not guarded(R,db,SCOPE):return persist_permanent(R,'JOURNAL_HOLD')
  if not db.exists():J.init(db,SCOPE,CAPACITY)
  websocket.enableTrace(False)
  try:
   ws=websocket.create_connection(SOURCE,timeout=10,redirect_limit=0,sslopt={'cert_reqs':ssl.CERT_REQUIRED,'check_hostname':True})
   need(ws.connected and ws.getstatus()==101)
   cn=time.monotonic_ns();cw=time.time_ns()
   reason=consume_session(R,db,Feed(ws),C.advance,cn,cw,cn+ROTATE_SECONDS*1000000000)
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

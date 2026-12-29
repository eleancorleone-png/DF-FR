"""USD-M two-source recovery candidate; one runtime, independent generation directories."""
import os,sys,ssl,json,stat,hashlib,time,urllib.request,importlib.util
from pathlib import Path
R=Path(__file__).resolve().parent
SOL_OLD=Path('/home/northstarlab/df-fr-usdm-arrival-synthetic-20261229-private/usdm-service-r1')
PARAM_OLD=Path('/home/northstarlab/df-fr-usdm-parameterized-source-20261229-private')
TRANSPORT=Path('/home/northstarlab/df-fr-shared-transport-r2-20261229-private/transport_r2.py')
PINS={SOL_OLD/'service.py':'e71aea697d4e575a37273b9abf8add0389e4c28e720659a56dbf0bb5efcd4f47',PARAM_OLD/'service.py':'8155ec6a327086561ad52043747905c8bb1983f804e108404cbdd60ffe4b1c38',TRANSPORT:'d345c7dab19f90685f274426e3f5be8264357b13c8cfd4e375854c43c2daedc3'}
def need(b,c='LOCAL_PREPARATION'):
 if not b:raise ValueError(c)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def load(name,p):
 need(p.is_file() and not p.is_symlink() and sha(p)==PINS[p],'SOURCE_PIN')
 s=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def old(mode):
 need(mode in ('sol','lane-002'),'LANE');return SOL_OLD if mode=='sol' else PARAM_OLD/'lane-002'
def root(mode):
 need(mode in ('sol','lane-002'),'LANE')
 p=R/(mode+'-g2');need(p.is_dir() and not p.is_symlink() and stat.S_IMODE(p.stat().st_mode)==0o700)
 return p
def bind(mode,p,fixture=None):
 if mode=='sol':
  S=load('g2_sol_usdm_service',SOL_OLD/'service.py')
  if fixture is None:S.preflight()
  S.R=p;S.J.R=p
 elif mode=='lane-002':
  G=load('g2_parameterized_usdm_service',PARAM_OLD/'service.py')
  S=G.load('g2_parameterized_lane_service',G.OLD)
  c=G.verified_config(S,old(mode),mode) if fixture is None else fixture
  S=G.bind_runtime(S,p,c)
 else:raise ValueError('LANE')
 T=load('g2_shared_transport',TRANSPORT)
 S.classify=T.classify
 S.TRANSIENT=set(T.TRANSIENT)|{'NORMAL_CONNECTION_ROTATION'}
 S.PERMANENT=set(S.PERMANENT)|set(T.PERMANENT)
 return S,T
def old_hold(mode):
 p=old(mode);m=p/'permanent-hold.json'
 need(m.is_file() and not m.is_symlink() and stat.S_IMODE(m.stat().st_mode)==0o600 and (p/'live.sqlite').is_file(),'OLD_HOLD')
 q=json.loads(m.read_bytes());need(q['status']=='PERMANENT_HOLD_NO_AUTOMATIC_START' and q['reason']=='UNKNOWN_TRANSPORT','OLD_REASON')
 return True
def identities():return {p.name+':'+str(p.parent.name):sha(p) for p in (*PINS,Path(__file__))}
def prepare(mode):
 p=root(mode);need(not any(p.iterdir()),'NOT_EMPTY');old_hold(mode)
 S,T=bind(mode,p)
 q={'status':'PRELOCKED_NEW_GENERATION_SOURCE_ONLY','mode':mode,'code_pins':identities(),'old_unknown_hold_preserved':True}
 S.marker(p,'prelock.json',q)
 out={'status':q['status'],'mode':mode,'prior_binding_validated':True,'old_unknown_hold_preserved':True,'market_requests':0,'network_connections':0,'economic_calculations':0,'raw_market_values_output':0,'data_hashes_output':0,'real_orders':0}
 S.marker(p,'prepare-technical.json',out);return out
def run(mode):
 p=root(mode);old_hold(mode)
 # Verify source roots before connecting. No old history/marker is altered.
 S,T=bind(mode,p)
 try:
  need(not urllib.request.getproxies() and S.websocket.__version__=='1.9.2')
  q=json.loads((p/'prelock.json').read_bytes())
  need(q=={'status':'PRELOCKED_NEW_GENERATION_SOURCE_ONLY','mode':mode,'code_pins':identities(),'old_unknown_hold_preserved':True})
 except Exception:return S.persist_permanent(p,'LOCAL_PREPARATION')
 a=p/'cutover-authorized.json';need(a.is_file() and not a.is_symlink() and stat.S_IMODE(a.stat().st_mode)==0o600)
 need(json.loads(a.read_bytes())=={'status':'OWNER_AUTHORIZED_USDM_G2_SOURCE_ONLY','mode':mode,'service_code_sha256':sha(Path(__file__)),'old_generation_stopped':True},'CUTOVER')
 fd=S.lock(p);db=p/'live.sqlite';ws=None;log=p/'transport-failures.jsonl'
 try:
  if not S.guarded(p,db,S.SCOPE):return S.persist_permanent(p,'JOURNAL_HOLD')
  if not db.exists():S.J.init(db,S.SCOPE,S.CAPACITY)
  S.websocket.enableTrace(False)
  try:
   ws=T.connect(S.SOURCE,timeout=10,redirect_limit=0,sslopt={'cert_reqs':ssl.CERT_REQUIRED,'check_hostname':True})
   need(ws.connected and ws.getstatus()==101,'CONNECT')
   cn=time.monotonic_ns();cw=time.time_ns()
   reason=S.consume_session(p,db,T.Feed(ws,log),S.technical_consumer,cn,cw,cn+S.ROTATE_SECONDS*10**9)
  except Exception as e:
   reason=T.classify(e)
   try:T.record_failure(log,reason,T.cls(e))
   except Exception:reason='DURABILITY_UNKNOWN'
  if ws is not None:
   try:ws.shutdown()
   except Exception:reason='DURABILITY_UNKNOWN'
  if reason in S.TRANSIENT:return S.EXIT_TRANSIENT
  return S.persist_permanent(p,reason if reason in S.PERMANENT else 'LOCAL_PREPARATION')
 finally:os.close(fd)
if __name__=='__main__':
 os.umask(0o077)
 try:
  cmd,mode=sys.argv[1:]
  if cmd=='prepare':print(json.dumps(prepare(mode),sort_keys=True))
  elif cmd=='run':sys.exit(run(mode))
  else:raise ValueError('COMMAND')
 except Exception:sys.exit(78)


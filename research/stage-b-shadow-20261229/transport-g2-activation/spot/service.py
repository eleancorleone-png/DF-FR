"""SOL Spot recovery generation R2. Old bounded and old service evidence untouched.
One shared receive adapter; existing journal and Decimal consumer reused.
"""
import os,sys,time,json,stat,ssl,hashlib,importlib.util,urllib.request
from pathlib import Path
R=Path(__file__).resolve().parent;BASE=R.parent
OLD=BASE/'spot-service-r1/service.py'
PRIOR=BASE/'bounded-spot-r2'
TP=Path('/home/northstarlab/df-fr-shared-transport-r2-20261229-private/transport_r2.py')
PINS={OLD:'489904fdd65f70dd4d56dc97e1741ae217a606d5ca67984d6ad628395d734c49',TP:'d345c7dab19f90685f274426e3f5be8264357b13c8cfd4e375854c43c2daedc3'}
def need(v):
 if not v:raise ValueError('RECOVERY_GENERATION_PREPARATION')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def load(n,p):
 need(p.is_file() and not p.is_symlink() and sha(p)==PINS[p])
 s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
G=load('fixed_spot_service_r1',OLD);T=load('fixed_shared_transport_r2',TP)
J=G.J;C=G.C;SOURCE=G.SOURCE;SCOPE=G.SCOPE
J.R=R
G.classify=T.classify
G.TRANSIENT=set(G.TRANSIENT)|T.TRANSIENT
G.PERMANENT=set(G.PERMANENT)|T.PERMANENT
def private(p):
 need(p.is_file() and not p.is_symlink() and stat.S_IMODE(p.stat().st_mode)==0o600)
 return json.loads(p.read_bytes())
def prior_check():
 # Only technical receipt; no raw/economic records. Prior generic cause
 # remains unknown, not retroactively classified as transport EOF or access refusal.
 need(not Path('/proc/367').exists())
 need(not (OLD.parent/'cutover-authorized.json').exists() and not (OLD.parent/'live.sqlite').exists())
 p=private(PRIOR/'run-technical.json');q=p['driver'];j=q['journal']
 need(p['status']=='HOLD_SOURCE_FAILURE_NO_RETRY' and p['connected'] is True and p['connection_attempts']==1)
 need(q['status']=='HOLD_SOURCE_FAILURE_NO_RETRY' and q['failure_category']=='SOURCE_FAILURE')
 need(q['committed_closed']==j['closed_unique_records']==j['persisted_commit_witnesses']==37)
 need(j['active_sessions']==j['hold_segments']==j['gap_segments']==0 and j['sqlite_integrity_pass'] is True)
 return {'prior_status':'HOLD_SOURCE_FAILURE_NO_RETRY','prior_closed':37,'prior_witnesses':37,'prior_cause':'UNKNOWN','prior_process_ended':True}
def auth_descriptor():
 return {'status':'OWNER_AUTHORIZED_SOL_SPOT_RECOVERY_GENERATION_R2','source':SOURCE,'service_code_sha256':sha(Path(__file__)), 'prior':prior_check(),'new_generation':True}
def preflight():
 need(R.is_dir() and not R.is_symlink() and stat.S_IMODE(R.stat().st_mode)==0o700)
 need(J.SOURCE==SOURCE and T.websocket.__version__=='1.9.2' and not urllib.request.getproxies())
 need(all(sha(p)==h for p,h in G.PINS.items()) and len(C.candidates())==12)
 need(private(R/'start-authorized.json')==auth_descriptor())
def run_generation(root,scope,connector):
 # New generation DB starts empty; later permitted transport reconnects
 # reuse only this DB, with new journal session/segment and warmup.
 fd=G.lock(root);db=root/'live.sqlite';ws=None;log=root/'transport-technical.jsonl'
 try:
  if not G.guarded(root,db,scope):return G.persist_permanent(root,'JOURNAL_HOLD')
  if not db.exists():J.init(db,scope,G.CAPACITY)
  try:
   ws=connector(SOURCE,timeout=10,redirect_limit=0,sslopt={'cert_reqs':ssl.CERT_REQUIRED,'check_hostname':True})
   need(ws.connected and ws.getstatus()==101)
   cn=time.monotonic_ns();cw=time.time_ns()
   reason=G.consume_session(root,db,T.Feed(ws,log),C.advance,cn,cw,cn+G.ROTATE_SECONDS*10**9)
  except Exception as e:
   reason=T.classify(e)
   if not isinstance(e,T.ReceiveOutcome):
    try:T.record_failure(log,reason,T.cls(e))
    except Exception:reason='DURABILITY_UNKNOWN'
  if ws is not None:
   try:ws.shutdown()
   except Exception:reason='DURABILITY_UNKNOWN'
  if reason in G.TRANSIENT:return G.EXIT_TRANSIENT
  return G.persist_permanent(root,reason if reason in G.PERMANENT else 'LOCAL_PREPARATION')
 finally:os.close(fd)
def live():
 os.umask(0o077)
 # No actual market contact without new explicit recovery authorization.
 if not (R/'start-authorized.json').is_file():return G.EXIT_PERMANENT
 try:preflight()
 except Exception:return G.persist_permanent(R,'LOCAL_PREPARATION')
 T.websocket.enableTrace(False)
 return run_generation(R,SCOPE,T.connect)
if __name__=='__main__':
 try:sys.exit(live())
 except Exception:sys.exit(G.EXIT_PERMANENT)

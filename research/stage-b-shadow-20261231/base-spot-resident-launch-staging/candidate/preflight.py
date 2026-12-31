'''Read-only plan builder. No seal, mkdir, launch, network, database writes or private output.
Import prepare() only on the original host, then independently decide whether to seal.
The command-line interface emits technical readiness counts only.
'''
import os,sys,json,stat,hashlib,subprocess,sqlite3,time
from pathlib import Path
H=Path.home()
C=H/'df-fr-base-spot-observer-long-r1r2-20261231-private/observer.py'
C_SHA='515787b03b31d7ce3186843e9f9fadacb21ad28f7050d8d4966488771ca7e1e5'
W=H/'df-fr-resident-observer-wrapper-20261230-synthetic/wrapper.py'
W_SHA='c97087a4bab038c91534cf7330030ede9abb73d16bd33ecd202e334cb4e54a7a'
PY=H/'df-fr-online-durable-20261230-private/venv/bin/python'
RES=H/'df-fr-resident-observer-base-spot-r1r2-20261231-private'
UNIT='df-fr-resident-observer-base-spot-r1r2-20261231'
def ck(x,msg):
 if not x:raise ValueError(msg)
def h(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def canonical_pin(p,d):
 ck(p.is_file() and p.is_absolute() and p.resolve()==p and h(p)==d,'CODE_PIN')
def safe_missing(p):
 return not p.exists() and not p.is_symlink()
def ready_counts(db,epoch):
 ck(db.is_file() and not db.is_symlink() and stat.S_IMODE(db.stat().st_mode)==0o600,'DB_FILE')
 with sqlite3.connect(db.as_uri()+'?mode=ro',uri=True,timeout=3) as q:
  q.execute('PRAGMA query_only=ON');q.execute('BEGIN')
  ck(q.execute("SELECT COUNT(*) FROM sessions WHERE state='ACTIVE'").fetchone()==(1,) and q.execute("SELECT COUNT(*) FROM segments WHERE state='ACTIVE'").fetchone()==(1,),'ACTIVE_SCOPE')
  g,s,n,cn=q.execute("SELECT s.generation,s.segment,s.last_index,t.connected_mono FROM segments s JOIN sessions t ON t.generation=s.generation WHERE s.state='ACTIVE' AND t.state='ACTIVE'").fetchone()
  ck(epoch['start_mono_ns']<=cn<time.monotonic_ns(),'STALE_CONNECTION')
  total,complete,minidx,maxidx,maxrx=q.execute("SELECT COUNT(*),COUNT(witness_mono),MIN(record_index),MAX(record_index),MAX(received_mono) FROM observations WHERE generation=? AND segment=?",(g,s)).fetchone()
  ck(total==n and (n==0 or (minidx,maxidx)==(1,n)),'GAP')
  ck(n==0 or 0<=time.monotonic_ns()-maxrx<=120*10**9,'STALE_RECEIVE')
  q.rollback()
 return g,s,total,complete
def assemble(O,b,epoch,snap):
 g=snap['generation'];sg=snap['segment']
 ck(type(g)is int and type(sg)is int and g>0 and sg>0,'ACTIVE_SCOPE')
 ck(len(snap['rows'])==50,'PREHEAT')
 pins={str(k):v for k,v in O.PINS.items()}
 ck(str(C) not in pins and str(W) not in pins,'DUP_PIN')
 auth={'scope':'ONE_NEW_BASE_SPOT_READ_ONLY_LONG_AUTO_REFERENCE_FRESH_CUT_PILOT','observer_sha256':C_SHA,'pins':pins,'source_epoch':epoch,'source_scope':b['scope'],'source':b['source'],'generation':g,'segment':sg}
 O.validate_authorization(auth,epoch,b,g,sg,C_SHA,pins)
 manifest={'kind':'ACTUAL_FUTURE','unit':UNIT,'candidate':str(C),'pins':{**pins,str(C):C_SHA},'runtime_s':12090,'fixture_mode':None,'wrapper_sha256':W_SHA}
 ck(O.MAX_OBSERVATION_SECONDS==12060 and O.MAX_FRESH==191 and O.MAX_PENDING_WITNESS_NS==10*10**9,'RUNTIME')
 return auth,manifest
def wrapper_args(manifest_digest):
 ck(len(manifest_digest)==64 and all(x in '0123456789abcdef' for x in manifest_digest),'MANIFEST_DIGEST')
 return [str(PY),'-B',str(W),'launch',str(RES/'manifest.json'),manifest_digest]
def prepare():
 ck(os.getuid()==1000 and Path(sys.executable)==PY,'INTERPRETER')
 ck('PYTHONPATH' not in os.environ and 'PYTHONHOME' not in os.environ,'PYTHON_ENV')
 env=subprocess.check_output(['systemctl','--user','show-environment'],text=True,timeout=3)
 keys={x.split('=',1)[0] for x in env.splitlines() if '=' in x}
 ck(not keys.intersection({'PYTHONPATH','PYTHONHOME'}),'PYTHON_ENV')
 ck(all(safe_missing(C.parent/f) for f in ('authorization.json','manifest.json','native-run-private')) and safe_missing(RES),'NO_RETRY')
 q=subprocess.check_output(['systemctl','--user','show',UNIT+'.service','-p','LoadState','-p','ActiveState'],text=True,timeout=3)
 status=dict(x.split('=',1) for x in q.splitlines())
 ck(status.get('LoadState')=='not-found' and status.get('ActiveState')=='inactive','UNIT_EXISTS')
 canonical_pin(C,C_SHA);canonical_pin(W,W_SHA)
 sys.path.insert(0,str(C.parent))
 import observer as O
 ck(Path(O.__file__)==C,'IMPORTED_OBSERVER')
 for p,d in O.PINS.items():canonical_pin(p,d)
 O.build_consumer(True);src=O.source_module();b=src.source_binding();e=src.service_witness()
 deadline=time.monotonic_ns()+10**9*15
 src.guard(e,deadline)
 g,s,n,w=ready_counts(src.LANE/'live.sqlite',e)
 src.guard(e,deadline)
 if n<50 or w<n:return None,{'status':'WAIT_FRESH_MATURITY','active_rows':n,'witnessed_rows':w}
 cut=time.monotonic_ns()
 snap=src.snapshots(src.LANE/'live.sqlite',b,e,cut=cut)
 src.guard(e,deadline)
 ck((snap['generation'],snap['segment'])==(g,s),'ACTIVE_SCOPE_CHANGED')
 ck(len(snap['rows'])==50 and 0<=cut-snap['rows'][-1]['event']['received_mono_ns']<=120*10**9,'STALE_RECEIVE')
 pre,cursor=O.prepare_preheat(snap,cut)
 ck(len(pre)==49 and cursor['next_source_index']==snap['next_source_index'],'PREHEAT')
 auth,manifest=assemble(O,b,e,snap)
 src.guard(e,deadline)
 return (auth,manifest),{'status':'READY_PLAN_ONLY','active_rows_at_count':n,'witnessed_rows_at_count':w,'exposed_preheat_rows':49,'fresh_first_not_observed':True}
if __name__=='__main__':
 try:
  plan,technical=prepare()
  print(json.dumps({**technical,'authorization_created':False,'manifest_created':False,'service_started':False,'new_requests':0},sort_keys=True))
 except Exception as exc:
  allowed={'INTERPRETER','PYTHON_ENV','NO_RETRY','UNIT_EXISTS','CODE_PIN','IMPORTED_OBSERVER','DB_FILE','ACTIVE_SCOPE','STALE_CONNECTION','GAP','STALE_RECEIVE','ACTIVE_SCOPE_CHANGED','PREHEAT','DUP_PIN','RUNTIME','SOURCE_NOT_ACTIVE','SOURCE_SERVICE_IDENTITY','SOURCE_PROCESS_CHANGED','HISTORICAL_HOLD','ACTIVE_GENERATION_WITNESS_HOLD','SOURCE_SESSION','SOURCE_DB_ID','SOURCE_HOLD','IMMATURE_50'}
  reason=str(exc) if type(exc)is ValueError and str(exc) in allowed else 'UNKNOWN_PREFLIGHT'
  print(json.dumps({'status':'HOLD_PLAN_ONLY','reason_category':reason,'authorization_created':False,'manifest_created':False,'service_started':False,'new_requests':0},sort_keys=True));sys.exit(1)

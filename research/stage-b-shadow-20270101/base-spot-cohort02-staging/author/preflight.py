'''Read-only plan builder. No seal, mkdir, launch, network, database writes or private output.
Import prepare() only on the original host, then independently decide whether to seal.
The command-line interface emits technical readiness counts only.
'''
import os,sys,json,stat,hashlib,subprocess,sqlite3,time
from pathlib import Path
H=Path.home()
C=H/'df-fr-base-spot-observer-long-r1r2-cohort02-20270101-private/observer.py'
C_SHA='515787b03b31d7ce3186843e9f9fadacb21ad28f7050d8d4966488771ca7e1e5'
W=H/'df-fr-resident-observer-wrapper-20261230-synthetic/wrapper.py'
W_SHA='c97087a4bab038c91534cf7330030ede9abb73d16bd33ecd202e334cb4e54a7a'
PY=H/'df-fr-online-durable-20261230-private/venv/bin/python'
RES=H/'df-fr-resident-observer-base-spot-r1r2-cohort02-20270101-private'
UNIT='df-fr-resident-observer-base-spot-r1r2-cohort02-20270101'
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
PRIOR=H/'df-fr-base-spot-observer-long-r1r2-20261231-private'
PRIOR_RES=H/'df-fr-resident-observer-base-spot-r1r2-20261231-private'
PRIOR_COLD=H/'df-fr-base-spot-observer-long-r1r2-20261231-terminal-independent-cold/technical.json'
PRIOR_COLD_SHA='95e6c9c736a487779b39f4fe5f0f55d140e82dd238e54c3c57315a58ed0dcdac'
def private_json(p):
 ck(p.is_file() and not p.is_symlink() and stat.S_IMODE(p.stat().st_mode)==0o600 and p.stat().st_uid==os.getuid(),'PRIOR_FILE')
 return json.loads(p.read_bytes())
def prior_scope(O,src,b):
 canonical_pin(PRIOR/'observer.py',C_SHA);canonical_pin(PRIOR_COLD,PRIOR_COLD_SHA)
 cold=json.loads(PRIOR_COLD.read_bytes())
 ck(cold['status']=='PASS_INDEPENDENT_FULL_BASE_SPOT_REFERENCE_CLOSE' and cold['decision_locks']==191 and cold['matched_intervals']==189 and cold['pending_unscored']==2,'PRIOR_TERMINAL')
 run=PRIOR/'native-run-private';terminal=private_json(PRIOR_RES/'terminal.json');tech=private_json(run/'technical.json')
 ck(terminal['service_result']=='success' and terminal['exit_code_kind']=='exited' and terminal['exit_status']=='0' and terminal['started'] is True and terminal['child_final_present'] is True and terminal['child_technical_present'] is True and terminal['child_hold_present'] is False,'PRIOR_TERMINAL')
 ck(tech['status']=='PASS_BASE_SPOT_LONG_AUTONOMOUS_REFERENCE_PILOT' and tech['decision_locks']==191 and tech['paired_all_arm_prefix']==189 and tech['pending_unscored_decisions']==2 and private_json(run/'final-witness.json')=={'status':'FINAL_GUARDED_REFERENCE_PILOT'} and not (run/'terminal-hold.json').exists(),'PRIOR_TERMINAL')
 old=private_json(PRIOR/'authorization.json');marker=private_json(run/'preheat-marker.private.json')
 O.validate_authorization(old,marker['epoch'],b,old['generation'],old['segment'],C_SHA,{str(k):v for k,v in O.PINS.items()})
 ck(marker['session']=='GEN-%d-SEG-%d'%(old['generation'],old['segment']) and marker['source']==b['source'],'PRIOR_SCOPE')
 db=run/'native.sqlite'
 ck(db.is_file() and not db.is_symlink() and stat.S_IMODE(db.stat().st_mode)==0o600,'PRIOR_FILE')
 with sqlite3.connect(db.as_uri()+'?mode=ro',uri=True,timeout=3) as q:
  q.execute('PRAGMA query_only=ON')
  ck(q.execute('SELECT count(*),count(witness_done),min(i),max(i) FROM commits').fetchone()==(191,191,50,240),'PRIOR_TERMINAL')
  i,rx,w,done=q.execute('SELECT source_index,source_receive,source_witness,witness_done FROM commits ORDER BY i DESC LIMIT 1').fetchone()
  ck(type(i)is int and rx<w<done,'PRIOR_TERMINAL')
 return {'epoch':marker['epoch'],'generation':old['generation'],'segment':old['segment'],'last_source_index':i,'last_source_receive':rx,'last_source_witness':w,'last_done':done}
def verify_new_boundary(old,epoch,snap,cut):
 ck(epoch==old['epoch'] and (snap['generation'],snap['segment'])==(old['generation'],old['segment']),'PRIOR_SCOPE_CHANGED')
 tail=snap['rows'][-1]
 ck(tail['source_index']>old['last_source_index'] and tail['event']['received_mono_ns']>old['last_done'] and tail['witness']>old['last_source_witness'] and old['last_done']<cut,'PRIOR_FRONTIER')
 ck(snap['next_source_index']>old['last_source_index'],'PRIOR_FRONTIER')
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
 old=prior_scope(O,src,b)
 ck(e==old['epoch'],'PRIOR_SCOPE_CHANGED')
 deadline=time.monotonic_ns()+10**9*15
 src.guard(e,deadline)
 g,s,n,w=ready_counts(src.LANE/'live.sqlite',e)
 src.guard(e,deadline)
 if n<50 or w<n:return None,{'status':'WAIT_FRESH_MATURITY','active_rows':n,'witnessed_rows':w}
 cut=time.monotonic_ns()
 snap=src.snapshots(src.LANE/'live.sqlite',b,e,cut=cut)
 src.guard(e,deadline)
 ck((snap['generation'],snap['segment'])==(g,s),'ACTIVE_SCOPE_CHANGED')
 verify_new_boundary(old,e,snap,cut)
 ck(len(snap['rows'])==50 and 0<=cut-snap['rows'][-1]['event']['received_mono_ns']<=120*10**9,'STALE_RECEIVE')
 pre,cursor=O.prepare_preheat(snap,cut)
 ck(len(pre)==49 and cursor['next_source_index']==snap['next_source_index'],'PREHEAT')
 auth,manifest=assemble(O,b,e,snap)
 src.guard(e,deadline)
 return (auth,manifest),{'status':'READY_PLAN_ONLY','active_rows_at_count':n,'witnessed_rows_at_count':w,'exposed_preheat_rows':49,'fresh_first_not_observed':True,'prior_closed_window_preserved':True,'old_feedback_imported':False,'new_tail_after_prior_close':True}
if __name__=='__main__':
 try:
  plan,technical=prepare()
  print(json.dumps({**technical,'authorization_created':False,'manifest_created':False,'service_started':False,'new_requests':0},sort_keys=True))
 except Exception as exc:
  allowed={'INTERPRETER','PYTHON_ENV','NO_RETRY','UNIT_EXISTS','CODE_PIN','IMPORTED_OBSERVER','DB_FILE','ACTIVE_SCOPE','STALE_CONNECTION','GAP','STALE_RECEIVE','ACTIVE_SCOPE_CHANGED','PREHEAT','DUP_PIN','RUNTIME','SOURCE_NOT_ACTIVE','SOURCE_SERVICE_IDENTITY','SOURCE_PROCESS_CHANGED','HISTORICAL_HOLD','ACTIVE_GENERATION_WITNESS_HOLD','SOURCE_SESSION','SOURCE_DB_ID','SOURCE_HOLD','IMMATURE_50','PRIOR_FILE','PRIOR_TERMINAL','PRIOR_SCOPE','PRIOR_SCOPE_CHANGED','PRIOR_FRONTIER'}
  reason=str(exc) if type(exc)is ValueError and str(exc) in allowed else 'UNKNOWN_PREFLIGHT'
  print(json.dumps({'status':'HOLD_PLAN_ONLY','reason_category':reason,'authorization_created':False,'manifest_created':False,'service_started':False,'new_requests':0},sort_keys=True));sys.exit(1)

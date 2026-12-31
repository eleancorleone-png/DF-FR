"""Future-only PFR02 B actual reference observer. No operation on import.
The candidate is inert in this synthetic folder. Root must later establish an
exact separately approved private deployment and immutable run authorization.
No strategy or market-source changes; no new external request.
"""
from pathlib import Path
import os,stat,hashlib,json,time,sqlite3,contextlib,signal,copy,sys,re
import adapter,admission,diagnostics
H=Path.home();R=Path(__file__).resolve().parent
DEPLOY=H/'df-fr-pfr02-e01-b-base191-20270101-private'
RESIDENT=H/'df-fr-resident-observer-pfr02-e01-b-base191-20270101-private'
UNIT='df-fr-resident-observer-pfr02-e01-b-base191-20270101'
WRAPPER=H/'df-fr-resident-observer-wrapper-20261230-synthetic/wrapper.py'
WRAP_PIN='c97087a4bab038c91534cf7330030ede9abb73d16bd33ecd202e334cb4e54a7a'
C02=H/'df-fr-base-spot-observer-long-r1r2-cohort02-20270101-private'
C02_RESIDENT=H/'df-fr-resident-observer-base-spot-r1r2-cohort02-20270101-private'
SCOPE='ONE_NEW_BASE_SPOT_PFR02_E01_B_191_REFERENCE_ONLY'
A4_COMMIT='218a3ae77a28cbd445728f590823d607a76221c6'
A4_REPO='eleancorleone-png/DF-FR'
A4_REPO_PATH='research/pfr-e01-20270101/README.md'
A4_BLOB='2c8ad9380904af307aa063eab406401b32780efc'
A4_SHA256='3a6ea2739f5dbc004b78215aadf9a879e13e28d9cfe0b4779f101f08e3c4ec39'
def need(x,why='ACTUAL_GATE'):
 if not x:raise ValueError(why)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def private(p):
 fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
 try:
  st=os.fstat(fd);need(stat.S_ISREG(st.st_mode) and st.st_uid==os.getuid() and stat.S_IMODE(st.st_mode)==0o600 and st.st_size<=16*1024*1024,'PRIVATE_FILE')
  with os.fdopen(os.dup(fd),'rb') as f:return json.load(f)
 finally:os.close(fd)
def code_pins(o):
 need(WRAPPER.resolve()==WRAPPER and sha(WRAPPER)==WRAP_PIN,'WRAPPER_PIN')
 paths={**{str(k):v for k,v in o.PINS.items()},str(C02/'observer.py'):adapter.PIN,str(WRAPPER):WRAP_PIN}
 paths.update({str(R/n):sha(R/n) for n in ('adapter.py','admission.py','diagnostics.py','observer.py')});paths[str(R/'A4-fixed-README.md')]=A4_SHA256
 need(all(Path(k).resolve()==Path(k) and Path(k).is_file() and sha(Path(k))==v for k,v in paths.items()),'CODE_PIN')
 return paths
def a4_receipt():
 cfg=adapter.actual_reference_config()
 return {'schema':'PFR02_E01_A4_FIXED_EVIDENCE_V1','scope':adapter.A4_SCOPE,'repository':A4_REPO,
         'fixed_commit':A4_COMMIT,'repository_path':A4_REPO_PATH,'git_blob_sha1':A4_BLOB,'content_sha256':A4_SHA256,
         'quoted_traded_notional_bps':cfg['quoted_bps'],'native_l1_multipliers':cfg['fee_multiplier'],
         'original_cost_status':'ORIGINAL_MODEL_ASSUMPTION_NOT_MEASURED',
         'fee_only_status':'NOMINAL_FEE_ONLY_NOT_EXECUTION_ESTIMATE',
         'conservative_total_status':'HYPOTHETICAL_STRESS_NOT_MEASURED',
         'actual_execution_cost_status':'A3_UNKNOWN','other_100bp_stress':'NOT_ACTIVE_B_TREATMENT'}
def valid_a4(e):
 # A4 is the connector-verified exact public blob at a fixed repository
 # commit/path, not an arbitrary home file or an asserted commit shape.
 need(type(e)is dict and json.dumps(e,sort_keys=True,separators=(',',':'),allow_nan=False)==json.dumps(a4_receipt(),sort_keys=True,separators=(',',':'),allow_nan=False),'A4_RECEIPT')
 p=R/'A4-fixed-README.md';need(p.resolve()==p and p.is_file() and not p.is_symlink(),'A4_EVIDENCE_PIN')
 raw=p.read_bytes()
 need(hashlib.sha256(raw).hexdigest()==A4_SHA256 and hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==A4_BLOB,'A4_EVIDENCE_PIN')
def prior_gate():
 p=private(R/'prior-c02-approved.private.json');terminal=private(C02_RESIDENT/'terminal.json');tech=private(C02/'native-run-private/technical.json')
 need(type(p)is dict and set(p)=={'schema','scope','prior_observer_sha256','prior_terminal_sha256','prior_technical_sha256','independent_receipt_path','independent_receipt_sha256','prior_cut','c01_nonoverlap_verified'} and p['schema']=='PFR02_B_C02_PREDECESSOR_APPROVAL_V1' and p['scope']==SCOPE and p['prior_observer_sha256']==adapter.PIN and p['prior_terminal_sha256']==sha(C02_RESIDENT/'terminal.json') and p['prior_technical_sha256']==sha(C02/'native-run-private/technical.json') and p['c01_nonoverlap_verified'] is True,'PRIOR_PIN')
 need(terminal['status']=='SYSTEMD_STOP_POST_RECEIPT' and terminal['started'] is True and terminal['service_result']=='success' and terminal['exit_code_kind']=='exited' and terminal['exit_status']=='0' and terminal['child_final_present'] is True and terminal['child_technical_present'] is True and terminal['child_hold_present'] is False,'PRIOR_TERMINAL')
 need(tech==private(C02/'native-run-private/technical-candidate.json') and private(C02/'native-run-private/final-witness.json')=={'status':'FINAL_GUARDED_REFERENCE_PILOT'} and not (C02/'native-run-private/terminal-hold.json').exists(),'PRIOR_FINAL')
 for k,n in {'decision_locks':191,'settled_reference_intervals':189,'paired_all_arm_prefix':189,'pending_unscored_decisions':2,'new_ws':0,'new_get':0,'real_orders':0,'actual_fills':0}.items():need(type(tech[k])is int and tech[k]==n,'PRIOR_FULL')
 need(tech['status']=='PASS_BASE_SPOT_LONG_AUTONOMOUS_REFERENCE_PILOT' and tech['formal_qualification']=='NOT_EVALUATED','PRIOR_SCOPE')
 cut=p['prior_cut'];receipt=Path(p['independent_receipt_path'])
 need(receipt.is_absolute() and receipt.resolve()==receipt and H in receipt.parents and receipt.is_file() and sha(receipt)==p['independent_receipt_sha256'],'PRIOR_COLD_PIN')
 # Root independent normalized receipt: no market values, but exact prior
 # last source identity/generation/index/open label and verified terminal.
 cold=private(receipt)
 need(cold=={'schema':'PFR02_B_NORMALIZED_C02_COLD_V1','status':'PASS_ACTUAL_C02_COLD_REFERENCE_ONLY','prior_observer_sha256':adapter.PIN,'prior_terminal_sha256':p['prior_terminal_sha256'],'prior_technical_sha256':p['prior_technical_sha256'],'prior_cut':cut,'c01_nonoverlap_verified':True},'PRIOR_COLD_SCOPE')
 need(type(cut)is dict and set(cut)=={'independent_terminal','started_once','terminal_success','active','locks','mature','source_identity','last_source_open_ms','last_generation','last_source_index'},'PRIOR_CUT')
 return cut
def auth(o):
 need(os.getuid()==1000 and R==DEPLOY and R.resolve()==R and stat.S_IMODE(R.stat().st_mode)==0o700,'DEPLOY_DISABLED')
 a=private(R/'authorization.json')
 need(type(a)is dict and set(a)=={'scope','observer_sha256','pins','cost_config','a4_evidence','prior_proof_sha256','source_epoch','source_scope','source','generation','segment'} and a['scope']==SCOPE and a['observer_sha256']==sha(Path(__file__)) and a['pins']==code_pins(o) and a['cost_config']==adapter.actual_reference_config(),'AUTH')
 valid_a4(a['a4_evidence'])
 cut=prior_gate();need(a['prior_proof_sha256']==sha(R/'prior-c02-approved.private.json') and a['source']==cut['source_identity'],'PRIOR_AUTH')
 need(type(a['generation'])is int and a['generation']>0 and type(a['segment'])is int and a['segment']>0,'SOURCE_AUTH')
 o.verify_root(RESIDENT)
 m=private(RESIDENT/'manifest.json');sub=private(RESIDENT/'submitted.json');start=private(RESIDENT/'started.json')
 need(m=={'kind':'ACTUAL_FUTURE','unit':UNIT,'candidate':str(R/'observer.py'),'pins':a['pins'],'runtime_s':12090,'fixture_mode':None,'wrapper_sha256':WRAP_PIN},'RESIDENT_MANIFEST')
 need(not (RESIDENT/'terminal.json').exists() and sub['status']=='SUBMITTED_ONCE' and start['status']=='STARTED_ONCE' and type(sub['mono_ns'])is int and type(start['mono_ns'])is int and 0<sub['mono_ns']<start['mono_ns'],'RESIDENT_PHASE')
 return a,cut
def source_inode(p):
 st=p.lstat();need(p.resolve()==p and stat.S_ISREG(st.st_mode) and stat.S_IMODE(st.st_mode)==0o600 and st.st_uid==os.getuid(),'SOURCE_DB_ID')
 return st.st_dev,st.st_ino
def source_admission(source,b,epoch,snap,prior,cut,source_path,expected_inode):
 # Technical local source descriptor from same active generation; no raw
 # payload emitted. A racing next bar fails before preheat arming.
 need(source_inode(source_path)==expected_inode,'SOURCE_DB_ID')
 with contextlib.closing(sqlite3.connect(source_path.as_uri()+'?mode=ro',uri=True,timeout=3)) as q:
  q.execute('PRAGMA query_only=ON');q.execute('BEGIN')
  need(q.execute('SELECT scope,source,capacity FROM meta WHERE singleton=1').fetchone()==(b['scope'],b['source'],admission.SOURCE_CAPACITY),'SOURCE_DB_ID')
  rows=q.execute("SELECT s.generation,s.segment,s.last_index,t.connected_mono FROM segments s JOIN sessions t ON t.generation=s.generation WHERE s.state='ACTIVE' AND t.state='ACTIVE'").fetchall()
  need(len(rows)==1,'SOURCE_SESSION');g,sg,last,connected=rows[0]
  total=q.execute('SELECT count(*) FROM observations').fetchone()[0];q.rollback()
 need(source_inode(source_path)==expected_inode,'SOURCE_DB_ID')
 need((g,sg)==(snap['generation'],snap['segment']) and last==snap['next_source_index']-1,'SOURCE_CURSOR')
 local_epoch={'boot':epoch['boot'],'invocation':epoch['invocation'],'source_identity':b['source'],'pid':epoch['pid'],'start_mono_ns':epoch['start_mono_ns']}
 desc={'active':True,'hold':False,'boot':epoch['boot'],'invocation':epoch['invocation'],'identity':b['source'],'connected_mono_ns':connected,'total_observations':total,'generation':g,'segment':sg,'latest_source_index':last}
 meta=[{'generation':g,'segment':sg,'index':r['source_index'],'seq':r['seq'],'open_ms':r['event']['open_ms'],'received_mono_ns':r['event']['received_mono_ns'],'witness_mono_ns':r['witness']} for r in snap['rows']]
 # Pure guard verifies exact 50 wholly new preheat, source capacity, rotation.
 admission.check(prior,local_epoch,desc,meta,cut)
 need(source.service_witness()==epoch,'SOURCE_PROCESS_CHANGED')
 return connected+admission.ROTATE_S*10**9
def actual():
 o=adapter.observer();a,prior=auth(o) # all auth and predecessor before source
 model=adapter.build_actual_reference(a['cost_config']);source=o.source_module();b=source.source_binding();epoch=source.service_witness()
 need(a['source_epoch']==epoch and a['source_scope']==b['scope'] and a['source']==b['source'],'SOURCE_AUTH')
 deadline=time.monotonic_ns()+o.MAX_OBSERVATION_SECONDS*10**9
 path=source.LANE/'live.sqlite';source_id=source_inode(path)
 def guard():
  source.guard(epoch,deadline);need(source_inode(path)==source_id,'SOURCE_DB_ID')
 run=R/'native-run-private';need(not run.exists(),'NO_RETRY');run.mkdir(mode=0o700);o.sync_dir(R)
 db=run/'native.sqlite';o.init_db(db)
 signal.signal(signal.SIGALRM,source.alarm);signal.setitimer(signal.ITIMER_REAL,max(.001,(deadline-time.monotonic_ns())/1e9))
 later=0;stage='PREHEAT';wait_metrics={'pending_witness_rows_seen':0,'pending_witness_rows_resolved':0,'pending_witness_polls':0}
 try:
  guard();cut=time.monotonic_ns();snap=source.snapshots(path,b,epoch,cut=cut);guard()
  need((snap['generation'],snap['segment'])==(a['generation'],a['segment']),'SOURCE_SESSION_CHANGED')
  rotation=source_admission(source,b,epoch,snap,prior,cut,path,source_id)
  deadline=min(deadline,rotation);guard()
  preheat,snap=o.prepare_preheat(snap,cut);authority=o.durable_preheat(run,preheat,snap,cut,epoch,source.store,guard)
  fresh_cut=authority['durable_arm_completion_mono_ns'];stage='WAIT_FIRST_FRESH'
  nxt=o.wait_next(source,b,epoch,snap,fresh_cut,guard,wait_metrics);tail=nxt['rows'][0];snap=nxt
  bootstrap=o.fresh_bootstrap(preheat,tail,fresh_cut);stage='PERSIST_FIRST'
  began=time.monotonic_ns();need(began>tail['witness'],'WARMUP_AFTER_SOURCE_WITNESS');out=o.warmup(model,bootstrap);finished=time.monotonic_ns();need(finished>began,'COMPUTE_CLOCK')
  out['state']['preheat_authority']=copy.deepcopy(authority);out['receipt']['preheat_authority']=copy.deepcopy(authority);out['receipt']['observer_compute']={'start':began,'end':finished,'local_monotonic_only':True}
  o.persist(db,tail,out['state'],out['receipt'],guard)
  for _ in range(o.MAX_LATER):
   stage='WAIT_NEXT_FRESH';nxt=o.wait_next(source,b,epoch,snap,o.previous(db)[-1],guard,wait_metrics);item=nxt['rows'][0]
   stage='PERSIST_NEXT';began=time.monotonic_ns();need(began>item['witness'],'COMPUTE_AFTER_SOURCE_WITNESS');out=o.advance_next(model,db,item);finished=time.monotonic_ns();need(finished>began,'COMPUTE_CLOCK')
   out['receipt']['observer_compute']={'start':began,'end':finished,'local_monotonic_only':True}
   o.persist(db,item,out['state'],out['receipt'],guard);snap=nxt;later+=1
  stage='FINAL_GUARD';guard();source.active_segment_matches(source.LANE/'live.sqlite',snap);guard()
  rep=model.report(out['state']);need(rep['common_adaptive_mature']==189 and rep['pending']==2 and later==190,'PILOT_OUTCOME_COUNT')
  with contextlib.closing(o.connect(db,'ro')) as q:
   q.execute('BEGIN');rows=q.execute('SELECT i,source_index,source_receive,source_witness,source_seq,state,receipt,witness,witness_done FROM commits ORDER BY i LIMIT 192').fetchall();q.rollback()
  parsed=[(*x[:5],o.obj(x[5]),o.obj(x[6]),*x[7:]) for x in rows];need(len(parsed)==191,'PILOT_OUTCOME_COUNT')
  local=diagnostics.analyze(parsed);need(local['mature_common']==189 and local['pending']==2,'PILOT_OUTCOME_COUNT')
  guard();source.store(run,'diagnostics.private.json',local);guard()
  safe={'status':'PASS_PFR02_E01_B_BASE191_REFERENCE_ONLY','warmup_rows':49,'decision_locks':191,'paired_adaptive_common_mature':189,'pending_unscored':2,'cost_scenarios':3,'proposal_attempts_per_cost':78,'formal_qualification':'NOT_EVALUATED','absolute_clock':'HOLD','new_ws':0,'new_get':0,'real_orders':0,'actual_fills':0,'economic_values_output':0,'raw_market_values_output':0,'witness_wait_metrics':wait_metrics,'diagnostics_private_only':True}
  source.store(run,'technical-candidate.json',safe);guard();source.active_segment_matches(source.LANE/'live.sqlite',snap);guard();source.store(run,'technical.json',safe);guard();source.store(run,'final-witness.json',{'status':'FINAL_GUARDED_REFERENCE_PILOT'});guard();source.active_segment_matches(source.LANE/'live.sqlite',snap);guard()
  print(json.dumps(safe,sort_keys=True))
 except Exception as exc:
  safe={'status':'HOLD_PFR02_E01_B_BASE191_REFERENCE_ONLY_NO_RETRY','reason_category':o.causal_category(exc),'stage':stage,'future_source_rows_completed_before_hold':later,'partial_economic_path':'LOCAL_PREFIX_RETAINED_REQUIRES_COLD_REVIEW_NO_SPLICE','new_ws':0,'new_get':0,'real_orders':0,'economic_values_output':0,'raw_market_values_output':0}
  source.store(run,'terminal-hold.json',safe);print(json.dumps(safe,sort_keys=True));raise SystemExit(1) from None
 finally:signal.setitimer(signal.ITIMER_REAL,0)
def static_preflight():
 o=adapter.observer();pins=code_pins(o);valid_a4(a4_receipt())
 # Construct pure compute and static source verifier ONLY. Do not call its
 # source_binding, service_witness, DB, or actual observer.
 m=adapter.build_actual_reference(adapter.actual_reference_config());src=o.source_module()
 need(len(m.modules)==3 and o.MAX_REFERENCE_BARS==240 and o.MAX_FRESH==191 and o.MAX_OBSERVATION_SECONDS==12060,'STATIC')
 return {'status':'PASS_PFR02_B_STATIC_PREFLIGHT_ONLY','verified_code_pins':len(pins),'source_reads':0,'actual_requests':0,'actual_authorization':False,'real_orders':0}
if __name__=='__main__':
 os.umask(0o077)
 try:
  if sys.argv[1:]==['--static-preflight']:print(json.dumps(static_preflight(),sort_keys=True))
  else:need(sys.argv[1:]==['actual'],'MODE');actual()
 except Exception:
  print('HOLD_PFR02_B_PREFLIGHT_NO_SOURCE_REQUEST');raise SystemExit(1) from None

"""New bounded two-version forward-only economic reference consumer.
No own exchange connector. One planned independent refresh worker after
the fourth durable lock. Exact existing native cursor/checkpoint, current
version adapter and local capture chain. Failure never retries or erases
prior books; data remain private and no net/funding or actual order claim.
"""
from pathlib import Path
import hashlib,os,stat,sys,time,json,importlib.util,subprocess,types,fcntl,signal
H=Path.home();R=Path(__file__).resolve().parent
DEPLOY=H/'df-fr-um-two-version-carry-20270102-future-private-r3'
A_PATH=H/'df-fr-um-typed-quantity-carry-20270102-source-only-r1/host.py';A_PIN='d24096949240b8703efda51920e75ef960960e821aef9852520f2de398894222'
V_PATH=H/'df-fr-um-reference-rollover-seam-20270102-source-only-r1/versions.py';V_PIN='8d42118fa7c9af3549301be0b18b3fe57cf1b74a52dbf0e35649fbe9e4e35b27'
B_PATH=H/'df-fr-um-shared-b-intraday-20270102-source-only-r2/host.py';B_PIN='7663cbba8b2ae0d70067eeef248ef8233119298b5dada1d55ce735c0c11befb8'
P1=H/'df-fr-um-two-version-phase1-atomic-20270102-future-private-r3';P1_PIN='84a6582065eb6a2052f0202e8ec770db68dd91507de76df61b984bb8eda2a1bf'
P2=H/'df-fr-um-two-version-phase2-atomic-20270102-future-private-r3';P2_PIN='e94a864220d3967ab80e22a10cfcb3e2b08539307d297de423e97a961051f8e0'
M1=H/'df-fr-um-two-version-phase1-model-20270102-future-private-r3'
M2=H/'df-fr-um-two-version-phase2-model-20270102-future-private-r3'
AST=H/'df-fr-usdm-ast-compatible-env-20261229-private/venv/bin/python'
OWNER_GUARD=H/'df-fr-um-two-version-carry-20270102-source-only-r3/parent_guard.py';OWNER_GUARD_PIN='d4ebacf9670da450b15767c16205947f09240c1d9d2cd735a83d8f449823dcd6'
SCOPE='TWO_VERSION_NATIVE_CARRY_REFERENCE_ONLY_NO_NET';NS=10**9
TARGET=12;REFRESH_AFTER=4;PREP_SECONDS=50+40+45+30
# No new economic validity time. Actual permission bounded by each original
# local reference/fee lease, original source lease and prospective 12-row goal.
# 4 rows then one bounded prep worker, 8 further rows; watchdog only.
LIMIT=TARGET*60+PREP_SECONDS
BUDGET={'target_rows':TARGET,'refresh_after_locks':REFRESH_AFTER,'planned_refreshes':1,'directory_gets':1,'bapi_gets':1,'retries':0,'new_ws':0,'account_requests':0,'real_orders':0}
def need(v,r):
 if not v:raise ValueError(r)
def sha(p):
 need(p.resolve()==p and p.is_file() and not p.is_symlink(),'PIN_FILE');return hashlib.sha256(p.read_bytes()).hexdigest()
def load(p,pin,name):
 need(sha(p)==pin,'CODE_PIN');s=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(s);sys.modules[name]=m;s.loader.exec_module(m);return m
def read(p):
 need(p.resolve()==p and p.is_file() and not p.is_symlink() and p.stat().st_uid==os.getuid() and stat.S_IMODE(p.stat().st_mode)==0o600,'PRIVATE_FILE');return json.loads(p.read_bytes())
def phase_model(A,V,path,atomic,pin,d,c,pre,*,phase):
 need(sha(atomic/'orchestrate.py')==pin,'MODEL_CHAIN_PIN')
 t=read(atomic/'technical.json')
 need(t=={'scope':f'TWO_VERSION_PHASE_{phase}_FRESH_RULE_MODEL_LOCAL_CHAIN_ONLY','status':'PASS_TWO_VERSION_FRESH_MODEL_READY_ONLY','net_evaluations':0,'real_orders':0,'new_ws':0},'FRESH_MODEL_TERMINAL')
 model=read(path/'model.private.json');origin=A.R;A.R=path
 try:quantity=A.reviewed_model(d,c,pre,model,time.monotonic_ns())
 finally:A.R=origin
 for k in ('independent_directory_review_sha','independent_fee_review_sha'):
  need(sha(path/(k+'.private.json'))==model[k],'MODEL_REVIEW_PIN')
 now=time.monotonic_ns();lookup=V.lookup(A.REGISTRY,c,pre,model['fresh'],d['boot'],now)
 need(lookup['status']=='LATEST_GENERIC_REFERENCE_ONLY' and lookup['version_id']==model['version'] and lookup['actual_native_authority']=='HOLD' and lookup['account_authority']=='UNKNOWN','MODEL_LATEST')
 return model,quantity,lookup
def policy(model):
 # Same independently reviewed 1x/max-only reference as previous A,
 # except new source-only same-tier reversal and explicit rollover seam.
 return dict(model['policy'],min_open_model='DOCUMENTED_MAX_ONLY_VIRTUAL_REFERENCE_SENSITIVITY')
def context():
 A=load(A_PATH,A_PIN,'two_version_a_source');U=A.load_reader(A.SOURCE);W=A.load(A.E/'window.py',A.W_PIN,'two_version_window');V=load(V_PATH,V_PIN,'two_version_reference');B=load(B_PATH,B_PIN,'two_version_prior_a')
 d=read(A.SOURCE/'source-identity.private.json');c,pre=A.source_identity(U,d);epoch=A.current_source_guard(U,d)
 at=B.prerequisite(A,U,d,c,pre)
 # Existing B cohort may have completed or stopped; never inherit its book.
 old_b=B.DEPLOY/'consumer-terminal.json';b=read(old_b)
 need(b['scope']==B.SCOPE and b['status'] in ('PASS_B_BOUNDED_FLAT_REFERENCE_ONLY','HOLD_B_INCOMPLETE_REFERENCE','HOLD_B_WINDOW_UNRESOLVED_EXPOSURE') and type(b['durable_consumer_locks']) is int and 0<=b['durable_consumer_locks']<=B.TARGET and b['actual_requests']==b['real_orders']==b['net_evaluations']==0,'PRIOR_B_SEALED')
 model,qty,lookup=phase_model(A,V,M1,P1,P1_PIN,d,c,pre,phase=1)
 now=time.monotonic_ns()
 need(lookup['model_use_until_ns']>now+(REFRESH_AFTER*60+PREP_SECONDS)*NS and d['lease_end_ns']>now+LIMIT*NS,'FIRST_REFERENCE_RUNWAY')
 need(sha(P2/'orchestrate.py')==P2_PIN,'PLANNED_REFRESH_PIN')
 ident={'scope':SCOPE,'entry_sha256':sha(Path(__file__)),'version_adapter_sha256':V_PIN,'source_host_sha256':A_PIN,'first_chain_sha256':P1_PIN,'refresh_entry_sha256':P2_PIN,'source_namespace':d['namespace'],'source_epoch':epoch,'source_prelock_sha256':pre,'prior_a_carry_terminal_sha256':at,'prior_b_terminal_sha256':sha(old_b),'first_model_sha256':sha(M1/'model.private.json'),'first_version_id':model['version'],'first_chain_terminal_sha256':sha(P1/'technical.json'),'budget':BUDGET}
 return ident,A,U,W,V,d,c,pre,model,qty,lookup
def authorize(ident,now,expires):return {**ident,'created_mono_ns':now,'expires_mono_ns':expires}
def trial(a,W):return W.digest({'scope':SCOPE,'authorization':a})
def actual():
 if R!=DEPLOY:return 78
 os.umask(0o077);G=load(OWNER_GUARD,OWNER_GUARD_PIN,'native_refresh_custody');ident,A,U,W,V,d,c,pre,model,qty,lookup=context();O=A.old_checkpoint();O.verify_root(R)
 ap=R/'authorized.private.json';a=read(ap);ar=A.raw(ap);now=time.monotonic_ns()
 need(type(a['created_mono_ns']) is int and type(a['expires_mono_ns']) is int and a['created_mono_ns']<=now<a['expires_mono_ns']<=a['created_mono_ns']+120*NS and a==authorize(ident,a['created_mono_ns'],a['expires_mono_ns']),'AUTH_BIND')
 need(not any(os.path.lexists(R/x) for x in ('consumer-reserved.json','consumer.sqlite','consumer-terminal.json','consumer.lock','refresh-reserved.private.json','refresh-stop.private.json')),'NEW_CONSUMER_ONLY')
 fd=os.open(R/'consumer.lock',os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
 proc=None;session_owner=None;status='HOLD_TWO_VERSION_INCOMPLETE';n=0;switches=0;refresh_started=False
 try:
  fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB);A.marker(R/'consumer-reserved.json',{'scope':SCOPE,'trial_id':trial(a,W),'budget':BUDGET},O)
  tid=trial(a,W);route=types.SimpleNamespace(market_key=('UM',d['symbol']),symbol=d['symbol'],stream=d['symbol'].lower()+'@kline_1m',source=d['source'])
  def bind(m,q,handoff=None):
   return V.bind_latest_host(A.REGISTRY,route,c,pre,m['fresh'],d['boot'],A.CLOCK,time.monotonic_ns(),policy(m),m['manual_rule'],m['manual_sha'],quantity_config=q,window_id=tid,experiment_mode='A_1X',handoff=handoff)
  cb,proof=bind(model,qty);need(proof['bound_reference_version_id']==ident['first_version_id'],'FIRST_VERSION_BIND')
  db=R/'consumer.sqlite';O.init_db(db);deadline=time.monotonic_ns()+LIMIT*NS;cursor=U.open_cursor(d,time.monotonic_ns(),d['boot']);prior=pc=None;path=M1;refsha=ident['first_model_sha256']
  def base_guard():
   need(A.raw(ap)==ar and read(A.SOURCE/'source-identity.private.json')==d and A.boot()==d['boot'] and time.monotonic_ns()<min(deadline,d['lease_end_ns']),'SCOPE_CHANGED')
   A.current_source_guard(U,d,a['source_epoch'])
  def start_refresh():
   # Exact one exclusive runtime reservation bound to current durable lock
   # and its original native state/receipt, before any worker request.
   last=O.previous(db);need(n==REFRESH_AFTER and last[1]==pc['source_index'] and last[-1]==pc['durable_witness_ns'] and W.digest(O.obj(last[5]))==pc['state_digest'],'REFRESH_DURABLE_PREDECESSOR')
   marker={'scope':'ONE_PLANNED_ADJACENT_REFRESH_AFTER_DURABLE_LOCK','parent_authorization_sha256':sha(ap),'source_epoch':a['source_epoch'],'locks':n,'prior_commit':pc,'prior_receipt_digest':W.digest(O.obj(last[6])),'old_version_id':proof['bound_reference_version_id'],'owner':G.own(fd,min(deadline,d['lease_end_ns']),d['boot'])}
   A.marker(R/'refresh-reserved.private.json',marker,O)
   C=load(P2/'orchestrate.py',P2_PIN,'two_version_refresh');P=C.load(C.PIPE/'pipeline.py',C.PP,'two_version_refresh_pipeline');ex=C.expected(P);t=time.monotonic_ns()
   C.write(P2/'authorized.private.json',C.authorization(ex,t,t+120*NS))
   return subprocess.Popen([str(AST),'-B',str(P2/'orchestrate.py'),'actual'],cwd=str(P2),stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,start_new_session=True)
  while n<TARGET:
   base_guard();need(time.monotonic_ns()<=proof['local_use_until_ns'],'CURRENT_REFERENCE_EXPIRED')
   if proc is not None and proc.poll() not in (None,0):raise ValueError('REFRESH_FAILED_NO_RETRY')
   result=U.read_next(d,cursor,time.monotonic_ns(),d['boot'])
   if result is None:time.sleep(.2);continue
   e=result['event'];row=O.previous(db);item={'event':e,'source_index':e['record_index'],'seq':result['cursor']['last_seq'],'witness':result['witness_mono_ns']}
   O.check_source_step(item,row,initial=prior is None)
   def no_backlog():
    base_guard();x=U.open_cursor(d,time.monotonic_ns(),d['boot'])
    need(x['generation']==a['source_epoch']['generation'] and x['segment']==a['source_epoch']['segment'] and x['last_index']==e['record_index'] and x['last_seq']==item['seq'],'SOURCE_BACKLOG_OR_NEW_GAP')
   def current_head():
    z=V.chain(A.REGISTRY);need(z,'NO_REFERENCE_HEAD');return z[-1]
   head=current_head()
   if head['version_id']!=proof['bound_reference_version_id']:
    need(refresh_started and switches==0 and head['previous_id']==proof['bound_reference_version_id'] and head['registered_cut_ns']<e['received_mono_ns'],'ADJACENT_REFRESH_NOT_BEFORE_RECEIVE')
    # Review may finish shortly after receipt; no subsequent RX may
    # occur before decision witness and no old lease expiry allowed.
    while proc.poll() is None:
     no_backlog();need(time.monotonic_ns()<proof['local_use_until_ns'],'OVERLAP_EXPIRED');time.sleep(.1)
    need(proc.returncode==0,'REFRESH_FAILED_NO_RETRY')
    m2,q2,z2=phase_model(A,V,M2,P2,P2_PIN,d,c,pre,phase=2);need(z2['version_id']==head['version_id'],'REFRESH_HEAD_CHANGED')
    h=V.handoff_evidence(O,db,prior,pc,d,result,time.monotonic_ns())
    cb2,p2=bind(m2,q2,handoff=h)
    cut=time.monotonic_ns();need(p2['rollover_minimum_decision_cut_ns']<=cut<=p2['rollover_use_until_ns'],'ROLLOVER_DECISION_OVERLAP')
    z=W.advance_reference_only(cb2,tid,prior,d,result,cut,pc);r=z['receipt'];need(r.get('reference_rollover',{}).get('state_migrated') is True,'EXPLICIT_HANDOFF_RECEIPT')
    commit_proof=p2;commit_path=M2;commit_sha=sha(M2/'model.private.json')
    handoff_until=p2['rollover_use_until_ns']
    changing=True
   else:
    cut=time.monotonic_ns();z=W.advance_reference_only(cb,tid,prior,d,result,cut,pc);r=z['receipt'];commit_proof=proof;commit_path=path;commit_sha=refsha;handoff_until=proof['local_use_until_ns'];changing=False
   need(r.get('net') is None and r.get('real_orders')==r.get('actual_fills')==0 and r.get('funding_status')=='UNKNOWN_NOT_ZERO','REFERENCE_SCOPE')
   def guard():
    no_backlog();now=time.monotonic_ns();need(now<=min(commit_proof['local_use_until_ns'],handoff_until) and V.bound_status(A.REGISTRY,commit_proof['bound_reference_version_id'],d['boot'],now)=='BOUND_REFERENCE_CURRENT_LOCAL_MODEL_LEASE_ONLY' and sha(commit_path/'model.private.json')==commit_sha,'COMMIT_REFERENCE_CUSTODY')
    # All original source/model proof files remain pinned by independent evidence.
    model_now=read(commit_path/'model.private.json')
    need(all(sha(commit_path/(k+'.private.json'))==model_now[k] for k in ('independent_directory_review_sha','independent_fee_review_sha')),'COMMIT_REVIEW_CUSTODY')
   with G.registry_shared(A.REGISTRY):
    # Writer lock SH spans decision row and both durable witness writes.
    # Phase2 append uses the same lock EX; never commit old after append.
    guard();done=O.persist(db,item,z['state'],r,check=guard)
   prior=z['state'];pc={'window_id':tid,'source_index':e['record_index'],'state_digest':W.digest(prior),'durable_witness_ns':done};cursor=U.advance_after_lock(result,done);n+=1
   if changing:cb,proof,path,refsha=cb2,p2,M2,commit_sha;switches+=1
   if n==REFRESH_AFTER:
    need(not refresh_started and proc is None,'REFRESH_ONCE');proc=start_refresh();session_owner=G.session_owner(proc.pid);refresh_started=True
  if n==TARGET and switches==1 and proc is not None and proc.poll()==0:status='PASS_TWO_VERSION_CONTINUOUS_REFERENCE_ONLY'
 except Exception:
  # Keep original native partial prefix and any unresolved book. Never
  # restart, repeat worker, re-age reference or fabricate final close.
  pass
 finally:
  # Cancel future stages before joining the exact planned child. If a
  # GET was already in progress, its attempt receipt remains unknown;
  # no retry. Shared registry lock excludes any in-flight append while
  # sealing; append also checks parent stop under EX.
  try:
   # Linearize cancellation against the same registry EX append. If
   # an append is already in flight, allow it to finish before stop.
   # Do not hold SH while waiting for worker/session exit.
   append_present=None
   with G.registry_shared(A.REGISTRY,timeout_s=45):
    try:
     z=V.chain(A.REGISTRY);need(z,'REFRESH_STOP_HEAD')
     phase2_snapshot=H/'df-fr-um-two-version-phase2-preflight-20270102-future-private-r3/generic-snapshot.private.json'
     matches=[v for v in z if v.get('snapshot_path')==str(phase2_snapshot)]
     need(len(matches)<=1,'REFRESH_APPEND_MULTIPLE')
     append_present=bool(matches)
     if matches:
      mv=matches[0];need(mv['previous_id']==ident['first_version_id'],'REFRESH_APPEND_NOT_ADJACENT')
      V.immutable_snapshot(phase2_snapshot,mv['snapshot_sha256'])
     if status.startswith('PASS_'):need(append_present and z[-1]['version_id']==proof['bound_reference_version_id'],'TERMINAL_REFRESH_HEAD')
    except Exception:append_present=None;status='HOLD_TWO_VERSION_TERMINAL_REGISTRY_CUSTODY'
    A.marker(R/'refresh-stop.private.json',{'scope':SCOPE,'stop_requested':True,'refresh_append_verified_present':append_present},O)
   if proc is not None:
    need(session_owner is not None,'REFRESH_SESSION_PROOF_MISSING')
    G.stop_session(session_owner,proc)
    need(proc.poll() is not None and not G.session_members(session_owner),'REFRESH_SESSION_NOT_STOPPED')
   out={'scope':SCOPE,'status':status,'durable_consumer_locks':n,'explicit_version_handoffs':switches,'planned_refresh_started':refresh_started,'refresh_joined_before_terminal':True,'refresh_owned_session_stopped':True,'refresh_append_verified_present':append_present,'real_orders':0,'net_evaluations':0,'funding_status':'UNKNOWN_NOT_ZERO','raw_values_output':0,'economic_values_output':0}
   with G.registry_shared(A.REGISTRY,timeout_s=2):
    # Worker cannot append after stop marker even if an unknown outside
    # actor acts. Never overwrite the old native economic prefix.
    need(proc is None or proc.poll() is not None and not G.session_members(session_owner),'REFRESH_SESSION_NOT_STOPPED')
    A.marker(R/'consumer-terminal.json',out,O)
   print(json.dumps(out,sort_keys=True))
  finally:os.close(fd)
 return 0 if status.startswith('PASS_') else 78
def stage():
 need(R!=DEPLOY and not os.path.lexists(DEPLOY),'STAGE_NEW_ONLY');os.umask(0o077);DEPLOY.mkdir(mode=0o700)
 with os.fdopen(os.open(DEPLOY/'host.py',os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600),'wb') as f:f.write(Path(__file__).read_bytes());f.flush();os.fsync(f.fileno())
 print(json.dumps({'scope':SCOPE,'status':'PASS_PRESTAGED_SOURCE_ONLY','actual_requests':0,'real_orders':0},sort_keys=True))
if __name__=='__main__':
 try:
  if sys.argv[1:]==['stage']:stage();raise SystemExit(0)
  raise SystemExit(actual() if sys.argv[1:]==['actual'] else 78)
 except Exception:
  print(json.dumps({'scope':SCOPE,'status':'HOLD_TWO_VERSION_PRECONDITION','real_orders':0,'net_evaluations':0,'raw_values_output':0,'economic_values_output':0},sort_keys=True));raise SystemExit(78)

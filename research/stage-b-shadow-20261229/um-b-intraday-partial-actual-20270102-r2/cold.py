
import pathlib,sqlite3,json,hashlib,time,os,stat,importlib.util,sys,types,copy
from fractions import Fraction as Q
H=pathlib.Path.home()
B=H/'df-fr-um-shared-b-intraday-20270102-future-private-r2';AT=H/'df-fr-um-shared-b-atomic-20270102-future-private-r1'
HP='7663cbba8b2ae0d70067eeef248ef8233119298b5dada1d55ce735c0c11befb8';AP='2031f75ca3e7277cc6269998ee383491edf02b9e978f1b114f09c19c711cf019'
def ck(v):
 if not v:raise ValueError('HOLD')
def raw(p):
 st=p.lstat();ck(p.resolve()==p and stat.S_ISREG(st.st_mode) and st.st_uid==os.getuid() and stat.S_IMODE(st.st_mode)==0o600 and 0<st.st_size<=32*1024*1024);return p.read_bytes()
def obj(p):return json.loads(raw(p))
def sha(p):return hashlib.sha256(raw(p)).hexdigest()
def snap(p,sql,args=()):
 st=p.lstat();ck(p.resolve()==p and stat.S_ISREG(st.st_mode) and st.st_uid==os.getuid() and stat.S_IMODE(st.st_mode)==0o600)
 q=sqlite3.connect(p.as_uri()+'?mode=ro',uri=True,timeout=.1,isolation_level=None);end=time.monotonic()+1
 try:
  q.set_progress_handler(lambda:int(time.monotonic()>end),1000);q.execute('PRAGMA trusted_schema=OFF');q.execute('PRAGMA query_only=ON');q.execute('BEGIN')
  return tuple(q.execute(sql,args))
 finally:
  try:q.rollback()
  finally:q.close()
def run():
 if not ((B/'consumer-terminal.json').is_file() and (AT/'technical.json').is_file()):
  print('{"status":"WAIT_TERMINAL","private_values_output":0}');return 78
 stage='TERMINAL'
 try:
  ck(sha(AT/'orchestrate.py')==AP and sha(B/'host.py')==HP)
  at=obj(AT/'technical.json');t=obj(B/'consumer-terminal.json')
  if at.get('status')!='HOLD_B_CHAIN_NO_RETRY' or at.get('stage')!='B_INTRADAY_HOST' or t.get('status')!='HOLD_B_INCOMPLETE_REFERENCE':
   print('{"status":"HOLD_INCOMPLETE_TERMINAL_PRESERVED","private_values_output":0}');return 78
  ck(t['durable_consumer_locks']==4 and at['real_orders']==at['net_evaluations']==at['new_ws']==t['real_orders']==t['net_evaluations']==t['new_ws']==t['actual_requests']==t['raw_values_output']==t['economic_values_output']==0 and t['funding_status']=='UNKNOWN_NOT_ZERO')
  stage='IDENTITY';sp=importlib.util.spec_from_file_location('cold_b_host',B/'host.py');T=importlib.util.module_from_spec(sp);sys.modules[sp.name]=T;sp.loader.exec_module(T)
  A=T.load_A();W=A.load(A.E/'window.py',A.W_PIN,'cold_b_window');V=A.load(A.MIN_VARIANT/'versions.py',A.V_PIN,'cold_b_versions');M=A.load(T.RESOLVER,T.RESOLVER_PIN,'cold_b_resolver');O=A.old_checkpoint()
  a=obj(B/'authorized.private.json');model=obj(T.FRESH_MODEL/'model.private.json');d=obj(A.SOURCE/'source-identity.private.json');pr=raw(A.DIR/'batch-prelock.private.json');c=json.loads(pr)['configs'][0];pre=hashlib.sha256(pr).hexdigest();p=obj(B/'window-plan.private.json');pw=obj(B/'window-witness.private.json');ck(W.validate(p) is None)
  ck(a['scope']==T.SCOPE==t['scope'] and a['entry_sha256']==HP and a['model_sha256']==sha(T.FRESH_MODEL/'model.private.json') and a['model_version']==model['version'] and a['resolver_sha256']==T.RESOLVER_PIN and a['prior_a_terminal_sha256']==T.prerequisite(A,None,d,c,pre))
  ck(a['policy']==dict(T.policy_of(model),min_open_model=V.A.MAX_ONLY) and p['mode']=='B_INTRADAY_LEVERAGE' and p['source_scope']==d['namespace'] and pw['window_id']==p['window_id'] and pw['proof']==a['mark_epoch'] and a['created_mono_ns']<=p['plan_lock_ns']<pw['durable_witness_ns'])
  ck(obj(B/'consumer-reserved.json')=={'scope':T.SCOPE,'actual_requests':0,'retries':0})
  ck(a['mark_epoch']['mark_namespace']==p['anchor']['source_scope'] and a['mark_epoch']['successor_namespace']==d['namespace'])
  ma=obj(M.MARK/'mark-authorized.private.json');md=obj(M.MARK/'mark-identity.private.json');ck(md['mark_namespace']==a['mark_epoch']['mark_namespace'] and sha(M.MARK/'mark-identity.private.json')==a['mark_epoch']['mark_identity_sha'])
  stage='BOUNDED_SNAPSHOT';rows=snap(B/'consumer.sqlite','SELECT i,source_index,source_receive,source_witness,source_seq,state,receipt,witness,witness_done FROM commits ORDER BY i');ck(len(rows)==4 and snap(B/'consumer.sqlite','PRAGMA quick_check')==(('ok',),))
  source=snap(A.SOURCE/'live.sqlite',"SELECT seq,generation,segment,record_index,open_ms,event_ms,received_mono,witness_mono,json_extract(CAST(bar AS TEXT),'$.o'),json_extract(CAST(bar AS TEXT),'$.c') FROM observations WHERE seq IN (?,?,?,?) ORDER BY seq",tuple(r[4] for r in rows));ck(len(source)==4)
  stage='ASOF_MODEL';first=rows[0][2];cut0=p['plan_lock_ns'];orig=A.R;A.R=T.FRESH_MODEL
  try:current=A.reviewed_model(d,c,pre,model,cut0)
  finally:A.R=orig
  for n in ('independent_directory_review_sha','independent_fee_review_sha'):ck(sha(T.FRESH_MODEL/(n+'.private.json'))==model[n])
  ck(model['manual_rule']['terms']['standard']['USDT']=={'maker':'1/5000','taker':'1/2000'} and model['policy']['fixed_fee_reference']=='1/2000')
  route=types.SimpleNamespace(market_key=('UM',d['symbol']),symbol=d['symbol'],stream=d['symbol'].lower()+'@kline_1m',source=d['source'])
  V.time=types.SimpleNamespace(monotonic_ns=lambda:next(ticks));ticks=iter(range(cut0+1,cut0+9))
  cb,ref=V.bind_latest_host(A.REGISTRY,route,c,pre,model['fresh'],d['boot'],A.CLOCK,cut0,a['policy'],model['manual_rule'],model['manual_sha'],quantity_config=current,window_id=p['window_id'],experiment_mode='B_INTRADAY_LEVERAGE')
  ck(ref['actual_native_authority']=='HOLD' and ref['account_authority']=='UNKNOWN' and ref['bound_reference_version_id']==model['version'] and rows[-1][-1]<=min(ref['local_use_until_ns'],model['fresh']['valid_until_ns'],ma['expires_mono_ns']))
  stage='REPLAY';prior=pc=prev=previous=None;n=exact=0;stats={'rule_locks':0,'partial_components':0,'nonzero_locks':0,'positive_fee_rows':0,'nonzero_gross_rows':0,'carried_formula_rows':0,'refusal_rows':0,'flat_final':False};bids=set()
  for r,z in zip(rows,source):
   i,si,rx,wit,seq,sb,rb,wi,done=r;ss,g,seg,ri,op,ev,srx,sw,opx,cpx=z
   old=json.loads(sb);receipt=json.loads(rb);econ=receipt['economic'];state=old['economic'];cut=old['window']['decision_cut_ns'];marker=receipt['mark_schedule_proof'];proof=receipt['mark_compatibility']
   ck((seq,si,rx,wit)==(ss,ri,srx,sw) and i==si and pw['durable_witness_ns']<rx<wit<cut<wi<done and g==a['source_epoch']['generation'] and seg==a['source_epoch']['segment'])
   if prev:ck(i==prev[0]+1 and seq==prev[1]+1 and op==prev[2]+60000 and prev[3]<rx)
   ck(T.stable_identity(proof)==a['mark_epoch'] and marker['source_scope']==md['mark_namespace'] and proof['checked_ns']<cut and receipt['window']==old['window'] and receipt['funding_status']=='UNKNOWN_NOT_ZERO' and receipt['net'] is None and econ['net'] is None and econ['real_orders']==econ['actual_fills']==0)
   mg,ms=proof['mark_generation'],proof['mark_segment'];mm=snap(M.MARK/'lane-000/events.sqlite','SELECT seq,event_ms,g,segment,received_mono,witness_mono,next_funding_ms,schedule_pre_event FROM observations WHERE g=? AND segment=? AND event_ms BETWEEN ? AND ? AND witness_mono<=? ORDER BY seq LIMIT 1025',(mg,ms,p['anchor']['event_ms'],ev,marker['witness_ns']))
   f={'symbol':marker['symbol'],'clock':marker['clock'],'boot':marker['boot'],'generation':mg,'segment':ms,'event_ms':marker['event_ms'],'next_funding_ms':marker['boundary_ms'],'witness_mono_ns':marker['witness_ns']}
   ck(T.checked_rows(list(mm),f,proof,p['anchor'],ev,cut)==marker)
   ck(state['bound_reference_version_id']==econ['bound_reference_version_id']==model['version']);bid=state['generic_reference_binding_id'];ck(type(bid)is str and len(bid)==64 and econ['generic_reference_binding_id']==bid);bids.add(bid)
   for lock in econ['virtual_rule_locks'].values():stats['rule_locks']+=1;stats['nonzero_locks']+=int(Q(lock['quantity'])!=0)
   stats['refusal_rows']+=len(econ['virtual_rule_refusals'])
   for k,x in econ['partial_components'].items():
    ck(Q(x['modeled_fee_component_interval'])==abs(Q(x['modeled_executed_delta']))*Q(x['reference_price'])/2000 and x['funding'] is None and x['net'] is None and x['actual_execution_price'] is None)
    stats['partial_components']+=1;stats['positive_fee_rows']+=int(Q(x['modeled_fee_component_interval'])>0);stats['nonzero_gross_rows']+=int(Q(x['gross_price_component_interval'])!=0)
    if previous is not None and k in previous['component_books'] and previous['pending'] is not None:
     qty=Q(previous['component_books'][k]['quantity']);ck(Q(x['gross_price_component_interval'])==qty*(Q(x['reference_price'])-Q(previous['pending']['reference_close'])));stats['carried_formula_rows']+=int(qty!=0)
   e={'session_id':f'GEN-{g}-SEG-{seg}','record_index':i,'received_mono_ns':rx,'open_ms':op,'event_ms':ev,'open':opx,'close':cpx};res={'event':e,'witness_mono_ns':wit,'cursor':{'namespace':d['namespace'],'generation':g,'segment':seg,'last_index':i,'last_seq':seq,'last_open_ms':op,'last_witness_ns':wit,'not_before_ns':cut,'pending':True}}
   out=W.advance_shared(cb,p,prior,d,res,marker,cut,pc);exs=copy.deepcopy(out['state']);exr=copy.deepcopy(receipt);exr['economic']=copy.deepcopy(out['receipt']);exr['window']=exs['window'];exact+=int(O.canon(exs)==sb and O.canon(exr)==rb)
   exs['economic']['generic_reference_binding_id']=bid;exr['economic']['generic_reference_binding_id']=bid
   ck(O.canon(exs)==sb and O.canon(exr)==rb);n+=1;prior=out['state'];pc={'window_id':p['window_id'],'source_index':i,'state_digest':W.digest(prior),'durable_witness_ns':done};prev=(i,seq,op,done);previous=state
  ck(n==4 and len(bids)==1 and prev[-1]-pw['durable_witness_ns']<=480*10**9 and old['window']['phase']=='NORMAL')
  stats['flat_final']=state['status']=='WINDOW_FLAT_REFERENCE_CLOSED' and state['pending'] is None and not state['held'] and all(Q(x['quantity'])==Q(x['reserve'])==0 for x in state['component_books'].values());ck(not stats['flat_final']);stats['held_final']=len(state['held']);stats['nonzero_final_books']=sum(Q(x['quantity'])!=0 for x in state['component_books'].values());stats['pending_final']=state['pending'] is not None
  print(json.dumps({'status':'PASS_B_PARTIAL_PREFIX_LOCAL_COLD','locks':n,'mark_schedule_causal':n,'normalized_replay':n,'strict_byte_exact':exact,'stats':stats,'funding':'UNKNOWN_NOT_ZERO','net_evaluations':0,'network':0,'real_orders':0,'private_values_output':0},sort_keys=True));return 0
 except Exception:
  print(json.dumps({'status':'HOLD_B_PARTIAL_PREFIX_LOCAL_COLD','stage':stage,'private_values_output':0},sort_keys=True));return 78
if __name__=='__main__':raise SystemExit(run() if sys.argv[1:]==['--approved-terminal-cold-only'] else 78)

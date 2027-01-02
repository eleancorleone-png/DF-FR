"""Independent local-only paired typed quantity carry terminal cold replay; no network or start."""
import pathlib,sqlite3,json,hashlib,time,os,stat,importlib.util,sys,types,copy
from fractions import Fraction as Q
HOM=pathlib.Path.home();A=HOM/'df-fr-um-typed-quantity-carry-20270102-future-private-r1';S=HOM/'df-fr-um-shared-resident-successor-20270102-future-private-r4';D=HOM/'df-fr-market-scale-um-shared-resident-directory-20270102-private-r3';HOST_PIN='d24096949240b8703efda51920e75ef960960e821aef9852520f2de398894222'
AT=HOM/'df-fr-um-typed-quantity-carry-atomic-20270102-future-private-r1';AT_PIN='264def4f9d28b8c74f109cb47969a7cc65eef60f417250b5e1c70c5024d7e843'
REASONS=set('HOLD_REPORTED_MIN_OPEN_VIRTUAL_REFERENCE HOLD_UNKNOWN_NATIVE_BRACKET_BOUNDARY HOLD_OPEN_POSITION_RULE_PROFILE_TRANSITION HOLD_OPEN_POSITION_TRANSITION_RECONCILIATION VIRTUAL_OUTSIDE_DECLARED_TIER_COVERAGE VIRTUAL_ROUNDING_TIER_SHIFT VIRTUAL_HOLD_OR_OUTSIDE VIRTUAL_POLICY_CAP VIRTUAL_TIER_MAX_INITIAL_LEVERAGE VIRTUAL_INITIAL_CAPACITY VIRTUAL_MAINTENANCE_OR_FEE_CAPACITY NO_VIRTUAL_FEASIBLE_LEVERAGE REFUSED_SYNTHETIC_MARGIN_CAPACITY HOLD_MAINTENANCE_OR_BANKRUPTCY_NO_LIQUIDATION HOLD_MARK_EXPOSURE_OR_TIER_LIMIT HOLD_TIER_COVERAGE HOLD_INITIAL_MARGIN HOLD_FUNDING_CASH_CAPACITY HOLD_SIZE_CAP HOLD_SIZING_EQUITY RISK_CAP MODEL_MARGIN TIER_COVERAGE ORDER_QTY_FILTER MIN_NOTIONAL HOLD_QUANTITY_REFERENCE_DOMAIN'.split())
def ck(v):
 if not v:raise ValueError('HOLD')
def raw(p):
 st=p.lstat();ck(p.resolve()==p and stat.S_ISREG(st.st_mode) and st.st_uid==os.getuid() and stat.S_IMODE(st.st_mode)==0o600 and 0<st.st_size<=32*1024*1024);return p.read_bytes()
def obj(p):return json.loads(raw(p))
def sha(p):return hashlib.sha256(raw(p)).hexdigest()
def snap(p,sql,args=()):
 st=p.lstat();ck(p.resolve()==p and stat.S_ISREG(st.st_mode) and st.st_uid==os.getuid() and stat.S_IMODE(st.st_mode)==0o600);q=sqlite3.connect(p.as_uri()+'?mode=ro',uri=True,timeout=.1,isolation_level=None);end=time.monotonic()+1
 try:
  q.set_progress_handler(lambda:int(time.monotonic()>end),1000);q.execute('PRAGMA trusted_schema=OFF');q.execute('PRAGMA query_only=ON');q.execute('BEGIN');return tuple(q.execute(sql,args))
 finally:
  try:q.rollback()
  finally:q.close()
def run():
 if not ((A/'consumer-terminal.json').is_file() and (AT/'technical.json').is_file()):print(json.dumps({'status':'WAIT_TERMINAL','private_values_output':0}));return 78
 stage='TERMINAL'
 try:
  ck(sha(AT/'orchestrate.py')==AT_PIN);at=obj(AT/'technical.json');ck(at=={'scope':'A_TYPED_QUANTITY_CARRY_PAIRED_FRESH_RULE_LOCAL_CHAIN_NO_NET','status':'PASS_A_TYPED_QUANTITY_CARRY_PAIRED_REFERENCE_ONLY','durable_consumer_locks':7,'net_evaluations':0,'real_orders':0,'new_ws':0});term=obj(A/'consumer-terminal.json')
  if term.get('status')!='PASS_A_BOUNDED_REFERENCE_ONLY' or term.get('durable_consumer_locks')!=7:print(json.dumps({'status':'HOLD_INCOMPLETE_TERMINAL','private_values_output':0}));return 78
  ck(term['mode']=='A_1X_REPORTED_MIN_VS_MAX_ONLY_TYPED_QUANTITY_CARRY_REFERENCE' and term['actual_requests']==term['real_orders']==term['net_evaluations']==term['raw_values_output']==term['economic_values_output']==0 and term['funding_status']=='UNKNOWN_NOT_ZERO')
  stage='PINS_AND_IDENTITY';p=A/'host.py';ck(sha(p)==HOST_PIN);sp=importlib.util.spec_from_file_location('cold_min_pair_host',p);H=importlib.util.module_from_spec(sp);sys.modules[sp.name]=H;sp.loader.exec_module(H);I=H.load(H.E/'intent.py',H.I_PIN,'cold_min_pair_intent');W=H.load(H.E/'window.py',H.W_PIN,'cold_min_pair_window');V=H.load(H.MIN_VARIANT/'versions.py',H.V_PIN,'cold_min_pair_versions');O=H.old_checkpoint()
  a=obj(A/'authorized.private.json');model=obj(A/'model.private.json');d=obj(S/'source-identity.private.json');pr=raw(D/'batch-prelock.private.json');c=json.loads(pr)['configs'][0];pre=hashlib.sha256(pr).hexdigest();reserve=obj(A/'consumer-reserved.json');ck(reserve=={'scope':H.SCOPE,'mode':a['mode'],'actual_requests':0,'retries':0} and a['scope']==H.SCOPE and a['entry_sha256']==HOST_PIN and a['model_proof_sha256']==sha(A/'model.private.json') and a['source_namespace']==d['namespace'] and a['source_market_id']==c['market_id'] and a['source_route']==c['source']==d['source'] and a['source_prelock_sha256']==pre and H.lineage(d)[2]==a['source_lineage_sha256'] and H.prior_intent(d,c,pre)==model['intent_terminal_sha']);ck(H.prior_gross(d,c,pre)==a['prior_gross_terminal_sha256'])
  ck(H.trial_identity(d,c,pre,a['model_proof_sha256'],a['mode'],a['created_mono_ns'],a['expires_mono_ns'],a['source_epoch'])==a['trial_id']);ck(d['db_identity']==[(S/'live.sqlite').stat().st_dev,(S/'live.sqlite').stat().st_ino] and d['db_identity']!=[(A/'consumer.sqlite').stat().st_dev,(A/'consumer.sqlite').stat().st_ino]);ck(H.lineage(d)[0]['old_ledger_reused'] is False and H.lineage(d)[0]['cross_gap_economics'] is False)
  stage='BOUNDED_SNAPSHOT';rows=snap(A/'consumer.sqlite','SELECT i,source_index,source_receive,source_witness,source_seq,state,receipt,witness,witness_done FROM commits ORDER BY i');ck(len(rows)==7 and snap(A/'consumer.sqlite','PRAGMA quick_check')==(('ok',),));seqs=tuple(r[4] for r in rows);source=snap(S/'live.sqlite',"SELECT seq,generation,segment,record_index,open_ms,event_ms,received_mono,witness_mono,json_extract(CAST(bar AS TEXT),'$.o'),json_extract(CAST(bar AS TEXT),'$.c') FROM observations WHERE seq IN (?,?,?,?,?,?,?) ORDER BY seq",seqs);ck(len(source)==7)
  stage='ASOF_REBIND';first=rows[0][2];ck(V.bound_status(H.REGISTRY,model['version'],d['boot'],first-11)=='BOUND_REFERENCE_CURRENT_LOCAL_MODEL_LEASE_ONLY');ck(model['manual_rule']['terms']['standard']['USDT']=={'maker':'1/5000','taker':'1/2000'} and model['policy']['fixed_fee_reference']=='1/2000');H.time=types.SimpleNamespace(monotonic_ns=lambda:first-11);ticks=iter(range(first-10,first-4));V.time=types.SimpleNamespace(monotonic_ns=lambda:next(ticks));cb,proof=H.callback(I,W,V,d,c,pre,a,model);ck(proof['bound_reference_version_id']==model['version'] and proof['actual_native_authority']=='HOLD' and proof['account_authority']=='UNKNOWN' and proof['local_use_until_ns']>=rows[-1][-1]);modes=V.A.MIN_MODES;ck(len(modes)==2);stats={m:{'virtual_rule_locks':0,'partial_component_rows':0,'min_open_refusals':0,'other_refusals':0,'nonzero_rule_lock_rows':0,'nonzero_component_rows':0,'nonzero_quantity':False,'positive_fee_rows':0,'positive_modeled_fee':False,'nonzero_gross_rows':0,'nonzero_gross_component':False,'reason_counts':{},'held_reason_counts':{},'carried_exposure_component_rows':0,'carried_exposure_changed_reference_rows':0,'carried_path_missing_component_rows':0,'carried_path_held_rows':0,'final_nonzero_books':0} for m in modes};ids={m:set() for m in modes};prior=pc=None;prev=None;stored_prev=None;n=full=0
  stage='LOCAL_REPLAY'
  for r,z in zip(rows,source):
   idx,si,rx,wit,seq,sb,rb,w,done=r;ss,g,seg,ri,op,ev,srx,sw,opx,cpx=z;ck((seq,si,rx,wit)==(ss,ri,srx,sw) and idx==si and a['created_mono_ns']<rx<wit<w<done and g==a['source_epoch']['generation'] and seg==a['source_epoch']['segment']);old=json.loads(sb);receipt=json.loads(rb);cut=old['decision_cut_ns'];ck(wit<cut<w and receipt['net'] is None and receipt['funding_status']=='UNKNOWN_NOT_ZERO' and receipt['actual_executable_leverage']=='UNKNOWN' and receipt['actual_native_min_open_meaning']=='UNKNOWN' and receipt['real_orders']==receipt['actual_fills']==0 and set(receipt['paired_receipts'])==set(modes));ck(receipt['paired_receipts'][modes[0]]['intent_receipt']==receipt['paired_receipts'][modes[1]]['intent_receipt'])
   if prev:ck(idx==prev[0]+1 and seq==prev[1]+1 and op==prev[2]+60000 and prev[3]<rx)
   for m in modes:
    ar=receipt['paired_receipts'][m]; st=stats[m];ck(ar['net'] is None and ar['actual_executable_leverage']=='UNKNOWN' and ar['actual_native_min_open_meaning']=='UNKNOWN' and ar['min_open_model']==m and ar['real_orders']==ar['actual_fills']==0 and ar['formal_qualification']=='NOT_EVALUATED');ck(old['economic'][m]['bound_reference_version_id']==ar['bound_reference_version_id']==model['version']);bid=old['economic'][m]['generic_reference_binding_id'];ck(type(bid)is str and len(bid)==64 and ar['generic_reference_binding_id']==bid);ids[m].add(bid)
    for lock in ar['virtual_rule_locks'].values():ck(Q(lock['chosen_leverage'])==1);st['virtual_rule_locks']+=1;st['nonzero_rule_lock_rows']+=int(Q(lock['quantity'])!=0)
    for ref in ar['virtual_rule_refusals'].values():
     for r0 in set(ref['reason'].split(',')):
      k=r0 if r0 in REASONS else 'OTHER_UNCLASSIFIED';st['reason_counts'][k]=st['reason_counts'].get(k,0)+1
     if 'HOLD_REPORTED_MIN_OPEN_VIRTUAL_REFERENCE' in ref['reason'].split(','):st['min_open_refusals']+=1
     else:st['other_refusals']+=1
    current=old['economic'][m];st['final_nonzero_books']=sum(Q(b['quantity'])!=0 for b in current['component_books'].values())
    for h0 in current['held'].values():
     for r0 in set(h0['reason'].split(',')):
      k=r0 if r0 in REASONS else 'OTHER_UNCLASSIFIED';st['held_reason_counts'][k]=st['held_reason_counts'].get(k,0)+1
    if stored_prev is not None:
     pp=stored_prev['economic'][m]
     for cid,b in pp['component_books'].items():
      qty=Q(b['quantity'])
      if qty==0:continue
      if cid in ar['partial_components']:
       zz=ar['partial_components'][cid];ck(pp['pending'] is not None)
       change=Q(zz['reference_price'])-Q(pp['pending']['reference_close'])
       ck(Q(zz['gross_price_component_interval'])==qty*change)
       st['carried_exposure_component_rows']+=1;st['carried_exposure_changed_reference_rows']+=int(change!=0)
      else:
       st['carried_path_missing_component_rows']+=1;st['carried_path_held_rows']+=int(cid in current['held'] or cid in pp['held'])
    for z0 in ar['partial_components'].values():
     ck(Q(z0['chosen_virtual_initial_leverage'])==1 and Q(z0['modeled_fee_component_interval'])==abs(Q(z0['modeled_executed_delta']))*Q(z0['reference_price'])/2000 and z0['funding'] is None and z0['net'] is None and z0['actual_execution_price'] is None);st['partial_component_rows']+=1;st['nonzero_component_rows']+=int(Q(z0['modeled_signed_qty'])!=0);st['positive_fee_rows']+=int(Q(z0['modeled_fee_component_interval'])>0);st['nonzero_gross_rows']+=int(Q(z0['gross_price_component_interval'])!=0);st['nonzero_quantity']|=Q(z0['modeled_signed_qty'])!=0;st['positive_modeled_fee']|=Q(z0['modeled_fee_component_interval'])>0;st['nonzero_gross_component']|=Q(z0['gross_price_component_interval'])!=0
   e={'session_id':f'GEN-{g}-SEG-{seg}','record_index':idx,'received_mono_ns':rx,'open_ms':op,'event_ms':ev,'open':opx,'close':cpx};res={'event':e,'witness_mono_ns':wit,'cursor':{'namespace':d['namespace'],'generation':g,'segment':seg,'last_index':idx,'last_seq':seq,'last_open_ms':op,'last_witness_ns':wit,'not_before_ns':cut,'pending':True}};out=W.advance_reference_only(cb,a['trial_id'],prior,d,res,cut,pc);exs=copy.deepcopy(out['state']);exr=copy.deepcopy(out['receipt']);full+=int(O.canon(exs)==sb and O.canon(exr)==rb)
   for m in modes:
    bid=old['economic'][m]['generic_reference_binding_id'];exs['economic'][m]['generic_reference_binding_id']=bid;exr['paired_receipts'][m]['generic_reference_binding_id']=bid
   ck(O.canon(exs)==sb and O.canon(exr)==rb);n+=1;prior=out['state'];pc={'window_id':a['trial_id'],'source_index':idx,'state_digest':W.digest(prior),'durable_witness_ns':done};prev=(idx,seq,op,done);stored_prev=old
  ck(n==7 and all(len(x)==1 for x in ids.values()) and rows[-1][-1]-rows[0][2]<=480*10**9 and stats[modes[1]]['min_open_refusals']==0)
  print(json.dumps({'status':'PASS_PAIRED_TYPED_QUANTITY_CARRY_LOCAL_COLD','locks':7,'witnessed':7,'same_intent_pair':7,'replays_excluding_transient_binding_digest':n,'strict_full_byte_exact':full,'reported_min':stats[modes[0]],'max_only_sensitivity':stats[modes[1]],'funding':'UNKNOWN_NOT_ZERO','actual_native_min_open_meaning':'UNKNOWN','actual_executable_leverage':'UNKNOWN','net_evaluations':0,'actual_requests':0,'real_orders':0,'private_values_output':0},sort_keys=True));return 0
 except Exception:print(json.dumps({'status':'HOLD_PAIRED_TYPED_QUANTITY_CARRY_LOCAL_COLD','stage':stage,'private_values_output':0},sort_keys=True));return 78
if __name__=='__main__':
 if sys.argv[1:]!=['--approved-terminal-cold-only']:raise SystemExit(78)
 raise SystemExit(run())

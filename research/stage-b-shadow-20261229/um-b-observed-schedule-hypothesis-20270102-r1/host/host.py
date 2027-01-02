"""B intraday reference consumer: no connector, raw Mark payload or real trade.
Uses existing A checkpoint, window callback and independently reviewed rules.
The Mark bridge is schedule metadata only; current source must remain active.
"""
from pathlib import Path
import os,sys,time,json,hashlib,types,fcntl,stat,sqlite3
H=Path.home();R=Path(__file__).resolve().parent
DEPLOY=H/'df-fr-um-shared-b-observed-schedule-20270102-future-private-r1'
A_PATH=H/'df-fr-um-typed-quantity-carry-20270102-source-only-r1/host.py'
A_PIN='d24096949240b8703efda51920e75ef960960e821aef9852520f2de398894222'
A_ACTUAL=H/'df-fr-um-typed-quantity-carry-20270102-future-private-r1'
FRESH_MODEL=H/'df-fr-um-shared-b-observed-schedule-economic-model-20270102-future-private-r1'
RESOLVER=H/'df-fr-um-mark-successor-compatibility-20270102-future-private-r3/resolver.py'
RESOLVER_PIN='3b892b8abcc93f9963831d8220715d0f2bdb2af8f592c27e0e239951aefb7216'
SCOPE='B_SHARED_UM_OBSERVED_SCHEDULE_INTRADAY_HYPOTHESIS_ONLY_NO_NET'
WINDOW=H/'df-fr-um-shared-b-observed-schedule-20270102-source-only-r1/window.py'
WINDOW_PIN='4c1c0d3c997282f78e4f7ade64d7f5e2fa0a45fae0352fcdd8db928c9de5bed3'
TARGET=7;LIMIT=480;NS=10**9
def need(v,r):
    if not v:raise ValueError(r)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def load_A():
    import importlib.util
    need(sha(A_PATH)==A_PIN,'A_CODE_PIN')
    spec=importlib.util.spec_from_file_location('b_exact_a_host',A_PATH)
    m=importlib.util.module_from_spec(spec);sys.modules[spec.name]=m;spec.loader.exec_module(m);return m
def mark_call(Q):
    # Mark resolver pins its local imports. Do not reuse the Kline resident
    # modules already loaded by the exact A reader.
    names=('resident','stage_driver','exact_mark_successor_source_r3')
    saved={n:sys.modules.pop(n,None) for n in names}
    try:return Q.resolve()
    finally:
        for n in names:sys.modules.pop(n,None)
        for n,v in saved.items():
            if v is not None:sys.modules[n]=v
def stable_identity(proof):
    keys=('mark_namespace','successor_namespace','successor_db_identity','successor_generation','successor_segment','successor_connected_ns','successor_segment_first_witness_ns','mark_generation','mark_segment','kline_epoch','mark_epoch','mark_identity_sha','kline_identity_sha','lineage_sha','mark_lineage_sha','mark_predecessor_identity_sha')
    return {k:proof[k] for k in keys}
def marker(fact,proof,coverage,receipt,pairs=0,over3=0):
    return {'symbol':fact['symbol'],'boot':fact['boot'],'clock':fact['clock'],'source_scope':proof['mark_namespace'],'segment':str(fact['generation'])+':'+str(fact['segment']),'event_ms':fact['event_ms'],'boundary_ms':fact['next_funding_ms'],'witness_ns':fact['witness_mono_ns'],'coverage_start_ms':coverage,'schedule_observed_constant':True,'local_sequence_contiguous':True,'strict_event_cadence':over3==0,'observed_pairs':pairs,'over3_lt6_pairs':over3,'receipt_id':receipt}
def anchor_from(fact,proof,W):
    m=marker(fact,proof,fact['event_ms'],W.digest({'fact':fact,'proof':proof}))
    W.mark_ok(m);return m
def schedule_rows(Q,fact,proof,anchor,event_ms,cut):
    # Exact schedule metadata only; no raw, prices or rate column.
    path=Q.MARK/'lane-000/events.sqlite'
    with Q.short_read(path) as db:
        need(db.execute('PRAGMA application_id').fetchone()==(0x44464D4B,) and db.execute('PRAGMA user_version').fetchone()==(1,),'MARK_SCHEMA')
        need(db.execute("SELECT g FROM sessions WHERE state='ACTIVE'").fetchall()==[(fact['generation'],)],'MARK_ACTIVE')
        rows=db.execute('SELECT seq,event_ms,g,segment,received_mono,witness_mono,next_funding_ms,schedule_pre_event FROM observations WHERE g=? AND segment=? AND event_ms BETWEEN ? AND ? AND witness_mono<=? ORDER BY seq LIMIT 1025',(fact['generation'],fact['segment'],anchor['event_ms'],event_ms,cut)).fetchall()
    return checked_rows(rows,fact,proof,anchor,event_ms,cut)
def checked_rows(rows,fact,proof,anchor,event_ms,cut):
    need(type(rows)is list and 1<=len(rows)<=1024 and all(type(x)is tuple and len(x)==8 and all(type(z)is int for z in x) for x in rows),'MARK_WINDOW_ROWS')
    need(rows[0][1]==anchor['event_ms'] and rows[0][5]==anchor['witness_ns'],'MARK_WINDOW_ENDPOINTS')
    need(all(x[2:4]==(fact['generation'],fact['segment']) and x[6]==anchor['boundary_ms'] and x[7]==1 and proof['successor_segment_first_witness_ns']<x[4]<x[5]<cut for x in rows),'MARK_WINDOW_IDENTITY')
    over3=0
    for a,b in zip(rows,rows[1:]):
        need(b[0]==a[0]+1 and 0<b[1]-a[1]<6000 and a[4]<a[5]<b[4]<b[5],'MARK_OBSERVED_SCHEDULE_GAP_OR_CLOCK')
        over3+=int(b[1]-a[1]>3000)
    need(all(x[1]<=event_ms for x in rows) and 0<=event_ms-rows[-1][1]<6000,'MARK_CAUSAL_EVENT_COVERAGE')
    last=rows[-1]
    f=dict(fact,event_ms=last[1],received_mono_ns=last[4],witness_mono_ns=last[5],next_funding_ms=last[6])
    ident=hashlib.sha256(json.dumps({'rows':rows,'anchor':anchor,'proof':stable_identity(proof)},sort_keys=True,separators=(',',':')).encode()).hexdigest()
    return marker(f,proof,anchor['event_ms'],ident,len(rows)-1,over3)
def prerequisite(A,U,d,c,pre):
    # Prior A intent proof is R3 predecessor; prior A gross terminal is R4.
    A.prior_intent(d,c,pre)
    A.pin(A_ACTUAL/'host.py',A_PIN);a=A.read(A_ACTUAL/'authorized.private.json');t=A.read(A_ACTUAL/'consumer-terminal.json')
    need(a['entry_sha256']==A_PIN and a['source_namespace']==d['namespace'] and a['source_lineage_sha256']==A.lineage(d)[2] and a['source_market_id']==c['market_id'] and a['source_route']==d['source'] and a['source_prelock_sha256']==pre and a['mode']==A.MODES[1] and t['scope']==A.SCOPE and t['mode']==A.MODES[1] and t['status']=='PASS_A_BOUNDED_REFERENCE_ONLY' and t['durable_consumer_locks']==7 and t['real_orders']==t['net_evaluations']==0,'PRIOR_A_GROSS_TERMINAL')
    need((A_ACTUAL/'consumer-terminal.json').stat().st_mtime_ns>(A_ACTUAL/'authorized.private.json').stat().st_mtime_ns,'PRIOR_A_TERMINAL_ORDER')
    return A.sha(A_ACTUAL/'consumer-terminal.json')
STRICT_B=H/'df-fr-um-shared-b-intraday-20270102-future-private-r2'
STRICT_ATOMIC=H/'df-fr-um-shared-b-atomic-20270102-future-private-r1'
STRICT_HOST_PIN='7663cbba8b2ae0d70067eeef248ef8233119298b5dada1d55ce735c0c11befb8'
STRICT_ATOMIC_PIN='2031f75ca3e7277cc6269998ee383491edf02b9e978f1b114f09c19c711cf019'
STRICT_COLD=H/'df-fr-um-b-partial-actual-cold-source-only-76yco6gb/cold.py'
STRICT_COLD_PIN='0cd309f9a5dd60f7784d6923aa91e2ec9f2d9def293fd86fc0f65489fb270e65'
COLD_ARCHIVE=H/'df-fr-um-shared-b-observed-schedule-20270102-source-only-r1/strict-b-cold.fixed.json'
COLD_ARCHIVE_SHA='09e8b8a8c14a05a8e645e70d82bf31cac543e5dee3ff884e450caf77e0753a4a'
COLD_ARCHIVE_COMMIT='40b64b9d363906a03ff815a86d12c4a5f3c11472'
def dbstat(db):
    need(not any(os.path.lexists(str(db)+x) for x in ('-journal','-wal','-shm')),'STRICT_B_DB_NOT_SEALED')
    st=db.lstat();need(db.resolve()==db and stat.S_ISREG(st.st_mode) and stat.S_IMODE(st.st_mode)==0o600 and st.st_uid==os.getuid(),'STRICT_B_DB')
    return [st.st_dev,st.st_ino,st.st_size,st.st_mtime_ns,st.st_ctime_ns]
def strict_b_prior(A,d,c,pre):
    """Sealed previous technical evidence only, no old state/receipt columns."""
    for path,pin in ((STRICT_B/'host.py',STRICT_HOST_PIN),(STRICT_ATOMIC/'orchestrate.py',STRICT_ATOMIC_PIN),(STRICT_COLD,STRICT_COLD_PIN),(COLD_ARCHIVE,COLD_ARCHIVE_SHA)):A.pin(path,pin)
    archive=json.loads(COLD_ARCHIVE.read_bytes())
    need(archive['scope']=='UM_B_INTRADAY_REFERENCE_PARTIAL_ONLY' and archive['durable_locks']==archive['witnessed']==archive['causal_mark_schedule']==archive['normalized_local_replay']==4 and archive['actual_terminal']=='HOLD_B_CHAIN_NO_RETRY' and archive['host_terminal']=='HOLD_B_INCOMPLETE_REFERENCE' and archive['net_evaluations']==archive['actual_host_requests']==archive['real_orders']==0 and archive['source_pins']=={'host':STRICT_HOST_PIN,'orchestrate':STRICT_ATOMIC_PIN,'cold':STRICT_COLD_PIN},'STRICT_B_ARCHIVE')
    paths=(STRICT_B/'authorized.private.json',STRICT_B/'consumer-terminal.json',STRICT_B/'consumer-reserved.json',STRICT_B/'window-plan.private.json',STRICT_B/'window-witness.private.json',STRICT_ATOMIC/'authorized.private.json',STRICT_ATOMIC/'technical.json',STRICT_ATOMIC/'reservation.private.json')
    pins={str(p):A.sha(p) for p in paths};a,t,res,plan,pw,aa,at,ares=[A.read(p) for p in paths]
    need(t['scope']=='B_SHARED_UM_INTRADAY_LEVERAGE_REFERENCE_ONLY_NO_NET' and t['status']=='HOLD_B_INCOMPLETE_REFERENCE' and t['durable_consumer_locks']==4 and t['actual_requests']==t['new_ws']==t['real_orders']==t['net_evaluations']==0 and t['funding_status']=='UNKNOWN_NOT_ZERO','STRICT_B_TERMINAL')
    need(at=={'scope':'B_INTRADAY_LEVERAGE_FRESH_RULE_LOCAL_CHAIN_NO_NET','status':'HOLD_B_CHAIN_NO_RETRY','stage':'B_INTRADAY_HOST','net_evaluations':0,'real_orders':0,'new_ws':0} and res=={'scope':t['scope'],'actual_requests':0,'retries':0} and ares=={'scope':at['scope'],'fresh_pair_reserved':True,'retries':0},'STRICT_B_ATOMIC_TERMINAL')
    need(a['scope']==t['scope'] and a['entry_sha256']==STRICT_HOST_PIN and aa['orchestrator_sha256']==STRICT_ATOMIC_PIN and aa['b_host_sha256']==STRICT_HOST_PIN and aa['source_epoch']==a['source_epoch'] and aa['mark_epoch']==a['mark_epoch'] and aa['source_namespace']==d['namespace'] and aa['source_market_id']==c['market_id'] and aa['source_prelock_sha256']==pre and aa['boot']==d['boot'] and a['prior_a_terminal_sha256']==aa['prior_a_carry_terminal_sha256']==prerequisite(A,None,d,c,pre),'STRICT_B_PREDECESSOR_BIND')
    need(pw['window_id']==plan['window_id'] and pw['proof']==a['mark_epoch'] and plan['source_scope']==d['namespace'] and plan['mode']=='B_INTRADAY_LEVERAGE' and plan['anchor']['boot']==d['boot'],'STRICT_B_WINDOW')
    db=STRICT_B/'consumer.sqlite';ds=dbstat(db);q=sqlite3.connect(db.as_uri()+'?mode=ro',uri=True,timeout=.1);deadline=time.monotonic()+1
    try:
        q.execute('PRAGMA query_only=ON');q.set_progress_handler(lambda:int(time.monotonic()>=deadline),1000)
        rows=q.execute('SELECT i,source_index,source_receive,source_witness,source_seq,witness,witness_done FROM commits ORDER BY i LIMIT 5').fetchall()
    finally:q.close()
    need(time.monotonic()<deadline and len(rows)==4 and all(all(type(z)is int and z>0 for z in x) and x[2]<x[3]<x[5]<x[6] for x in rows) and pw['durable_witness_ns']<rows[0][2] and all(b[0]==a0[0]+1 and b[1]==a0[1]+1 and b[4]>a0[4] and a0[6]<b[2] for a0,b in zip(rows,rows[1:])),'STRICT_B_WITNESSED_PREFIX')
    need(dbstat(db)==ds and all(A.sha(p)==v for p,v in ((Path(p),v) for p,v in pins.items())),'STRICT_B_CUSTODY_CHANGED')
    return {'archive_commit':COLD_ARCHIVE_COMMIT,'archive_sha256':COLD_ARCHIVE_SHA,'prior_local_marker_pins':pins,'db_stat':ds,'locks':4,'last_witness_done_ns':rows[-1][6],'prior_source_epoch':a['source_epoch'],'prior_mark_epoch':a['mark_epoch']}
def policy_of(model):
    # Same pre-reviewed model fee and VIRTUAL unit identity. B searches
    # fractions of each reference tier, not one market-wide venue cap.
    p=dict(model['policy'],virtual_ratio_cap=None,leverage_fractions=['1/2','1'])
    need(p['capital_anchor']=='1000' and p['fixed_fee_reference']=='1/2000','B_REFERENCE_POLICY')
    return p
def context(path):
    A=load_A();need(path==FRESH_MODEL,'FRESH_B_MODEL_ROOT_ONLY')
    U=A.load_reader(A.SOURCE);d=A.read(A.SOURCE/'source-identity.private.json');c,pre=A.source_identity(U,d)
    epoch=A.current_source_guard(U,d);terminal=prerequisite(A,U,d,c,pre);sealed=strict_b_prior(A,d,c,pre)
    W=A.load(WINDOW,WINDOW_PIN,'b_observed_schedule_window');V=A.load(A.MIN_VARIANT/'versions.py',A.V_PIN,'b_versions')
    model=A.read(path/'model.private.json');orig=A.R;A.R=path
    try:current=A.reviewed_model(d,c,pre,model,time.monotonic_ns())
    finally:A.R=orig
    for n in ('independent_directory_review_sha','independent_fee_review_sha'):
        need(A.sha(path/(n+'.private.json'))==model[n],'INDEPENDENT_REVIEW_PIN')
    latest=V.lookup(A.REGISTRY,c,pre,model['fresh'],d['boot'],time.monotonic_ns())
    now=time.monotonic_ns()
    need(latest['status']=='LATEST_GENERIC_REFERENCE_ONLY' and latest['version_id']==model['version'] and latest['model_use_until_ns']>now+LIMIT*NS and model['fresh']['valid_until_ns']>now+LIMIT*NS,'B_CURRENT_REFERENCE_LEASE')
    Q=A.load(RESOLVER,RESOLVER_PIN,'b_mark_resolver')
    fact,proof=mark_call(Q)
    need(fact['witness_mono_ns']>sealed['last_witness_done_ns'],'B_OBSERVED_PROSPECTIVE_CUT')
    need(proof['successor_namespace']==d['namespace'] and proof['successor_db_identity']==d['db_identity'] and proof['successor_generation']==epoch['generation'] and proof['successor_segment']==epoch['segment'] and fact['contract_id']==c['market_id'],'B_MARK_KLINE_SCOPE')
    ma,_=Q.private(Q.MARK/'mark-authorized.private.json');need(type(ma['expires_mono_ns']) is int and ma['expires_mono_ns']>time.monotonic_ns()+LIMIT*NS,'B_MARK_LEASE')
    p=dict(policy_of(model),min_open_model=V.A.MAX_ONLY)
    identity={'scope':SCOPE,'entry_sha256':sha(Path(__file__)),'a_code_sha256':A_PIN,'resolver_sha256':RESOLVER_PIN,'window_sha256':WINDOW_PIN,'source_epoch':epoch,'mark_epoch':stable_identity(proof),'prior_a_terminal_sha256':terminal,'sealed_strict_b':sealed,'model_root':str(path),'model_sha256':A.sha(path/'model.private.json'),'model_version':model['version'],'policy':p,'budget':{'max_seconds':LIMIT,'target_rows':TARGET,'public_requests':0,'new_ws':0,'real_orders':0}}
    return identity,A,U,W,V,Q,d,c,pre,model,fact,proof,current
def authorize(identity,created,expires):
    return {**identity,'created_mono_ns':created,'expires_mono_ns':expires}
def actual():
    if R!=DEPLOY:return 78
    os.umask(0o077);A=load_A();O=A.old_checkpoint();O.verify_root(R)
    ap=R/'authorized.private.json';ar=A.raw(ap);a=json.loads(ar);path=Path(a['model_root'])
    ident,A,U,W,V,Q,d,c,pre,model,fact,proof,current=context(path)
    n=time.monotonic_ns();need(type(a['created_mono_ns'])is int and type(a['expires_mono_ns'])is int and a['created_mono_ns']<=n<a['expires_mono_ns']<=a['created_mono_ns']+120*NS and a==authorize(ident,a['created_mono_ns'],a['expires_mono_ns']),'B_AUTH_BIND')
    need(not any(os.path.lexists(R/x) for x in ('consumer-reserved.json','consumer.sqlite','consumer-terminal.json','consumer.lock','window-plan.private.json','window-witness.private.json')),'NEW_B_ONLY')
    fd=os.open(R/'consumer.lock',os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
    try:
        fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
        A.marker(R/'consumer-reserved.json',{'scope':SCOPE,'actual_requests':0,'retries':0},O)
        # Fixed plan chosen from present schedule, never future outcomes.
        anchor=anchor_from(fact,proof,W);first=(anchor['event_ms']//60000+1)*60000;final=first+(TARGET-1)*60000;locked=time.monotonic_ns()
        plan=W.plan(anchor,d['namespace'],first,final,locked,'B_INTRADAY_LEVERAGE')
        A.marker(R/'window-plan.private.json',plan,O);pd=time.monotonic_ns()
        A.marker(R/'window-witness.private.json',{'window_id':plan['window_id'],'durable_witness_ns':pd,'proof':stable_identity(proof)},O)
        route=types.SimpleNamespace(market_key=('UM',d['symbol']),symbol=d['symbol'],stream=d['symbol'].lower()+'@kline_1m',source=d['source'])
        cb,ref=V.bind_latest_host(A.REGISTRY,route,c,pre,model['fresh'],d['boot'],A.CLOCK,time.monotonic_ns(),ident['policy'],model['manual_rule'],model['manual_sha'],quantity_config=current,window_id=plan['window_id'],experiment_mode='B_INTRADAY_LEVERAGE')
        deadline=locked+LIMIT*NS
        need(ref['bound_reference_version_id']==model['version'] and ref['local_use_until_ns']>=deadline and ref['actual_native_authority']=='HOLD' and ref['account_authority']=='UNKNOWN','B_MODEL_REFERENCE')
        db=R/'consumer.sqlite';O.init_db(db);prior=pc=cur=None;n=0;status='HOLD_B_OBSERVED_SCHEDULE_INCOMPLETE_REFERENCE';strict_pass=flagged=0;failure='NONE';stage='SOURCE_READ'
        def guard():
            sp=ident['sealed_strict_b'];need(dbstat(STRICT_B/'consumer.sqlite')==sp['db_stat'] and all(A.sha(Path(p))==v for p,v in sp['prior_local_marker_pins'].items()),'STRICT_B_CUSTODY_CHANGED')
            need(A.raw(ap)==ar and A.read(A.SOURCE/'source-identity.private.json')==d and A.boot()==d['boot'] and A.sha(path/'model.private.json')==ident['model_sha256'] and time.monotonic_ns()<deadline,'B_SCOPE_CHANGED')
            U.validate_descriptor(d,time.monotonic_ns(),d['boot'])
            need(V.bound_status(A.REGISTRY,ref['bound_reference_version_id'],d['boot'],time.monotonic_ns())=='BOUND_REFERENCE_CURRENT_LOCAL_MODEL_LEASE_ONLY' and time.monotonic_ns()<=ref['local_use_until_ns'],'B_REFERENCE_EXPIRED')
            need(all(A.sha(path/(k+'.private.json'))==model[k] for k in ('independent_directory_review_sha','independent_fee_review_sha')),'B_MODEL_REVIEW_CHANGED')
        try:
            while n<TARGET and time.monotonic_ns()<deadline:
                stage='SOURCE_GUARD';guard()
                if cur is None:
                    A.current_source_guard(U,d,ident['source_epoch']);x=U.open_cursor(d,time.monotonic_ns(),d['boot'])
                    need(x['last_open_ms']<=first-60000,'B_PRELOCK_WINDOW_MISSED')
                    if x['last_open_ms']<first-60000:time.sleep(.5);continue
                    cur=x
                result=U.read_next(d,cur,time.monotonic_ns(),d['boot'])
                if result is None:time.sleep(.5);continue
                A.current_source_guard(U,d,ident['source_epoch'])
                stage='MARK_COMPATIBILITY';f,proof2=mark_call(Q);need(stable_identity(proof2)==ident['mark_epoch'],'B_MARK_EPOCH_CHANGED')
                e=result['event'];need(pd<e['received_mono_ns'],'B_PLAN_NOT_DURABLE_BEFORE_RECEIVE')
                stage='OBSERVED_SCHEDULE';cut0=time.monotonic_ns();m=schedule_rows(Q,f,proof2,anchor,e['event_ms'],cut0);cut=time.monotonic_ns()
                stage='ECONOMIC_REFERENCE';z=W.advance_shared(cb,plan,prior,d,result,m,cut,pc)
                r=z['receipt'];need(r.get('net') is None and r.get('funding_status')=='UNKNOWN_NOT_ZERO' and r.get('real_orders')==r.get('actual_fills')==0,'B_REFERENCE_SCOPE')
                # Keep the explicit override and economic failures; no force fills.
                item={'event':e,'source_index':e['record_index'],'seq':result['cursor']['last_seq'],'witness':result['witness_mono_ns']}
                O.check_source_step(item,O.previous(db),initial=prior is None)
                def commit_guard():
                    guard();A.current_source_guard(U,d,ident['source_epoch'])
                    need(Q.epoch(Q.MUNIT,Q.MARK)==proof2['mark_epoch'] and not (Q.MARK/'resident-terminal.json').exists(),'B_MARK_COMMIT_EPOCH')
                    mk,mid=Q.private(Q.MARK/'mark-identity.private.json');mp=Q.MARK/'lane-000/events.sqlite'
                    need(mid==proof2['mark_identity_sha'] and Q.file_id(mp)==mk['mark_db_identity'],'B_MARK_COMMIT_CUSTODY')
                    with Q.short_read(mp) as dbm:
                        need(dbm.execute("SELECT g FROM sessions WHERE state='ACTIVE'").fetchall()==[(proof2['mark_generation'],)],'B_MARK_COMMIT_ACTIVE')
                        last=dbm.execute('SELECT segment FROM observations WHERE g=? ORDER BY seq DESC LIMIT 1',(proof2['mark_generation'],)).fetchone()
                        need(last==(proof2['mark_segment'],),'B_MARK_COMMIT_SEGMENT')
                stage='COMMIT_CUSTODY';done=O.persist(db,item,z['state'],{'economic':r,'window':z['state']['window'],'mark_schedule_proof':m,'mark_compatibility':proof2,'funding_status':'UNKNOWN_NOT_ZERO','net':None},check=commit_guard)
                strict_pass+=int(m['strict_event_cadence']);flagged+=int(not m['strict_event_cadence'])
                n+=1;prior=z['state'];pc={'window_id':plan['window_id'],'source_index':e['record_index'],'state_digest':W.digest(prior),'durable_witness_ns':done};stage='CURSOR_ADVANCE';cur=U.advance_after_lock(result,done)
            if n==TARGET and prior['window']['phase']=='FINAL_SETTLE':
                e=prior['economic'];flat=e.get('status')=='WINDOW_FLAT_REFERENCE_CLOSED' and e.get('pending') is None and not e.get('held') and all(V.A.q(b['quantity'])==V.A.q(b['reserve'])==0 for b in e['component_books'].values())
                status='PASS_B_OBSERVED_SCHEDULE_BOUNDED_FLAT_REFERENCE_ONLY_NO_NET' if flat else 'HOLD_B_OBSERVED_SCHEDULE_WINDOW_UNRESOLVED_EXPOSURE'
        except Exception as exc:
            safe={'MARK_OBSERVED_SCHEDULE_GAP_OR_CLOCK':'MARK_GAP_OR_CLOCK','MARK_CAUSAL_EVENT_COVERAGE':'MARK_STALE','MARK_WINDOW_IDENTITY':'MARK_SCHEDULE_OR_IDENTITY','B_MARK_EPOCH_CHANGED':'SOURCE_EPOCH','B_MARK_COMMIT_EPOCH':'SOURCE_EPOCH','B_MARK_COMMIT_SEGMENT':'SOURCE_EPOCH','B_REFERENCE_EXPIRED':'MODEL_LEASE','B_SCOPE_CHANGED':'CUSTODY','B_MODEL_REVIEW_CHANGED':'CUSTODY','STRICT_B_CUSTODY_CHANGED':'CUSTODY'}
            failure=safe.get(exc.args[0],'UNKNOWN') if type(exc)is ValueError and len(exc.args)==1 and type(exc.args[0])is str else 'UNKNOWN'
            status='HOLD_B_OBSERVED_SCHEDULE_INCOMPLETE_REFERENCE'
        try:
            q=sqlite3.connect(db.as_uri()+'?mode=ro',uri=True,timeout=.1);deadline_count=time.monotonic()+1
            try:
                q.execute('PRAGMA query_only=ON');q.set_progress_handler(lambda:int(time.monotonic()>=deadline_count),1000)
                total,witnessed=q.execute('SELECT count(*),count(CASE WHEN source_witness<witness AND witness<witness_done THEN 1 END) FROM commits').fetchone()
            finally:q.close()
            need(time.monotonic()<deadline_count and type(total)is int and type(witnessed)is int and 0<=witnessed<=total<=TARGET,'B_TERMINAL_COUNT')
            if (total,witnessed)!=(n,n) or strict_pass+flagged!=n:
                status='HOLD_B_OBSERVED_SCHEDULE_DURABILITY_COUNT';failure='CUSTODY';stage='TERMINAL_COUNT';n=witnessed;strict_pass=flagged=None
        except Exception:
            status='HOLD_B_OBSERVED_SCHEDULE_DURABILITY_COUNT';failure='CUSTODY';stage='TERMINAL_COUNT';n=strict_pass=flagged=None
        out={'scope':SCOPE,'status':status,'last_safe_stage':stage,'failure_class':failure,'durable_consumer_locks':n,'strict_3s_counterfactual_pass_locks':strict_pass,'strict_3s_counterfactual_hold_locks':flagged,'complete_mark_path':'UNKNOWN_NOT_PROVED','actual_requests':0,'new_ws':0,'real_orders':0,'net_evaluations':0,'funding_status':'UNKNOWN_NOT_ZERO','raw_values_output':0,'economic_values_output':0}
        A.marker(R/'consumer-terminal.json',out,O);print(json.dumps(out,sort_keys=True));return 0 if status.startswith('PASS_') else 78
    finally:os.close(fd)
if __name__=='__main__':
    try:raise SystemExit(actual() if sys.argv[1:]==['actual'] else 78)
    except Exception:
        print(json.dumps({'scope':SCOPE,'status':'HOLD_B_PRECONDITION','real_orders':0,'actual_requests':0,'raw_values_output':0,'economic_values_output':0},sort_keys=True));raise SystemExit(78)

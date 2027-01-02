"""B intraday reference consumer: no connector, raw Mark payload or real trade.
Uses existing A checkpoint, window callback and independently reviewed rules.
The Mark bridge is schedule metadata only; current source must remain active.
"""
from pathlib import Path
import os,sys,time,json,hashlib,types,fcntl,stat
H=Path.home();R=Path(__file__).resolve().parent
DEPLOY=H/'df-fr-um-shared-b-intraday-20270102-future-private-r2'
A_PATH=H/'df-fr-um-typed-quantity-carry-20270102-source-only-r1/host.py'
A_PIN='d24096949240b8703efda51920e75ef960960e821aef9852520f2de398894222'
A_ACTUAL=H/'df-fr-um-typed-quantity-carry-20270102-future-private-r1'
FRESH_MODEL=H/'df-fr-um-shared-b-economic-model-20270102-future-private-r2'
RESOLVER=H/'df-fr-um-mark-successor-compatibility-20270102-future-private-r3/resolver.py'
RESOLVER_PIN='3b892b8abcc93f9963831d8220715d0f2bdb2af8f592c27e0e239951aefb7216'
SCOPE='B_SHARED_UM_INTRADAY_LEVERAGE_REFERENCE_ONLY_NO_NET'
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
def marker(fact,proof,coverage,receipt):
    return {'symbol':fact['symbol'],'boot':fact['boot'],'clock':fact['clock'],'source_scope':proof['mark_namespace'],'segment':str(fact['generation'])+':'+str(fact['segment']),'event_ms':fact['event_ms'],'boundary_ms':fact['next_funding_ms'],'witness_ns':fact['witness_mono_ns'],'coverage_start_ms':coverage,'schedule_constant_contiguous':True,'receipt_id':receipt}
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
    for a,b in zip(rows,rows[1:]):
        need(b[0]==a[0]+1 and 0<b[1]-a[1]<=3000 and a[4]<a[5]<b[4]<b[5],'MARK_WINDOW_GAP_OR_CLOCK')
    need(all(x[1]<=event_ms for x in rows) and 0<=event_ms-rows[-1][1]<=6000,'MARK_CAUSAL_EVENT_COVERAGE')
    last=rows[-1]
    f=dict(fact,event_ms=last[1],received_mono_ns=last[4],witness_mono_ns=last[5],next_funding_ms=last[6])
    ident=hashlib.sha256(json.dumps({'rows':rows,'anchor':anchor,'proof':stable_identity(proof)},sort_keys=True,separators=(',',':')).encode()).hexdigest()
    return marker(f,proof,anchor['event_ms'],ident)
def prerequisite(A,U,d,c,pre):
    # Prior A intent proof is R3 predecessor; prior A gross terminal is R4.
    A.prior_intent(d,c,pre)
    A.pin(A_ACTUAL/'host.py',A_PIN);a=A.read(A_ACTUAL/'authorized.private.json');t=A.read(A_ACTUAL/'consumer-terminal.json')
    need(a['entry_sha256']==A_PIN and a['source_namespace']==d['namespace'] and a['source_lineage_sha256']==A.lineage(d)[2] and a['source_market_id']==c['market_id'] and a['source_route']==d['source'] and a['source_prelock_sha256']==pre and a['mode']==A.MODES[1] and t['scope']==A.SCOPE and t['mode']==A.MODES[1] and t['status']=='PASS_A_BOUNDED_REFERENCE_ONLY' and t['durable_consumer_locks']==7 and t['real_orders']==t['net_evaluations']==0,'PRIOR_A_GROSS_TERMINAL')
    need((A_ACTUAL/'consumer-terminal.json').stat().st_mtime_ns>(A_ACTUAL/'authorized.private.json').stat().st_mtime_ns,'PRIOR_A_TERMINAL_ORDER')
    return A.sha(A_ACTUAL/'consumer-terminal.json')
def policy_of(model):
    # Same pre-reviewed model fee and VIRTUAL unit identity. B searches
    # fractions of each reference tier, not one market-wide venue cap.
    p=dict(model['policy'],virtual_ratio_cap=None,leverage_fractions=['1/2','1'])
    need(p['capital_anchor']=='1000' and p['fixed_fee_reference']=='1/2000','B_REFERENCE_POLICY')
    return p
def context(path):
    A=load_A();need(path==FRESH_MODEL,'FRESH_B_MODEL_ROOT_ONLY')
    U=A.load_reader(A.SOURCE);d=A.read(A.SOURCE/'source-identity.private.json');c,pre=A.source_identity(U,d)
    epoch=A.current_source_guard(U,d);terminal=prerequisite(A,U,d,c,pre)
    W=A.load(A.E/'window.py',A.W_PIN,'b_window');V=A.load(A.MIN_VARIANT/'versions.py',A.V_PIN,'b_versions')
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
    need(proof['successor_namespace']==d['namespace'] and proof['successor_db_identity']==d['db_identity'] and proof['successor_generation']==epoch['generation'] and proof['successor_segment']==epoch['segment'] and fact['contract_id']==c['market_id'],'B_MARK_KLINE_SCOPE')
    ma,_=Q.private(Q.MARK/'mark-authorized.private.json');need(type(ma['expires_mono_ns']) is int and ma['expires_mono_ns']>time.monotonic_ns()+LIMIT*NS,'B_MARK_LEASE')
    p=dict(policy_of(model),min_open_model=V.A.MAX_ONLY)
    identity={'scope':SCOPE,'entry_sha256':sha(Path(__file__)),'a_code_sha256':A_PIN,'resolver_sha256':RESOLVER_PIN,'source_epoch':epoch,'mark_epoch':stable_identity(proof),'prior_a_terminal_sha256':terminal,'model_root':str(path),'model_sha256':A.sha(path/'model.private.json'),'model_version':model['version'],'policy':p,'budget':{'max_seconds':LIMIT,'target_rows':TARGET,'public_requests':0,'new_ws':0,'real_orders':0}}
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
        db=R/'consumer.sqlite';O.init_db(db);prior=pc=cur=None;n=0;status='HOLD_B_INCOMPLETE_REFERENCE'
        def guard():
            need(A.raw(ap)==ar and A.read(A.SOURCE/'source-identity.private.json')==d and A.boot()==d['boot'] and A.sha(path/'model.private.json')==ident['model_sha256'] and time.monotonic_ns()<deadline,'B_SCOPE_CHANGED')
            U.validate_descriptor(d,time.monotonic_ns(),d['boot'])
            need(V.bound_status(A.REGISTRY,ref['bound_reference_version_id'],d['boot'],time.monotonic_ns())=='BOUND_REFERENCE_CURRENT_LOCAL_MODEL_LEASE_ONLY' and time.monotonic_ns()<=ref['local_use_until_ns'],'B_REFERENCE_EXPIRED')
            need(all(A.sha(path/(k+'.private.json'))==model[k] for k in ('independent_directory_review_sha','independent_fee_review_sha')),'B_MODEL_REVIEW_CHANGED')
        try:
            while n<TARGET and time.monotonic_ns()<deadline:
                guard()
                if cur is None:
                    A.current_source_guard(U,d,ident['source_epoch']);x=U.open_cursor(d,time.monotonic_ns(),d['boot'])
                    need(x['last_open_ms']<=first-60000,'B_PRELOCK_WINDOW_MISSED')
                    if x['last_open_ms']<first-60000:time.sleep(.5);continue
                    cur=x
                result=U.read_next(d,cur,time.monotonic_ns(),d['boot'])
                if result is None:time.sleep(.5);continue
                A.current_source_guard(U,d,ident['source_epoch'])
                f,proof2=mark_call(Q);need(stable_identity(proof2)==ident['mark_epoch'],'B_MARK_EPOCH_CHANGED')
                e=result['event'];need(pd<e['received_mono_ns'],'B_PLAN_NOT_DURABLE_BEFORE_RECEIVE')
                cut0=time.monotonic_ns();m=schedule_rows(Q,f,proof2,anchor,e['event_ms'],cut0);cut=time.monotonic_ns()
                z=W.advance_shared(cb,plan,prior,d,result,m,cut,pc)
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
                done=O.persist(db,item,z['state'],{'economic':r,'window':z['state']['window'],'mark_schedule_proof':m,'mark_compatibility':proof2,'funding_status':'UNKNOWN_NOT_ZERO','net':None},check=commit_guard)
                prior=z['state'];pc={'window_id':plan['window_id'],'source_index':e['record_index'],'state_digest':W.digest(prior),'durable_witness_ns':done};cur=U.advance_after_lock(result,done);n+=1
            if n==TARGET and prior['window']['phase']=='FINAL_SETTLE':
                e=prior['economic'];flat=e.get('status')=='WINDOW_FLAT_REFERENCE_CLOSED' and e.get('pending') is None and not e.get('held') and all(V.A.q(b['quantity'])==V.A.q(b['reserve'])==0 for b in e['component_books'].values())
                status='PASS_B_BOUNDED_FLAT_REFERENCE_ONLY' if flat else 'HOLD_B_WINDOW_UNRESOLVED_EXPOSURE'
        except Exception:pass
        out={'scope':SCOPE,'status':status,'durable_consumer_locks':n,'actual_requests':0,'new_ws':0,'real_orders':0,'net_evaluations':0,'funding_status':'UNKNOWN_NOT_ZERO','raw_values_output':0,'economic_values_output':0}
        A.marker(R/'consumer-terminal.json',out,O);print(json.dumps(out,sort_keys=True));return 0 if status.startswith('PASS_') else 78
    finally:os.close(fd)
if __name__=='__main__':
    try:raise SystemExit(actual() if sys.argv[1:]==['actual'] else 78)
    except Exception:
        print(json.dumps({'scope':SCOPE,'status':'HOLD_B_PRECONDITION','real_orders':0,'actual_requests':0,'raw_values_output':0,'economic_values_output':0},sort_keys=True));raise SystemExit(78)

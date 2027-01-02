"""Paired min-open atomic local orchestration. Source-only staging has no market IO.
Actual requires explicit root authorization after source-independent cold
review. Exactly one fresh public directory and BAPI GET, then local proof,
independent reviewer and one bounded shared-source A gross/fee reference.
Never read/re-age old captures or retry failed stage."""
from pathlib import Path
import hashlib,importlib.util,json,os,stat,subprocess,sys,time
H=Path.home();R=Path(__file__).resolve().parent
DEPLOY=H/'df-fr-um-shared-b-observed-schedule-atomic-20270102-future-private-r1'
DIR=H/'df-fr-market-scale-um-shared-b-observed-schedule-economic-directory-20270102-private-r1'
BR=H/'df-fr-public-bracket-capture-20270102-shared-b-observed-schedule-economic-private-r1'
PIPE=H/'df-fr-um-shared-b-observed-schedule-economic-preflight-20270102-future-private-r1'
GROSS=H/'df-fr-um-shared-b-observed-schedule-economic-model-20270102-future-private-r1'
D_SRC=H/'df-fr-market-scale-um-directory-single-r1-20270101-source-only/bounded.py';DP='d9334eb1a2b404b46ca6db537a414f79a76b402f6493bcd707febe2c888b1586'
B_SRC=H/'df-fr-public-bracket-capture-20270102-refresh-source-only-r1/capture.py';BP='138289be6b1c01b8a5e0ecfc0d074df2917f5b29997cf2492bcb4b3fba62993e'
P_SRC=H/'df-fr-um-shared-b-observed-schedule-atomic-20270102-source-only-r1/pipeline.py';PP='915618f425dbbe2174e4811f9e3c4699769edd26d9616b657361857a5add58a3'
G_SRC=H/'df-fr-um-typed-quantity-carry-20270102-source-only-r1/host.py';GP='d24096949240b8703efda51920e75ef960960e821aef9852520f2de398894222'
REVIEW_SRC=H/'df-fr-um-shared-b-observed-schedule-atomic-20270102-source-only-r1/review.py';RP='2592b8ee97703cc4d48d4c8d67df9e37537f0e0e12bc1ec3640fe8e2a112d5eb'
REVIEW_DEST=PIPE/'review.py'
BHOST=H/'df-fr-um-shared-b-observed-schedule-20270102-future-private-r1'
B_SOURCE=H/'df-fr-um-shared-b-observed-schedule-20270102-source-only-r1/host.py';BHOST_PIN='2b3b715adb9be33a69e3d91efdd1bb2a0ef393330efb47d73ed26e6638fa040a'
PRIOR_ATOMIC=H/'df-fr-um-typed-quantity-carry-atomic-20270102-future-private-r1'
PRIOR_ATOMIC_PIN='264def4f9d28b8c74f109cb47969a7cc65eef60f417250b5e1c70c5024d7e843'
PREP_BOUND_SECONDS=50+40+45+30
AST=H/'df-fr-usdm-ast-compatible-env-20261229-private/venv/bin/python'
MARK_PY=H/'df-fr-binance-ws-qualification-20261229-private/venv/bin/python'
WATCHDOG=Path('/usr/bin/timeout');WATCHDOG_PIN='12690a043dfd555a6c14ccc1564f5649c18f1762c0d6ff66729948130898ec52'
SCOPE='B_OBSERVED_SCHEDULE_INTRADAY_FRESH_RULE_LOCAL_CHAIN_NO_NET'
SEC=10**9;REQUIRED=490*SEC
FILES=((D_SRC,DIR/'bounded.py',DP),(B_SRC,BR/'capture.py',BP),(P_SRC,PIPE/'pipeline.py',PP),(G_SRC,GROSS/'host.py',GP),(REVIEW_SRC,REVIEW_DEST,RP),(B_SOURCE,BHOST/'host.py',BHOST_PIN))
def need(v,r):
    if not v:raise ValueError(r)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def pin(p,d):need(p.resolve()==p and p.is_file() and sha(p)==d,'CODE_PIN')
def private(p):
    need(p.resolve()==p and p.is_file() and not p.is_symlink() and p.stat().st_uid==os.getuid() and stat.S_IMODE(p.stat().st_mode)==0o600,'PRIVATE_FILE')
    return p.read_bytes()
def read(p):return json.loads(private(p))
def root(p):need(p.resolve()==p and p.is_dir() and not p.is_symlink() and p.stat().st_uid==os.getuid() and stat.S_IMODE(p.stat().st_mode)==0o700,'PRIVATE_ROOT')
def load(p,d,n):
    pin(p,d);s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);sys.modules[n]=m;s.loader.exec_module(m);return m
def write_bytes(path,data):
    root(path.parent)
    with os.fdopen(os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600),'wb') as f:f.write(data);f.flush();os.fsync(f.fileno())
    fd=os.open(path.parent,os.O_DIRECTORY|os.O_NOFOLLOW)
    try:os.fsync(fd)
    finally:os.close(fd)
def write(path,obj):write_bytes(path,json.dumps(obj,sort_keys=True,separators=(',',':'),allow_nan=False).encode()+b'\n')
def runtime():
    need(Path(sys.executable)==AST and AST.is_file() and MARK_PY.is_file() and WATCHDOG.resolve()==WATCHDOG and sha(WATCHDOG)==WATCHDOG_PIN,'RUNTIME_PIN')
    import websocket
    need(websocket.__version__=='1.9.2','AST_DEPENDENCY')
def stage():
    # No actual source metadata, registry, network or account IO.
    runtime();need(R!=DEPLOY,'STAGE_FROM_SOURCE_ONLY')
    for f,_,d in FILES:pin(f,d)
    for p in (DEPLOY,DIR,BR,PIPE,GROSS,BHOST):need(not os.path.lexists(p),'NEW_PAIR_ROOT_ONLY')
    os.umask(0o077)
    for p in (DEPLOY,DIR,BR,PIPE,GROSS,BHOST):p.mkdir(mode=0o700)
    write_bytes(DEPLOY/'orchestrate.py',Path(__file__).read_bytes())
    for f,q,d in FILES:write_bytes(q,f.read_bytes());pin(q,d)
    print(json.dumps({'scope':SCOPE,'status':'PASS_PRESTAGED_SOURCE_ONLY','actual_requests':0,'real_orders':0},sort_keys=True))
def sealed_old():
    # Existence only; no user data or old proof payload read or reused.
    old_d=H/'df-fr-market-scale-um-same-market-economic-directory-20270102-private-r1'
    old_b=H/'df-fr-public-bracket-capture-20270102-shared-a-economic-private-r1'
    old_p=H/'df-fr-um-shared-a-economic-preflight-20270102-future-private-r1'
    need(all((old_d/n).is_file() for n in ('directory-attempt.json','UM-receipt.private.json','technical.json')) and all((old_b/n).is_file() for n in ('reservation.private.json','receipt.private.json')) and not (old_p/'registration-reserved.json').exists(),'OLD_SCOPE_NOT_EXPECTED_SEALED')
def local_b_guard(P,*,prep_seconds):
    # Metadata-only causal capability, no old economics or raw market payload.
    A,U,d,c,pre,terminal=P.source_proof();epoch=A.current_source_guard(U,d)
    B=load(B_SOURCE,BHOST_PIN,'b_preflight_host');at=B.prerequisite(A,U,d,c,pre);sealed=B.strict_b_prior(A,d,c,pre)
    pin(PRIOR_ATOMIC/'orchestrate.py',PRIOR_ATOMIC_PIN);t=read(PRIOR_ATOMIC/'technical.json');pa=read(PRIOR_ATOMIC/'authorized.private.json')
    need(t=={'scope':'A_TYPED_QUANTITY_CARRY_PAIRED_FRESH_RULE_LOCAL_CHAIN_NO_NET','status':'PASS_A_TYPED_QUANTITY_CARRY_PAIRED_REFERENCE_ONLY','durable_consumer_locks':7,'net_evaluations':0,'real_orders':0,'new_ws':0} and pa['orchestrator_sha256']==PRIOR_ATOMIC_PIN and pa['gross_entry_sha256']==GP,'PRIOR_A_CARRY_ATOMIC_SEALED')
    aa=read(B.A_ACTUAL/'authorized.private.json');need(pa['source_epoch']==aa['source_epoch'] and pa['source_namespace']==d['namespace'] and (PRIOR_ATOMIC/'technical.json').stat().st_mtime_ns>(B.A_ACTUAL/'consumer-terminal.json').stat().st_mtime_ns,'PRIOR_A_CARRY_ATOMIC_BIND')
    W=A.load(B.WINDOW,B.WINDOW_PIN,'b_observed_geometry_guard');Q=A.load(B.RESOLVER,B.RESOLVER_PIN,'b_mark_preflight');fact,proof=B.mark_call(Q)
    need(fact['witness_mono_ns']>sealed['last_witness_done_ns'],'B_OBSERVED_PROSPECTIVE_CUT')
    need(proof['successor_namespace']==d['namespace'] and proof['successor_db_identity']==d['db_identity'] and proof['successor_generation']==epoch['generation'] and proof['successor_segment']==epoch['segment'] and fact['contract_id']==c['market_id'],'B_MARK_KLINE_SCOPE')
    mark_auth,_=Q.private(Q.MARK/'mark-authorized.private.json');now=time.monotonic_ns()
    need(now+(prep_seconds+B.LIMIT)*SEC<min(mark_auth['expires_mono_ns'],d['lease_end_ns']),'B_LEASE_RUNWAY')
    m=B.anchor_from(fact,proof,W)
    first=(m['event_ms']//60000+1+(prep_seconds+59)//60)*60000
    W.plan(m,d['namespace'],first,first+(B.TARGET-1)*60000,now,'B_INTRADAY_LEVERAGE')
    return A,U,d,c,pre,terminal,epoch,B.stable_identity(proof),at,sha(PRIOR_ATOMIC/'technical.json'),sealed
def expected(P):
    # Actual orchestrator-local source identity and previous terminal only.
    A,U,d,c,pre,terminal,epoch,mark_epoch,at,atomic,sealed=local_b_guard(P,prep_seconds=PREP_BOUND_SECONDS)
    return {'scope':SCOPE,'orchestrator_sha256':sha(Path(__file__)),'directory_entry_sha256':DP,'bracket_entry_sha256':BP,'pipeline_entry_sha256':PP,'review_entry_sha256':RP,'gross_entry_sha256':GP,'ast_python':str(AST),'mark_watchdog_python':str(MARK_PY),'source_namespace':d['namespace'],'source_epoch':epoch,'mark_epoch':mark_epoch,'prior_a_carry_terminal_sha256':at,'prior_a_carry_atomic_terminal_sha256':atomic,'sealed_strict_b':sealed,'b_host_sha256':BHOST_PIN,'source_market_id':c['market_id'],'source_prelock_sha256':pre,'prior_intent_terminal_sha256':terminal,'prior_gross_terminal_sha256':A.prior_gross(d,c,pre),'boot':d['boot'],'owner_approved_distinct_observed_schedule_reference_after_sealed_strict_b':True,'budget':{'directory_gets':1,'bapi_gets':1,'retries':0,'new_ws':0,'account_requests':0,'real_orders':0}}
def authorization(ex,created,expires):return {**ex,'created_mono_ns':created,'expires_mono_ns':expires}
def auth(a,ex,now):
    need(type(a)is dict and type(a.get('created_mono_ns'))is int and type(a.get('expires_mono_ns'))is int and a['created_mono_ns']<=now<a['expires_mono_ns']<=a['created_mono_ns']+120*SEC,'AUTH_FRESH')
    need(json.dumps(a,sort_keys=True)==json.dumps(authorization(ex,a['created_mono_ns'],a['expires_mono_ns']),sort_keys=True),'AUTH_BIND')
def child(args,timeout,cwd):
    # Never emit child raw stderr, exception body, paths, or unvalidated stdout.
    p=subprocess.run([str(x) for x in args],cwd=str(cwd),capture_output=True,text=True,timeout=timeout)
    need(p.returncode==0 and len(p.stdout)<=4096,'CHILD_LOCAL_HOLD')
    try:obj=json.loads(p.stdout)
    except (ValueError,TypeError):raise ValueError('CHILD_RESULT_HOLD')
    need(type(obj)is dict,'CHILD_RESULT_HOLD')
    return obj
def check_budget(obj,keys):
    need(all(type(obj.get(k))is int and obj[k]==v for k,v in keys.items()),'CHILD_BUDGET')
def actual():
    if R!=DEPLOY:return 78
    runtime();root(R);sealed_old()
    for p in (DIR,BR,PIPE,GROSS,BHOST):root(p)
    for _,f,h in FILES:pin(f,h)
    need(not any(os.path.lexists(p) for p in (R/'reservation.private.json',R/'technical.json',DIR/'directory-authorized.json',BR/'authorization.private.json',PIPE/'authorized.private.json',GROSS/'authorized.private.json',BHOST/'authorized.private.json')),'PAIR_SCOPE_CONSUMED')
    P=load(PIPE/'pipeline.py',PP,'atomic_replay');D=load(DIR/'bounded.py',DP,'atomic_single_directory');B=load(BR/'capture.py',BP,'atomic_bracket')
    ex=expected(P);a=read(R/'authorized.private.json');auth(a,ex,time.monotonic_ns())
    write(R/'reservation.private.json',{'scope':SCOPE,'fresh_pair_reserved':True,'retries':0})
    # Stage both exact capture authorizations before first GET.
    now=time.monotonic_ns()
    da={'scope':D.SCOPE,'entry_sha256':DP,'pins':{str(k):v for k,v in D.PINS.items()},'method':'GET','endpoint':D.ENDPOINT,'budget':D.BUDGET,'boot':D.boot(),'created_mono_ns':now,'expires_mono_ns':now+120*SEC}
    D.authorization(da,now,D.boot());write(DIR/'directory-authorized.json',da)
    ba=B.expected(now);B.exact_auth(ba,now);write(BR/'authorization.private.json',ba)
    def active_epoch(prep_seconds=0):
        # Native source guard at each transition; never continue after a gap.
        a0,u0,d0,c0,p0,t0,ep,me,at,atomic,sealed=local_b_guard(P,prep_seconds=prep_seconds)
        need(ep==ex['source_epoch'] and me==ex['mark_epoch'] and at==ex['prior_a_carry_terminal_sha256'] and atomic==ex['prior_a_carry_atomic_terminal_sha256'] and sealed==ex['sealed_strict_b'],'B_PREDECESSOR_OR_MARK_EPOCH_CHANGED')
        need(d0['namespace']==ex['source_namespace'] and c0['market_id']==ex['source_market_id'] and p0==ex['source_prelock_sha256'] and t0==ex['prior_intent_terminal_sha256'] and a0.prior_gross(d0,c0,p0)==ex['prior_gross_terminal_sha256'],'SOURCE_CHANGED')
        a0.current_source_guard(u0,d0,ex['source_epoch'])
    stage_name='DIRECTORY'
    try:
        active_epoch(PREP_BOUND_SECONDS)
        z=child([WATCHDOG,'--signal=KILL','45s',MARK_PY,'-B',DIR/'bounded.py','actual'],50,DIR)
        need(z.get('scope')==D.SCOPE and z.get('status')=='PASS_SINGLE_UM_COMPLETE_DIRECTORY_MARK_PROOF_ONLY' and z.get('complete_um_receipt') is True,'DIRECTORY_HOLD')
        check_budget(z,{'requests_attempted':1,'cm_requests':0,'ws_connections':0,'account_requests':0,'real_orders':0,'raw_values_output':0,'data_hashes_output':0})
        stage_name='BAPI'
        active_epoch(40+45+30)
        z=child([AST,'-B',BR/'capture.py','actual'],40,BR)
        need(z.get('scope')==B.SCOPE and z.get('http_status')==200 and z.get('content_type_class')=='JSON' and type(z.get('response_bytes'))is int and z['response_bytes']>0,'BAPI_HOLD')
        check_budget(z,{'attempted_get':1,'credential_reads':0,'redirects':0,'retries':0})
        # Capture projector may report UNKNOWN for the actual newer BAPI
        # envelope; authoritative local normalizer proves real row schema.
        stage_name='LOCAL_REPLAY'
        active_epoch(45+30)
        e,A,d,c,pre,t,dp,bp,_,_,_,_=P.proof();now=time.monotonic_ns()
        need(d['namespace']==ex['source_namespace'] and c['market_id']==ex['source_market_id'] and pre==ex['source_prelock_sha256'] and t==ex['prior_intent_terminal_sha256'] and A.prior_gross(d,c,pre)==ex['prior_gross_terminal_sha256'],'SOURCE_CHANGED')
        need(min(dp['fresh']['valid_until_ns'],bp['received_mono_ns']+P.AGE)>now+REQUIRED,'POST_CAPTURE_LEASE_INSUFFICIENT')
        write(PIPE/'authorized.private.json',P.authorization(e,now,now+120*SEC))
        z=child([AST,'-B',PIPE/'pipeline.py','actual'],45,PIPE)
        need(z.get('scope')==P.SCOPE and z.get('status')=='PASS_SAME_MARKET_REFERENCE_REGISTERED_REVIEW_DRAFTS_ONLY' and z.get('same_market_exact_reference') is True,'LOCAL_REFERENCE_HOLD')
        check_budget(z,{'actual_requests':0,'ws_connections':0,'real_orders':0,'net_evaluations':0,'raw_values_output':0,'data_hashes_output':0})
        stage_name='INDEPENDENT_REVIEW'
        active_epoch(30)
        z=child([AST,'-B',REVIEW_DEST,'actual'],30,PIPE)
        need(z.get('status')=='GO_INDEPENDENT_LOCAL_SAME_MARKET_MODEL_REVIEW_ONLY' and type(z.get('staged_files'))is int and z['staged_files']==4,'INDEPENDENT_REVIEW_HOLD')
        stage_name='B_HOST_PRELOCK'
        active_epoch()
        B=load(BHOST/'host.py',BHOST_PIN,'atomic_b_intraday_host')
        ident,A2,U2,W,V,Q,d2,c2,p2,model,fact,proof,current=B.context(GROSS)
        need(ident['source_epoch']==ex['source_epoch'] and ident['mark_epoch']==ex['mark_epoch'] and ident['prior_a_terminal_sha256']==ex['prior_a_carry_terminal_sha256'] and ident['sealed_strict_b']==ex['sealed_strict_b'] and d2['namespace']==ex['source_namespace'] and p2==ex['source_prelock_sha256'],'B_SOURCE_CHANGED')
        m=B.anchor_from(fact,proof,W);first=(m['event_ms']//60000+1)*60000
        now=time.monotonic_ns();W.plan(m,d2['namespace'],first,first+(B.TARGET-1)*60000,now,'B_INTRADAY_LEVERAGE')
        need(model['fresh']['valid_until_ns']>now+B.LIMIT*SEC,'B_MODEL_LEASE')
        write(BHOST/'authorized.private.json',B.authorize(ident,now,now+120*SEC))
        stage_name='B_INTRADAY_HOST'
        active_epoch()
        z=child([AST,'-B',BHOST/'host.py','actual'],500,BHOST)
        need(z.get('scope')==B.SCOPE and z.get('status')=='PASS_B_OBSERVED_SCHEDULE_BOUNDED_FLAT_REFERENCE_ONLY_NO_NET' and type(z.get('durable_consumer_locks'))is int and z['durable_consumer_locks']==B.TARGET,'B_FLAT_REFERENCE_HOLD')
        check_budget(z,{'actual_requests':0,'new_ws':0,'real_orders':0,'net_evaluations':0,'raw_values_output':0,'economic_values_output':0})
        need(type(z.get('strict_3s_counterfactual_pass_locks'))is int and type(z.get('strict_3s_counterfactual_hold_locks'))is int and z['strict_3s_counterfactual_pass_locks']+z['strict_3s_counterfactual_hold_locks']==B.TARGET and z.get('complete_mark_path')=='UNKNOWN_NOT_PROVED','B_OBSERVED_TERMINAL_COUNTS')
        out={'scope':SCOPE,'status':'PASS_B_OBSERVED_SCHEDULE_FLAT_REFERENCE_ONLY','durable_consumer_locks':B.TARGET,'strict_3s_counterfactual_pass_locks':z['strict_3s_counterfactual_pass_locks'],'strict_3s_counterfactual_hold_locks':z['strict_3s_counterfactual_hold_locks'],'complete_mark_path':'UNKNOWN_NOT_PROVED','net_evaluations':0,'real_orders':0,'new_ws':0}
    except Exception:
        out={'scope':SCOPE,'status':'HOLD_B_CHAIN_NO_RETRY','stage':stage_name,'net_evaluations':0,'real_orders':0,'new_ws':0}
    write(R/'technical.json',out);print(json.dumps(out,sort_keys=True));return 0 if out['status'].startswith('PASS_') else 78
if __name__=='__main__':
    try:
        if sys.argv[1:]==['stage']:stage();raise SystemExit(0)
        if sys.argv[1:]==['actual']:raise SystemExit(actual())
        raise SystemExit(78)
    except Exception:
        print(json.dumps({'scope':SCOPE,'status':'HOLD_UNARMED_OR_LOCAL_GATE','real_orders':0,'new_ws':0},sort_keys=True));raise SystemExit(78)

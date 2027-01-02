"""Paired min-open atomic local orchestration. Source-only staging has no market IO.
Actual requires explicit root authorization after source-independent cold
review. Exactly one fresh public directory and BAPI GET, then local proof,
independent reviewer and one bounded shared-source A gross/fee reference.
Never read/re-age old captures or retry failed stage."""
from pathlib import Path
import hashlib,importlib.util,json,os,stat,subprocess,sys,time
H=Path.home();R=Path(__file__).resolve().parent
DEPLOY=H/'df-fr-um-two-version-phase2-atomic-20270102-future-private-r3'
DIR=H/'df-fr-market-scale-um-two-version-phase2-directory-20270102-private-r3'
BR=H/'df-fr-public-bracket-capture-20270102-two-version-phase2-private-r3'
PIPE=H/'df-fr-um-two-version-phase2-preflight-20270102-future-private-r3'
GROSS=H/'df-fr-um-two-version-phase2-model-20270102-future-private-r3'
D_SRC=H/'df-fr-market-scale-um-directory-single-r1-20270101-source-only/bounded.py';DP='d9334eb1a2b404b46ca6db537a414f79a76b402f6493bcd707febe2c888b1586'
B_SRC=H/'df-fr-public-bracket-capture-20270102-refresh-source-only-r1/capture.py';BP='138289be6b1c01b8a5e0ecfc0d074df2917f5b29997cf2492bcb4b3fba62993e'
P_SRC=H/'df-fr-um-two-version-carry-20270102-source-only-r3/phase2/pipeline.py';PP='76ab7e2c3026ca4f6b5fa4d4840bc6541134dd13524ba312a6f8d8fe6323cdeb'
G_SRC=H/'df-fr-um-typed-quantity-carry-20270102-source-only-r1/host.py';GP='d24096949240b8703efda51920e75ef960960e821aef9852520f2de398894222'
REVIEW_SRC=H/'df-fr-um-two-version-carry-20270102-source-only-r3/phase2/review.py';RP='87f41ff8861f3accd939712b981829ebf3ea8ba1956a409d3f6b64d6acb12e30'
REVIEW_DEST=PIPE/'review.py'
AST=H/'df-fr-usdm-ast-compatible-env-20261229-private/venv/bin/python'
MARK_PY=H/'df-fr-binance-ws-qualification-20261229-private/venv/bin/python'
WATCHDOG=Path('/usr/bin/timeout');WATCHDOG_PIN='12690a043dfd555a6c14ccc1564f5649c18f1762c0d6ff66729948130898ec52'
SCOPE='TWO_VERSION_PHASE_2_FRESH_RULE_MODEL_LOCAL_CHAIN_ONLY'
SEC=10**9;REQUIRED=490*SEC
CONTINUOUS=H/'df-fr-um-two-version-carry-20270102-future-private-r3'
OWNER_GUARD=H/'df-fr-um-two-version-carry-20270102-source-only-r3/parent_guard.py';OWNER_GUARD_PIN='d4ebacf9670da450b15767c16205947f09240c1d9d2cd735a83d8f449823dcd6'
FILES=((D_SRC,DIR/'bounded.py',DP),(B_SRC,BR/'capture.py',BP),(P_SRC,PIPE/'pipeline.py',PP),(G_SRC,GROSS/'host.py',GP),(REVIEW_SRC,REVIEW_DEST,RP))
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
    for p in (DEPLOY,DIR,BR,PIPE,GROSS):need(not os.path.lexists(p),'NEW_PAIR_ROOT_ONLY')
    os.umask(0o077)
    for p in (DEPLOY,DIR,BR,PIPE,GROSS):p.mkdir(mode=0o700)
    write_bytes(DEPLOY/'orchestrate.py',Path(__file__).read_bytes())
    for f,q,d in FILES:write_bytes(q,f.read_bytes());pin(q,d)
    print(json.dumps({'scope':SCOPE,'status':'PASS_PRESTAGED_SOURCE_ONLY','actual_requests':0,'real_orders':0},sort_keys=True))
def sealed_old():
    # Existence only; no user data or old proof payload read or reused.
    old_d=H/'df-fr-market-scale-um-same-market-economic-directory-20270102-private-r1'
    old_b=H/'df-fr-public-bracket-capture-20270102-shared-a-economic-private-r1'
    old_p=H/'df-fr-um-shared-a-economic-preflight-20270102-future-private-r1'
    need(all((old_d/n).is_file() for n in ('directory-attempt.json','UM-receipt.private.json','technical.json')) and all((old_b/n).is_file() for n in ('reservation.private.json','receipt.private.json')) and not (old_p/'registration-reserved.json').exists(),'OLD_SCOPE_NOT_EXPECTED_SEALED')
def parent_refresh_proof(P,A,d,epoch):
    # Phase2 is not a free-running acquisition: only one reservation from
    # the exact authorized new native host after its fourth durable lock.
    G=load(OWNER_GUARD,OWNER_GUARD_PIN,'phase2_expected_parent');G.check(allow_parent=True)
    root(CONTINUOUS);pa=read(CONTINUOUS/'authorized.private.json');mr=read(CONTINUOUS/'refresh-reserved.private.json')
    need(pa['scope']=='TWO_VERSION_NATIVE_CARRY_REFERENCE_ONLY_NO_NET' and pa['entry_sha256']==sha(CONTINUOUS/'host.py') and pa['refresh_entry_sha256']==sha(Path(__file__)) and pa['source_epoch']==epoch and pa['source_namespace']==d['namespace'],'PARENT_REFRESH_AUTH')
    need(pa['budget']=={'target_rows':12,'refresh_after_locks':4,'planned_refreshes':1,'directory_gets':1,'bapi_gets':1,'retries':0,'new_ws':0,'account_requests':0,'real_orders':0},'PARENT_REFRESH_BUDGET')
    need(mr['scope']=='ONE_PLANNED_ADJACENT_REFRESH_AFTER_DURABLE_LOCK' and mr['parent_authorization_sha256']==sha(CONTINUOUS/'authorized.private.json') and mr['source_epoch']==epoch and mr['locks']==4,'PARENT_REFRESH_RESERVATION')
    O=A.old_checkpoint();last=O.previous(CONTINUOUS/'consumer.sqlite');W=A.load(A.E/'window.py',A.W_PIN,'parent_refresh_window')
    need(last is not None and last[1]==mr['prior_commit']['source_index'] and last[-1]==mr['prior_commit']['durable_witness_ns'] and last[-2]<last[-1] and W.digest(O.obj(last[5]))==mr['prior_commit']['state_digest'] and W.digest(O.obj(last[6]))==mr['prior_receipt_digest'],'PARENT_REFRESH_DURABLE_COMMIT')
    es=O.obj(last[5])['economic'];er=O.obj(last[6])
    need(es['bound_reference_version_id']==er['bound_reference_version_id']==mr['old_version_id'],'PARENT_REFRESH_OLD_VERSION')
    V=load(H/'df-fr-um-reference-rollover-seam-20270102-source-only-r1/versions.py','8d42118fa7c9af3549301be0b18b3fe57cf1b74a52dbf0e35649fbe9e4e35b27','refresh_registry_guard')
    z=V.chain(A.REGISTRY);need(z and z[-1]['version_id']==mr['old_version_id'],'REFRESH_OLD_HEAD_CHANGED')
    return sha(CONTINUOUS/'refresh-reserved.private.json')
def expected(P):
    # Actual orchestrator-local source identity and previous terminal only.
    A,U,d,c,pre,terminal=P.source_proof();epoch=A.current_source_guard(U,d);parent=parent_refresh_proof(P,A,d,epoch)
    return {'scope':SCOPE,'orchestrator_sha256':sha(Path(__file__)),'directory_entry_sha256':DP,'bracket_entry_sha256':BP,'pipeline_entry_sha256':PP,'review_entry_sha256':RP,'model_host_sha256':GP,'ast_python':str(AST),'mark_watchdog_python':str(MARK_PY),'source_namespace':d['namespace'],'source_epoch':epoch,'parent_refresh_reservation_sha256':parent,'source_market_id':c['market_id'],'source_prelock_sha256':pre,'prior_intent_terminal_sha256':terminal,'prior_gross_terminal_sha256':A.prior_gross(d,c,pre),'boot':d['boot'],'owner_approved_distinct_fresh_two_version_phase_2':True,'budget':{'directory_gets':1,'bapi_gets':1,'retries':0,'new_ws':0,'account_requests':0,'real_orders':0}}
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
    for p in (DIR,BR,PIPE,GROSS):root(p)
    for _,f,h in FILES:pin(f,h)
    need(not any(os.path.lexists(p) for p in (R/'reservation.private.json',R/'technical.json',DIR/'directory-authorized.json',BR/'authorization.private.json',PIPE/'authorized.private.json',GROSS/'authorized.private.json')),'PAIR_SCOPE_CONSUMED')
    P=load(PIPE/'pipeline.py',PP,'atomic_replay');D=load(DIR/'bounded.py',DP,'atomic_single_directory');B=load(BR/'capture.py',BP,'atomic_bracket')
    G=load(OWNER_GUARD,OWNER_GUARD_PIN,'phase2_actual_parent');G.check()
    ex=expected(P);a=read(R/'authorized.private.json');auth(a,ex,time.monotonic_ns());G.check()
    write(R/'reservation.private.json',{'scope':SCOPE,'fresh_pair_reserved':True,'retries':0})
    # Stage both exact capture authorizations before first GET.
    now=time.monotonic_ns()
    da={'scope':D.SCOPE,'entry_sha256':DP,'pins':{str(k):v for k,v in D.PINS.items()},'method':'GET','endpoint':D.ENDPOINT,'budget':D.BUDGET,'boot':D.boot(),'created_mono_ns':now,'expires_mono_ns':now+120*SEC}
    D.authorization(da,now,D.boot());write(DIR/'directory-authorized.json',da)
    ba=B.expected(now);B.exact_auth(ba,now);write(BR/'authorization.private.json',ba)
    def active_epoch():
        # Native source guard at each transition; never continue after a gap.
        G.check();a0,u0,d0,c0,p0,t0=P.source_proof()
        need(d0['namespace']==ex['source_namespace'] and c0['market_id']==ex['source_market_id'] and p0==ex['source_prelock_sha256'] and t0==ex['prior_intent_terminal_sha256'] and a0.prior_gross(d0,c0,p0)==ex['prior_gross_terminal_sha256'],'SOURCE_CHANGED')
        a0.current_source_guard(u0,d0,ex['source_epoch'])
    def prior_head():
        mk=read(CONTINUOUS/'refresh-reserved.private.json')
        need(sha(CONTINUOUS/'refresh-reserved.private.json')==ex['parent_refresh_reservation_sha256'],'REFRESH_RESERVATION_CHANGED')
        P0=load(H/'df-fr-um-reference-rollover-seam-20270102-source-only-r1/versions.py','8d42118fa7c9af3549301be0b18b3fe57cf1b74a52dbf0e35649fbe9e4e35b27','refresh_head_guard')
        z=P0.chain(P.source_proof()[0].REGISTRY);need(z and z[-1]['version_id']==mk['old_version_id'],'REFRESH_OLD_HEAD_CHANGED')
        return mk['old_version_id']
    stage_name='DIRECTORY'
    try:
        active_epoch();prior_head()
        z=child([WATCHDOG,'--signal=KILL','45s',MARK_PY,'-B',DIR/'bounded.py','actual'],50,DIR)
        need(z.get('scope')==D.SCOPE and z.get('status')=='PASS_SINGLE_UM_COMPLETE_DIRECTORY_MARK_PROOF_ONLY' and z.get('complete_um_receipt') is True,'DIRECTORY_HOLD')
        check_budget(z,{'requests_attempted':1,'cm_requests':0,'ws_connections':0,'account_requests':0,'real_orders':0,'raw_values_output':0,'data_hashes_output':0})
        stage_name='BAPI'
        active_epoch();prior_head()
        z=child([AST,'-B',BR/'capture.py','actual'],40,BR)
        need(z.get('scope')==B.SCOPE and z.get('http_status')==200 and z.get('content_type_class')=='JSON' and type(z.get('response_bytes'))is int and z['response_bytes']>0,'BAPI_HOLD')
        check_budget(z,{'attempted_get':1,'credential_reads':0,'redirects':0,'retries':0})
        # Capture projector may report UNKNOWN for the actual newer BAPI
        # envelope; authoritative local normalizer proves real row schema.
        stage_name='LOCAL_REPLAY'
        active_epoch();oldversion=prior_head()
        e,A,d,c,pre,t,dp,bp,_,_,_,_=P.proof();now=time.monotonic_ns();need(e['prior_registry_version']==oldversion,'REFRESH_OLD_HEAD_CHANGED')
        need(d['namespace']==ex['source_namespace'] and c['market_id']==ex['source_market_id'] and pre==ex['source_prelock_sha256'] and t==ex['prior_intent_terminal_sha256'] and A.prior_gross(d,c,pre)==ex['prior_gross_terminal_sha256'],'SOURCE_CHANGED')
        need(min(dp['fresh']['valid_until_ns'],bp['received_mono_ns']+P.AGE)>now+REQUIRED,'POST_CAPTURE_LEASE_INSUFFICIENT')
        G.check();write(PIPE/'authorized.private.json',P.authorization(e,now,now+120*SEC))
        z=child([AST,'-B',PIPE/'pipeline.py','actual'],45,PIPE)
        need(z.get('scope')==P.SCOPE and z.get('status')=='PASS_SAME_MARKET_REFERENCE_REGISTERED_REVIEW_DRAFTS_ONLY' and z.get('same_market_exact_reference') is True,'LOCAL_REFERENCE_HOLD')
        check_budget(z,{'actual_requests':0,'ws_connections':0,'real_orders':0,'net_evaluations':0,'raw_values_output':0,'data_hashes_output':0})
        stage_name='INDEPENDENT_REVIEW'
        active_epoch()
        z=child([AST,'-B',REVIEW_DEST,'actual'],30,PIPE)
        need(z.get('status')=='GO_INDEPENDENT_LOCAL_SAME_MARKET_MODEL_REVIEW_ONLY' and type(z.get('staged_files'))is int and z['staged_files']==4,'INDEPENDENT_REVIEW_HOLD')
        stage_name='MODEL_READY'
        active_epoch()
        model=read(GROSS/'model.private.json');now=time.monotonic_ns()
        need(model['kind']=='INDEPENDENT_ACTUAL_SAME_PRODUCT_FRESH_RULE_FEE_REVIEW' and model['intent_terminal_sha']==ex['prior_intent_terminal_sha256'] and model['fresh']['valid_until_ns']>now+480*SEC,'MODEL_LEASE')
        G.check();out={'scope':SCOPE,'status':'PASS_TWO_VERSION_FRESH_MODEL_READY_ONLY','net_evaluations':0,'real_orders':0,'new_ws':0}
    except Exception:
        out={'scope':SCOPE,'status':'HOLD_TWO_VERSION_MODEL_CHAIN_NO_RETRY','stage':stage_name,'net_evaluations':0,'real_orders':0,'new_ws':0}
    write(R/'technical.json',out);print(json.dumps(out,sort_keys=True));return 0 if out['status'].startswith('PASS_') else 78
if __name__=='__main__':
    try:
        if sys.argv[1:]==['stage']:stage();raise SystemExit(0)
        if sys.argv[1:]==['actual']:raise SystemExit(actual())
        raise SystemExit(78)
    except Exception:
        print(json.dumps({'scope':SCOPE,'status':'HOLD_UNARMED_OR_LOCAL_GATE','real_orders':0,'new_ws':0},sort_keys=True));raise SystemExit(78)

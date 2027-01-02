"""Future A cohort on one admitted shared UM journal. No network or orders.
Source-only location cannot run. Only new independent private checkpoint.
Existing native checkpoint handles transactional decision+durable witness.
Actual gross/fee path additionally requires independently reviewed local
same-product fresh directory+registry+manual fee binding; no fallback."""
from pathlib import Path
import ast,hashlib,importlib.util,json,os,sqlite3,stat,sys,time,types,fcntl
H=Path.home();R=Path(__file__).resolve().parent
DEPLOY=H/'df-fr-um-shared-a-consumer-20270102-future-private-r2'
SOURCE=H/'df-fr-um-shared-resident-20270102-future-private-r3'
DIR=H/'df-fr-market-scale-um-shared-resident-directory-20270102-private-r3'
E=H/'df-fr-um-windowed-cultivation-20270102-source-only-r1'
OBS=H/'df-fr-base-spot-observer-long-r1r2-cohort02-20270101-private/observer.py'
OBS_PIN='515787b03b31d7ce3186843e9f9fadacb21ad28f7050d8d4966488771ca7e1e5'
S_PIN='0fad5f7846b5416def7d754a676b62040e63cc88491e61acd55e46e327118df9'
RESIDENT_PIN='5e9b16a73758ded559f869fad1156d02a2c4ce91db2ca5952c0ca81ad95cdbd2'
DRIVER_PIN='5a226b76cd5f834b0e68f3e092e71438484ad1f0ea6ac5bd0fb8c1cd22fe4059'
ADMISSION_PIN='96c8b1f46f5afa72ebb2d00d604c3b290e08f513cd929e251302c7a7647f097b'
I_PIN='726e0d05a93ad68c07f36022a84ffb2779ca21fbd60e806d603c30f83ff7d243'
W_PIN='cca7624239abb00aa1273867e56909b021f0f9227873eb878ca2b80c5f4ec76c'
V_PIN='77337915a2bf9b34e85461f57168d2e862e58834d588a04455023ae7da041e90'
REGISTRY=H/'df-fr-generic-rule-version-registry-20270102-private-r1'
SCOPE='A_SHARED_UM_1X_REFERENCE_ONLY_NO_NET'
CLOCK='WSL_MONOTONIC_LOCAL_BOOT';LIMIT=480;TARGET=5
MODES=('A_1X_INTENT_ONLY','A_1X_GROSS_MODELED_FEE_ONLY')
def need(v,r):
    if not v:raise ValueError(r)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def raw(p):
    need(p.resolve()==p and p.is_file() and not p.is_symlink(),'FILE')
    st=p.stat();need(st.st_uid==os.getuid() and stat.S_IMODE(st.st_mode)==0o600,'PRIVATE_FILE')
    return p.read_bytes()
def read(p):return json.loads(raw(p))
def pin(p,d):
    need(p.resolve()==p and p.is_file() and sha(p)==d,'CODE_PIN')
def load(p,d,name):
    pin(p,d);s=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(s);sys.modules[name]=m;s.loader.exec_module(m);return m
def load_reader(root):
    # Exact sibling dependency pins; avoid ambient working-directory imports.
    pin(root/'admission.py',ADMISSION_PIN)
    load(root/'stage_driver.py',DRIVER_PIN,'stage_driver')
    load(root/'resident.py',RESIDENT_PIN,'resident')
    return load(root/'shared_um.py',S_PIN,'shared_a_reader')
def old_checkpoint():
    pin(OBS,OBS_PIN)
    names={'need','canon','obj','verify_root','connect','sync_dir','init_db','previous','check_source_step','persist'}
    ns={'os':os,'stat':stat,'sqlite3':sqlite3,'json':json,'time':time}
    nodes=[x for x in ast.parse(OBS.read_text()).body if isinstance(x,ast.FunctionDef) and x.name in names]
    need({x.name for x in nodes}==names,'CHECKPOINT_SEAM')
    exec(compile(ast.Module(body=nodes,type_ignores=[]),'pinned_checkpoint','exec'),ns)
    return types.SimpleNamespace(**{k:ns[k] for k in names})
def marker(path,obj,O):
    data=O.canon(obj)+b'\n'
    fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
    with os.fdopen(fd,'wb') as f:f.write(data);f.flush();os.fsync(f.fileno())
    O.sync_dir(path.parent)
def boot():return Path('/proc/sys/kernel/random/boot_id').read_text().strip()
def source_identity(U,d):
    U.validate_descriptor(d,time.monotonic_ns(),boot())
    a=read(SOURCE/'source-authorized.private.json');ob=a['observed']
    need(sha(SOURCE/'source-authorized.private.json')==d['namespace'] and ob['namespace']==str(SOURCE) and ob['boot']==d['boot'] and ob['source']==d['source'],'SOURCE_AUTH_BIND')
    need(ob['local_pins']=={'admission.py':ADMISSION_PIN,'resident.py':RESIDENT_PIN,'stage_driver.py':DRIVER_PIN,'shared_um.py':S_PIN},'SOURCE_AUTH_CODE_PINS')
    pre=DIR/'batch-prelock.private.json';pr=raw(pre)
    need(hashlib.sha256(pr).hexdigest()==ob['directory_proof_pins']['batch-prelock.private.json'],'SOURCE_PRELOCK_PIN')
    z=json.loads(pr);need(type(z['configs'])is list and len(z['configs'])==2,'SOURCE_CONFIG')
    c=z['configs'][0];i=c['identity']
    need(c['source']==d['source'] and c['market_id']==ob['market_id'] and i['symbol']==d['symbol'] and i['base_asset'] not in ('BTC','ETH','SOL'),'SOURCE_PRODUCT')
    # Startup proof authenticates identity; it is NOT a fresh economic lease.
    return c,hashlib.sha256(pr).hexdigest()
def auth_expected(d,c,prelock,model_sha,mode,trial,created,expires):
    return {'scope':SCOPE,'entry_sha256':sha(Path(__file__)),'shared_reader_sha256':S_PIN,'shared_resident_sha256':RESIDENT_PIN,'shared_driver_sha256':DRIVER_PIN,'shared_admission_sha256':ADMISSION_PIN,'checkpoint_sha256':OBS_PIN,'intent_sha256':I_PIN,'window_sha256':W_PIN,'versions_sha256':V_PIN,'boot':d['boot'],'source_namespace':d['namespace'],'source_route':d['source'],'source_symbol':d['symbol'],'source_market_id':c['market_id'],'source_prelock_sha256':prelock,'model_proof_sha256':model_sha,'mode':mode,'trial_id':trial,'created_mono_ns':created,'expires_mono_ns':expires,'budget':{'target_rows':TARGET,'max_seconds':LIMIT,'public_requests':0,'real_orders':0,'retries':0}}
def trial_identity(d,c,prelock,model_sha,mode,created,expires):
    payload={'scope':SCOPE,'boot':d['boot'],'source_namespace':d['namespace'],'source_route':d['source'],'source_market_id':c['market_id'],'source_prelock_sha256':prelock,'mode':mode,'model_sha':model_sha,'created_mono_ns':created,'expires_mono_ns':expires,'entry_sha256':sha(Path(__file__))}
    return hashlib.sha256(json.dumps(payload,sort_keys=True,separators=(',',':')).encode()).hexdigest()
def auth(a,d,c,prelock,model_sha,now):
    need(type(a)is dict and a.get('mode') in MODES and type(a.get('trial_id'))is str and len(a['trial_id'])==64 and all(x in '0123456789abcdef' for x in a['trial_id']),'AUTH_SCOPE')
    t=a['created_mono_ns'];u=a['expires_mono_ns'];need(type(t)is int and type(u)is int and t<=now<u<=t+120*10**9 and now+LIMIT*10**9<d['lease_end_ns'],'AUTH_FRESH')
    need(a['trial_id']==trial_identity(d,c,prelock,model_sha,a['mode'],t,u),'TRIAL_IDENTITY')
    want=auth_expected(d,c,prelock,model_sha,a['mode'],a['trial_id'],t,u)
    need(json.dumps(a,sort_keys=True)==json.dumps(want,sort_keys=True),'AUTH_BIND')
def reviewed_model(d,c,model,now):
    files=('directory-authorized.json','directory-attempt.json','UM-raw.private.json','UM-receipt.private.json','batch-prelock.private.json','technical.json')
    q=read(R/'independent_directory_review_sha.private.json')
    expected={'scope':'INDEPENDENT_FRESH_UM_DIRECTORY_BINDING','source_namespace':d['namespace'],'source_market_id':c['market_id'],'source_route':d['source'],'boot':d['boot'],'fresh':model['fresh']}
    need(type(q)is dict and set(q)==set(expected)|{'directory_root','directory_proof_pins','reviewed_ns'} and all(q[k]==v for k,v in expected.items()),'DIRECTORY_REVIEW_BIND')
    need(type(q['reviewed_ns']) is int and model['fresh']['observed_ns']<q['reviewed_ns']<=now<model['fresh']['valid_until_ns'],'DIRECTORY_REVIEW_FRESH')
    dr=Path(q['directory_root']);need(dr.resolve()==dr and dr.parent==H and dr.name.startswith('df-fr-market-scale-um-'),'DIRECTORY_REVIEW_ROOT')
    need(type(q['directory_proof_pins'])is dict and set(q['directory_proof_pins'])==set(files) and all(hashlib.sha256(raw(dr/n)).hexdigest()==q['directory_proof_pins'][n] for n in files),'DIRECTORY_REVIEW_CUSTODY')
    f=read(R/'independent_fee_review_sha.private.json')
    expected={'scope':'INDEPENDENT_OWNER_MANUAL_STANDARD_FEE_BINDING','source_namespace':d['namespace'],'source_market_id':c['market_id'],'boot':d['boot'],'manual_sha':model['manual_sha'],'native_fee_status':'UNKNOWN_OWNER_MANUAL_REFERENCE_ONLY'}
    need(type(f)is dict and set(f)==set(expected)|{'reviewed_ns'} and all(f[k]==v for k,v in expected.items()) and type(f['reviewed_ns']) is int and f['reviewed_ns']<=now,'FEE_REVIEW_BIND')
def callback(I,W,V,d,c,prelock,a,model):
    route=types.SimpleNamespace(market_key=('UM',d['symbol']),symbol=d['symbol'],stream=d['symbol'].lower()+'@kline_1m',source=d['source'])
    if a['mode']=='A_1X_INTENT_ONLY':
        # Ratio exploration only: no invented native leverage, margin or fee.
        need(model=={'kind':'A_INTENTS_WITHOUT_GENERIC_OR_MARK_AUTHORITY'},'INTENT_MODEL')
        p={'basis':'HYPOTHETICAL_RATIO_SEARCH_SPACE_NOT_MARGIN_PERMISSION','risk_cap':'1','fixed_target_ratio':'1/2','attempts_per_arm_per_cycle':2,'cycle':3,'pool_cap':8}
        return I.bind(route,c,prelock,p,mode=I.HOST,window_id=a['trial_id']),None
    # External independent preflight must examine fixed official fresh source
    # evidence, current registry and Owner fee evidence. Root authorization
    # pins every byte of this local model declaration; labels alone confer no authority.
    need(type(model)is dict and set(model)=={'kind','fresh','policy','manual_rule','manual_sha','version','independent_directory_review_sha','independent_fee_review_sha'} and model['kind']=='INDEPENDENT_ACTUAL_SAME_PRODUCT_FRESH_RULE_FEE_REVIEW','MODEL_SCOPE')
    for n in ('independent_directory_review_sha','independent_fee_review_sha'):
        p=R/(n+'.private.json');need(hashlib.sha256(raw(p)).hexdigest()==model[n],'INDEPENDENT_REVIEW_PIN')
    now=time.monotonic_ns();reviewed_model(d,c,model,now);cb,proof=V.bind_latest_host(REGISTRY,route,c,prelock,model['fresh'],d['boot'],CLOCK,now,model['policy'],model['manual_rule'],model['manual_sha'],window_id=a['trial_id'],experiment_mode='A_1X')
    need(proof['bound_reference_version_id']==model['version'] and proof['local_use_until_ns']>=now+LIMIT*10**9 and proof['actual_native_authority']=='HOLD' and proof['account_authority']=='UNKNOWN','MODEL_LEASE')
    return cb,proof
def step(O,U,W,db,cb,a,d,result,prior,prior_commit,cut,guard):
    # No raw data in model output. State and receipt stay in native private DB.
    z=W.advance_reference_only(cb,a['trial_id'],prior,d,result,cut,prior_commit)
    r=z['receipt'];need(r.get('net') is None and r.get('funding_status')=='UNKNOWN_NOT_ZERO' and r.get('real_orders')==0 and r.get('actual_fills')==0,'REFERENCE_SCOPE')
    if a['mode']=='A_1X_INTENT_ONLY':
        need(r.get('quantity') is None and r.get('pnl') is None and not r.get('partial_components'),'INTENT_NO_ECONOMICS')
    else:
        need(r.get('actual_executable_leverage')=='UNKNOWN' and all(W.Fraction(x['chosen_leverage'])==1 for x in r['virtual_rule_locks'].values()),'A_1X_REFERENCE')
    e=result['event'];item={'event':e,'source_index':e['record_index'],'seq':result['cursor']['last_seq'],'witness':result['witness_mono_ns']}
    old=O.previous(db);O.check_source_step(item,old,initial=prior is None)
    done=O.persist(db,item,z['state'],r,check=guard)
    cursor=U.advance_after_lock(result,done)
    pc={'window_id':a['trial_id'],'source_index':e['record_index'],'state_digest':W.digest(z['state']),'durable_witness_ns':done}
    return z['state'],pc,cursor
def actual():
    if R!=DEPLOY:return 78
    os.umask(0o077);O=old_checkpoint();O.verify_root(R)
    U=load_reader(SOURCE);I=load(E/'intent.py',I_PIN,'shared_a_intent');W=load(E/'window.py',W_PIN,'shared_a_window');V=None
    d=read(SOURCE/'source-identity.private.json');c,prelock=source_identity(U,d)
    ap=R/'authorized.private.json';mp=R/'model.private.json';ar=raw(ap);mr=raw(mp);a=json.loads(ar);model=json.loads(mr);ms=hashlib.sha256(mr).hexdigest()
    auth(a,d,c,prelock,ms,time.monotonic_ns())
    if a['mode']==MODES[1]:V=load(E/'versions.py',V_PIN,'shared_a_versions')
    cb,proof=callback(I,W,V,d,c,prelock,a,model)
    need(not any(os.path.lexists(R/n) for n in ('consumer-reserved.json','consumer.sqlite','consumer-terminal.json','consumer.lock')),'NEW_COHORT_ONLY')
    fd=os.open(R/'consumer.lock',os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
    try:
        fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
        auth(a,d,c,prelock,ms,time.monotonic_ns())
        marker(R/'consumer-reserved.json',{'scope':SCOPE,'mode':a['mode'],'actual_requests':0,'retries':0},O)
        db=R/'consumer.sqlite';O.init_db(db)
        deadline=time.monotonic_ns()+LIMIT*10**9
        cur=U.open_cursor(d,time.monotonic_ns(),d['boot']);prior=pc=None;n=0;status='HOLD_INCOMPLETE_COHORT'
        def guard():
            need(raw(ap)==ar and raw(mp)==mr and read(SOURCE/'source-identity.private.json')==d and boot()==d['boot'] and time.monotonic_ns()<deadline,'COHORT_SCOPE_CHANGED')
            U.validate_descriptor(d,time.monotonic_ns(),d['boot'])
            if proof is not None:
                need(all(hashlib.sha256(raw(R/(n+'.private.json'))).hexdigest()==model[n] for n in ('independent_directory_review_sha','independent_fee_review_sha')),'MODEL_REVIEW_CHANGED')
                need(V.bound_status(REGISTRY,proof['bound_reference_version_id'],d['boot'],time.monotonic_ns())=='BOUND_REFERENCE_CURRENT_LOCAL_MODEL_LEASE_ONLY' and time.monotonic_ns()<=proof['local_use_until_ns'],'MODEL_REFERENCE_EXPIRED')
        try:
            while n<TARGET and time.monotonic_ns()<deadline:
                guard();result=U.read_next(d,cur,time.monotonic_ns(),d['boot'])
                if result is None:time.sleep(.5);continue
                cut=time.monotonic_ns();prior,pc,cur=step(O,U,W,db,cb,a,d,result,prior,pc,cut,guard);n+=1
            if n==TARGET:status='PASS_A_BOUNDED_REFERENCE_ONLY'
        except Exception:status='HOLD_INCOMPLETE_COHORT'
        out={'scope':SCOPE,'mode':a['mode'],'status':status,'durable_consumer_locks':n,'actual_requests':0,'real_orders':0,'net_evaluations':0,'funding_status':'UNKNOWN_NOT_ZERO','raw_values_output':0,'economic_values_output':0}
        marker(R/'consumer-terminal.json',out,O);print(json.dumps(out,sort_keys=True));return 0 if status.startswith('PASS_') else 78
    finally:os.close(fd)
if __name__=='__main__':
    try:raise SystemExit(actual() if sys.argv[1:]==['actual'] else 78)
    except Exception:
        print(json.dumps({'scope':SCOPE,'status':'HOLD_PRECONDITION_OR_LOCAL_FAILURE','actual_requests':0,'real_orders':0,'raw_values_output':0,'economic_values_output':0},sort_keys=True))
        raise SystemExit(78)


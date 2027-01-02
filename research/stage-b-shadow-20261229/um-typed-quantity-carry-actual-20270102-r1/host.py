"""Future A cohort on one admitted shared UM journal. No network or orders.
Source-only location cannot run. Only new independent private checkpoint.
Existing native checkpoint handles transactional decision+durable witness.
Actual gross/fee path additionally requires independently reviewed local
same-product fresh directory+registry+manual fee binding; no fallback."""
from pathlib import Path
import ast,hashlib,importlib.util,json,os,sqlite3,stat,sys,time,types,fcntl,subprocess
H=Path.home();R=Path(__file__).resolve().parent
DEPLOY=H/'df-fr-um-typed-quantity-carry-20270102-future-private-r1'
PRIOR_GROSS=H/'df-fr-um-typed-quantity-reference-20270102-future-private-r1'
PRIOR_ATOMIC=H/'df-fr-um-typed-quantity-atomic-20270102-future-private-r1'
PRIOR_ATOMIC_PIN='9f6b53fde22363c5d3cdecf50f36bcd216f23c7cc3894d1eb8540058d64a56de'
PRIOR_GROSS_PIN='c54b311f074286937556af8bba4bf5d9262f354eb4342f6d7762f2139b995b39'
MIN_VARIANT=H/'df-fr-um-typed-quantity-reference-20270102-source-only-r1'
PRIOR_A=H/'df-fr-um-shared-a-consumer-20270102-future-private-r2'
PRIOR_A_PIN='27867b1d020470b3ee1a6f211e31c5aede0bc7fc817d65b12867043a3b9deec6'
OLD_SOURCE=H/'df-fr-um-shared-resident-20270102-future-private-r3'
SOURCE=H/'df-fr-um-shared-resident-successor-20270102-future-private-r4'
UNIT='df-fr-um-shared-resident-successor-20270102-r4.service'
UNIT_PATH=H/'.config/systemd/user'/UNIT
SOURCE_PY=H/'df-fr-wide-shadow-synthetic-20261229-private/readside-r1/venv/bin/python'
DIR=H/'df-fr-market-scale-um-shared-resident-directory-20270102-private-r3'
E=H/'df-fr-um-windowed-cultivation-20270102-source-only-r1'
OBS=H/'df-fr-base-spot-observer-long-r1r2-cohort02-20270101-private/observer.py'
OBS_PIN='515787b03b31d7ce3186843e9f9fadacb21ad28f7050d8d4966488771ca7e1e5'
S_PIN='a4c428e24489a50d213b4323509555e0a1f01593f534b87b98d586e761c92acb'
RESIDENT_PIN='e7f0fbf1f6424795799c9de0b87d7121103ebfbc57159c35a0e665f0698d0623'
DRIVER_PIN='3e3eb4e313ff6db002745b45d926dfe2c21147e87641a55874d83aa36bd2644c'
ADMISSION_PIN='fdd71ec03abb1fcff88c6f3b9b8ee62bc271767890df89bada7c7e08278f327f'
I_PIN='726e0d05a93ad68c07f36022a84ffb2779ca21fbd60e806d603c30f83ff7d243'
W_PIN='cca7624239abb00aa1273867e56909b021f0f9227873eb878ca2b80c5f4ec76c'
V_PIN='0cdf68c8deaf58c20011bb74d514c3562d25391601bd33ce8f9312768afa520d'
REGISTRY=H/'df-fr-generic-rule-version-registry-20270102-private-r1'
SCOPE='A_SHARED_UM_1X_REFERENCE_ONLY_NO_NET'
CLOCK='WSL_MONOTONIC_LOCAL_BOOT';LIMIT=480;TARGET=7
MODES=('A_1X_INTENT_ONLY','A_1X_REPORTED_MIN_VS_MAX_ONLY_TYPED_QUANTITY_CARRY_REFERENCE')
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
def lineage(d):
    a=read(SOURCE/'source-authorized.private.json');ob=a['observed'];p=ob['prior']
    need(a['scope']=='ONE_CONTROLLED_SAME_ROUTE_UM_SUCCESSOR_NO_OLD_MUTATION' and sha(SOURCE/'source-authorized.private.json')==d['namespace'] and ob['namespace']==str(SOURCE) and ob['unit']==UNIT and p['boot']==d['boot'] and d['lease_end_ns']==a['expires_mono_ns']<=p['lease_end_ns'],'SUCCESSOR_AUTH_BIND')
    need(ob['local_pins']=={'admission.py':ADMISSION_PIN,'resident.py':RESIDENT_PIN,'stage_driver.py':DRIVER_PIN,'shared_um.py':S_PIN},'SOURCE_AUTH_CODE_PINS')
    for n in ('source-authorized.private.json','source-identity.private.json','resident-terminal.json'):
        need(hashlib.sha256(raw(OLD_SOURCE/n)).hexdigest()==p['marker_pins'][n],'PREDECESSOR_MARKER_PIN')
    od=read(OLD_SOURCE/'source-identity.private.json');oa=read(OLD_SOURCE/'source-authorized.private.json')
    need(p['namespace']==od['namespace']==p['marker_pins']['source-authorized.private.json'] and od['boot']==d['boot'] and od['source']==d['source'] and od['symbol']==d['symbol'] and od['lease_end_ns']==p['lease_end_ns'] and od['db_identity']!=d['db_identity'],'PREDECESSOR_IDENTITY')
    need(p['source_sha']==hashlib.sha256(d['source'].encode()).hexdigest() and oa['observed']['source']==d['source'] and oa['observed']['market_id']==p['market_id'],'PREDECESSOR_ROUTE')
    z=read(SOURCE/'source-lineage.private.json')
    want={'scope':'SAME_PRODUCT_NEW_INDEPENDENT_SOURCE_EPOCH','predecessor_namespace':p['namespace'],'predecessor_db_identity':od['db_identity'],'successor_namespace':d['namespace'],'successor_db_identity':d['db_identity'],'fence_stat':p['fence_stat'],'original_lease_end_ns':p['lease_end_ns'],'old_ledger_reused':False,'cross_gap_economics':False}
    need(z==want,'SUCCESSOR_LINEAGE')
    return z,oa['observed'],sha(SOURCE/'source-lineage.private.json')
def source_identity(U,d):
    U.validate_descriptor(d,time.monotonic_ns(),boot())
    z,ob,_=lineage(d)
    pre=DIR/'batch-prelock.private.json';pr=raw(pre)
    need(hashlib.sha256(pr).hexdigest()==ob['directory_proof_pins']['batch-prelock.private.json'],'SOURCE_PRELOCK_PIN')
    q=json.loads(pr);need(type(q['configs'])is list and len(q['configs'])==2,'SOURCE_CONFIG')
    c=q['configs'][0];i=c['identity']
    need(c['source']==d['source'] and c['market_id']==ob['market_id'] and i['symbol']==d['symbol'] and i['base_asset'] not in ('BTC','ETH','SOL'),'SOURCE_PRODUCT')
    return c,hashlib.sha256(pr).hexdigest()
def current_source_guard(U,d,previous=None):
    # No source payload, only existing reader metadata and service invocation.
    need(boot()==d['boot'],'SOURCE_BOOT_CHANGED');z,_,ls=lineage(d)
    a=read(SOURCE/'source-authorized.private.json')['observed']
    props=('ActiveState','SubState','MainPID','InvocationID','FragmentPath','LoadState','DropInPaths','NeedDaemonReload','ExecStart','Restart')
    cmd=['systemctl','--user','show',UNIT]
    for k in props:cmd+=['-p',k]
    p=subprocess.run(cmd,capture_output=True,text=True,timeout=3)
    q=dict(x.split('=',1) for x in p.stdout.splitlines() if '=' in x)
    need(p.returncode==0 and set(q)==set(props) and q['ActiveState']=='active' and q['SubState']=='running' and q['MainPID'].isdigit() and int(q['MainPID'])>0 and len(q['InvocationID'])==32 and all(x in '0123456789abcdef' for x in q['InvocationID']) and q['FragmentPath']==str(UNIT_PATH) and sha(UNIT_PATH)==a['unit_sha'] and q['LoadState']=='loaded' and q['DropInPaths']=='' and q['NeedDaemonReload']=='no' and q['Restart']=='no' and q['ExecStart'].startswith(f'{{ path={SOURCE_PY} ; argv[]={SOURCE_PY} -B {SOURCE}/admission.py ; ignore_errors=no ; ') and q['ExecStart'].count('argv[]=')==1,'SOURCE_UNIT_EPOCH')
    now=time.monotonic_ns();cur=U.open_cursor(d,now,d['boot'])
    need(0<=now-cur['last_witness_ns']<=90*10**9 and now+LIMIT*10**9<d['lease_end_ns'],'SOURCE_WITNESS_FRESH')
    op={'namespace':d['namespace'],'boot':d['boot'],'lineage_sha':ls,'invocation':q['InvocationID'],'pid':q['MainPID'],'generation':cur['generation'],'segment':cur['segment']}
    need(previous is None or op==previous,'SOURCE_EPOCH_CHANGED')
    # Prior typed cohort is already sealed. Same healthy or strictly newer
    # active epoch is allowed; new open_cursor imposes strictly future RX.
    prior=read(PRIOR_GROSS/'authorized.private.json')['source_epoch']
    need(all(type(e[k]) is int for e in (op,prior) for k in ('generation','segment')) and (op['generation'],op['segment'])>=(prior['generation'],prior['segment']),'PRIOR_PAIRED_EPOCH_REGRESSION')
    return op
def prior_intent(d,c,pre):
    z,_,_=lineage(d)
    pin(PRIOR_A/'host.py',PRIOR_A_PIN);prev=read(PRIOR_A/'consumer-terminal.json');pa=read(PRIOR_A/'authorized.private.json')
    need(prev['scope']==SCOPE and prev['mode']==MODES[0] and prev['status']=='PASS_A_BOUNDED_REFERENCE_ONLY' and type(prev['durable_consumer_locks'])is int and prev['durable_consumer_locks']==5 and prev['net_evaluations']==prev['real_orders']==0 and pa['source_namespace']==z['predecessor_namespace'] and pa['source_market_id']==c['market_id'] and pa['source_route']==d['source'] and pa['source_prelock_sha256']==pre and pa['mode']==MODES[0] and pa['entry_sha256']==PRIOR_A_PIN and pa['boot']==d['boot'],'PRIOR_INTENT_TERMINAL')
    need((PRIOR_A/'consumer-terminal.json').stat().st_mtime_ns>(PRIOR_A/'authorized.private.json').stat().st_mtime_ns,'PRIOR_INTENT_ORDER')
    return sha(PRIOR_A/'consumer-terminal.json')
def prior_gross(d,c,pre):
    pin(PRIOR_GROSS/'host.py',PRIOR_GROSS_PIN);t=read(PRIOR_GROSS/'consumer-terminal.json');a=read(PRIOR_GROSS/'authorized.private.json')
    need(a['entry_sha256']==PRIOR_GROSS_PIN and a['source_namespace']==d['namespace'] and a['source_lineage_sha256']==lineage(d)[2] and a['source_market_id']==c['market_id'] and a['source_route']==d['source'] and a['source_prelock_sha256']==pre and a['boot']==d['boot'] and a['mode']=='A_1X_REPORTED_MIN_VS_MAX_ONLY_TYPED_QUANTITY_REFERENCE','PRIOR_GROSS_IDENTITY')
    need(t['scope']==SCOPE and t['mode']==a['mode'] and t['status']=='PASS_A_BOUNDED_REFERENCE_ONLY' and t['durable_consumer_locks']==5 and t['net_evaluations']==t['real_orders']==0,'PRIOR_GROSS_TERMINAL')
    need((PRIOR_GROSS/'consumer-terminal.json').stat().st_mtime_ns>(PRIOR_GROSS/'authorized.private.json').stat().st_mtime_ns,'PRIOR_GROSS_ORDER')
    pin(PRIOR_ATOMIC/'orchestrate.py',PRIOR_ATOMIC_PIN);pt=read(PRIOR_ATOMIC/'technical.json');pa=read(PRIOR_ATOMIC/'authorized.private.json')
    need(pt=={'scope':'A_TYPED_QUANTITY_PAIRED_FRESH_RULE_LOCAL_CHAIN_NO_NET','status':'PASS_A_TYPED_QUANTITY_PAIRED_REFERENCE_ONLY','durable_consumer_locks':5,'net_evaluations':0,'real_orders':0,'new_ws':0} and pa['orchestrator_sha256']==PRIOR_ATOMIC_PIN and pa['gross_entry_sha256']==PRIOR_GROSS_PIN and pa['source_epoch']==a['source_epoch'],'PRIOR_ATOMIC_SEALED')
    need((PRIOR_ATOMIC/'technical.json').stat().st_mtime_ns>(PRIOR_GROSS/'consumer-terminal.json').stat().st_mtime_ns,'PRIOR_ATOMIC_TERMINAL_ORDER')
    return sha(PRIOR_GROSS/'consumer-terminal.json')
def auth_expected(d,c,prelock,model_sha,mode,trial,created,expires,epoch):
    return {'scope':SCOPE,'entry_sha256':sha(Path(__file__)),'shared_reader_sha256':S_PIN,'shared_resident_sha256':RESIDENT_PIN,'shared_driver_sha256':DRIVER_PIN,'shared_admission_sha256':ADMISSION_PIN,'checkpoint_sha256':OBS_PIN,'intent_sha256':I_PIN,'window_sha256':W_PIN,'versions_sha256':V_PIN,'boot':d['boot'],'source_namespace':d['namespace'],'source_lineage_sha256':lineage(d)[2],'source_epoch':epoch,'prior_gross_terminal_sha256':prior_gross(d,c,prelock),'source_route':d['source'],'source_symbol':d['symbol'],'source_market_id':c['market_id'],'source_prelock_sha256':prelock,'model_proof_sha256':model_sha,'mode':mode,'trial_id':trial,'created_mono_ns':created,'expires_mono_ns':expires,'budget':{'target_rows':TARGET,'max_seconds':LIMIT,'public_requests':0,'real_orders':0,'retries':0}}
def trial_identity(d,c,prelock,model_sha,mode,created,expires,epoch):
    payload={'scope':SCOPE,'boot':d['boot'],'source_namespace':d['namespace'],'source_lineage_sha256':lineage(d)[2],'source_epoch':epoch,'prior_gross_terminal_sha256':prior_gross(d,c,prelock),'source_route':d['source'],'source_market_id':c['market_id'],'source_prelock_sha256':prelock,'mode':mode,'model_sha':model_sha,'created_mono_ns':created,'expires_mono_ns':expires,'entry_sha256':sha(Path(__file__))}
    return hashlib.sha256(json.dumps(payload,sort_keys=True,separators=(',',':')).encode()).hexdigest()
def auth(a,d,c,prelock,model_sha,now,epoch):
    need(type(a)is dict and a.get('mode')==MODES[1] and type(a.get('trial_id'))is str and len(a['trial_id'])==64 and all(x in '0123456789abcdef' for x in a['trial_id']),'AUTH_SCOPE')
    t=a['created_mono_ns'];u=a['expires_mono_ns'];need(type(t)is int and type(u)is int and t<=now<u<=t+120*10**9 and now+LIMIT*10**9<d['lease_end_ns'],'AUTH_FRESH')
    need(a['trial_id']==trial_identity(d,c,prelock,model_sha,a['mode'],t,u,epoch),'TRIAL_IDENTITY')
    want=auth_expected(d,c,prelock,model_sha,a['mode'],a['trial_id'],t,u,epoch)
    need(json.dumps(a,sort_keys=True)==json.dumps(want,sort_keys=True),'AUTH_BIND')
def reviewed_model(d,c,prelock,model,now):
    files=('directory-authorized.json','directory-attempt.json','UM-raw.private.json','UM-receipt.private.json','same-market-proof.private.json','technical.json')
    q=read(R/'independent_directory_review_sha.private.json')
    expected={'scope':'INDEPENDENT_FRESH_UM_DIRECTORY_BINDING','source_namespace':d['namespace'],'source_market_id':c['market_id'],'source_route':d['source'],'boot':d['boot'],'fresh':model['fresh']}
    need(type(q)is dict and set(q)==set(expected)|{'directory_root','directory_proof_pins','reviewed_ns'} and all(q[k]==v for k,v in expected.items()),'DIRECTORY_REVIEW_BIND')
    need(type(q['reviewed_ns']) is int and model['fresh']['observed_ns']<q['reviewed_ns']<=now<model['fresh']['valid_until_ns'],'DIRECTORY_REVIEW_FRESH')
    dr=Path(q['directory_root']);need(dr.resolve()==dr and dr.parent==H and dr.name.startswith('df-fr-market-scale-um-'),'DIRECTORY_REVIEW_ROOT')
    need(type(q['directory_proof_pins'])is dict and set(q['directory_proof_pins'])==set(files) and all(hashlib.sha256(raw(dr/n)).hexdigest()==q['directory_proof_pins'][n] for n in files),'DIRECTORY_REVIEW_CUSTODY')
    same=read(dr/'same-market-proof.private.json')
    need(same['scope']=='SAME_EXISTING_SHARED_MARKET_FRESH_DIRECTORY_PROOF_ONLY' and same['source_namespace']==d['namespace'] and same['source_route']==d['source'] and same['source_market_id']==c['market_id'] and same['fresh']==model['fresh'] and same['actual_native_authority']=='HOLD','SAME_MARKET_PROOF_BIND')
    need(prior_intent(d,c,prelock)==model['intent_terminal_sha'],'PRIOR_INTENT_PIN')
    ev=read(R/'manual-fee-evidence.private.json');es=sha(R/'manual-fee-evidence.private.json')
    need(ev['scope']=='OWNER_MANUAL_UM_STANDARD_FEE_REFERENCE_ONLY' and ev['source_class']=='OWNER_ATTESTED_MANUAL_NOT_API' and ev['terms']==model['manual_rule']['terms'] and ev['actual_native_fee_status']=='UNKNOWN_NOT_API_NOT_CURRENT_ATTESTATION' and es==model['manual_rule']['evidence_sha256'],'FEE_EVIDENCE_PIN')
    f=read(R/'independent_fee_review_sha.private.json')
    expected={'scope':'INDEPENDENT_OWNER_MANUAL_STANDARD_FEE_BINDING','source_namespace':d['namespace'],'source_market_id':c['market_id'],'boot':d['boot'],'manual_sha':model['manual_sha'],'manual_evidence_sha':es,'native_fee_status':'UNKNOWN_OWNER_MANUAL_REFERENCE_ONLY'}
    need(type(f)is dict and set(f)==set(expected)|{'reviewed_ns'} and all(f[k]==v for k,v in expected.items()) and type(f['reviewed_ns']) is int and f['reviewed_ns']<=now,'FEE_REVIEW_BIND')
    current=same['current_metadata_config'];need(all(current[k]==c[k] for k in ('identity','market_id','source')),'TYPED_QUANTITY_CONFIG_BIND');return current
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
    need(type(model)is dict and set(model)=={'kind','fresh','policy','manual_rule','manual_sha','version','intent_terminal_sha','independent_directory_review_sha','independent_fee_review_sha'} and model['kind']=='INDEPENDENT_ACTUAL_SAME_PRODUCT_FRESH_RULE_FEE_REVIEW','MODEL_SCOPE')
    for n in ('independent_directory_review_sha','independent_fee_review_sha'):
        p=R/(n+'.private.json');need(hashlib.sha256(raw(p)).hexdigest()==model[n],'INDEPENDENT_REVIEW_PIN')
    now=time.monotonic_ns();current=reviewed_model(d,c,prelock,model,now)
    modes=V.A.MIN_MODES;callbacks={};proofs={}
    for m in modes:
        # Same 1x profile, target generator, initial virtual capital, fee,
        # source events and comparison IDs. Only undocumented-min handling
        # differs. Existing A diagnostic remains unchanged in prior archive.
        policy=dict(model['policy'],min_open_model=m)
        callbacks[m],proofs[m]=V.bind_latest_host(REGISTRY,route,c,prelock,model['fresh'],d['boot'],CLOCK,now,policy,model['manual_rule'],model['manual_sha'],quantity_config=current,window_id=a['trial_id'],experiment_mode='A_1X')
        p=proofs[m]
        need(p['bound_reference_version_id']==model['version'] and p['local_use_until_ns']>=now+LIMIT*10**9 and p['actual_native_authority']=='HOLD' and p['account_authority']=='UNKNOWN','MODEL_LEASE')
    def pair(state,event,*,window_phase='NORMAL'):
        need(state is None or set(state)==set(modes),'PAIR_STATE')
        out={m:callbacks[m](None if state is None else state[m],event,window_phase=window_phase) for m in modes}
        rs={m:o['receipt'] for m,o in out.items()}
        for m,r in rs.items():
            need(r['net'] is None and r['real_orders']==r['actual_fills']==0 and r['min_open_model']==m and r['actual_native_min_open_meaning']=='UNKNOWN','PAIR_SCOPE')
            need(all(W.Fraction(x['chosen_leverage'])==1 for x in r['virtual_rule_locks'].values()),'PAIR_1X')
        need(rs[modes[0]]['intent_receipt']==rs[modes[1]]['intent_receipt'],'PAIR_UNEQUAL_GENERATION')
        return {'state':{m:o['state'] for m,o in out.items()},'receipt':{'scope':'A_1X_PAIRED_MIN_OPEN_VIRTUAL_REFERENCE_ONLY','window_id':a['trial_id'],'window_phase':window_phase,'paired_receipts':rs,'actual_executable_leverage':'UNKNOWN','actual_native_min_open_meaning':'UNKNOWN','actual_native_authority':'HOLD','funding_status':'UNKNOWN_NOT_ZERO','net':None,'real_orders':0,'actual_fills':0}}
    proof=dict(proofs[modes[0]],local_use_until_ns=min(x['local_use_until_ns'] for x in proofs.values()))
    return pair,proof
def step(O,U,W,db,cb,a,d,result,prior,prior_commit,cut,guard):
    # No raw data in model output. State and receipt stay in native private DB.
    z=W.advance_reference_only(cb,a['trial_id'],prior,d,result,cut,prior_commit)
    r=z['receipt'];need(r.get('net') is None and r.get('funding_status')=='UNKNOWN_NOT_ZERO' and r.get('real_orders')==0 and r.get('actual_fills')==0,'REFERENCE_SCOPE')
    if a['mode']=='A_1X_INTENT_ONLY':
        need(r.get('quantity') is None and r.get('pnl') is None and not r.get('partial_components'),'INTENT_NO_ECONOMICS')
    else:
        need(r.get('actual_executable_leverage')=='UNKNOWN' and type(r.get('paired_receipts'))is dict and len(r['paired_receipts'])==2,'A_PAIRED_1X_REFERENCE')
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
    d=read(SOURCE/'source-identity.private.json');c,prelock=source_identity(U,d);epoch=current_source_guard(U,d)
    ap=R/'authorized.private.json';mp=R/'model.private.json';ar=raw(ap);mr=raw(mp);a=json.loads(ar);model=json.loads(mr);ms=hashlib.sha256(mr).hexdigest()
    auth(a,d,c,prelock,ms,time.monotonic_ns(),epoch)
    if a['mode']==MODES[1]:V=load(MIN_VARIANT/'versions.py',V_PIN,'shared_a_min_versions')
    cb,proof=callback(I,W,V,d,c,prelock,a,model)
    need(not any(os.path.lexists(R/n) for n in ('consumer-reserved.json','consumer.sqlite','consumer-terminal.json','consumer.lock')),'NEW_COHORT_ONLY')
    fd=os.open(R/'consumer.lock',os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
    try:
        fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
        auth(a,d,c,prelock,ms,time.monotonic_ns(),epoch)
        marker(R/'consumer-reserved.json',{'scope':SCOPE,'mode':a['mode'],'actual_requests':0,'retries':0},O)
        db=R/'consumer.sqlite';O.init_db(db)
        deadline=time.monotonic_ns()+LIMIT*10**9
        cur=U.open_cursor(d,time.monotonic_ns(),d['boot']);prior=pc=None;n=0;status='HOLD_INCOMPLETE_COHORT'
        def guard():
            need(raw(ap)==ar and raw(mp)==mr and read(SOURCE/'source-identity.private.json')==d and boot()==d['boot'] and time.monotonic_ns()<deadline,'COHORT_SCOPE_CHANGED')
            U.validate_descriptor(d,time.monotonic_ns(),d['boot'])
            need(lineage(d)[2]==a['source_lineage_sha256'],'COHORT_LINEAGE_CHANGED')
            if proof is not None:
                need(all(hashlib.sha256(raw(R/(n+'.private.json'))).hexdigest()==model[n] for n in ('independent_directory_review_sha','independent_fee_review_sha')),'MODEL_REVIEW_CHANGED')
                need(V.bound_status(REGISTRY,proof['bound_reference_version_id'],d['boot'],time.monotonic_ns())=='BOUND_REFERENCE_CURRENT_LOCAL_MODEL_LEASE_ONLY' and time.monotonic_ns()<=proof['local_use_until_ns'],'MODEL_REFERENCE_EXPIRED')
        try:
            while n<TARGET and time.monotonic_ns()<deadline:
                guard();result=U.read_next(d,cur,time.monotonic_ns(),d['boot'])
                if result is None:time.sleep(.5);continue
                current_source_guard(U,d,epoch);cut=time.monotonic_ns();prior,pc,cur=step(O,U,W,db,cb,a,d,result,prior,pc,cut,guard);n+=1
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


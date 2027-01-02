"""Future same-market A economics evidence replay. No HTTP/WS in this entry.
The two independently authorized existing public captures run separately.
Only new immutable local evidence, existing generic registry append, review
drafts; no actual account/native authority or final net economics."""
from pathlib import Path
import hashlib,importlib.util,json,os,runpy,stat,sys,time
H=Path.home();R=Path(__file__).resolve().parent
DEPLOY=H/'df-fr-um-two-version-phase2-preflight-20270102-future-private-r3'
DIR=H/'df-fr-market-scale-um-two-version-phase2-directory-20270102-private-r3'
BR=H/'df-fr-public-bracket-capture-20270102-two-version-phase2-private-r3'
SRC=H/'df-fr-um-typed-quantity-carry-20270102-source-only-r1/host.py'
SRC_PIN='d24096949240b8703efda51920e75ef960960e821aef9852520f2de398894222'
DP='d9334eb1a2b404b46ca6db537a414f79a76b402f6493bcd707febe2c888b1586'
BP='138289be6b1c01b8a5e0ecfc0d074df2917f5b29997cf2492bcb4b3fba62993e'
NP=H/'df-fr-public-bracket-normalizer-20270102-source-only-r1/normalize.py'
N_PIN='e9c7d69c24a58780f74d05b090dc8979dccc25049613ee51c2c194614ee56adf'
E=H/'df-fr-um-windowed-cultivation-20270102-source-only-r1';VP='77337915a2bf9b34e85461f57168d2e862e58834d588a04455023ae7da041e90'
F_PATH=H/'df-fr-um-owner-manual-fee-reference-20270101-source-only-r1/manual_fee.py';F_PIN='d382d5a8daa7fa1eec737046af9b97ef29367cd19ea078f8cc694080c4a00093'
SCOPE='UM_TWO_VERSION_PHASE_2_FRESH_MODEL_LOCAL_REPLAY_ONLY'
SEC=10**9;AGE=600*SEC;REQUIRED_FUTURE=480*SEC
OWNER_GUARD=H/'df-fr-um-two-version-carry-20270102-source-only-r3/parent_guard.py';OWNER_GUARD_PIN='d4ebacf9670da450b15767c16205947f09240c1d9d2cd735a83d8f449823dcd6'
DIR_NAMES=('directory-authorized.json','directory-attempt.json','UM-raw.private.json','UM-receipt.private.json','technical.json')
B_NAMES=('authorization.private.json','reservation.private.json','response.private.bin','receipt.private.json')
def need(v,r):
    if not v:raise ValueError(r)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def raw(p):
    need(p.resolve()==p and p.is_file() and not p.is_symlink() and p.stat().st_uid==os.getuid() and stat.S_IMODE(p.stat().st_mode)==0o600,'PRIVATE_FILE')
    return p.read_bytes()
def read(p):return json.loads(raw(p))
def pin(p,d):need(p.resolve()==p and p.is_file() and sha(p)==d,'CODE_PIN')
def load(p,d,n):
    pin(p,d);s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);sys.modules[n]=m;s.loader.exec_module(m);return m
def private_root(p):
    need(p.resolve()==p and p.parent==H and p.is_dir() and not p.is_symlink() and p.stat().st_uid==os.getuid() and stat.S_IMODE(p.stat().st_mode)==0o700,'PRIVATE_ROOT')
def typed_directory(D,c,pre,desc):
    private_root(DIR);pin(DIR/'bounded.py',DP)
    files={n:raw(DIR/n) for n in DIR_NAMES};pins={n:hashlib.sha256(v).hexdigest() for n,v in files.items()}
    a,res,st,out=[D.parse(files[n]) for n in ('directory-authorized.json','directory-attempt.json','UM-receipt.private.json','technical.json')]
    rb=files['UM-raw.private.json'];boot=D.boot();D.authorization(a,st['start_mono'],boot)
    need(res=={'scope':D.SCOPE,'request_budget':1,'no_retry':True,'watchdog_seconds':45},'DIRECTORY_RESERVATION')
    need(out.get('scope')==D.SCOPE and out.get('status')=='PASS_SINGLE_UM_COMPLETE_DIRECTORY_MARK_PROOF_ONLY' and out.get('complete_um_receipt') is True and out.get('required_sol_identity_verified') is True and all(type(out.get(k))is int and out[k]==v for k,v in {'requests_attempted':1,'cm_requests':0,'ws_connections':0,'account_requests':0,'raw_values_output':0,'data_hashes_output':0,'real_orders':0}.items()),'DIRECTORY_TERMINAL')
    mark,q,u,S,snap,strict,pick=D.ready_tools()
    need(q.stamp_valid(st,'UM',D.ENDPOINT,st['epoch'],boot,rb),'DIRECTORY_RECEIPT')
    mt=[(DIR/n).stat().st_mtime_ns for n in DIR_NAMES]
    need(mt[0]<=mt[1]<=st['start_wall']<=st['end_wall']<=mt[2]<=mt[3]<=mt[4]<=time.time_ns() and st['boot']==desc['boot']==boot and 0<=time.monotonic_ns()-st['end_mono']<=AGE and 0<=time.time_ns()-st['end_wall']<=AGE,'DIRECTORY_CHRONOLOGY')
    um=u.full_raw(rb);us=q.full_symbols(u,S,um,'UM');cat=list(S.catalog('UM',um['symbols'],0));need(len(cat)==len(us) and len({i.symbol for i in cat})==len(cat),'DIRECTORY_UNIQUE')
    lookup={i.symbol:i for i in cat};i=lookup.get(desc['symbol'])
    need(i is not None and i.eligible and i.product=='USDM_PERPETUAL' and i.symbol==desc['symbol'] and i.quote==i.settlement=='USDT','SAME_MARKET_ELIGIBLE')
    x=c['identity'];need(i.base==x['base_asset'] and i.quote==x['quote_asset'] and i.settlement==x['settle_asset'],'SAME_MARKET_IDENTITY')
    # Reuse official full directory's existing product/filter validator for this
    # already admitted market. No disjoint selector and no new market prelock.
    _,p,s,_,_,_,_,_=q.modules()
    shaped={'USDM_PERPETUAL':{'schema':'df-fr/research-universe-proposals/v1','selected_market_ids':[c['market_id']],'rows':[{'market_id':c['market_id'],'identity':x,'disposition':'RESEARCH_OBSERVATION_PROPOSAL_ONLY','execution_authorized':False,'formal_qualification':'NOT_EVALUATED','compatible_material_ids':[]}]}}
    new=p.source_config(shaped,um,s.D.positive)
    need(all(new[k]==c[k] for k in ('identity','market_id','source')) and new['source']==desc['source'],'CURRENT_MARKET_CONFIG')
    fresh={'kind':'HOST_VERIFIED_UM_DIRECTORY_RESEARCH_ONLY','instrument':['BINANCE','UM_PERPETUAL',i.symbol,i.base,i.quote,i.settlement],'market_id':c['market_id'],'prelock_digest':pre,'boot':boot,'observed_ns':st['end_mono'],'valid_until_ns':st['end_mono']+AGE}
    # Generic snapshot join remains historical reference, not account/native authority.
    dproof={'raw_sha256':pins['UM-raw.private.json'],'receipt_sha256':pins['UM-receipt.private.json'],'historical_only':True}
    proof={'scope':'SAME_EXISTING_SHARED_MARKET_FRESH_DIRECTORY_PROOF_ONLY','source_namespace':desc['namespace'],'source_route':desc['source'],'source_market_id':c['market_id'],'source_prelock_sha256':pre,'fresh':fresh,'directory_proof_pins':pins,'current_metadata_config':new,'actual_native_authority':'HOLD'}
    need(all(hashlib.sha256(raw(DIR/n)).hexdigest()==v for n,v in pins.items()),'DIRECTORY_CHANGED')
    return lookup,dproof,proof
def source_proof():
    A=load(SRC,SRC_PIN,'existing_r3_a_host')
    U=A.load_reader(A.SOURCE);d=A.read(A.SOURCE/'source-identity.private.json');c,pre=A.source_identity(U,d)
    terminal=A.prior_intent(d,c,pre);A.prior_gross(d,c,pre)
    B=load(H/'df-fr-um-shared-b-intraday-20270102-source-only-r2/host.py','7663cbba8b2ae0d70067eeef248ef8233119298b5dada1d55ce735c0c11befb8','two_version_prior_carry');B.prerequisite(A,U,d,c,pre)
    return A,U,d,c,pre,terminal
def proof():
    A,U,d,c,pre,terminal=source_proof()
    D=load(DIR/'bounded.py',DP,'same_market_single_get_reader')
    cat,dproof,dp=typed_directory(D,c,pre,d)
    private_root(BR);pin(BR/'capture.py',BP)
    bpins={n:hashlib.sha256(raw(BR/n)).hexdigest() for n in B_NAMES}
    pin(NP,N_PIN);N=runpy.run_path(str(NP));g=N['capture'].__globals__;g['B']=BR
    doc,bproof=N['capture']()
    need(bproof['capture_boot']==d['boot'] and dp['fresh']['observed_ns']<bproof['received_mono_ns']<time.monotonic_ns() and bproof['receipt_sha256']==bpins['receipt.private.json'],'CAPTURE_ORDER_CUSTODY')
    V=load(E/'versions.py',VP,'current_window_registry_version_writer')
    prior=V.chain(A.REGISTRY);old_version=prior[-1]['version_id'] if prior else None
    expected={'scope':SCOPE,'entry_sha256':sha(Path(__file__)),'source_host_sha256':SRC_PIN,'directory_entry_sha256':DP,'bracket_entry_sha256':BP,'normalizer_sha256':N_PIN,'registry_code_sha256':VP,'manual_fee_sha256':F_PIN,'boot':d['boot'],'source_namespace':d['namespace'],'source_lineage_sha256':A.lineage(d)[2],'source_market_id':c['market_id'],'source_prelock_sha256':pre,'intent_terminal_sha256':terminal,'prior_gross_terminal_sha256':A.prior_gross(d,c,pre),'directory_pins':dp['directory_proof_pins'],'bracket_pins':bpins,'prior_registry_version':old_version,'budget':{'new_public_requests':0,'new_ws':0,'account_requests':0,'real_orders':0,'reference_lease_ns':AGE}}
    g['directory']=lambda:(cat,dproof)
    return expected,A,d,c,pre,terminal,dp,bproof,bpins,V,N,doc
def authorization(expected,created,expires):
    return {**expected,'created_mono_ns':created,'expires_mono_ns':expires}
def auth(a,expected,now):
    need(type(a)is dict and type(a.get('created_mono_ns'))is int and type(a.get('expires_mono_ns'))is int and a['created_mono_ns']<=now<a['expires_mono_ns']<=a['created_mono_ns']+120*SEC,'AUTH_FRESH')
    need(json.dumps(a,sort_keys=True)==json.dumps(authorization(expected,a['created_mono_ns'],a['expires_mono_ns']),sort_keys=True),'AUTH_BIND')
def safe(status,rows=0,exact=False):
    return {'scope':SCOPE,'status':status,'snapshot_rows':rows,'same_market_exact_reference':exact,'actual_native_authority':'HOLD','account_authority':'UNKNOWN','net_evaluations':0,'actual_requests':0,'ws_connections':0,'real_orders':0,'raw_values_output':0,'data_hashes_output':0}
def actual():
    if R!=DEPLOY:return 78
    os.umask(0o077);private_root(R)
    G=load(OWNER_GUARD,OWNER_GUARD_PIN,'phase2_registry_parent_guard');G.check()
    ex,A,d,c,pre,terminal,dp,bproof,bpins,V,N,doc=proof();O=A.old_checkpoint()
    def mark(path,obj):A.marker(path,obj,O)
    a=read(R/'authorized.private.json');auth(a,ex,time.monotonic_ns())
    names=('registration-reserved.json','generic-snapshot.private.json','technical.json','directory-review-draft.private.json','fee-review-draft.private.json','manual-fee-evidence.private.json','manual-rule.private.json','model-draft.private.json','same-market-proof.private.json')
    need(not any(os.path.lexists(R/n) for n in names) and not os.path.lexists(DIR/'same-market-proof.private.json'),'NEW_REPLAY_ONLY')
    now=time.monotonic_ns();need(min(dp['fresh']['valid_until_ns'],bproof['received_mono_ns']+AGE)>now+REQUIRED_FUTURE,'LOCAL_REFERENCE_LEASE_TOO_SHORT')
    mark(R/'registration-reserved.json',{'scope':SCOPE,'actual_requests':0,'no_retry':True})
    rr,_=N['rows'](doc);eligible,sums=N['joined']()
    snap=V.S.make(rr,eligible,sums,bproof,{'raw_sha256':dp['directory_proof_pins']['UM-raw.private.json'],'receipt_sha256':dp['directory_proof_pins']['UM-receipt.private.json'],'historical_only':True})
    # Only local registry: prior V3 authority schema and append unchanged.
    path=R/'generic-snapshot.private.json';V.write_new(path,V.S.canonical(snap));need(V.S.load_snapshot(path)==snap,'SNAPSHOT_READBACK')
    F=V.A.F;ft_receipt=json.loads(V.private(V.A.FT_ROOT/'github-read-technical.json'));need(ft_receipt['status']=='PASS_FIXED_GITHUB_BLOB_ONLY','FREQTRADE_FIXED_READ')
    ft_raw=V.private(V.A.FT_ROOT/'freqtrade.fixed.private.json');read_ns=time.monotonic_ns();cut=time.monotonic_ns()
    while cut<=read_ns:cut=time.monotonic_ns()
    ft_source={'kind':F.KIND,'repository':F.REPO,'path':F.PATH,'commit':F.COMMIT,'blob_sha':F.BLOB,'publication_utc':F.PUBLISHED,'exchange_effective_utc':None,'local_observed_ns':read_ns,'reference_use_budget_ns':AGE}
    old=V.chain(A.REGISTRY);need((old[-1]['version_id'] if old else None)==ex['prior_registry_version'],'REGISTRY_CHANGED')
    need(all(hashlib.sha256(raw(DIR/n)).hexdigest()==p for n,p in dp['directory_proof_pins'].items()) and all(hashlib.sha256(raw(BR/n)).hexdigest()==p for n,p in bpins.items()),'ACQUIRED_PROOF_CHANGED')
    auth(a,ex,time.monotonic_ns())
    original_append=V.append
    def bound_append(root,derive):
        def checked(prior):
            G.check();mr=json.loads(G.private(G.CONTINUOUS/'refresh-reserved.private.json'));need(mr['old_version_id']==ex['prior_registry_version'],'REFRESH_RESERVED_HEAD_CHANGED')
            A.current_source_guard(A.load_reader(A.SOURCE),d,mr['source_epoch'])
            need((prior[-1]['version_id'] if prior else None)==ex['prior_registry_version'],'REGISTRY_CHANGED_INSIDE_LOCK')
            return derive(prior)
        return original_append(root,checked)
    V.append=bound_append
    z=V.register(A.REGISTRY,path,sha(path),ft_raw,ft_source,time.monotonic_ns(),d['boot'],AGE)
    # Register latest even if target unavailable, preventing stale fallback.
    G.check();latest=V.chain(A.REGISTRY);need(latest and latest[-1]['sequence']==z['sequence'] and latest[-1]['snapshot_path']==str(path) and latest[-1]['snapshot_sha256']==sha(path),'VERSION_READBACK');version=latest[-1]['version_id']
    now=time.monotonic_ns();q=V.lookup(A.REGISTRY,c,pre,dp['fresh'],d['boot'],now)
    if q['status']!='LATEST_GENERIC_REFERENCE_ONLY' or q['model_use_until_ns']<now+REQUIRED_FUTURE:
        out=safe('HOLD_CURRENT_SAME_MARKET_REFERENCE_OR_LEASE',len(rr));mark(R/'technical.json',out);print(json.dumps(out,sort_keys=True));return 78
    # same-market proof is not a fake disjoint prelock. Review drafts remain drafts.
    mark(DIR/'same-market-proof.private.json',dp)
    pins={**dp['directory_proof_pins'],'same-market-proof.private.json':sha(DIR/'same-market-proof.private.json')}
    dr={'scope':'DRAFT_PENDING_INDEPENDENT_FRESH_UM_DIRECTORY_BINDING','source_namespace':d['namespace'],'source_market_id':c['market_id'],'source_route':d['source'],'boot':d['boot'],'fresh':dp['fresh'],'directory_root':str(DIR),'directory_proof_pins':pins}
    mark(R/'directory-review-draft.private.json',dr)
    M=load(F_PATH,F_PIN,'owner_standard_manual_fee')
    recv=time.monotonic_ns();evidence={'scope':'OWNER_MANUAL_UM_STANDARD_FEE_REFERENCE_ONLY','source_class':'OWNER_ATTESTED_MANUAL_NOT_API','terms':M.terms(),'actual_native_fee_status':'UNKNOWN_NOT_API_NOT_CURRENT_ATTESTATION'}
    mark(R/'manual-fee-evidence.private.json',evidence);wit=time.monotonic_ns()
    rule=M.observation(sha(R/'manual-fee-evidence.private.json'),d['boot'],A.CLOCK,recv,wit,AGE)
    mark(R/'manual-rule.private.json',rule)
    rd=M.R.digest(rule)
    fee={'scope':'DRAFT_PENDING_INDEPENDENT_OWNER_MANUAL_STANDARD_FEE_BINDING','source_namespace':d['namespace'],'source_market_id':c['market_id'],'boot':d['boot'],'manual_sha':rd,'manual_evidence_sha':sha(R/'manual-fee-evidence.private.json'),'native_fee_status':'UNKNOWN_OWNER_MANUAL_REFERENCE_ONLY'}
    mark(R/'fee-review-draft.private.json',fee)
    policy={'basis':V.A.BASIS,'reference_use_budget_ns':AGE,'virtual_ratio_cap':'1','fixed_fee_reference':'1/2000','leverage_fractions':['1'],'exposure_fractions':['1/2','1'],'capital_anchor':'1000','quantity_step':'1/1000','max_abs_qty':'1000','fixed_comparator_fraction':'1/2'}
    model={'kind':'DRAFT_PENDING_INDEPENDENT_ACTUAL_SAME_PRODUCT_FRESH_RULE_FEE_REVIEW','fresh':dp['fresh'],'policy':policy,'manual_rule':rule,'manual_sha':rd,'version':version,'intent_terminal_sha':terminal}
    mark(R/'model-draft.private.json',model)
    out=safe('PASS_SAME_MARKET_REFERENCE_REGISTERED_REVIEW_DRAFTS_ONLY',len(rr),True);mark(R/'technical.json',out);print(json.dumps(out,sort_keys=True));return 0
if __name__=='__main__':
    try:raise SystemExit(actual() if sys.argv[1:]==['actual'] else 78)
    except Exception:print(json.dumps(safe('HOLD_LOCAL_PRECONDITION_OR_REPLAY'),sort_keys=True));raise SystemExit(78)

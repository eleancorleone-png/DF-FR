"""Unarmed same-market A economic evidence independent reviewer. No network or execution."""
from pathlib import Path
import os,sys,json,hashlib,importlib.util,time,stat
H=Path.home(); PPATH=H/'df-fr-um-shared-b-observed-schedule-economic-preflight-20270102-future-private-r1/pipeline.py'; PPIN='915618f425dbbe2174e4811f9e3c4699769edd26d9616b657361857a5add58a3'; C=H/'df-fr-um-shared-b-observed-schedule-economic-model-20270102-future-private-r1'; CPIN='d24096949240b8703efda51920e75ef960960e821aef9852520f2de398894222';SEC=10**9; MODE='A_1X_REPORTED_MIN_VS_MAX_ONLY_TYPED_QUANTITY_CARRY_REFERENCE'
def need(v):
 if not v:raise ValueError('HOLD')
def sha_bytes(b):return hashlib.sha256(b).hexdigest()
def raw(p):
 st=p.lstat();need(p.resolve()==p and stat.S_ISREG(st.st_mode) and st.st_uid==os.getuid() and stat.S_IMODE(st.st_mode)==0o600 and 0<st.st_size<=32*1024*1024);return p.read_bytes()
def read(p):return json.loads(raw(p))
def load(p,pin,n):
 need(p.resolve()==p and sha_bytes(p.read_bytes())==pin);s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);sys.modules[n]=m;s.loader.exec_module(m);return m
def write_new(p,b):
 fd=os.open(p,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
 with os.fdopen(fd,'wb') as f:f.write(b);f.flush();os.fsync(f.fileno())
 fd=os.open(p.parent,os.O_DIRECTORY|os.O_RDONLY)
 try:os.fsync(fd)
 finally:os.close(fd)
 need(raw(p)==b)
def encode(o):return (json.dumps(o,sort_keys=True,allow_nan=False)+'\n').encode()
def check_lease(now,*ends):need(all(type(x)is int and now+480*SEC<=x for x in ends))
def actual():
 os.umask(0o077); stage='PIN_AND_PROOF'
 try:
  need(os.getuid()==1000);P=load(PPATH,PPIN,'independent_same_market_pipeline');P.private_root(C);HST=load(C/'host.py',CPIN,'independent_a_economic_host');root=P.DEPLOY
  ex,A,d,c,pre,terminal,dp,bproof,bpins,V,N,doc=P.proof(); U=HST.load_reader(HST.SOURCE); epoch=HST.current_source_guard(U,d); now=time.monotonic_ns();auth=read(root/'authorized.private.json')
  latest=V.chain(A.REGISTRY);need(latest and latest[-1]['version_id']==ex['prior_registry_version']);z=latest[-1]
  expected=dict(ex,prior_registry_version=z['previous_id']);P.auth(auth,expected,auth['created_mono_ns'])
  stage='LATEST_SNAPSHOT_CROSSCHECK'; snap_path=root/'generic-snapshot.private.json';snap_raw=raw(snap_path);snap_sha=sha_bytes(snap_raw);need(z['snapshot_path']==str(snap_path) and z['snapshot_sha256']==snap_sha and z['boot']==d['boot'] and z['status']=='REFERENCE_VERSION_ONLY')
  rr,_=N['rows'](doc);eligible,sums=N['joined']();recomputed=V.S.make(rr,eligible,sums,bproof,{'raw_sha256':dp['directory_proof_pins']['UM-raw.private.json'],'receipt_sha256':dp['directory_proof_pins']['UM-receipt.private.json'],'historical_only':True});need(V.S.canonical(recomputed)==snap_raw)
  F=V.A.F;ft_receipt=json.loads(V.private(V.A.FT_ROOT/'github-read-technical.json'));need(ft_receipt['status']=='PASS_FIXED_GITHUB_BLOB_ONLY');ft_raw=V.private(V.A.FT_ROOT/'freqtrade.fixed.private.json');rd=time.monotonic_ns();cut=time.monotonic_ns()
  while cut<=rd:cut=time.monotonic_ns()
  fs={'kind':F.KIND,'repository':F.REPO,'path':F.PATH,'commit':F.COMMIT,'blob_sha':F.BLOB,'publication_utc':F.PUBLISHED,'exchange_effective_utc':None,'local_observed_ns':rd,'reference_use_budget_ns':600*SEC};decisions,counts,ft=V.crosscheck(recomputed,ft_raw,fs,cut)
  need(decisions==z['decisions_private'] and counts==z['summary_counts']['crosscheck'] and ft==z['crosscheck_provenance'] and decisions[d['symbol']]=='EXACT_COMMON_FIELDS_REFERENCE_ONLY')
  now=time.monotonic_ns();lookup=V.lookup(A.REGISTRY,c,pre,dp['fresh'],d['boot'],now);need(lookup['status']=='LATEST_GENERIC_REFERENCE_ONLY' and lookup['version_id']==z['version_id'] and lookup['actual_native_authority']=='HOLD' and lookup['account_authority']=='UNKNOWN');check_lease(now,lookup['model_use_until_ns'],d['lease_end_ns'])
  stage='DRAFTS_AND_FEES';same=P.DIR/'same-market-proof.private.json';need(read(same)==dp);pins={**dp['directory_proof_pins'],'same-market-proof.private.json':sha_bytes(raw(same))};dr=read(root/'directory-review-draft.private.json');need(dr=={'scope':'DRAFT_PENDING_INDEPENDENT_FRESH_UM_DIRECTORY_BINDING','source_namespace':d['namespace'],'source_market_id':c['market_id'],'source_route':d['source'],'boot':d['boot'],'fresh':dp['fresh'],'directory_root':str(P.DIR),'directory_proof_pins':pins})
  M=load(P.F_PATH,P.F_PIN,'independent_owner_fee');ev=raw(root/'manual-fee-evidence.private.json');e=json.loads(ev);rule=read(root/'manual-rule.private.json');manual=M.R.digest(rule);need(e=={'scope':'OWNER_MANUAL_UM_STANDARD_FEE_REFERENCE_ONLY','source_class':'OWNER_ATTESTED_MANUAL_NOT_API','terms':M.terms(),'actual_native_fee_status':'UNKNOWN_NOT_API_NOT_CURRENT_ATTESTATION'} and e['terms']['standard']['USDT']=={'maker':'1/5000','taker':'1/2000'} and rule['evidence_sha256']==sha_bytes(ev));now=time.monotonic_ns();M.rule_ok(rule,manual,d['boot'],A.CLOCK,now);M.rule_ok(rule,manual,d['boot'],A.CLOCK,now+480*SEC)
  fr=read(root/'fee-review-draft.private.json');need(fr=={'scope':'DRAFT_PENDING_INDEPENDENT_OWNER_MANUAL_STANDARD_FEE_BINDING','source_namespace':d['namespace'],'source_market_id':c['market_id'],'boot':d['boot'],'manual_sha':manual,'manual_evidence_sha':sha_bytes(ev),'native_fee_status':'UNKNOWN_OWNER_MANUAL_REFERENCE_ONLY'})
  md=read(root/'model-draft.private.json');policy={'basis':V.A.BASIS,'reference_use_budget_ns':600*SEC,'virtual_ratio_cap':'1','fixed_fee_reference':'1/2000','leverage_fractions':['1'],'exposure_fractions':['1/2','1'],'capital_anchor':'1000','quantity_step':'1/1000','max_abs_qty':'1000','fixed_comparator_fraction':'1/2'};need(md=={'kind':'DRAFT_PENDING_INDEPENDENT_ACTUAL_SAME_PRODUCT_FRESH_RULE_FEE_REVIEW','fresh':dp['fresh'],'policy':policy,'manual_rule':rule,'manual_sha':manual,'version':z['version_id'],'intent_terminal_sha':terminal})
  tech=read(root/'technical.json');need(tech==P.safe('PASS_SAME_MARKET_REFERENCE_REGISTERED_REVIEW_DRAFTS_ONLY',len(rr),True));need(V.bound_status(A.REGISTRY,z['version_id'],d['boot'],time.monotonic_ns())=='BOUND_REFERENCE_CURRENT_LOCAL_MODEL_LEASE_ONLY')
  stage='TYPED_QUANTITY_INPUT';VQ=load(H/'df-fr-um-typed-quantity-reference-20270102-source-only-r1/versions.py','0cdf68c8deaf58c20011bb74d514c3562d25391601bd33ce8f9312768afa520d','typed_quantity_review_adapter');QMP=VQ.A.load(VQ.A.P_PATH,'typed_quantity_review_partial');B=load(H/'df-fr-um-shared-b-observed-schedule-20270102-source-only-r1/host.py','2b3b715adb9be33a69e3d91efdd1bb2a0ef393330efb47d73ed26e6638fa040a','review_b_model');bpolicy=dict(B.policy_of(md),min_open_model=VQ.A.MAX_ONLY)
  fact=VQ.A.F.normalize(ft_raw,fs,pair=c['identity']['base_asset']+'/'+c['identity']['quote_asset']+':'+c['identity']['settle_asset'],cut=now)
  vprofile,vunits,vproof=VQ.A.profile_from(recomputed,fact,c,pre,dp['fresh'],d['boot'],now,bpolicy,VQ.A.HOST,quantity_config=dp['current_metadata_config'])
  QMP.units_ok(vunits);need(vproof['actual_native_authority']=='HOLD' and vproof['account_authority']=='UNKNOWN')
  stage='FINAL_CUSTODY_AND_STAGE';HST.current_source_guard(U,d,epoch);now=time.monotonic_ns();check_lease(now,lookup['model_use_until_ns'],d['lease_end_ns']);M.rule_ok(rule,manual,d['boot'],A.CLOCK,now+480*SEC)
  need(all(sha_bytes(raw(P.DIR/n))==v for n,v in pins.items()) and all(sha_bytes(raw(P.BR/n))==v for n,v in bpins.items()) and sha_bytes(raw(snap_path))==snap_sha)
  names=('independent_directory_review_sha.private.json','independent_fee_review_sha.private.json','manual-fee-evidence.private.json','model.private.json','authorized.private.json','consumer-reserved.json','consumer.sqlite','consumer-terminal.json','consumer.lock');need(not any(os.path.lexists(C/n) for n in names))
  dr=dict(dr,scope='INDEPENDENT_FRESH_UM_DIRECTORY_BINDING',reviewed_ns=now);fr=dict(fr,scope='INDEPENDENT_OWNER_MANUAL_STANDARD_FEE_BINDING',reviewed_ns=now);drb=encode(dr);frb=encode(fr);ready=dict(md,kind='INDEPENDENT_ACTUAL_SAME_PRODUCT_FRESH_RULE_FEE_REVIEW',independent_directory_review_sha=sha_bytes(drb),independent_fee_review_sha=sha_bytes(frb));write_new(C/'independent_directory_review_sha.private.json',drb);write_new(C/'independent_fee_review_sha.private.json',frb);write_new(C/'manual-fee-evidence.private.json',ev);write_new(C/'model.private.json',encode(ready))
  # Reuse actual host's strict local review gate before exposing a GO. No authorization or start here.
  HST.reviewed_model(d,c,pre,ready,time.monotonic_ns());HST.current_source_guard(U,d,epoch);check_lease(time.monotonic_ns(),lookup['model_use_until_ns'],d['lease_end_ns']);need(V.bound_status(A.REGISTRY,z['version_id'],d['boot'],time.monotonic_ns())=='BOUND_REFERENCE_CURRENT_LOCAL_MODEL_LEASE_ONLY')
  print(json.dumps({'status':'GO_INDEPENDENT_LOCAL_SAME_MARKET_MODEL_REVIEW_ONLY','staged_files':4,'actual_native_authority':'HOLD','net_evaluations':0,'actual_requests':0,'real_orders':0,'private_values_output':0}));return 0
 except Exception:
  print(json.dumps({'status':'HOLD_INDEPENDENT_LOCAL_SAME_MARKET_MODEL_REVIEW','stage':stage,'actual_requests':0,'real_orders':0,'private_values_output':0}));return 78
if __name__=='__main__':
 if sys.argv[1:]!=['actual'] or Path(__file__).resolve().parent!=PPATH.parent:raise SystemExit(78)
 raise SystemExit(actual())

"""Append-only local version references for already acquired generic brackets.
No network, scheduler, account, execution authority, raw export or live activation.
"""
import copy,collections,fcntl,hashlib,importlib.util,json,os,runpy,stat,sys,time,sqlite3,types
from decimal import Decimal
from pathlib import Path
H=Path.home()
S_PATH=H/'df-fr-public-generic-rule-snapshot-20270102-source-only-r1/snapshot.py'
N_PATH=H/'df-fr-public-bracket-normalizer-20270102-source-only-r1/normalize.py'
X_PATH=H/'df-fr-freqtrade-bapi-crosscheck-20270102-private-r1/compare-r2.py'
A_PATH=Path(__file__).resolve().parent/'generic.py'
W_PATH=H/'df-fr-um-windowed-cultivation-20270102-source-only-r1/window.py'
ROLL_PATH=Path(__file__).resolve().parent/'rollover.py'
PINS={ROLL_PATH:'610feda78eba575809fa0e634c346e179360195e7101328c84a807b914667173',W_PATH:'cca7624239abb00aa1273867e56909b021f0f9227873eb878ca2b80c5f4ec76c',S_PATH:'94913439f2ba1a81335346d1c8ff2df602d78ccd72897db543521b6c21e55588',N_PATH:'e9c7d69c24a58780f74d05b090dc8979dccc25049613ee51c2c194614ee56adf',X_PATH:'5ffb8fc330d8ed2eda0188a86d737216a963d010d90829da032915521cf4157f',A_PATH:'a5fa51285003249e6466e9903c5c01e7e7917a1f1df1a3c32d046c771d010414'}
SCOPE='IMMUTABLE_GENERIC_REFERENCE_VERSION_NOT_NATIVE_AUTHORITY'
O_PATH=H/'df-fr-base-spot-observer-long-r1r2-cohort02-20270101-private/observer.py'
O_PIN='515787b03b31d7ce3186843e9f9fadacb21ad28f7050d8d4966488771ca7e1e5'
AUTH_SCOPE='GENERIC_REFERENCE_NATIVE_HIGH_WATER_NOT_MARKET_WITNESS'
def need(x,c):
 if not x:raise ValueError(c)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def i(v):return type(v)is int and v>=0
def canonical(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode('utf-8')+b'\n'
def verify(path):need(path.resolve()==path and path.is_file() and not path.is_symlink() and sha(path.read_bytes())==PINS[path],'SOURCE_PIN')
def load(path,name):
 verify(path);spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);sys.modules[name]=m;spec.loader.exec_module(m);return m
S=load(S_PATH,'refresh_snapshot_ref');A=load(A_PATH,'refresh_fresh_directory_ref');W=load(W_PATH,'window_reference_policy');ROLL=load(ROLL_PATH,'explicit_reference_rollover')
need(O_PATH.resolve()==O_PATH and sha(O_PATH.read_bytes())==O_PIN,'AUTHORITY_PIN')
O=types.ModuleType('pinned_native_version_authority');O.__file__=str(O_PATH);exec(compile(O_PATH.read_bytes(),str(O_PATH),'exec'),O.__dict__)
verify(X_PATH);X=runpy.run_path(str(X_PATH));F=X['AD'];norm=X['norm']
def private(p):
 need(p.resolve()==p and p.is_file() and not p.is_symlink() and p.stat().st_uid==os.getuid() and stat.S_IMODE(p.stat().st_mode)==0o600,'PRIVATE_FILE')
 return p.read_bytes()
def immutable_snapshot(path,expected_sha):
 raw=private(path);need(sha(raw)==expected_sha,'SNAPSHOT_PIN')
 x=S.load_snapshot(path);need(S.canonical(x)==raw,'SNAPSHOT_PIN_READBACK');return x
def root_ok(root):
 need(root.resolve()==root and root.is_dir() and not root.is_symlink() and root.stat().st_uid==os.getuid() and stat.S_IMODE(root.stat().st_mode)==0o700,'PRIVATE_VERSION_ROOT')
def write_new(path,raw):
 fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
 with os.fdopen(fd,'wb') as f:f.write(raw);f.flush();os.fsync(f.fileno())
 fd=os.open(path.parent,os.O_DIRECTORY|os.O_RDONLY);os.fsync(fd);os.close(fd)
 need(private(path)==raw,'VERSION_READBACK')
def authority_path(root):return root/'version-high-water.sqlite'
def initialize(root):
 # Explicit one-time empty registry only. Never silently recreate missing
 # authority at lookup/register or adopt existing descriptors.
 root_ok(root);need(not any(root.iterdir()),'AUTHORITY_INIT_EMPTY_ONLY')
 O.init_db(authority_path(root))
def authority_rows(root,versions):
 path=authority_path(root);need(path.resolve()==path and path.is_file() and not path.is_symlink(),'AUTHORITY_ABSENT')
 con=O.connect(path,'ro')
 try:rows=con.execute('SELECT i,source_index,source_receive,source_witness,source_seq,state,receipt,witness,witness_done FROM commits ORDER BY i').fetchall()
 finally:con.close()
 need(len(rows)==len(versions),'AUTHORITY_HIGH_WATER_MISMATCH')
 prior=None
 for row,z in zip(rows,versions):
  state={'scope':AUTH_SCOPE,'sequence':z['sequence'],'version_id':z['version_id'],'boot':z['boot']}
  receipt={'scope':AUTH_SCOPE,'sequence':z['sequence'],'version_id':z['version_id'],'status':z['status']}
  need((row[0],row[1],row[4])==(z['sequence'],)*3 and row[5]==O.canon(state) and row[6]==O.canon(receipt) and all(type(row[k]) is int for k in (2,3,7,8)) and 0<row[2]<row[3]<row[7]<row[8],'AUTHORITY_ROW_MISMATCH')
  if prior is not None and prior[1]==z['boot']:need(prior[0]<row[2],'AUTHORITY_LOCAL_ORDER')
  prior=(row[8],z['boot'])
 return rows[-1] if rows else None
def chain(root):
 root_ok(root);files=sorted(root.glob('version-*.private.json'));out=[];prev=None
 for n,f in enumerate(files,1):
  need(f.name==f'version-{n:08d}.private.json','VERSION_SEQUENCE')
  raw=private(f);z=json.loads(raw)
  need(canonical(z)==raw and z['scope']==SCOPE and type(z['sequence'])is int and z['sequence']==n and z['previous_id']==prev and z['actual_native_authority']=='HOLD','VERSION_CHAIN')
  material={k:v for k,v in z.items() if k!='version_id'};need(z['version_id']==sha(canonical(material)),'VERSION_DIGEST')
  if out:need(z['registered_cut_ns']>out[-1]['registered_cut_ns'] or z['boot']!=out[-1]['boot'],'VERSION_LOCAL_ORDER')
  out.append(z);prev=z['version_id']
 authority_rows(root,out)
 return out
def append(root,derive):
 root_ok(root);fd=os.open(root/'.writer.lock',os.O_WRONLY|os.O_CREAT|os.O_NOFOLLOW,0o600)
 try:
  fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
  prior=chain(root);z=derive(prior)
  need(i(z['registered_cut_ns']) and type(z['boot'])is str and bool(z['boot']) and (not prior or z['boot']!=prior[-1]['boot'] or z['registered_cut_ns']>prior[-1]['registered_cut_ns']),'REGISTER_ORDER')
  z.update(scope=SCOPE,sequence=len(prior)+1,previous_id=prior[-1]['version_id'] if prior else None,actual_native_authority='HOLD',account_authority='UNKNOWN')
  z['version_id']=sha(canonical(z))
  old=authority_rows(root,prior)
  # Descriptor first, then existing native FULL/witness high-water. Either
  # interrupted prefix is a mismatch -> HOLD, never recover by truncation.
  write_new(root/f"version-{z['sequence']:08d}.private.json",canonical(z))
  rx=time.monotonic_ns();w=time.monotonic_ns()
  while w<=rx:w=time.monotonic_ns()
  seq=z['sequence'];item={'event':{'record_index':seq,'received_mono_ns':rx},'source_index':seq,'seq':seq,'witness':w}
  if not prior or prior[-1]['boot']==z['boot']:O.check_source_step(item,old,initial=not prior)
  else:need(old is not None and old[0]==seq-1 and old[8] is not None,'AUTHORITY_BOOT_TRANSITION') # no monotonic comparison across boots
  state={'scope':AUTH_SCOPE,'sequence':seq,'version_id':z['version_id'],'boot':z['boot']}
  receipt={'scope':AUTH_SCOPE,'sequence':seq,'version_id':z['version_id'],'status':z['status']}
  O.persist(authority_path(root),item,state,receipt)
  need(chain(root)[-1]==z,'CHAIN_READBACK')
  return {'status':z['status'],'sequence':z['sequence'],'counts':z.get('summary_counts',{}),'actual_native_authority':'HOLD','raw_values_output':0}
 finally:os.close(fd)
def prepare_snapshot(capture_root,directory_root,output):
 # Already-acquired immutable source files only, with identical previously
 # reviewed capture/directory code pins. New code/schema requires new review.
 for path in (capture_root,directory_root):
  need(path.resolve()==path and path.parent==H and path.is_dir() and not path.is_symlink() and path.stat().st_uid==os.getuid() and stat.S_IMODE(path.stat().st_mode)==0o700,'ACQUIRED_ROOT_SCOPE')
 root_ok(output.parent);need(output.resolve()==output and not os.path.lexists(output),'SNAPSHOT_NO_OVERWRITE')
 verify(N_PATH);m=runpy.run_path(str(N_PATH));g=m['capture'].__globals__
 need(all(f.resolve()==f and f.is_file() and not f.is_symlink() and sha(f.read_bytes())==pin for f,pin in ((capture_root/'capture.py',g['BP']),(directory_root/'bounded.py',g['DP']))),'ACQUIRED_CODE_PIN')
 g['B']=capture_root;g['D']=directory_root
 doc,bproof=m['capture']();_,dproof=m['directory']();rr,_=m['rows'](doc);eligible,sums=m['joined']()
 snap=S.make(rr,eligible,sums,bproof,dproof);write_new(output,S.canonical(snap));need(S.load_snapshot(output)==snap,'SNAPSHOT_READBACK')
 return {'status':'PASS_LOCAL_REFERENCE_SNAPSHOT_READBACK_NOT_NATIVE_ADMISSION','rows':len(snap['rows']),'actual_native_authority':'HOLD','raw_values_output':0}
def crosscheck(snapshot,ft_raw,ft_source,cut):
 src=F['descriptor'](ft_raw,ft_source,cut)
 data=json.loads(ft_raw.decode('utf-8'),parse_float=Decimal,parse_int=int,object_pairs_hook=F['unique'],parse_constant=lambda _:(_ for _ in ()).throw(ValueError('NONFINITE')))
 decisions={};count=collections.Counter();fields=('floor','cap','max_initial_leverage','mmr','cum')
 for sym,row in snapshot['rows'].items():
  if row['status']!='GENERIC_REFERENCE_HISTORICAL_DIRECTORY_JOIN_ONLY':
   status='HOLD_UNCLASSIFIED'
  else:
   ref=row['reference'];ins=ref['instrument'];need(ins[2]==sym and ins[:2]==['BINANCE','UM_PERPETUAL'],'CLASSIFIED_PRODUCT')
   pair=ins[3]+'/'+ins[4]+':'+ins[5]
   try:f=norm(data,src,pair)
   except ValueError:status='HOLD_FT_MISSING_OR_SCHEMA'
   else:
    a,b=ref['tiers'],f['tiers']
    status='EXACT_COMMON_FIELDS_REFERENCE_ONLY' if f['instrument']==ins and len(a)==len(b) and all(all(x[k]==y[k] for k in fields) for x,y in zip(a,b)) else 'HOLD_REFERENCE_DIFFERENCE'
  decisions[sym]=status;count[status]+=1
 return decisions,dict(count),{'kind':src['kind'],'commit':src['commit'],'blob_sha':src['blob_sha'],'publication_utc':src['publication_utc'],'exchange_effective_utc':None,'actual_authority':'HOLD'}
def diff(a,b):
 c=collections.Counter()
 if a is None:return {'initial_rows':len(b['rows'])}
 aa,bb=a['rows'],b['rows']
 for sym in set(aa)|set(bb):
  x,y=aa.get(sym),bb.get(sym)
  if x is None:c['new_rows']+=1
  elif y is None:c['removed_rows']+=1
  else:
   o,n=x['observed_table'],y['observed_table'];changed=o['tiers']!=n['tiers']
   if changed:c['tier_rows_changed_symbols']+=1
   elif x['status']!=y['status'] or x['hold_reasons']!=y['hold_reasons']:c['eligibility_or_unknown_changed_symbols']+=1
   elif (o['source_update_time'],o['source_version'])!=(n['source_update_time'],n['source_version']):c['source_labels_only_changed_symbols']+=1
   else:c['unchanged_rows']+=1
 return dict(c)
def register(root,path,expected_sha,ft_raw,ft_source,cut,boot,use_budget_ns):
 need(i(use_budget_ns) and use_budget_ns>0,'EXPLICIT_REFERENCE_BUDGET')
 snap=immutable_snapshot(path,expected_sha)
 proof=snap['source_proof'];observed=proof['received_mono_ns'];need(proof['capture_boot']==boot and i(observed) and observed<cut,'SOURCE_BOOT_OR_ORDER')
 decisions,counts,ft=crosscheck(snap,ft_raw,ft_source,cut)
 def derive(prior):
  old=None
  for z in reversed(prior):
   if z.get('snapshot_path') is not None:
    old=immutable_snapshot(Path(z['snapshot_path']),z['snapshot_sha256'])
    if z['boot']==boot:need(observed>z['source_observed_ns'],'SOURCE_OBSERVATION_NOT_NEW')
    break
  expires=observed+use_budget_ns
  return {'status':'REFERENCE_VERSION_ONLY' if cut<=expires else 'HOLD_EXPIRED_AT_INGEST','boot':boot,'registered_cut_ns':cut,'source_observed_ns':observed,'local_use_until_ns':expires,'snapshot_path':str(path),'snapshot_sha256':expected_sha,'snapshot_proof':proof,'directory_proof':snap['directory_proof'],'snapshot_effective_until':'UNKNOWN','crosscheck_provenance':ft,'decisions_private':decisions,'summary_counts':{'crosscheck':counts,'change_vs_previous_snapshot':diff(old,snap)}}
 return append(root,derive)
def register_failure(root,*,boot,cut,reason,verified_terminal_digest):
 # Caller supplies independently verified local terminal identity; this
 # marks no new source authority and explicitly invalidates all prior use.
 need(reason in ('SOURCE_REFRESH_FAILED','SOURCE_SCHEMA_HOLD','DIRECTORY_HOLD','CROSSCHECK_HOLD') and type(verified_terminal_digest)is str and len(verified_terminal_digest)==64 and all(x in '0123456789abcdef' for x in verified_terminal_digest),'FAILURE_REFERENCE')
 return append(root,lambda prior:{'status':'HOLD_REFRESH_FAILED_NO_OLD_FALLBACK','boot':boot,'registered_cut_ns':cut,'failure_reason':reason,'verified_terminal_digest_private':verified_terminal_digest,'snapshot_path':None,'summary_counts':{}})
def lookup(root,cfg,prelock_digest,fresh,boot,cut):
 try:latest=chain(root)
 except (ValueError,OSError,sqlite3.DatabaseError,KeyError,TypeError):return {'status':'HOLD_VERSION_AUTHORITY_OR_CUSTODY_MISMATCH','actual_native_authority':'HOLD'}
 if not latest:return {'status':'HOLD_NO_VERSION','actual_native_authority':'HOLD'}
 z=latest[-1]
 # Never search older descriptors if latest failed, stale or mismatched.
 if z['status']!='REFERENCE_VERSION_ONLY' or z['boot']!=boot or not z['registered_cut_ns']<cut<=z['local_use_until_ns']:
  return {'status':'HOLD_LATEST_FAILED_OR_STALE','actual_native_authority':'HOLD'}
 ins=A.fresh_identity(cfg,prelock_digest,fresh,boot,cut);sym=ins[2]
 if z['decisions_private'].get(sym)!='EXACT_COMMON_FIELDS_REFERENCE_ONLY':
  return {'status':'HOLD_LATEST_SYMBOL_MISSING_OR_NONEXACT','actual_native_authority':'HOLD'}
 try:snap=immutable_snapshot(Path(z['snapshot_path']),z['snapshot_sha256'])
 except (ValueError,OSError,KeyError,TypeError):return {'status':'HOLD_LATEST_SNAPSHOT_CUSTODY','actual_native_authority':'HOLD'}
 row=S.lookup(snap,sym)
 need(row['status']=='GENERIC_REFERENCE_HISTORICAL_DIRECTORY_JOIN_ONLY' and row['row']['reference']['instrument']==ins,'VERSION_FRESH_INSTRUMENT_BINDING')
 # Private return for authorized local model adapter, never a trading permission.
 return {'status':'LATEST_GENERIC_REFERENCE_ONLY','version_id':z['version_id'],'snapshot_path':z['snapshot_path'],'snapshot_sha256':z['snapshot_sha256'],'model_use_until_ns':min(z['local_use_until_ns'],fresh['valid_until_ns']),'reference':row['row']['reference'],'actual_native_authority':'HOLD','account_authority':'UNKNOWN'}
def bound_status(root,version_id,boot,cut):
 try:current=chain(root)
 except (ValueError,OSError,sqlite3.DatabaseError,KeyError,TypeError):return 'HOLD_VERSION_AUTHORITY_OR_CUSTODY_MISMATCH'
 if not current:return 'HOLD_NO_VERSION'
 z=current[-1]
 if z['version_id']!=version_id:return 'HOLD_NEWER_VERSION_INVALIDATES_BOUND_REFERENCE'
 if z['status']!='REFERENCE_VERSION_ONLY' or z['boot']!=boot or not z['registered_cut_ns']<cut<=z['local_use_until_ns']:return 'HOLD_BOUND_REFERENCE_STALE_OR_FAILED'
 try:need(sha(private(Path(z['snapshot_path'])))==z['snapshot_sha256'],'BOUND_SNAPSHOT_PIN')
 except (ValueError,OSError,TypeError,KeyError):return 'HOLD_BOUND_SNAPSHOT_CUSTODY'
 return 'BOUND_REFERENCE_CURRENT_LOCAL_MODEL_LEASE_ONLY'
def verify_prior_binding_receipt(oldstate,oldreceipt):
 old=copy.deepcopy(oldstate['reference_binding_material_private']);need(oldstate['reference_binding_material_digest']==A.d(old),'ROLLOVER_MATERIAL_PIN')
 need(oldreceipt['reference_binding_material_digest']==oldstate['reference_binding_material_digest'] and oldreceipt['generic_reference_binding_id']==oldstate['generic_reference_binding_id'] and oldreceipt['bound_reference_version_id']==oldstate['bound_reference_version_id'],'ROLLOVER_NATIVE_MATERIAL_RECEIPT')
 if 'reference_binding_material_private' in oldreceipt:need(oldreceipt['reference_binding_material_private']==old,'ROLLOVER_NATIVE_MATERIAL_CUSTODY')
 return old
def handoff_evidence(O,db,prior,prior_commit,descriptor,result,cut,*,arm_key=None):
 # Existing native checkpoint seam only; no state/receipt rewrite, no
 # separate authority store. Caller has already verified O and source.
 row=O.previous(db);need(type(row) is tuple and len(row)==9 and row[-1]==prior_commit['durable_witness_ns'] and row[1]==prior_commit['source_index']==prior['source_index'] and row[-2]<row[-1],'ROLLOVER_NATIVE_PREDECESSOR')
 need(O.obj(row[5])==prior and prior_commit['state_digest']==W.digest(prior),'ROLLOVER_NATIVE_STATE')
 receipt=O.obj(row[6]);e=result['event'];w=W.shared_witness(descriptor,result)
 item={'event':e,'source_index':e['record_index'],'seq':result['cursor']['last_seq'],'witness':result['witness_mono_ns']}
 need(type(item['seq']) is int and type(row[4]) is int and item['seq']==row[4]+1,'ROLLOVER_NATIVE_SEQUENCE_NEXT')
 O.check_source_step(item,row,initial=False)
 return {'prior':copy.deepcopy(prior),'prior_commit':copy.deepcopy(prior_commit),'prior_receipt':receipt,'event':copy.deepcopy(e),'witness':w,'cut_ns':cut,'arm_key':arm_key}
def bind_latest_host(root,route,cfg,prelock_digest,fresh,boot,clock,cut,policy,manual_rule,manual_sha,*,quantity_config,window_id=None,experiment_mode=None,handoff=None):
 # Local input/callback ONLY. Independent host must verify actual source
 # authorization, and each reference version's protected cold source proof.
 z=lookup(root,cfg,prelock_digest,fresh,boot,cut)
 need(z['status']=='LATEST_GENERIC_REFERENCE_ONLY','HOLD_NO_LATEST_EXACT_REFERENCE')
 version=z['version_id'];snap=immutable_snapshot(Path(z['snapshot_path']),z['snapshot_sha256'])
 ft_receipt=json.loads(private(A.FT_ROOT/'github-read-technical.json'));need(ft_receipt['status']=='PASS_FIXED_GITHUB_BLOB_ONLY','FREQTRADE_FIXED_READ')
 raw=private(A.FT_ROOT/'freqtrade.fixed.private.json')
 read=time.monotonic_ns();after=time.monotonic_ns()
 while after<=read:after=time.monotonic_ns()
 x=cfg['identity'];pair=x['base_asset']+'/'+x['quote_asset']+':'+x['settle_asset']
 source={'kind':A.F.KIND,'repository':A.F.REPO,'path':A.F.PATH,'commit':A.F.COMMIT,'blob_sha':A.F.BLOB,'publication_utc':A.F.PUBLISHED,'exchange_effective_utc':None,'local_observed_ns':read,'reference_use_budget_ns':600*10**9}
 ft=A.F.normalize(raw,source,pair=pair,cut=after);actual_cut=time.monotonic_ns()
 need(bound_status(root,version,boot,actual_cut)=='BOUND_REFERENCE_CURRENT_LOCAL_MODEL_LEASE_ONLY','HOLD_REFERENCE_CHANGED_WHILE_BINDING')
 limited=dict(policy);origin=z['reference']['source_proof']['received_mono_ns']
 need(experiment_mode is None or window_id is not None and experiment_mode in ('A_1X','B_INTRADAY_LEVERAGE'),'EXPERIMENT_SCOPE')
 if experiment_mode=='A_1X':
  # Every tier exact model L=max(1,Lmax*f), f=1/global(max) means L=1.
  limited=W.policy_1x(limited,z['reference']['tiers'])
 limited['reference_use_budget_ns']=min(policy['reference_use_budget_ns'],z['model_use_until_ns']-origin)
 # Material is typed private model evidence, not raw market rows.
 # Record full bind once per state; native receipt carries full material
 # at first lock and explicit handoff, and its digest on subsequent locks.
 mat={};transition_cert=None
 keys=('version_id','previous_id','sequence','boot','status','actual_native_authority','account_authority','source_observed_ns','registered_cut_ns','local_use_until_ns')
 def project(desc):return {k:desc[k] for k in keys}
 def observe(P,seed):
  nonlocal mat,transition_cert
  cur=chain(root);need(cur and cur[-1]['version_id']==version,'ROLLOVER_REGISTRY_CHANGED')
  mat={**seed,'proof':{**seed['proof'],'bound_reference_version_id':version},'version':project(cur[-1])}
  if handoff is None:return None
  # Outer native host supplies exact already durable predecessor state
  # and commit receipt; source event/witness validated by original reader.
  need(type(handoff)is dict and set(handoff)=={'prior','prior_commit','prior_receipt','event','witness','cut_ns','arm_key'} and len(cur)>=2,'ROLLOVER_HANDOFF_SCHEMA')
  prior=handoff['prior'];arm=handoff['arm_key'];oldstate=prior['economic'] if arm is None else prior['economic'][arm]
  oldreceipt=handoff['prior_receipt'] if arm is None else handoff['prior_receipt']['paired_receipts'][arm]
  old=verify_prior_binding_receipt(oldstate,oldreceipt)
  oldz=cur[-2];need(old['version']==project(oldz),'ROLLOVER_OLD_ADJACENT_CUSTODY')
  oldsnapshot=immutable_snapshot(Path(oldz['snapshot_path']),oldz['snapshot_sha256'])
  oldref=S.lookup(oldsnapshot,cfg['identity']['symbol']);need(oldref['status']=='GENERIC_REFERENCE_HISTORICAL_DIRECTORY_JOIN_ONLY' and A.d(oldref['row']['reference'])==old['proof']['generic_reference_digest'],'ROLLOVER_OLD_SNAPSHOT_BIND')
  cert_cut=time.monotonic_ns();need(handoff['cut_ns']<=cert_cut and actual_cut<=cert_cut,'ROLLOVER_ACTUAL_CUT')
  transition_cert=ROLL.certify(A,P,W,old,mat,prior,handoff['prior_commit'],handoff['event'],handoff['witness'],cert_cut,boot=boot,clock=clock,arm_key=arm)
  transition_cert['prior_native_receipt_digest']=W.digest(handoff['prior_receipt'])
  return {'certificate':transition_cert,'old_profile':old['profile'],'old_units':old['units'],'old_manual_rule':old['manual_rule'],'old_manual_sha':old['manual_sha']}
 cb,proof=A.bind_checked(route,cfg,prelock_digest,fresh,boot,clock,actual_cut,limited,snap,ft,manual_rule,manual_sha,mode=A.HOST,quantity_config=quantity_config,window_id=window_id,binding_observer=observe)
 def consume(state,event,*,window_phase='NORMAL'):
  # Revocation/staleness of newest reference invalidates bound model. Do
  # not reset book, issue new intent or fabricate settlement. Native Writer
  # can continue retaining raw source observations and explicit HOLD receipt.
  status=bound_status(root,version,boot,event['received_mono_ns'])
  if state is not None and state.get('version_halted') is not None:status=state['version_halted']
  if status!='BOUND_REFERENCE_CURRENT_LOCAL_MODEL_LEASE_ONLY':
   need(state is None or state.get('bound_reference_version_id')==version,'ROLLOVER_FAILED_KEEP_OLD_VERSION')
   from copy import deepcopy
   out=deepcopy(state) if state is not None else {}
   out['version_halted']=status;out['bound_reference_version_id']=version
   return {'state':out,'receipt':{'scope':SCOPE,'component_status':status,'bound_reference_version_id':version,'source_index':event['record_index'],'intent_receipt':None,'partial_components':{},'funding':'UNKNOWN_NOT_ZERO','net':None,'actual_authority':'HOLD','actual_native_authority':'HOLD','real_orders':0,'actual_fills':0}}
  initial=state is None
  changing=(state is not None and state.get('bound_reference_version_id')!=version)
  if changing:
   need(transition_cert is not None and state['bound_reference_version_id']==transition_cert['old_version_id'] and A.d(state['reference_binding_material_private'])==state['reference_binding_material_digest'],'ROLLOVER_CONSUMER_STATE')
  elif not initial:need(state.get('reference_binding_material_digest')==A.d(mat) and state.get('reference_binding_material_private')==mat,'REFERENCE_MATERIAL_STATE')
  out=cb(state,event,window_phase=window_phase)
  if changing:need(out['receipt'].get('reference_rollover',{}).get('state_migrated') is True,'ROLLOVER_COMMIT_RECEIPT')
  out['state']['bound_reference_version_id']=version;out['receipt']['bound_reference_version_id']=version
  out['state']['reference_binding_material_private']=copy.deepcopy(mat);out['state']['reference_binding_material_digest']=A.d(mat);out['receipt']['reference_binding_material_digest']=A.d(mat)
  if initial or changing:out['receipt']['reference_binding_material_private']=copy.deepcopy(mat)
  return out
 return consume,{**proof,'bound_reference_version_id':version,'rollover_minimum_decision_cut_ns':None if transition_cert is None else transition_cert['cut_ns'],'rollover_use_until_ns':None if transition_cert is None else transition_cert['handoff_use_until_ns']}
if __name__=='__main__':raise SystemExit(78)

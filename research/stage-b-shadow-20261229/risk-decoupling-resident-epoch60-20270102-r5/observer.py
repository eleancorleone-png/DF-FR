# Source-only adaptation of exact reviewed Hold5 long host.
import os,sys,time,hashlib,copy,sqlite3,contextlib,importlib.util,ast,subprocess
from pathlib import Path
H=Path.home();R=Path(__file__).resolve().parent
DEPLOY=H/'df-fr-risk-decoupling-resident-epoch60-20270102-future-private-r5'
RESIDENT=H/'df-fr-resident-observer-risk-decoupling-resident-epoch60-20270102-r5-private'
UNIT='df-fr-resident-observer-risk-decoupling-resident-epoch60-20270102-r5'
BASE=H/'df-fr-spot-hold5-long-host-20270102-source-only-r1/observer.py'
HPIN='fc3375c908ec8f3ccb74c0afd5ad82361f010a1df38614519200c48408423394'
CONSUMER=H/'df-fr-risk-decoupling-20270102-source-only-r2/consumer.py'
CPIN='ae6f34055505ed101b6663c70a3684d61c634291a099584eca774de843ea195a'
DIAG=CONSUMER.parent/'diagnostics.py'
DPIN='d5edeedb238990a82ad5388e687394091fc6a818a050c33386d7b8baea1f2f08'
SHORT=H/'df-fr-spot-observed-fee-e01-native-20270101-short-r2-future-private/observer.py'
SPIN='49a0f589009ca431154938ebedff03edce15c869bac4775339cace1fce8ee246'
WRAP=H/'df-fr-risk-decoupling-resident-epoch60-host-20270102-source-only-r5/resident-wrapper.py'
WPIN='cba0711424f235ba53dbe12eb10b799b1bd79d0cb413739efaae6551327da827'
OP=H/'df-fr-operational-lifecycle-actual-20270102-future-private'
OPRES=H/'df-fr-resident-observer-operational-lifecycle-20270102-private'
COLD=H/'df-fr-operational-lifecycle-terminal-independent-20270102/partial-exposure.private.json'
COLDTECH=COLD.parent/'cold-technical.json'
SOURCE='wss://data-stream.binance.vision:443/ws/solusdt@kline_1m'
AUTH='ONE_STRICT_RISK_DECOUPLING_RESIDENT_EPOCH_REFERENCE_60_R5_ONLY'
CUT='PASS_OPERATIONAL_LIFECYCLE_ACTUAL_COLD_ONLY'
NS=10**9
EPOCHBASE=H/'df-fr-operational-gap-next-epoch-20270102-source-only-r1/observer.py'
EPOCHPIN='6a65b9bc242a52dd2c3cbc7011bd938acfaca4d96ced7969c65dd481276a8e8a'
R2BASE=H/'df-fr-risk-decoupling-long-host-20270102-source-only-r2/observer.py'
R2PIN='7322dfe9bab68929e329bae52b1d253aba203cc2c07322d82b14d15f5e74b21f'
LIFEGUARD=H/'df-fr-operational-lifecycle-actual-adapter-20270102-source-only-r2/observer.py'
LIFEGUARD_PIN='1e75da602624d1079369a55d07fc1e9474c1aa2b875e33c4d3456ddbb6f8479b'
def need(v,m):
 if not v:raise ValueError(m)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
# Exact reviewed resident observer overlap guard (local systemctl metadata only).
need(LIFEGUARD.resolve()==LIFEGUARD and sha(LIFEGUARD)==LIFEGUARD_PIN,'OVERLAP_GUARD_PIN')
_guard_src=LIFEGUARD.read_text();_guard_nodes=[n for n in ast.parse(_guard_src).body if isinstance(n,ast.FunctionDef) and n.name=='no_overlap'];need(len(_guard_nodes)==1,'OVERLAP_GUARD_ANCHOR')
exec(compile(ast.get_source_segment(_guard_src,_guard_nodes[0]),'pinned-no-overlap','exec'),globals())
def load(p,d,n):
 need(p.resolve()==p and p.is_file() and sha(p)==d,'PIN');s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);sys.modules[n]=m;s.loader.exec_module(m);return m
BPATH=H/'df-fr-risk-decoupling-resident-epoch60-host-20270102-source-only-r5/binding.py'
BPIN='ddb5423ef5c1c70500326c18f907283b9cc3463e696a9033384dc4ad6e2d9565'
R3PATH=H/'df-fr-risk-decoupling-new-epoch60-host-20270102-source-only-r3/observer.py'
R3PIN='23f174d1c6876cde8c7f0444a7c640152405e601cd237d86bbc47ee4b91ebd3a'
READINESS=H/'df-fr-spot-resident-recovery-20270102-independent-ready60-r5/ready.private.json'
ADMISSION=H/'df-fr-risk-resident-epoch60-independent-admission-20270102-r5/metadata.private.json'
B=load(BPATH,BPIN,'distinct_epoch_binding_r4')
need(sha(R3PATH)==R3PIN,'R3_PIN')
S=load(CONSUMER,CPIN,'risk_decoupling_consumer')
# diagnostics.py only imports the pinned source; do not leave a global import alias.
old=sys.modules.get('consumer');sys.modules['consumer']=S
try:D=load(DIAG,DPIN,'risk_diagnostics')
finally:
 if old is None:sys.modules.pop('consumer',None)
 else:sys.modules['consumer']=old
O=S.O
def digest(x):return hashlib.sha256(O.canon(x)).hexdigest()
def read(p):return O.read_private(p)
class ProductionConsumer(S.Consumer):
 def __init__(self):
  need(R==DEPLOY and os.getuid()==1000,'UNARMED_CONSUMER')
  self.m=O.build_consumer(True);self.m.COST=self.m.strategy.COST=S.COST;self.m.MAX_BARS=240;self.m.MAX_POP=16
# Extract exact reviewed source functions, no execution of prior host module.
need(BASE.resolve()==BASE and sha(BASE)==HPIN,'HOST_BASE_PIN')
source=BASE.read_text();parsed=ast.parse(source)
def reuse(name,changes=()):
 nodes=[n for n in parsed.body if isinstance(n,ast.FunctionDef) and n.name==name];need(len(nodes)==1,'FUNCTION_ANCHOR')
 raw=ast.get_source_segment(source,nodes[0])
 for a,b in changes:
  need(raw.count(a)==1,'EXACT_HOST_ANCHOR');raw=raw.replace(a,b,1)
 exec(compile(raw,'pinned-host-'+name,'exec'),globals())
for name in ('load_session','highwater','prefix','compute_commit'):reuse(name)
reuse('exposure_records', [('SAME_HEALTHY_SOURCE_SEPARATE_FRESH_WINDOW','HOLD_SUCCESSOR_AUTHORITY_NOT_VERIFIED')])
need(EPOCHBASE.resolve()==EPOCHBASE and sha(EPOCHBASE)==EPOCHPIN,'NEW_EPOCH_SOURCE_PIN')
_epoch_src=EPOCHBASE.read_text();_nodes=[n for n in ast.parse(_epoch_src).body if isinstance(n,ast.FunctionDef) and n.name=='new_epoch'];need(len(_nodes)==1,'NEW_EPOCH_ANCHOR')
def exposure(c):exposure_records(c);return c['last_authority'],c['last_exposure']
exec(compile(ast.get_source_segment(_epoch_src,_nodes[0]),'pinned-natural-new-epoch','exec'),globals())
def geometry(c,epoch,b,snap,cut,lineage):
 exposure_records(c);u=c['last_authority'];z=c['last_exposure']
 a={'boot':epoch['boot'],'source':b['source'],'namespace':lineage['namespace'],'db_identity':lineage['new_db_identity'],'generation':snap['generation'],'segment':snap['segment'],'invocation':epoch['invocation'],'start_ns':epoch['start_mono_ns']}
 need(lineage['boot']==a['boot'] and lineage['source']==a['source']==SOURCE,'SOURCE_SCOPE');new_epoch(c,a);sid=load_session(a['namespace'],a['generation'],a['segment'])
 rows=snap['rows'];need(c['cold_complete_mono_ns']<cut and len(rows)==50 and rows[-1]['source_index']+1==snap['next_source_index'],'FRESH_PREHEAT')
 for x in rows:
  e=x['event'];need(e['source']==SOURCE and e['session_id']==sid and type(x['source_index']) is int and x['source_index']>0 and x['seq']>z['seq'] and e['open_ms']>z['open_ms'] and max(c['cold_complete_mono_ns'],a['start_ns'])<e['received_mono_ns']<x['witness']<=cut,'POST_COLD_EXPOSURE')
 for x,y in zip(rows,rows[1:]):need(y['seq']==x['seq']+1 and y['source_index']==x['source_index']+1 and y['event']['open_ms']==x['event']['open_ms']+60000 and x['witness']<y['event']['received_mono_ns'],'CONTIGUOUS')
# This comparator is a different schema; shared native C and an immutable
# outer treatment lock. Revalidate both on each persisted prefix.
def validate_arms(s,r,i,rx,old):
 need(s['scope']==r['scope']==S.STORE and r['record_index']==i and set(s['books'])==set(S.ARMS),'ARM_SCOPE')
 n=s['native'];p=r['native'];d=r['decision'];lock=p['decision']['lock']
 need(lock==n['pending'][str(i)] and lock['origin']==i and lock['source_receive_mono']==rx and lock['witness'] is None,'NATIVE_LOCK')
 check=copy.deepcopy(lock);lid=check.pop('id');need(lid==digest(check),'NATIVE_LOCK_DIGEST')
 need(lock['source']==n['source'] and lock['session']==n['session'],'LOCK_SOURCE_SESSION')
 need(d==s['pending'][str(i)] and d['origin']==i and d['native_lock_id']==lid and d['candidate_supply']==lock['candidates'] and d['proposal_attempts']==p['decision']['proposal_attempts'] and len(d['proposal_attempts'])==(2 if (i-50)%5==0 else 0),'SHARED_SUPPLY')
 check=copy.deepcopy(d);did=check.pop('id');need(did==digest(check) and d['shared_policy_budget']==len(S.CAPS),'TREATMENT_DIGEST')
 need(set(d['targets'])==set(S.ARMS) and d['targets']['C_native']==float(lock['target']) and d['targets']['A_economic'] in (0.,1.) and d['targets']['B_light']==.5*d['targets']['A_economic'] and d['D_cap'] in S.CAPS and d['targets']['D_evolved']==d['D_cap']*d['targets']['A_economic'],'TARGETS')
 need(d['policy_targets']=={str(c):c*d['targets']['A_economic'] for c in S.CAPS},'POLICY_TARGETS')
 need(d['D_cap']==S.policy_choice({str(c):S.book() for c in S.CAPS} if old is None else old['policies']),'D_PRIOR')
 need(p['real_orders']==p['actual_fills']==r['real_orders']==r['actual_fills']==0 and r['formal_qualification']=='NOT_EVALUATED','ZERO_EFFECT')
 if i>=52:
  y=r['settlement'];z=old['pending'][str(i-2)];native=p['settlement']
  need(y['origin']==i-2 and y['lock_id']==z['id'] and native['lock_id']==z['native_lock_id'] and (native['reference_start'],native['reference_end'])==(i-1,i),'MATURITY_BIND')
  need(set(y['results'])==set(S.ARMS) and all(y['results'][a]['target']==z['targets'][a] for a in S.ARMS),'MATURE_TARGETS')
 else:need(r['settlement'] is p['settlement'] is None,'IMMATURE')
def lifecycle_cold_contract(z,c,tech,final):
 need(set(z)=={'status','fixed_pins','records','byte_exact_replays','source_metadata_rows','historical_relations','successor_eligibility_relation','formal_qualification','disjoint','splice','separate_capital','qualification','new_requests','actual_orders'},'PRIOR_COLD_SCHEMA')
 need(z['status']==CUT and z['formal_qualification']=='NOT_EVALUATED' and z['qualification']=='NOT_EVALUATED' and z['fixed_pins']==60,'PRIOR_COLD_STATUS')
 records=z['records'];need(type(records)is list and len(records)==2,'PRIOR_COLD_RECORDS')
 for k in records:
  n=k['locks'];need(type(n)is int and 1<=n<=191 and k['mature']==max(0,n-2) and k['pending']==min(2,n) and (k['reason']=='COMPLETE')==(n==191) and k['status']==('SEGMENT_COMPLETE_OPERATIONAL_ONLY' if n==191 else 'PARTIAL_HOLD_PRESERVED'),'PRIOR_COLD_COUNT_SHAPE')
 need(records==[{'locks':75,'mature':73,'pending':2,'status':'PARTIAL_HOLD_PRESERVED','reason':'SOURCE_NOT_ACTIVE'},{'locks':131,'mature':129,'pending':2,'status':'PARTIAL_HOLD_PRESERVED','reason':'SOURCE_NOT_ACTIVE'}] and z['byte_exact_replays']==206 and z['source_metadata_rows']==306 and z['historical_relations'][-1]=='NEW_SOURCE_EPOCH','PRIOR_TWO_PARTIAL_REPLAY')
 need(z['successor_eligibility_relation']==c['relation']=='HOLD_SUCCESSOR_AUTHORITY_NOT_VERIFIED' and z['disjoint'] is True and z['splice'] is False and z['separate_capital'] is True and z['new_requests']==z['actual_orders']==0,'PRIOR_CAUSAL_SCOPE')
 need(tech=={'status':'BOUNDED_TWO_ATTEMPTS_OPERATIONAL_ONLY','records':records,'aggregate_return':'NOT_COMPUTED_NO_SPLICING','qualification':'NOT_EVALUATED','new_requests':0,'actual_orders':0} and final=={'status':'FINAL_OPERATIONAL_LIFECYCLE_ONLY_NOT_FINANCIAL','actual_orders':0},'PRIOR_TERMINAL_MATCH')
def lifecycle_last_contract(c,b,t,seal,last,counts):
 e=c['last_exposure'];n=t['native']
 need(b['authority']==c['last_authority'] and t['exposure']==e and t['status']=='PARTIAL_HOLD_PRESERVED' and t['reason']=='SOURCE_NOT_ACTIVE' and n['decision_rows']==n['witnessed_locks']==131 and n['mature_intervals']==129 and n['pending_unscored']==2 and n['orphan_rows']==0 and n['last_complete_done_ns']==c['last_done_mono_ns'],'PRIOR_FINAL_SEGMENT')
 need(seal['terminal_sha256']==digest(t) and seal['ready_ns']==c['terminal_ready_ns'] and c['last_done_mono_ns']<t['cut_ns']<seal['ready_ns']<c['cold_complete_mono_ns'],'PRIOR_FINAL_SEAL')
 need(counts==(131,131,50,180) and last==(180,e['source_index'],e['seq'],e['received_ns'],e['witness_ns'],last[5],c['last_done_mono_ns']) and e['witness_ns']<last[5]<last[6],'PRIOR_LAST_WITNESS')
def prior_last_db(path,c,b,t,seal):
 with contextlib.closing(O.connect(path,'ro')) as db:
  counts=db.execute('SELECT count(*),count(witness_done),min(i),max(i) FROM commits').fetchone()
  last=db.execute('SELECT i,source_index,source_seq,source_receive,source_witness,witness,witness_done FROM commits ORDER BY i DESC LIMIT 1').fetchone()
 need(last is not None,'PRIOR_LAST_ABSENT');lifecycle_last_contract(c,b,t,seal,last,counts)
def predecessor_files():
 t=read(OPRES/'terminal.json');q=OP/'native-run-private'
 need(t['started'] is True and t['exit_code_kind']=='exited' and t['service_result']=='success' and t['exit_status']=='0' and t['child_final_present'] and t['child_technical_present'] and not t['child_hold_present'],'PRIOR_NOT_COMPLETE')
 need(not (q/'terminal-hold.json').exists() and not (q/'policy-hold.json').exists(),'PRIOR_HOLD')
 paths=[COLD,COLDTECH,COLD.parent/'cold.py',OP/'observer.py',OP/'authorization.json',OPRES/'manifest.json',OPRES/'terminal.json',q/'policy.json',q/'technical.json',q/'final-witness.json']
 cycles=sorted(q.glob('fixture-cycle-*'));need([p.name for p in cycles]==['fixture-cycle-001','fixture-cycle-002'],'PRIOR_CYCLE_PATHS')
 for p in cycles:
  paths.append(p/'authorization.json')
  ds=sorted((p/'native-run-private').glob('segment-*'));need(len(ds)==1,'PRIOR_SEGMENT_PATH')
  paths.extend(ds[0]/k for k in ('terminal.private.json','terminal-ready.private.json','segment-bound.private.json'))
 return paths
def source_guard_files(c):
 no_overlap();exposure_records(c);need(read(COLD)==c,'COLD_PIN')
 lifecycle_cold_contract(read(COLDTECH),c,read(OP/'native-run-private/technical.json'),read(OP/'native-run-private/final-witness.json'))
 pins=read(R/'authorization.json')['pins'];need(all(sha(p)==pins.get(str(p)) for p in predecessor_files()),'PRIOR_PIN')
 d,=sorted((OP/'native-run-private/fixture-cycle-002/native-run-private').glob('segment-*'))
 prior_last_db(d/'native.sqlite',c,read(d/'segment-bound.private.json'),read(d/'terminal.private.json'),read(d/'terminal-ready.private.json'))
def required_pins(short):
 need(R2BASE.resolve()==R2BASE and sha(R2BASE)==R2PIN,'R2_BASE_PIN')
 p=short.required_pins();p.update({str(k):sha(k) for k in predecessor_files()})
 p.update({str(BASE):HPIN,str(LIFEGUARD):LIFEGUARD_PIN,str(EPOCHBASE):EPOCHPIN,str(R2BASE):R2PIN,str(CONSUMER):CPIN,str(DIAG):DPIN,str(R/'observer.py'):sha(R/'observer.py'),str(R/'prior-exposure-cold.private.json'):sha(R/'prior-exposure-cold.private.json'),str(SHORT):SPIN,str(WRAP):WPIN,str(S.P):S.PIN})
 p.update({str(BPATH):BPIN,str(R3PATH):R3PIN,str(READINESS):sha(READINESS),str(ADMISSION):sha(ADMISSION),str(B.UNIT):B.UNIT_PIN})
 for k,v in B.SOURCE_PINS.items():p[str(B.NEW/k)]=v
 for k in ('resident-authorized.private.json','resident-reserved.json','new-db-identity.private.json','standalone-review.private.json'):p[str(B.NEW/k)]=sha(B.NEW/k)
 return p
def authorization(short):
 need(R==DEPLOY and os.getuid()==1000,'UNARMED');O.verify_root(R);O.verify_root(RESIDENT)
 a=read(R/'authorization.json');need(set(a)=={'scope','pins','exposure_sha256','source_epoch','source_scope','source','generation','segment','deadline_ns','cost_basis','cost_multiplier'} and a['scope']==AUTH and a['source']==SOURCE and a['cost_basis']=='FIXED_NOMINAL_10BP_ONE_WAY_NOT_ACTUAL' and a['cost_multiplier']==S.COST,'AUTH')
 c=read(R/'prior-exposure-cold.private.json');exposure_records(c);need(a['exposure_sha256']==sha(R/'prior-exposure-cold.private.json'),'EXPOSURE_PIN');source_guard_files(c)
 need(all(a['pins'].get(k)==v for k,v in required_pins(short).items()),'REQUIRED_PINS');short.check_pins(a['pins'])
 m=read(RESIDENT/'manifest.json');sub=read(RESIDENT/'submitted.json');start=read(RESIDENT/'started.json')
 need(m=={'kind':'ACTUAL_FUTURE','unit':UNIT,'candidate':str(R/'observer.py'),'pins':a['pins'],'runtime_s':3960,'fixture_mode':None,'wrapper_sha256':WPIN},'MANIFEST')
 need(sub['status']=='SUBMITTED_ONCE' and start['status']=='STARTED_ONCE' and 0<sub['mono_ns']<start['mono_ns'] and not (RESIDENT/'terminal.json').exists(),'RESIDENT_PHASE')
 return a,c
def technical_counts(db,binding_sha):
 last=prefix(db,binding_sha);need(last is not None,'NO_NATIVE');s=O.obj(last[5]);counts={'attempts':0,'accepted':0,'refused':0}
 with contextlib.closing(O.connect(db,'ro')) as q:
  for (rb,) in q.execute('SELECT receipt FROM commits ORDER BY i'):
   for z in O.obj(rb)['decision']['proposal_attempts']:
    counts['attempts']+=1;counts['accepted' if z['accepted'] else 'refused']+=1
 need(all(b['count']==s['native']['paired']['closed_count'] for b in list(s['books'].values())+list(s['policies'].values())),'BOOK_COUNTS')
 return counts
# Preserve exact actual pipeline, with predeclared distinct 60-decision bound; substitute only
# summary shape, scope/status labels and private local diagnostic sidecar.
nodes=[n for n in parsed.body if isinstance(n,ast.FunctionDef) and n.name=='actual'];need(len(nodes)==1,'ACTUAL_ANCHOR')
raw=ast.get_source_segment(source,nodes[0])
changes=[
 ("past,earlier=short.predecessor(short.O);src,b,lineage=short.C.adapt_module(short.O,earlier);epoch=src.service_witness();path=src.LANE/'live.sqlite';iid=short.P.inode(path)","src,b,lineage,r=B.adapt(O,c,READINESS);epoch=src.service_witness();path=src.LANE/'live.sqlite';iid=short.P.inode(path);prior_admit=read(ADMISSION);current_admit=B.metadata_admission(c,r);B.validate_admission(prior_admit,current_admit,r)",1),
 ("c['boot']==epoch['boot'] and c['namespace']==lineage['namespace'] and c['source_db_identity']==list(iid) and a['source_epoch']==epoch and a['source_scope']==b['scope']","c['boot']==epoch['boot'] and c['namespace']!=lineage['namespace'] and c['source_db_identity']==lineage['old_db_identity'] and lineage['new_db_identity']==list(iid) and a['source_epoch']==epoch and a['source_scope']==b['scope'] and (a['generation'],a['segment'])==(r['generation'],r['segment'])",1),
 ("highwater(c,path);guard();cut=time.monotonic_ns();snap=src.snapshots(path,b,epoch,cut=cut);guard()","guard();cut=time.monotonic_ns();snap=src.snapshots(path,b,epoch,cut=cut);guard()",1),
 ("short.P.source_gate(earlier,a,src,b,epoch,snap,cut,path,iid,lineage)>=deadline+30*NS,'LONG_RUNWAY');geometry(c,epoch,b,snap,cut,lineage)","B.admission_geometry(c,epoch,b,snap,cut,lineage,r)>=deadline+30*NS,'DISTINCT_60_RUNWAY')",1),
 ("now+12030*NS<=deadline<=now+12060*NS","now+3870*NS<=deadline<=now+3900*NS",1),
 ("range(50,241)","range(50,110)",1),
 ("==(191,191)","==(60,60)",1),
 ("all(out['state']['arms'][k]['paired']['closed_count']==189 and len(out['state']['arms'][k]['pending'])==2 for k in S.ARMS)","out['state']['native']['paired']['closed_count']==58 and len(out['state']['pending'])==2",1),
 ("'decision_locks':191,'mature_reference_intervals':189","'decision_locks':60,'mature_reference_intervals':58",1),
  ("hold5-arm-completion.private.json","risk-arm-completion.private.json",3),
 ("all(counts[k]['attempts']==78 for k in S.ARMS)","counts['attempts']==24",1),
 ("'PASS_HOLD5_LONG_REFERENCE_WINDOW_ONLY'","'PASS_RISK_DECOUPLING_RESIDENT_EPOCH60_R5_REFERENCE_ONLY'",1),
 ("'proposal_attempts_per_arm':78,'same_candidate_supply':False","'shared_proposal_attempts':24,'same_candidate_supply':True,'route_settlements':232,'shared_policy_settlements':290",1),
 ("src.store(run,'technical.json',safe)","src.store(run,'risk-diagnostic.private.json',D.summary(out['state']));guard();src.store(run,'technical.json',safe)",1),
 ("FINAL_GUARDED_HOLD5_LONG_REFERENCE_ONLY","FINAL_GUARDED_RISK_DECOUPLING_RESIDENT_EPOCH60_R5_REFERENCE_ONLY",1),
 ("HOLD_HOLD5_LONG_NO_RETRY","HOLD_RISK_DECOUPLING_RESIDENT_EPOCH60_R5_NO_RETRY",1)]
for a,b,count in changes:
 need(raw.count(a)==count,'ACTUAL_EXACT_ANCHOR');raw=raw.replace(a,b)
exec(compile(raw,'pinned-risk-long-actual','exec'),globals())
if __name__=='__main__':
 os.umask(0o077)
 try:need(sys.argv[1:]==['actual'],'MODE');actual()
 except Exception:print('HOLD_UNARMED_RISK_NEW_EPOCH60_NO_SOURCE_REQUEST');raise SystemExit(1) from None

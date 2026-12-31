"""Independent R2 diagnostic semantics against source-independent synthetic receipts."""
import sys,hashlib,json,copy,time,math,statistics
from pathlib import Path
from itertools import combinations
H=Path.home();A=H/'df-fr-pfr02-e01-b-base191-20270101-synthetic-r3'
PINS={'adapter.py':'e6fec3195e74363b843b02440e9dce25103953e6aa50378996fe0d86ed460ad4','diagnostics.py':'1440e40b98c7bfb04a3675a8377de2e700951f90a271acc1a60bc61a114ee710','controls.py':'41d1213c588095f65099791e16402e4a5fade344f8752144c4cb8a074a27153c','admission.py':'a873ece72e226a78b1db65f89d33f6c583826b5ded8f69decd09a9401b9fffc1','admission_controls.py':'4ee6f3902a9a1a59cc5ca47c02ae8351b49caf27a9698676abc13941c9b1875b','retarget_plan.py':'32de70f538eec102f34438b74230092c9905a02eb4920101d6318c85d625239b','observer.py':'b8e9673b41ae65b29b3488bf009825a4a98c24b3ade97f712442fa7f52174ae7','future_controls.py':'a4a43f497744c779a8dd3fa412c0930dfe070c1027a63c5e810dae0afee831dd','a4_controls.py':'007ea4c14739d35a2246d5c694fadc0c7a978e15d65b0abb14e508b6c3cc2001'}
n=0
def ck(v):
 global n
 assert v;n+=1
def reject(f):
 try:f()
 except (ValueError,KeyError,TypeError):ck(True)
 else:raise AssertionError('EXPECTED_HOLD')
ck(bool(PINS))
for k,v in PINS.items():ck(hashlib.sha256((A/k).read_bytes()).hexdigest()==v and (A/k).resolve()==A/k)
sys.path.insert(0,str(A));import adapter as a,diagnostics as D
def near(x,y):return math.isclose(x,y,rel_tol=2e-10,abs_tol=2e-12)
# Isolated path-level semantic counterexamples: no active rows is unknown,
# never zero; a mature cash prefix can be truncated; censoring is explicit.
for p,t in [(0,False),(2,False),(0,True),(2,True)]:
 z=D.describe_path([],pending=p,truncated=t);ck(z['net_status']=='UNKNOWN' and z['zero_mechanism']=='UNKNOWN' and z['pending']==p)
z=D.describe_path([(1,False,0.,0.),(2,False,0.,0.)],truncated=True)
ck(z['status']=='TRUNCATED_PREFIX_ONLY' and z['risk_intervals']==0 and z['net_status']=='EXACT_ZERO')
z=D.describe_path([(1,False,0.,0.),(2,False,0.,0.)],known_risk_signals=2)
ck(z['zero_mechanism']=='CASH_DESPITE_KNOWN_RISK_SIGNAL')
z=D.describe_path([(1,True,1.,2.),(2,True,-.5,0.)],truncated=True)
ck(z['zero_mechanism']=='OFFSET_NONZERO_INTERVAL_RETURNS' and z['holding_runs']==[{'intervals':2,'right_censored':True}])
z=D.describe_path([(1,True,0.,2.),(2,False,0.,2.),(3,True,0.,2.),(4,True,0.,0.),(5,False,0.,2.)])
ck(z['switches']==4 and z['traded_risk_notional']==4 and z['holding_runs']==[{'intervals':1,'right_censored':False},{'intervals':2,'right_censored':False}])
reject(lambda:D.describe_path([(1,False,0.,0.),(3,False,0.,0.)]))
reject(lambda:D.describe_path([(1,True,0.,0.)]))
reject(lambda:D.describe_path([(1,True,float('nan'),2.)]))
z=D.diversity({'a':{'ast':['x']},'b':{'ast':['x']},'c':{'ast':['y']},'d':{'ast':['z']}},{'a':{1:True,2:None},'b':{1:True,2:False},'c':{1:False,2:None},'d':{3:True}})
ck(z['unique_expression_structures']==3 and z['known_behavior_pair_equal']==1 and z['known_behavior_pair_distinct']==2 and z['behavior_pair_no_known_overlap']==3 and z['known_overlap_min']==z['known_overlap_max']==1)
model,O=a.build(25,max_bars=79);state=None;last=None;clock=time.monotonic_ns()-10**9;commits=[]
for i,r in enumerate(model.r3.fixture(3032,79),1):
 rx=clock+i*10000;e={'source':'SYNTHETIC-COLD-R2','session_id':'SYNTHETIC-COLD-R2','record_index':i,'received_mono_ns':rx,'open_ms':i*60000,'event_ms':i*60000+60000,'prior_witness':last,**{k:str(r[k]) for k in ('open','high','low','close','base_qty')}}
 out=model.advance(state,e);state=O.obj(O.canon(out['state']));receipt=O.obj(O.canon(out['receipt']));last=rx+3
 if i>=50:commits.append((i,i+10,rx,rx+1,i+20,state,receipt,rx+2,last))
D0=D.analyze(commits);ck(D0['locks']==30 and D0['mature_common']==28 and D0['pending']==2)
for arm,report in D0['treatments'].items():
 st=commits[-1][5]['states'][arm];pop=st['population'];m=report['actual_candidate_participation'];decisions={i:r['decision'][arm] for i,_,_,_,_,_,r,_,_ in commits}
 sig={cid:{} for cid in pop};esig={cid:{} for cid in pop}
 for i,x in decisions.items():
  for cid,v in x['lock']['candidates'].items():
   sig[cid][i]=v
   prevbook=commits[i-51][5]['states'][arm]['book'] if i>50 else {}
   if prevbook.get(cid,{'complete':True})['complete']:esig[cid][i]=v
 known=sum(type(v)is bool for z in sig.values() for v in z.values());risk=sum(v is True for z in sig.values() for v in z.values())
 ck(m['accepted']==len(pop) and m['known_signal_locks']==known and m['risk_signal_locks']==risk and m['unknown_signal_locks']==sum(v is None for z in sig.values() for v in z.values()))
 ck(m['trigger_rate']==(risk/known if known else None))
 ek=sum(type(v)is bool for z in esig.values() for v in z.values());er=sum(v is True for z in esig.values() for v in z.values())
 ck(m['eligible_known_signal_locks']==ek and m['eligible_risk_signal_locks']==er and m['eligible_unknown_signal_locks']==sum(v is None for z in esig.values() for v in z.values()) and m['eligible_trigger_rate']==(er/ek if ek else None))
 ck(m['mature_feedback']==len(st['feedback']) and m['candidates_with_mature_feedback']==len({x['candidate_id'] for x in st['feedback']}))
 ck(m['candidates_with_mature_risk']==len({x['candidate_id'] for x in st['feedback'] if x['target']}))
 p=m['path_status_partition'];seen={x['candidate_id'] for x in st['feedback']};complete={cid for cid in seen if st['book'][cid]['complete']};truncated=seen-complete;no_mature=set(pop)-seen
 ck(p['complete_mature_count']==len(complete) and p['truncated_mature_prefix_count']==len(truncated) and p['no_mature_feedback_count']==len(no_mature))
 ck(sum(p['complete_mature_net_status_counts'].values())==len(complete) and sum(p['truncated_mature_prefix_net_status_counts'].values())==len(truncated) and p['no_mature_net_status']=='UNKNOWN')
 ck(p['no_mature_truncated_count']==sum(not st['book'][cid]['complete'] for cid in no_mature) and p['no_mature_immature_count']==sum(st['book'][cid]['complete'] for cid in no_mature))
 ck(sum(m['zero_mechanisms'].values())==len(pop))
 d=report['expression_behavior_diversity'];ck(d['known_behavior_pair_equal']+d['known_behavior_pair_distinct']+d['behavior_pair_no_known_overlap']==len(pop)*(len(pop)-1)//2)
 # Independently derive the actual selected-risk path; never count hindsight
 # risk opportunities as ex ante selected risk. Use same inherited book cash.
 previous=False;selected=positive=beats=joint=0
 av={'mature_known_risk_plan_locks':0,'mature_all_known_no_risk_locks':0,'mature_unknown_signal_locks':0,'mature_no_candidate_locks':0,'mature_only_truncated_candidate_locks':0}
 for i,_,_,_,_,_,r,_,_ in commits[2:]:
  z=r['settlement'][arm];lk=decisions[i-2]['lock'];t=lk['target'];fee=z['cost'];move=z['movement']
  origin=i-2;prior_book=commits[origin-51][5]['states'][arm]['book'] if origin>50 else {}
  raw=lk['candidates'];eligible={cid:v for cid,v in raw.items() if prior_book.get(cid,{'complete':True})['complete']}
  av['mature_known_risk_plan_locks']+=any(v is True for v in eligible.values())
  av['mature_unknown_signal_locks']+=any(v is None for v in eligible.values())
  av['mature_all_known_no_risk_locks']+=bool(eligible) and all(v is False for v in eligible.values())
  av['mature_no_candidate_locks']+=not raw
  av['mature_only_truncated_candidate_locks']+=bool(raw) and not eligible
  if t:
   selected+=1;net=z['paired']['arms']['adaptive']['net'];cash=(1-fee*2*int(previous))-1
   pos=net>1e-12;bet=net-cash>1e-12;positive+=pos;beats+=bet;joint+=pos and bet
  previous=t
 ck(report['mature_risk_availability']==av)
 ex=report['exante_selected_realized'];ck(ex['exante_risky_selected']==selected and ex['exante_risky_selected_net_positive']==positive and ex['exante_risky_selected_beats_same_book_cash']==beats and ex['exante_selected_risky_both_positive_and_beats_cash']==joint)
 ck(report['process_cpu_ns']==commits[-1][5]['process_cpu_ns'][arm] and all(b[5]['process_cpu_ns'][arm]>=x[5]['process_cpu_ns'][arm]>=0 for x,b in zip(commits,commits[1:])))
 ck(report['mechanism_support'].startswith('UNKNOWN') and report['distinct_horizon_support'].startswith('UNKNOWN'))
 ck(report['parent_child']['matched_parent_child_pairs']+report['parent_child']['no_common_mature_origins']==sum(x['parent'] is not None for x in pop.values()))
ck(D0['causal_treatment_semantics'].endswith('NOT_EQUAL_CPU'))
p0=commits[-1][5]['states'][a.RATES[0]]['population']
for arm in a.RATES[1:]:
 p1=commits[-1][5]['states'][arm]['population'];shared=set(p0)&set(p1);q=D0['cross_treatment_population_comparison'][arm]
 ck(q['shared_expression_identities']==len(shared) and q['original_only_identities']==len(set(p0)-set(p1)) and q['treatment_only_identities']==len(set(p1)-set(p0)))
 ck(q['shared_identity_same_known_behavior']+q['shared_identity_changed_known_behavior']+q['shared_identity_no_known_overlap']==len(shared))
bad=copy.deepcopy(commits);bad[-1][5]['process_cpu_ns'][a.RATES[0]]=-1;reject(lambda:D.analyze(bad))
bad=copy.deepcopy(commits);bad[-1][5]['process_cpu_ns'][a.RATES[0]]=bad[-2][5]['process_cpu_ns'][a.RATES[0]]-1;reject(lambda:D.analyze(bad))
bad=copy.deepcopy(commits);bad[-1][5]['process_cpu_ns'][a.RATES[0]]=True;reject(lambda:D.analyze(bad))
for nrows in (1,2,5):
 q=D.analyze(commits[:nrows]);ck(q['mature_common']==max(0,nrows-2) and q['pending']==min(2,nrows))
# Directed diagnostic-only mock: empty candidate pool must not count as
# all-known cash. This tests category semantics, not an actual native run.
empty=copy.deepcopy(commits[:3])
for tup in empty:
 st,r=tup[5],tup[6]
 for arm in a.RATES:
  q=st['states'][arm];q['population']={};q['book']={};q['suitability']={};q['feedback']=[]
  lk=r['decision'][arm]['lock'];lk['candidates']={};lk['target']=False;lk['selected']=None;lk['id']=D.digest({k:v for k,v in lk.items() if k!='id'})
  for attempt in r['decision'][arm]['proposal_attempts']:attempt['accepted']=False;attempt['refusal']='SYNTHETIC_EMPTY_POOL'
  if r['settlement'] is not None:
   z=r['settlement'][arm];z['candidate_results']={};z['lock_id']=empty[0][6]['decision'][arm]['lock']['id']
q=D.analyze(empty)
for arm,z in q['treatments'].items():
 v=z['mature_risk_availability'];ck(v['mature_no_candidate_locks']==1 and v['mature_all_known_no_risk_locks']==0 and v['mature_only_truncated_candidate_locks']==0)
# Tamper identity/digest and witness chain. All are synthetic.
bad=copy.deepcopy(commits);bad[0][6]['decision'][a.RATES[0]]['lock']['target']=not bad[0][6]['decision'][a.RATES[0]]['lock']['target'];reject(lambda:D.analyze(bad))
bad=copy.deepcopy(commits);bad[2]=(*bad[2][:-1],bad[2][-2]);reject(lambda:D.analyze(bad))
# Direct partition counterexample includes complete, truncated and no mature.
paths=[D.describe_path([(1,True,.1,2.)]),D.describe_path([(1,True,.1,2.)],truncated=True),D.describe_path([],pending=2),D.describe_path([],truncated=True)]
part=D.path_status_partition(paths)
ck(part['complete_mature_count']==1 and part['truncated_mature_prefix_count']==1 and part['no_mature_feedback_count']==2 and part['no_mature_truncated_count']==part['no_mature_immature_count']==1)
# Future code-only actual-scope configuration and synthetic metadata descriptor;
# no deployment directory, real proof files, actual source, or source requests.
import observer as future,tempfile,sqlite3,admission
cfg=a.actual_reference_config()
ck(list(cfg['quoted_bps'].values())==[50,10,25] and list(cfg['fee_multiplier'].values())==[.0025,.0005,.00125] and cfg['conservative_total_status']==a.A4_SCOPE)
bad=copy.deepcopy(cfg);bad['quoted_bps'][a.RATES[2]]=30;reject(lambda:a.build_actual_reference(bad))
reject(lambda:future.auth(a.observer()))
pre=future.static_preflight();ck(pre['source_reads']==0 and pre['actual_requests']==0 and not pre['actual_authorization'])
with tempfile.TemporaryDirectory(dir=Path(__file__).parent,prefix='synthetic-future-') as tmp:
 d=Path(tmp);f=d/'unrelated-proof.txt';f.write_text('SYNTHETIC UNRELATED OBJECT, NO A4 APPROVAL')
 # Counterexample: valid_a4 accepts unrelated bytes when hash and commit shape
 # are caller supplied; no assertion about commit/evidence contents.
 future.valid_a4({'scope':a.A4_SCOPE,'fixed_commit':'0'*40,'evidence_path':str(f),'evidence_sha256':hashlib.sha256(f.read_bytes()).hexdigest()});ck(True)
 prior={'independent_terminal':'PASS_ACTUAL_C02_COLD_REFERENCE_ONLY','started_once':True,'terminal_success':True,'active':False,'locks':191,'mature':189,'source_identity':'SYNTHETIC','last_source_open_ms':60000*100,'last_generation':1,'last_source_index':100}
 b={'source':'SYNTHETIC','scope':'SYNTHETIC'};epoch={'boot':'BOOT','pid':123,'invocation':'INV','start_mono_ns':1}
 class S:
  def service_witness(self):return epoch
 snap={'generation':1,'segment':1,'next_source_index':151,'rows':[{'source_index':j,'seq':j,'witness':j*1000+1,'event':{'open_ms':j*60000,'received_mono_ns':j*1000}} for j in range(101,151)]}
 db=d/'synthetic.sqlite';q=sqlite3.connect(db)
 q.executescript("CREATE TABLE meta(singleton INTEGER,scope TEXT,source TEXT,capacity INTEGER);INSERT INTO meta VALUES(1,'SYNTHETIC','SYNTHETIC',150);CREATE TABLE segments(generation INTEGER,segment INTEGER,last_index INTEGER,state TEXT);INSERT INTO segments VALUES(1,1,150,'ACTIVE');CREATE TABLE sessions(generation INTEGER,connected_mono INTEGER,state TEXT);INSERT INTO sessions VALUES(1,10,'ACTIVE');CREATE TABLE observations(i INTEGER);")
 q.executemany('INSERT INTO observations VALUES(?)',[(i,) for i in range(150)]);q.commit();q.close()
 # Counterexample: actual metadata capacity is already exhausted, but
 # source_admission checks the hardcoded expected capacity only.
 ck(future.source_admission(S(),b,epoch,snap,prior,200000,db)==10+23*3600*10**9)
 bad=copy.deepcopy(snap);bad['rows'][0]['event']['open_ms']=prior['last_source_open_ms'];reject(lambda:future.source_admission(S(),b,epoch,bad,prior,200000,db))
 bad=copy.deepcopy(snap);bad['rows'][20]['witness']=bad['rows'][21]['event']['received_mono_ns'];reject(lambda:future.source_admission(S(),b,epoch,bad,prior,200000,db))
 class Changed:
  def service_witness(self):return {**epoch,'invocation':'OTHER'}
 reject(lambda:future.source_admission(Changed(),b,epoch,snap,prior,200000,db))
 # Future pure admission exact runway/capacity edge (strict expected bound).
 ep={'boot':'BOOT','invocation':'INV','source_identity':'SYNTHETIC','pid':123,'start_mono_ns':1}
 source={'active':True,'hold':False,'boot':'BOOT','invocation':'INV','identity':'SYNTHETIC','connected_mono_ns':10,'total_observations':100000-192,'generation':1,'segment':1,'latest_source_index':150}
 meta=[{'generation':1,'segment':1,'index':r['source_index'],'seq':r['seq'],'open_ms':r['event']['open_ms'],'received_mono_ns':r['event']['received_mono_ns'],'witness_mono_ns':r['witness']} for r in snap['rows']]
 cut=10+admission.ROTATE_S*10**9-12090*10**9
 ck(admission.check(prior,ep,source,meta,cut)['fresh_locks']==191)
 reject(lambda:admission.check(prior,ep,{**source,'total_observations':100000-191},meta,cut))
 reject(lambda:admission.check(prior,ep,source,meta,cut+1))
print(json.dumps({'status':'HOLD_R3_ACTUAL_PROOF_BINDING_SYNTHETIC_METRICS_GO','independent_checks':n,'actual_reads':0,'actual_requests':0,'actual_authorization':False,'actual_launch':False,'economic_values_output':0,'qualification':'NOT_EVALUATED','inference':'UNKNOWN'},sort_keys=True))

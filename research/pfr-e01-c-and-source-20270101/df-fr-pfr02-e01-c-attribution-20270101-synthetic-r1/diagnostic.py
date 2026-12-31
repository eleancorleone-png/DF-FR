"""PFR02 E01 C: exact descriptive native-lock decision attribution, local only.
No portfolio reselection, no actual order, no network, no per-period output.
"""
import pathlib,hashlib,types,math,statistics,os,sys,json,stat
from collections import Counter
H=pathlib.Path.home();HERE=pathlib.Path(__file__).resolve().parent
C01=H/'df-fr-candidate-descriptive-20270101-r2/adapter.py'
PFR=H/'df-fr-pfr30-local-aggregate-20270101/projection.py'
CORE=H/'df-fr-pfr02-cost-sensitivity-20270101-synthetic-r2/cost_sensitivity.py'
BASEOBS=H/'df-fr-base-spot-observer-long-r1r2-20261231-private/observer.py'
PFROBS=H/'df-fr-pfr-spot-preheat-observer30-20270101-r3-private/observer.py'
PINS={C01:'e034d7ef582713843667f2c399897317cc5f62976fd190941c3d52697aa41faf',
 PFR:'1f8337d18ef8ff8a64a5a2bae9528724a35f8b9ef49c9ddee4cb468af64bc5a7',
 CORE:'a9d52a4e287f10aaa3197f56746c26d5ef4dbdc2dd1d4971ea6192d19dbed825',
 BASEOBS:'515787b03b31d7ce3186843e9f9fadacb21ad28f7050d8d4966488771ca7e1e5',
 PFROBS:'52bfe9681709c30d62301b892ba9af160fb5cd278ee8f27060fc0b9b774dd128'}
CAUSES=('RISK_SELECTED','NO_COMPATIBLE_RISK_PLAN','ALL_COMPATIBLE_RISK_UNKNOWN',
 'KNOWN_NONPOSITIVE_RISK_PLUS_UNKNOWN','ALL_COMPATIBLE_RISK_NONPOSITIVE',
 'POSITIVE_RISK_NOT_SELECTED','SELECTED_CASH_WITHOUT_POSITIVE_RISK')
def need(x):
 if not x:raise ValueError('ATTRIBUTION_HOLD')
def code(p):
 need(p.resolve()==p and p.is_file() and not p.is_symlink())
 b=p.read_bytes();need(hashlib.sha256(b).hexdigest()==PINS[p]);return b.decode()
def mod(p,raw=None):
 m=types.ModuleType('pinned_attribution_'+p.stem);m.__file__=str(p)
 exec(compile(code(p) if raw is None else raw,str(p),'exec'),m.__dict__);return m
def once(s,a,b):
 need(s.count(a)==1);return s.replace(a,b,1)
def finite(x):return type(x) in (float,int) and math.isfinite(x)
def near(x,y):return finite(x) and finite(y) and math.isclose(x,y,rel_tol=2e-10,abs_tol=2e-12)
def classify(selected,target,compat,unknown,nonpositive,positive):
 need(type(target)is bool and compat==unknown+nonpositive+positive)
 if target:
  need(selected is not None and positive>0);return 'RISK_SELECTED'
 if positive:
  need(selected is not None);return 'POSITIVE_RISK_NOT_SELECTED'
 if selected is not None:return 'SELECTED_CASH_WITHOUT_POSITIVE_RISK'
 if not compat:return 'NO_COMPATIBLE_RISK_PLAN'
 if unknown==compat:return 'ALL_COMPATIBLE_RISK_UNKNOWN'
 if unknown:return 'KNOWN_NONPOSITIVE_RISK_PLUS_UNKNOWN'
 return 'ALL_COMPATIBLE_RISK_NONPOSITIVE'

def score_partition(score,m,se,fee):
 # Native strict sign only. Cause decomposition is mathematical at the fixed
 # lock, not a lower-cost candidate generation/selection counterfactual.
 need(all(finite(x) for x in (score,m,se,fee)) and se>=0 and fee<=0)
 need(near(score,(1+fee)*(1+m-se)-1))
 if score>0:return 'POSITIVE_RANK'
 if m<=0:return 'NONPOSITIVE_RAW_MEAN'
 if m-se<=0:return 'MEAN_POSITIVE_BUT_SE_ADJUSTMENT_NONPOSITIVE'
 if fee<0 and (1+m-se)-1>0:return 'COST_VETO_FIXED_SCORE'
 # Native arithmetic can round sub-ulp positive adjusted mean to exact zero.
 return 'POSITIVE_ADJUSTED_MEAN_NO_COST_NUMERIC_BOUNDARY'

def evaluate(rows,native,first=50,locks=191):
 need(type(first)is int and first==50 and type(locks)is int and locks in (30,191))
 need([r[0] for r in rows]==list(range(first,first+locks)))
 need(native.strategy.MIN_SUPPORT==3 and native.strategy.COST==native.COST==.0025)
 out={k:0 for k in CAUSES};plans=Counter();proposals=Counter();counts=Counter()
 prev=None
 for i,state,receipt in rows:
  need(receipt['record_index']==i and state['schema']=='MINUTE_AUTO_V1')
  d=receipt['decision'];lock=d['lock'];signals=lock['candidates'];selected=lock['selected'];target=lock['target']
  need(lock['origin']==i and lock['cost']==native.COST and signals.keys()==state['population'].keys()==state['suitability'].keys())
  need(len(state['rows'])==i and (prev is None or state['rows'][:-1]==prev['rows']))
  hist=[] if prev is None else prev['feedback']
  route=[0.,1.] if prev is None else prev['route']['weights']
  priority=[] if prev is None else prev['priority'];recipe=0 if prev is None else prev['recipe']
  need(d['mature_feedback']==len(hist) and state['feedback'][:len(hist)]==hist)
  need(all(type(e['origin']) is int and first<=e['origin']<=i-3 for e in hist))
  need(route in ([0.,1.],[1.,0.]))
  rs=[{k:v for k,v in r.items() if k!='event_ms'} for r in state['rows']]
  bank=native.bank_features(rs);snap=native.feature_snapshot(rs,bank,priority,recipe)
  saved=state['snapshots'][str(i)]
  need(saved=={k:snap[k] for k in ('status','recipe','raw')} and d['state_status']==snap['status'] and d['features_used']==len(snap['selected']))
  counts['valid_context_locks']+=snap['status']=='VALID'
  for p in d['proposal_attempts']:
   need(type(p['accepted'])is bool)
   proposals['attempts']+=1
   proposals['accepted' if p['accepted'] else p['refusal']]+=1
   need(p['accepted'] or p['refusal'] in ('BOUNDED_POPULATION','DUPLICATE_OR_UNKNOWN'))
  ranks={};risk=Counter();risk_kinds=Counter()
  for cid,signal in signals.items():
   need(signal is None or type(signal)is bool)
   computed=native.r3.eval_series(state['population'][cid]['ast'],bank,native.entries,native.env)[-1]
   need(computed is signal)
   wascomplete=True if prev is None or cid not in prev['book'] else prev['book'][cid]['complete']
   need(type(wascomplete)is bool)
   v=None
   if signal is None:kind='SIGNAL_UNKNOWN'
   elif not wascomplete:kind='TRUNCATED_PATH_UNKNOWN'
   elif snap['status']!='VALID':kind='CONTEXT_UNKNOWN'
   else:
    past=[]
    for e in hist:
     if e['candidate_id']!=cid or e['target'] is not signal:continue
     old=prev['snapshots'][str(e['origin'])];dist=native.distance(snap,old)
     if dist is not None and dist<=2:past.append(e['movement'])
    v=native.strategy.estimate(native.env['economic']['step'],route,signal,past)
    need((v is None)==(len(past)<3))
    if v is None:kind='MATCHED_SUPPORT_LT3'
    else:
     score,n,m,se,fee,turn=v
     need(n==len(past) and near(m,statistics.mean(past) if signal else 0.) and near(se,statistics.stdev(past)/math.sqrt(n) if signal else 0.))
     expected_fee,expected_turn,_=native.env['economic']['step']([float(signal),float(not signal)],route,[0.,0.],native.COST,first=False)
     need(near(fee,expected_fee) and near(turn,expected_turn))
     kind=score_partition(score,m,se,fee)
     if score>0:ranks[cid]=score
   want='UNKNOWN_INSUFFICIENT' if v is None else 'POSITIVE_RANK_HEURISTIC' if v[0]>0 else 'NONPOSITIVE_RANK_HEURISTIC'
   need(state['suitability'][cid]==want)
   plans['all_plan_evaluations']+=1
   plans['signal_unknown' if signal is None else 'risk_signal' if signal else 'cash_signal']+=1
   plans['all_'+kind]+=1
   if signal is True:
    plans['risk_'+kind]+=1
    if not wascomplete:continue
    risk_kinds[kind]+=1
    risk['compatible']+=1
    risk['unknown' if v is None else 'positive' if v[0]>0 else 'nonpositive']+=1
  chosen=max(ranks,key=lambda c:(ranks[c],c),default=None)
  need(chosen==selected and (signals[chosen] if chosen else False) is target)
  category=classify(selected,target,risk['compatible'],risk['unknown'],risk['nonpositive'],risk['positive'])
  out[category]+=1
  counts['risk_target_locks']+=target
  counts['cash_with_selected_candidate_locks']+=selected is not None and not target
  counts['compatible_risk_present_locks']+=risk['compatible']>0
  counts['positive_risky_rank_present_locks']+=risk['positive']>0
  counts['risk_signal_present_locks']+=any(x is True for x in signals.values())
  counts['cash_locks_with_any_unknown_compatible_risk']+=not target and risk['unknown']>0
  counts['cash_locks_with_any_matched_risk_cost_veto']+=not target and risk_kinds['COST_VETO_FIXED_SCORE']>0
  counts['cash_locks_with_any_matched_risk_mean_se_veto']+=not target and risk_kinds['MEAN_POSITIVE_BUT_SE_ADJUSTMENT_NONPOSITIVE']>0
  counts['cash_locks_with_any_nonpositive_raw_risk_mean']+=not target and risk_kinds['NONPOSITIVE_RAW_MEAN']>0
  prev=state
 need(sum(out.values())==locks and counts['risk_target_locks']==out['RISK_SELECTED'])
 return {'scope':'NATIVE_LOCK_DESCRIPTIVE_ATTRIBUTION_FIXED_AS_RUN_DECISIONS_ONLY',
  'locks':locks,'mature_reference_intervals':locks-2,'pending_unscored':2,
  'exclusive_lock_reason_counts':out,'lock_counts':dict(counts),'plan_counts':dict(plans),
  'proposal_counts':dict(proposals),'minimum_matched_support':3,'max_current_calibration_distance':2,
  'fee_coefficient':.0025,'rank':'(1+fee)*(1+mean-SE)-1; strict >0; lexicographic max(score,cid)',
  'history_cut':'PRIOR_DURABLE_COMMIT_THROUGH_ORIGIN_i_MINUS_3',
  'causal_counterfactual':'UNKNOWN_REQUIRES_PROSPECTIVE_B','formal_qualification':'NOT_EVALUATED',
  'no_raw_or_per_period_or_candidate_outputs':True}

def from_query(q,native,locks):
 need(q.in_transaction and q.execute('PRAGMA query_only').fetchone()==(1,))
 rows=[(i,json.loads(s),json.loads(r)) for i,s,r in q.execute('SELECT i,state,receipt FROM commits ORDER BY i LIMIT ?',(locks+1,))]
 return evaluate(rows,native,locks=locks)
def save(name,out):
 need(HERE==H/'df-fr-pfr02-e01-c-attribution-20270101-synthetic-r1' and stat.S_IMODE(HERE.stat().st_mode)==0o700 and HERE.stat().st_uid==os.getuid())
 p=HERE/name;payload=(json.dumps(out,sort_keys=True,allow_nan=False)+'\n').encode()
 fd=os.open(p,os.O_CREAT|os.O_EXCL|os.O_WRONLY|os.O_NOFOLLOW,0o600)
 with os.fdopen(fd,'wb') as f:f.write(payload);f.flush();os.fsync(f.fileno())
 fd=os.open(HERE,os.O_DIRECTORY|os.O_RDONLY|os.O_NOFOLLOW)
 try:os.fsync(fd)
 finally:os.close(fd)
 fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW)
 with os.fdopen(fd,'rb') as f:need(f.read()==payload)
def actual_c01():
 sys.path.insert(0,str(C01.parent))
 a=mod(C01);original=a.evaluate
 def evaluate_c01(q,rows,scope,epoch,marker,arm,fee,step):
  base=original(q,rows,scope,epoch,marker,arm,fee,step)
  need(base['paired_intervals']==189 and scope['evidence']=='REFERENCE_ONLY' and fee==.0025)
  return from_query(q,mod(BASEOBS).build_consumer(True),191)
 a.evaluate=evaluate_c01;a.save_private=lambda _,out:save('c01-attribution.private.json',out);a.actual()
def build_pfr_custody():
 raw=code(PFR)
 raw=once(raw,"HERE==H/'df-fr-pfr30-local-aggregate-20270101'","HERE==H/'df-fr-pfr02-e01-c-attribution-20270101-synthetic-r1'")
 raw=once(raw,"out=package(r,json.loads(rows[-1][5]),C,R,P,'REFERENCE_ONLY');q.rollback()","need(r['paired_intervals']==28 and scope['evidence']=='REFERENCE_ONLY');out=from_query(q,module,30);q.rollback()")
 raw=once(raw,"R.save(HERE/'aggregate.private.json',json.dumps(out,allow_nan=False,sort_keys=True)+'\\n');need(R.private_input(HERE/'aggregate.private.json')==out)","save('pfr30-attribution.private.json',out)")
 m=types.ModuleType('pinned_pfr30_attribution_custody');m.__file__=str(HERE/'custody.py');m.from_query=from_query;m.save=save
 exec(compile(raw,str(PFR),'exec'),m.__dict__);return m
def actual_pfr30():
 build_pfr_custody().actual()
def main():
 fd=os.dup(1);null=os.open(os.devnull,os.O_WRONLY);os.dup2(null,1);os.dup2(null,2);os.close(null)
 rc=1;status='HOLD_ATTRIBUTION'
 try:
  need(os.getuid()==1000)
  if sys.argv[1:]==['--actual-c01-private-only']:actual_c01()
  elif sys.argv[1:]==['--actual-pfr30-private-only']:actual_pfr30()
  else:raise ValueError('ARGS')
  status='PASS_NATIVE_LOCK_ATTRIBUTION_PRIVATE_ONLY';rc=0
 except BaseException:pass
 with os.fdopen(fd,'w') as f:f.write(json.dumps({'status':status,'actual_market_requests':0,'real_orders':0,'economic_values_output':0,'raw_values_output':0,'private_hashes_output':0},sort_keys=True)+'\n')
 return rc
if __name__=='__main__':sys.exit(main())

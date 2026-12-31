import sys,os,json,math,statistics,copy,types
from pathlib import Path
P=Path.home()/'df-fr-pfr02-e01-c-attribution-20270101-synthetic-r1';sys.path.insert(0,str(P));sys.dont_write_bytecode=True
import diagnostic as D
from collections import Counter
n=0
def ck(v):
 global n
 assert v;n+=1
def reject(f):
 try:f()
 except (ValueError,TypeError,KeyError):ck(True)
 else:raise AssertionError('expected HOLD')
try:
 for p,h in [('diagnostic.py','4457370b9c762795a851f3ccbeb7fce7cf8deca4449fe6b797e92e3aaf987a04'),('controls.py','40c2f78294da69393ed3b1b9e3622da9c69a2cf36e735ca671f06830389c14c5'),('README.md','48b8d3dcb311ea5494f862046738ced86fa3f51175a398486b97e123cf90973a')]:
  ck(D.hashlib.sha256((P/p).read_bytes()).hexdigest()==h)
 for p in D.PINS:D.code(p);ck(True)
 # Explicit mock native interface: real native estimate formula, but directed
 # synthetic histories isolate support, score vetoes, context and truncation.
 native=types.SimpleNamespace(COST=.0025,entries={},env={'economic':{'step':lambda target,route,movement,fee,first=False:(-fee*sum(abs(a-b) for a,b in zip(target,route)),sum(abs(a-b) for a,b in zip(target,route)),target)}})
 native.strategy=types.SimpleNamespace(MIN_SUPPORT=3,COST=.0025)
 def estimate(step,w,signal,x):
  if len(x)<3:return None
  m=statistics.mean(x) if signal else 0.;se=statistics.stdev(x)/math.sqrt(len(x)) if signal else 0.
  fee,turn,_=step([float(signal),float(not signal)],w,[0.,0.],.0025,first=False)
  return ((1+fee)*(1+m-se)-1,len(x),m,se,fee,turn)
 native.strategy.estimate=estimate
 ids=['A','B','C','D','E']
 def sig(cid,i):
  return None if cid=='D' and i<60 else False if cid=='E' else True
 native.r3=types.SimpleNamespace(eval_series=lambda ast,bank,entries,env:[sig(ast,bank)])
 native.bank_features=lambda rows:len(rows)
 calls=[]
 def snap(rows,bank,priority,recipe):
  calls.append((len(rows),tuple(priority),recipe))
  return {'status':'UNKNOWN' if len(rows)==61 else 'VALID','recipe':recipe,'raw':{'synthetic':len(rows)},'selected':['x'],'calibration':{}}
 native.feature_snapshot=snap
 native.distance=lambda a,b:0 if a['status']==b['status']=='VALID' and a['recipe']==b['recipe'] else None
 movements={'A':lambda i:.003,'B':lambda i:-.01,'C':lambda i:0 if i%2==0 else .02,'D':lambda i:.04,'E':lambda i:0}
 prev=None;rows=[];hist=[];snapshots={};pop={c:{'ast':c} for c in ids};book={c:{'complete':True} for c in ids};priority=[];recipe=0
 expectations=Counter();plan=Counter();flags=Counter();cal=[]
 for i in range(50,80):
  cal.append((i,tuple(priority),recipe))
  sn=snap([{}]*i,i,priority,recipe);snapshots[str(i)]={k:sn[k] for k in ('status','recipe','raw')}
  signals={c:sig(c,i) for c in ids};ranks={};risk=Counter();suit={}
  for c,v in signals.items():
   kind=None;score=None
   if v is None:kind='SIGNAL_UNKNOWN'
   elif not book[c]['complete']:kind='TRUNCATED_PATH_UNKNOWN'
   elif sn['status']!='VALID':kind='CONTEXT_UNKNOWN'
   else:
    samples=[x['movement'] for x in hist if x['candidate_id']==c and x['target'] is v and native.distance(sn,snapshots[str(x['origin'])])==0]
    z=estimate(native.env['economic']['step'],[0.,1.],v,samples)
    if z is None:kind='MATCHED_SUPPORT_LT3'
    else:
     score,k,m,se,fee,turn=z
     # independent classification explicit from arithmetic
     if score>0:kind='POSITIVE_RANK';ranks[c]=score
     elif m<=0:kind='NONPOSITIVE_RAW_MEAN'
     elif m-se<=0:kind='MEAN_POSITIVE_BUT_SE_ADJUSTMENT_NONPOSITIVE'
     elif fee<0 and (1+m-se)-1>0:kind='COST_VETO_FIXED_SCORE'
     else:kind='POSITIVE_ADJUSTED_MEAN_NO_COST_NUMERIC_BOUNDARY'
   suit[c]='UNKNOWN_INSUFFICIENT' if score is None else 'POSITIVE_RANK_HEURISTIC' if score>0 else 'NONPOSITIVE_RANK_HEURISTIC'
   plan['all_'+kind]+=1
   if v is True:
    plan['risk_'+kind]+=1
    if book[c]['complete']:risk[kind]+=1
  selected=max(ranks,key=lambda c:(ranks[c],c),default=None);target=signals[selected] if selected else False
  unknown=sum(risk[k] for k in ('CONTEXT_UNKNOWN','MATCHED_SUPPORT_LT3'))
  pos=risk['POSITIVE_RANK'];non=sum(risk.values())-unknown-pos
  if target:cat='RISK_SELECTED'
  elif pos:cat='POSITIVE_RISK_NOT_SELECTED'
  elif selected:cat='SELECTED_CASH_WITHOUT_POSITIVE_RISK'
  elif not sum(risk.values()):cat='NO_COMPATIBLE_RISK_PLAN'
  elif unknown==sum(risk.values()):cat='ALL_COMPATIBLE_RISK_UNKNOWN'
  elif unknown:cat='KNOWN_NONPOSITIVE_RISK_PLUS_UNKNOWN'
  else:cat='ALL_COMPATIBLE_RISK_NONPOSITIVE'
  expectations[cat]+=1
  flags['cash_locks_with_any_matched_risk_cost_veto']+=not target and bool(risk['COST_VETO_FIXED_SCORE'])
  flags['cash_locks_with_any_matched_risk_mean_se_veto']+=not target and bool(risk['MEAN_POSITIVE_BUT_SE_ADJUSTMENT_NONPOSITIVE'])
  flags['cash_locks_with_any_nonpositive_raw_risk_mean']+=not target and bool(risk['NONPOSITIVE_RAW_MEAN'])
  flags['cash_locks_with_any_unknown_compatible_risk']+=not target and unknown>0
  prior_count=len(hist)
  if i>=52:
   for c in ids:
    v=sig(c,i-2)
    if v is not None and book[c]['complete']:hist.append({'candidate_id':c,'target':v,'origin':i-2,'movement':movements[c](i-2)})
  if i==59:book['D']['complete']=False
  if i==64:priority=['synthetic-promoted'];recipe=1
  s={'schema':'MINUTE_AUTO_V1','rows':[{}]*i,'population':pop,'feedback':copy.deepcopy(hist),'route':{'weights':[0.,1.]},'priority':list(priority),'recipe':recipe,'snapshots':copy.deepcopy(snapshots),'book':copy.deepcopy(book),'suitability':suit}
  receipt={'record_index':i,'decision':{'lock':{'origin':i,'cost':.0025,'candidates':signals,'selected':selected,'target':target},'mature_feedback':prior_count,'state_status':sn['status'],'features_used':1,'proposal_attempts':[]}}
  rows.append((i,s,receipt))
 calls.clear();out=D.evaluate(rows,native,locks=30)
 ck(calls==cal)
 ck(all(out['exclusive_lock_reason_counts'][k]==expectations[k] for k in D.CAUSES))
 ck(sum(out['exclusive_lock_reason_counts'].values())==30)
 ck(all(out['plan_counts'][k]==v for k,v in plan.items()))
 ck(all(out['lock_counts'][k]==v for k,v in flags.items()))
 ck(out['plan_counts']['risk_COST_VETO_FIXED_SCORE']>0 and out['plan_counts']['risk_NONPOSITIVE_RAW_MEAN']>0 and out['plan_counts']['risk_MATCHED_SUPPORT_LT3']>0 and out['plan_counts']['risk_CONTEXT_UNKNOWN']>0 and out['plan_counts']['risk_TRUNCATED_PATH_UNKNOWN']>0)
 # Corrupt exact causal cut, calibration recipe, chosen lock, support status.
 bad=copy.deepcopy(rows);bad[-2][1]['feedback'][-1]['origin']=bad[-1][0]-2;bad[-1][1]['feedback'][:len(bad[-2][1]['feedback'])]=bad[-2][1]['feedback'];reject(lambda:D.evaluate(bad,native,locks=30))
 bad=copy.deepcopy(rows);bad[-2][1]['recipe']=9;reject(lambda:D.evaluate(bad,native,locks=30))
 bad=copy.deepcopy(rows);bad[-1][2]['decision']['lock']['selected']='FORGED';reject(lambda:D.evaluate(bad,native,locks=30))
 bad=copy.deepcopy(rows);bad[0][1]['suitability']['A']='NONPOSITIVE_RANK_HEURISTIC';reject(lambda:D.evaluate(bad,native,locks=30))
 ck(out['causal_counterfactual']=='UNKNOWN_REQUIRES_PROSPECTIVE_B' and out['formal_qualification']=='NOT_EVALUATED')
 # Overlapping diagnostic flag counts need not add to exclusive lock count.
 ck(sum(flags.values())>=max(flags.values()) and all(v<=30 for v in flags.values()))
 res={'status':'GO_ENGINEERING_ONLY_NATIVE_LOCK_ATTRIBUTION','independent_checks':n,'actual_reads':0,'actual_runs':0,'new_requests':0,'economic_values_output':0,'raw_values_output':0,'private_hashes_output':0}
 od=Path.home()/'df-fr-pfr02-e01-c-attribution-20270101-synthetic-r1-independent-cold';od.mkdir(mode=0o700)
 (od/'safe-technical.json').write_text(json.dumps(res,sort_keys=True)+'\n')
 print(json.dumps(res,sort_keys=True))
except BaseException as ex:print('HOLD_ATTRIBUTION_COLD',type(ex).__name__,n);sys.exit(1)

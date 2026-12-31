"""Bounded native-commit diagnostics; no IO, no selection, no source.
All numeric economic results returned here are local private only.
"""
import math,json,itertools,statistics,hashlib
from adapter import VERSION,RATES
def need(x,s):
 if not x:raise ValueError(s)
def near(x,y):return math.isclose(x,y,rel_tol=2e-10,abs_tol=2e-12)
def comp(values):return math.prod(1+x for x in values)-1
def digest(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()
def delta_sign(v):
 if v==0:return 'EXACT_ZERO'
 if abs(v)<=1e-12:return 'NUMERICAL_BOUNDARY_NOT_EXACT_ZERO'
 return 'POSITIVE' if v>0 else 'NEGATIVE'
def describe_path(rows,*,pending=0,known_risk_signals=0,truncated=False):
 """Rows=(origin,target,net,turn); only matured evidence, no zero-fill."""
 if not rows:
  return {'status':'TRUNCATED_WITHOUT_MATURE' if truncated else 'IMMATURE_NO_MATURE_FEEDBACK','mature':0,'pending':pending,'net_status':'UNKNOWN','zero_mechanism':'UNKNOWN','risk_intervals':0,'switches':0,'traded_risk_notional':0.,'holding_runs':[]}
 need(all(type(i)is int and type(t)is bool and math.isfinite(v) and v>-1 and math.isfinite(turn) and 0<=turn<=2 for i,t,v,turn in rows),'PATH_DOMAIN')
 need(all(a[0]+1==b[0] for a,b in zip(rows,rows[1:])),'PATH_GAP')
 previous=False;switches=0;runs=[];run=0;notional=0.
 for i,t,v,turn in rows:
  need(near(turn,2*abs(int(t)-int(previous))),'PATH_TURN')
  notional+=turn/2;switches+=t!=previous;previous=t
  if t:run+=1
  elif run:runs.append({'intervals':run,'right_censored':False});run=0
 if run:runs.append({'intervals':run,'right_censored':True})
 net=comp(v for _,_,v,_ in rows);sign=delta_sign(net)
 if truncated:status='TRUNCATED_PREFIX_ONLY'
 else:status='MATURE_OBSERVED_PATH'
 if sign=='NUMERICAL_BOUNDARY_NOT_EXACT_ZERO':cause='NUMERICAL_BOUNDARY_NOT_EXACT_ZERO'
 elif sign!='EXACT_ZERO':cause='NOT_ZERO'
 elif not any(t for _,t,_,_ in rows) and not switches:
  cause='CASH_NO_KNOWN_RISK_SIGNAL' if known_risk_signals==0 else 'CASH_DESPITE_KNOWN_RISK_SIGNAL'
 elif all(v==0 for _,_,v,_ in rows):cause='ALL_INTERVAL_NET_EXACT_ZERO_RISK_PATH'
 else:cause='OFFSET_NONZERO_INTERVAL_RETURNS'
 return {'status':status,'mature':len(rows),'pending':pending,'net_status':sign,'zero_mechanism':cause,'risk_intervals':sum(t for _,t,_,_ in rows),'switches':switches,'traded_risk_notional':notional,'holding_runs':runs,'net_compounded':net}
def path_status_partition(paths):
 signs=('POSITIVE','NEGATIVE','EXACT_ZERO','NUMERICAL_BOUNDARY_NOT_EXACT_ZERO','UNKNOWN')
 complete=[p for p in paths if p['status']=='MATURE_OBSERVED_PATH'];truncated=[p for p in paths if p['status']=='TRUNCATED_PREFIX_ONLY'];immature=[p for p in paths if p['status'] in ('IMMATURE_NO_MATURE_FEEDBACK','TRUNCATED_WITHOUT_MATURE')]
 need(len(complete)+len(truncated)+len(immature)==len(paths),'PATH_STATUS_PARTITION')
 need(all(p['mature']>0 for p in complete+truncated) and all(p['mature']==0 and p['net_status']=='UNKNOWN' for p in immature),'PATH_STATUS_MATURITY')
 def counts(x):return {s:sum(p['net_status']==s for p in x) for s in signs}
 return {'complete_mature_count':len(complete),'complete_mature_net_status_counts':counts(complete),'truncated_mature_prefix_count':len(truncated),'truncated_mature_prefix_net_status_counts':counts(truncated),'no_mature_feedback_count':len(immature),'no_mature_truncated_count':sum(p['status']=='TRUNCATED_WITHOUT_MATURE' for p in immature),'no_mature_immature_count':sum(p['status']=='IMMATURE_NO_MATURE_FEEDBACK' for p in immature),'no_mature_net_status':'UNKNOWN'}
def diversity(pop,signals):
 # Expression identity and observed behavioral distinction are intentionally
 # different. Compare only common known origins; no mechanism inference.
 ast={json.dumps(v['ast'],sort_keys=True,separators=(',',':'),allow_nan=False) for v in pop.values()}
 equal=distinct=unknown=0;overlaps=[]
 for a,b in itertools.combinations(pop,2):
  common=sorted(i for i in set(signals[a])&set(signals[b]) if type(signals[a][i])is bool and type(signals[b][i])is bool)
  if not common:unknown+=1;continue
  overlaps.append(len(common))
  if all(signals[a][i]==signals[b][i] for i in common):equal+=1
  else:distinct+=1
 return {'unique_expression_structures':len(ast),'known_behavior_pair_equal':equal,'known_behavior_pair_distinct':distinct,'behavior_pair_no_known_overlap':unknown,'known_overlap_min':min(overlaps) if overlaps else None,'known_overlap_max':max(overlaps) if overlaps else None,'economic_mechanism_diversity':'UNKNOWN_NOT_IDENTIFIED_BY_BOOLEAN_EXPRESSION'}
def risk_availability(targets,priorbook):
 eligible={c:t for c,t in targets.items() if priorbook.get(c,{'complete':True})['complete']}
 return ([c for c,t in eligible.items() if t is True],any(t is None for t in eligible.values()),bool(eligible) and all(t is False for t in eligible.values()),not targets,bool(targets) and not eligible)
def analyze(commits):
 """Exact witnessed prefix rows (i,index,rx,source_w,seq,state,receipt,w,dn).
 Caller supplies independently admitted native custody. No raw or source reads.
 """
 need(0<len(commits)<=191,'BOUNDED_PREFIX')
 known={};prev=None;cfg=None
 armdata={a:{'proposal_counts':{},'suitability_counts':{},'signals':{},'eligible_signals':{},'candidate_rows':{},'route_rows':[],
             'exante_risky_selected':0,'exante_risky_selected_net_positive':0,'exante_risky_selected_beats_same_book_cash':0,
             'exante_selected_risky_both_positive_and_beats_cash':0,'exante_risky_net_numerical_boundary':0,'exante_risky_cash_delta_numerical_boundary':0,'mature_known_risk_plan_locks':0,'mature_all_known_no_risk_locks':0,'mature_no_candidate_locks':0,'mature_only_truncated_candidate_locks':0,
             'mature_unknown_signal_locks':0,'candidate_target_prev':{},'adaptive_previous':False} for a in RATES}
 for k,z in enumerate(commits):
  i,index,rx,sw,seq,state,r,w,dn=z
  need(i==50+k and all(type(x)is int for x in (i,index,rx,sw,seq,w,dn)) and rx<sw<w<dn,'COMMIT_CLOCK')
  if prev is not None:need(prev[1]+1==index and prev[4]<seq and prev[8]<rx,'CONTIGUOUS_WITNESS')
  need(state['schema']==r['schema']==VERSION and state['config']==r['config'] and r['record_index']==i and r['formal_qualification']=='NOT_EVALUATED','SCOPE')
  cfg=state['config'] if cfg is None else cfg;need(state['config']==cfg,'COST_CONFIG')
  need(set(state['states'])==set(r['decision'])==set(RATES) and (r['settlement'] is None)==(i<52),'PAIRED_ARMS')
  need(len({(q['source'],q['session']) for q in state['states'].values()})==1,'SAME_SOURCE_SCOPE')
  cpu=state['process_cpu_ns'];need(set(cpu)==set(RATES) and all(type(v)is int and v>=0 for v in cpu.values()) and (prev is None or all(cpu[a]>=prev[5]['process_cpu_ns'][a] for a in RATES)),'CPU_COUNTERS')
  known[i]=(state,r,dn,rx)
  for a,d in armdata.items():
   ds=state['states'][a];dec=r['decision'][a];lock=dec['lock'];past=known[i-1][0]['states'][a] if i>50 else None
   need(lock['origin']==i and lock['source_receive_mono']==rx and lock['cost']==cfg['fee_multiplier'][a] and lock['id']==digest({k:v for k,v in lock.items() if k!='id'}) and lock['source']==ds['source'] and lock['session']==ds['session'],'LOCK_BIND')
   need(len(dec['proposal_attempts'])==(2 if (i-50)%5==0 else 0),'ATTEMPT_BUDGET')
   for p in dec['proposal_attempts']:
    key='ACCEPTED' if p['accepted'] else p['refusal'];need(type(key)is str and bool(key),'PROPOSAL_REASON')
    d['proposal_counts'][key]=d['proposal_counts'].get(key,0)+1
   for c,t in lock['candidates'].items():
    need(t is None or type(t)is bool,'SIGNAL_TYPE')
    d['signals'].setdefault(c,{})[i]=t
    if past is None or past['book'].get(c,{'complete':True})['complete']:d['eligible_signals'].setdefault(c,{})[i]=t
    status=ds['suitability'][c];d['suitability_counts'][status]=d['suitability_counts'].get(status,0)+1
   if i<52:continue
   origin=i-2;oldstate,oldreceipt,oldw,oldrx=known[origin];olddec=oldreceipt['decision'][a];oldlock=olddec['lock'];sett=r['settlement'][a]
   need(sett['origin']==origin and sett['lock_id']==oldlock['id'] and sett['reference_start']==i-1 and sett['reference_end']==i and oldrx<oldw<known[i-1][3]<rx,'SETTLE_BIND')
   fee=cfg['fee_multiplier'][a];movement=sett['movement'];need(sett['cost']==fee and math.isfinite(movement) and movement>-1,'SETTLEMENT_COST')
   targets=oldlock['candidates'];priorbook=known[origin-1][0]['states'][a]['book'] if origin>50 else {}
   risky,unknown,all_cash,empty,only_truncated=risk_availability(targets,priorbook)
   d['mature_known_risk_plan_locks']+=bool(risky);d['mature_unknown_signal_locks']+=unknown
   d['mature_all_known_no_risk_locks']+=all_cash;d['mature_no_candidate_locks']+=empty;d['mature_only_truncated_candidate_locks']+=only_truncated
   route=sett['paired']['arms']['adaptive'];t=oldlock['target'];need(type(t)is bool and route['target']==float(t),'ADAPTIVE_TARGET')
   previous=d['adaptive_previous'];turn=2*abs(int(t)-int(previous));net=(1-fee*turn)*(1+int(t)*movement)-1
   need(near(turn,route['turn']) and near(net,route['net']),'ADAPTIVE_ECONOMICS')
   cash=(1-fee*2*int(previous))-1
   if t:
    need(oldlock['selected'] in risky and oldstate['states'][a]['suitability'][oldlock['selected']]=='POSITIVE_RANK_HEURISTIC','EXANTE_SELECTED')
    net_sign=delta_sign(net);cash_sign=delta_sign(net-cash)
    d['exante_risky_selected']+=1;d['exante_risky_selected_net_positive']+=net_sign=='POSITIVE';d['exante_risky_selected_beats_same_book_cash']+=cash_sign=='POSITIVE'
    d['exante_selected_risky_both_positive_and_beats_cash']+=net_sign==cash_sign=='POSITIVE'
    d['exante_risky_net_numerical_boundary']+=net_sign=='NUMERICAL_BOUNDARY_NOT_EXACT_ZERO';d['exante_risky_cash_delta_numerical_boundary']+=cash_sign=='NUMERICAL_BOUNDARY_NOT_EXACT_ZERO'
   d['route_rows'].append((origin,t,net,turn));d['adaptive_previous']=t
   for c,x in sett['candidate_results'].items():
    if x.get('status')=='UNKNOWN_PATH_TRUNCATED':continue
    t=targets[c];need(type(t)is bool and x['target'] is t,'CANDIDATE_ECONOMICS')
    prev_t=d['candidate_target_prev'].get(c,False);turn=2*abs(int(t)-int(prev_t));net=(1-fee*turn)*(1+int(t)*movement)-1
    need(near(turn,x['turn']) and near(net,x['net']),'CANDIDATE_ECONOMICS')
    d['candidate_rows'].setdefault(c,[]).append((origin,t,net,turn));d['candidate_target_prev'][c]=t
  prev=z
 final=commits[-1][5];out={}
 for a,d in armdata.items():
  st=final['states'][a];pop=st['population'];book=st['book'];pending=st['pending'];need(len(pending)==min(2,len(commits)),'PENDING')
  paths={};candidate_zero={};holding_lengths=[];switches=0;notional=0.;mature_feedback=0
  for c in pop:
   obs=d['candidate_rows'].get(c,[]);sig=d['signals'][c];known_signals=sum(type(v)is bool for v in sig.values());risk_signals=sum(v is True for v in sig.values())
   path=describe_path(obs,pending=sum(c in p['candidates'] for p in pending.values()),known_risk_signals=sum(t is True for _,t,_,_ in obs),truncated=not book[c]['complete'])
   if obs:need(near(path['net_compounded']+1,book[c]['wealth']),'CANDIDATE_WEALTH')
   path.update(signal_locks=len(sig),known_signal_locks=known_signals,risk_signal_locks=risk_signals,unknown_signal_locks=len(sig)-known_signals,trigger_rate=risk_signals/known_signals if known_signals else None)
   es=d['eligible_signals'].get(c,{});ek=sum(type(v)is bool for v in es.values());er=sum(v is True for v in es.values());path.update(eligible_signal_locks=len(es),eligible_known_signal_locks=ek,eligible_risk_signal_locks=er,eligible_unknown_signal_locks=len(es)-ek)
   paths[c]=path;candidate_zero[path['zero_mechanism']]=candidate_zero.get(path['zero_mechanism'],0)+1
   holding_lengths.extend(path['holding_runs']);switches+=path['switches'];notional+=path['traded_risk_notional'];mature_feedback+=path['mature']
  need(mature_feedback==len(st['feedback']),'CANDIDATE_PARTICIPATION_COUNT')
  comparisons={'matched_parent_child_pairs':0,'no_common_mature_origins':0,'child_above':0,'child_below':0,'exact_tie':0,'numerical_boundary':0}
  for c,p in pop.items():
   parent=p['parent']
   if parent is None:continue
   x={r[0]:r[2] for r in d['candidate_rows'].get(c,[])};y={r[0]:r[2] for r in d['candidate_rows'].get(parent,[])};common=set(x)&set(y)
   if not common:comparisons['no_common_mature_origins']+=1;continue
   comparisons['matched_parent_child_pairs']+=1;delta=comp(x[i] for i in sorted(common))-comp(y[i] for i in sorted(common));sig=delta_sign(delta)
   comparisons[{'POSITIVE':'child_above','NEGATIVE':'child_below','EXACT_ZERO':'exact_tie','NUMERICAL_BOUNDARY_NOT_EXACT_ZERO':'numerical_boundary'}[sig]]+=1
  route=describe_path(d['route_rows'],pending=len(pending),known_risk_signals=d['mature_known_risk_plan_locks'])
  # No known risky plan can also stem from unknown signal; report distinction.
  if route['zero_mechanism']=='CASH_NO_KNOWN_RISK_SIGNAL' and d['mature_unknown_signal_locks']:
   route['zero_mechanism']='CASH_NO_KNOWN_RISK_SIGNAL_WITH_UNKNOWN_COVERAGE'
  total_known=sum(p['known_signal_locks'] for p in paths.values());total_risk=sum(p['risk_signal_locks'] for p in paths.values());eligible_known=sum(p['eligible_known_signal_locks'] for p in paths.values());eligible_risk=sum(p['eligible_risk_signal_locks'] for p in paths.values())
  out[a]={'actual_candidate_participation':{'accepted':len(pop),'mature_feedback':mature_feedback,'candidates_with_mature_feedback':sum(p['mature']>0 for p in paths.values()),'candidates_with_mature_risk':sum(p['risk_intervals']>0 for p in paths.values()),'known_signal_locks':total_known,'risk_signal_locks':total_risk,'unknown_signal_locks':sum(p['unknown_signal_locks'] for p in paths.values()),'trigger_rate':total_risk/total_known if total_known else None,'eligible_known_signal_locks':eligible_known,'eligible_risk_signal_locks':eligible_risk,'eligible_unknown_signal_locks':sum(p['eligible_unknown_signal_locks'] for p in paths.values()),'eligible_trigger_rate':eligible_risk/eligible_known if eligible_known else None,'candidate_switches':switches,'candidate_traded_risk_notional_sum':notional,'holding_run_count':len(holding_lengths),'holding_run_right_censored':sum(h['right_censored'] for h in holding_lengths),'holding_run_median_intervals':statistics.median(h['intervals'] for h in holding_lengths) if holding_lengths else None,'zero_mechanisms':candidate_zero,'path_status_partition':path_status_partition(list(paths.values()))},
   'adaptive_path':route,'proposal_reason_counts':d['proposal_counts'],'suitability_counts':d['suitability_counts'],'expression_behavior_diversity':diversity(pop,d['signals']),'parent_child':comparisons,
   'mature_risk_availability':{k:d[k] for k in ('mature_known_risk_plan_locks','mature_all_known_no_risk_locks','mature_unknown_signal_locks','mature_no_candidate_locks','mature_only_truncated_candidate_locks')},
   'exante_selected_realized':{k:d[k] for k in ('exante_risky_selected','exante_risky_selected_net_positive','exante_risky_selected_beats_same_book_cash','exante_selected_risky_both_positive_and_beats_cash','exante_risky_net_numerical_boundary','exante_risky_cash_delta_numerical_boundary')},
   'process_cpu_ns':final['process_cpu_ns'][a],'mechanism_support':'UNKNOWN_BOOLEAN_MINUTE_EXPRESSIONS_ONLY','distinct_horizon_support':'UNKNOWN_NATIVE_1MIN_DECISION_WITH_OBSERVED_HOLD_RUNS_ONLY'}
 comparisons={}
 for a in RATES[1:]:
  base=RATES[0];p0=final['states'][base]['population'];p1=final['states'][a]['population'];shared=set(p0)&set(p1)
  same=changed=unknown=0
  for c in shared:
   x=armdata[base]['signals'][c];y=armdata[a]['signals'][c]
   common=[i for i in set(x)&set(y) if type(x[i])is bool and type(y[i])is bool]
   if not common:unknown+=1
   elif all(x[i]==y[i] for i in common):same+=1
   else:changed+=1
  comparisons[a]={'shared_expression_identities':len(shared),'original_only_identities':len(set(p0)-set(p1)),'treatment_only_identities':len(set(p1)-set(p0)),'shared_identity_same_known_behavior':same,'shared_identity_changed_known_behavior':changed,'shared_identity_no_known_overlap':unknown}
 need(len({sum(x['proposal_reason_counts'].values()) for x in out.values()})==1,'MATCHED_PROPOSAL_ATTEMPTS')
 return {'scope':'LOCAL_PRIVATE_DESCRIPTIVE_ONLY','locks':len(commits),'mature_common':max(0,len(commits)-2),'pending':min(2,len(commits)),'treatments':out,'cross_treatment_population_comparison':comparisons,'formal_qualification':'NOT_EVALUATED','inference':'UNKNOWN','fixed_or_random_controls_do_not_define_adaptive_scope':True,'causal_treatment_semantics':'SAME_SOURCE_AND_PROPOSAL_BUDGET_COST_SPECIFIC_EVOLUTION_NOT_EQUAL_CPU'}

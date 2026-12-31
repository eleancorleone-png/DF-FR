"""Descriptive summaries exclusively from R1-verified native candidate feedback. No market replay."""
import math
def need(v):
 if not v:raise ValueError("HOLD_CANDIDATE_SUMMARY")
def finite(x):return type(x) in (float,int) and math.isfinite(x)
def compound(rows):
 return math.prod(1+r['net'] for r in rows)-1
def summarize(state,report):
 need(type(state)is dict and state['schema']=='MINUTE_AUTO_V1' and len(state['rows'])==240)
 need(report['paired_intervals']==189 and report['pending_unscored']==2 and report['uncertainty']['prospective_replication']=='UNKNOWN')
 pop=state['population'];book=state['book'];feedback=state['feedback'];pending=state['pending']
 need(type(pop)is dict and 0<len(pop)<=16 and set(book)==set(pop))
 need(report['lineage']['accepted_candidates_at_window_end']==len(pop))
 need(set(pending)=={'239','240'})
 aliases={cid:f'C{i+1:02}' for i,cid in enumerate(sorted(pop,key=lambda x:(pop[x]['origin'],x)))}
 by={cid:{} for cid in pop}
 for row in feedback:
  need(type(row)is dict and set(row)=={'candidate_id','origin','net','target','movement'})
  cid=row['candidate_id'];i=row['origin']
  need(cid in pop and type(i)is int and 50<=pop[cid]['origin']<=i<=238 and i not in by[cid])
  need(finite(row['net']) and row['net']>-1 and type(row['target'])is bool)
  by[cid][i]=row
 rows=[];comparisons=[]
 for cid,alias in aliases.items():
  proposal=pop[cid];birth=proposal['origin'];parent=proposal['parent']
  need(type(birth)is int and 50<=birth<=240 and proposal['accepted'] is True and proposal['refusal'] is None)
  need(parent is None or parent in pop and pop[parent]['origin']<birth)
  observations=by[cid];origins=sorted(observations);b=book[cid]
  need(type(b['complete'])is bool and finite(b['wealth']) and b['wealth']>0)
  # Missing signal permanently truncates the exact as-run candidate path,
  # so no filling gaps or assuming unobserved zero returns.
  expected=list(range(birth,min(birth+len(origins),239)))
  need(origins==expected)
  if b['complete']:need(origins==list(range(birth,239)))
  elif birth<=238:need(len(origins)<239-birth)
  need(math.isclose(1+compound([observations[i] for i in origins]),b['wealth'],rel_tol=2e-10,abs_tol=2e-12))
  pending_count=sum(cid in lock['candidates'] for lock in pending.values())
  net=b['wealth']-1 if origins else None
  rows.append({'candidate_alias':alias,'parent_alias':aliases[parent] if parent is not None else None,'accepted_origin':birth,
      'first_mature_origin':origins[0] if origins else None,'last_mature_origin':origins[-1] if origins else None,
      'mature_feedback_count':len(origins),'pending_unscored_count':pending_count,
      'active_target_count':sum(observations[i]['target'] for i in origins),
      'as_run_lifetime_net_compounded':net,
      'path_status':'TRUNCATED_PREFIX' if not b['complete'] else 'COMPLETE_MATURE_LIFETIME' if origins else 'NO_MATURE_FEEDBACK',
      'cultivation_qualification':'UNKNOWN'})
  if parent is not None:
   other=by[parent];common=sorted(set(observations)&set(other))
   need(not common or common==list(range(common[0],common[-1]+1)))
   cnet=compound([observations[i] for i in common]) if common else None
   pnet=compound([other[i] for i in common]) if common else None
   # Same realized origins, cost and source, but inherited candidate books and
   # adaptive selection are not equalized or independently randomized.
   comparisons.append({'child_alias':alias,'parent_alias':aliases[parent],'matched_mature_origins':len(common),
       'first_matched_origin':common[0] if common else None,'last_matched_origin':common[-1] if common else None,
       'child_as_run_overlap_net_compounded':cnet,'parent_as_run_overlap_net_compounded':pnet,
       'child_minus_parent_overlap_net':cnet-pnet if common else None,
       'comparison_scope':'DESCRIPTIVE_AS_RUN_SAME_ORIGINS_DIFFERENT_INHERITED_BOOKS' if common else 'UNKNOWN_NO_MATCHED_MATURE_ORIGINS',
       'independent_improvement':'UNKNOWN','nurture_qualification':'UNKNOWN'})
 need(len(comparisons)==report['lineage']['parent_derived_at_window_end'])
 positive=sum(x['path_status']=='COMPLETE_MATURE_LIFETIME' and x['as_run_lifetime_net_compounded']>0 for x in rows)
 return {'scope':'PRIVATE_DESCRIPTIVE_SINGLE_COHORT_ONLY','prospective_inference':'UNKNOWN','formal_qualification':'NOT_EVALUATED','nurture_qualification':'UNKNOWN',
     'observed_complete_mature_paths':sum(x['path_status']=='COMPLETE_MATURE_LIFETIME' for x in rows),
     'known_positive_complete_mature_paths':positive,
     'observed_positive_reference_candidate':'YES_SCOPED_LIFETIME_ONLY' if positive else 'UNKNOWN_NO_OBSERVED_POSITIVE_COMPLETE_PATH',
     'candidate_paths':rows,'parent_child_pairs':comparisons,
     'limitation':'Different lifetimes and inherited books; no candidate-universe or independent causal gain claim; no actual fills.'}

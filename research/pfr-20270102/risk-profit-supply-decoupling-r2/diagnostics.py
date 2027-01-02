# Local summary for a closed authorized mature window only; no I/O here.
import math
from consumer import *
def summarize(state,receipts):
 need(state['scope']==SCOPE,'SCOPE')
 report={'scope':SCOPE,'arms':{},'cost':'MODELED_NOMINAL_10BP_FEE_ONLY','other_costs':'UNKNOWN','financial_qualification':'NOT_EVALUATED'}
 for a in ARMS:
  x=state['arms'][a];t=x['treatments'][NOMINAL];pool=t['pools']['continuous'];books=t['books']['continuous'];hist=t['feedback']['continuous'];paths={};attempt=accepted=evaluations=valid=decision_locks=0
  for r in receipts:
   n=r['arms'][a];d=n['decision']
   if d is None:continue
   decision_locks+=1
   p=d['plans'][NOMINAL]['continuous'];attempt+=len(p['proposal_attempts']);accepted+=sum(z['accepted'] for z in p['proposal_attempts']);evaluations+=len(p['candidates'])
   for cid,v in p['candidates'].items():
    valid+=int(v is not None);paths.setdefault(cid,[]).append((d['origin'],v))
  eligible=[cid for cid,b in books.items() if b['complete'] and b['mature']>0]
  mature={}
  for z in hist:
   h=mature.setdefault(z['id'],{});need(z['origin'] not in h,'DUPLICATE_MATURE');h[z['origin']]=z['net']
  pairs=[]
  for cid,p in pool.items():
   par=p['parent_id']
   if par is None or cid not in eligible or par not in eligible:continue
   common=sorted(set(mature[cid])&set(mature[par]))
   if common:pairs.append(math.prod(1+mature[cid][k] for k in common)-math.prod(1+mature[par][k] for k in common))
  route=t['routes']['continuous'];wealth=peak=1.;dd=turn=cost=0.;risk=0;count=0
  for r in receipts:
   z=r['arms'][a]['settlement']
   if z is None:continue
   v=z['results'][NOMINAL]['continuous']['route'];cost+=wealth*v['fee_fraction'];turn+=v['turn_l1'];wealth*=1+v['net'];peak=max(peak,wealth);dd=max(dd,1-wealth/peak);risk+=int(v['target']>0);count+=1
  need(math.isclose(route['wealth'],wealth,rel_tol=1e-10,abs_tol=1e-12) and route['mature']==count,'ROUTE_PARITY')
  reserved=16*decision_locks;positive=sum(books[cid]['wealth']>1 for cid in eligible)
  need(0<=valid<=evaluations<=reserved,'ALLOCATED_CAPACITY')
  report['arms'][a]={'reserved_candidate_origin_slots':reserved,'unused_candidate_origin_slots':reserved-evaluations,'valid_candidate_origin_evaluations':valid,'positive_candidates_per_proposal_attempt':positive/attempt if attempt else None,'positive_candidates_per_valid_candidate_origin_evaluation':positive/valid if valid else None,'attempted':attempt,'accepted':accepted,'refused':attempt-accepted,'candidate_decision_evaluations':evaluations,'unique_admitted_behavior_paths_with_origin':len({tuple(v) for v in paths.values()}),'mature_complete_candidates_so_far':len(eligible),'positive_mature_complete_so_far':sum(books[cid]['wealth']>1 for cid in eligible),'common_origin_parent_child_pairs':len(pairs),'child_improved':sum(v>0 for v in pairs),'route_net':wealth-1,'route_drawdown':dd,'route_turnover_l1':turn,'route_fee_amount':cost,'route_market_participation':risk,'mature_intervals':count,'pending_unscored':len(x['pending'])}
 return report

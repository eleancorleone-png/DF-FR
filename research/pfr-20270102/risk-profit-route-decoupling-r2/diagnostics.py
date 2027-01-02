import math,collections
from consumer import *
def summary(s):
 need(s['scope']==STORE,'SCOPE')
 native=s['native'];history=native['feedback'];pop=native['population'];books=native['book']
 paths=collections.defaultdict(dict)
 for x in history:
  d=paths[x['candidate_id']];need(x['origin'] not in d,'DUPLICATE_MATURE');d[x['origin']]=x['net']
 pairs=[]
 for cid,p in sorted(pop.items()):
  if p['parent'] is None:continue
  parent=p['parent'];same=sorted(paths[cid].keys()&paths[parent].keys())
  if same and books[cid].get('complete',True) and books[parent].get('complete',True):
   child=math.prod(1+paths[cid][j] for j in same)-1;par=math.prod(1+paths[parent][j] for j in same)-1
   pairs.append((child-par,len(same)))
 eligible=[cid for cid,b in books.items() if b.get('complete',True) and paths[cid]]
 # Mature-so-far paths with unequal lifespan; not four independent searches.
 result={'shared_candidates':len(pop),'mature_complete_so_far':len(eligible),'positive_mature_so_far':sum(books[cid]['wealth']>1 for cid in eligible),'parent_child_common_origin_pairs':len(pairs),'child_improved':sum(x[0]>0 for x in pairs),'pending_not_scored':len(s['pending']), 'policy_path_steps':sum(b['count'] for b in s['policies'].values()), 'D_policy_changes':sum(a['cap']!=b['cap'] for a,b in zip(s['policy_history'],s['policy_history'][1:])), 'arms':{},'actual_economic_feasibility':'UNKNOWN_SPREAD_SLIPPAGE_FILL','derivatives':'HOLD_FUNDING_MARGIN_RULES','formal_qualification':'NOT_EVALUATED'}
 for a,b in s['books'].items():
  result['arms'][a]={'net_return':b['wealth']-1,'max_drawdown':b['max_drawdown'],'turnover_l1':b['turnover'],'modeled_fee_amount':b['modeled_fee'],'risk_intervals':b['risk_intervals'],'mature':b['count'],'ruin_status':'NOT_APPLICABLE_FULLY_COLLATERALIZED_SPOT_REFERENCE_NOT_DERIVATIVE'}
 return result

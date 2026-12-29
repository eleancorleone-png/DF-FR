import supply as S,json
N=0
def ck(x):
 global N;assert x;N+=1
ctx={'purpose':'SYNTHETIC_RESEARCH_ONLY','period':86400,'domain':'SPOT_STYLE_LONG_CASH_REFERENCE_ONLY','input':'CONTIGUOUS_CLOSED_PRICE','warmup_proved':True}
cs=S.candidates(ctx);ck(len(cs)==8 and len({x['candidate_id'] for x in cs})==8)
ck(all(cs[i+4]['parent_id']==cs[i]['candidate_id'] for i in range(4)))
for key,val in [('period',60),('domain','USDM_PERPETUAL'),('warmup_proved',False),('purpose','LIVE_REFERENCE')]:
 try:S.candidates({**ctx,key:val})
 except ValueError as e:ck(str(e)=='DOMAIN')
 else:raise AssertionError('UNEXPECTED_DOMAIN')
# Four isolated synthetic trigger/confirm examples; all original mechanism variants preserved.
examples=[('RES_FAIL',120,100),('RES_STAY',120,115),('SUP_FAIL',80,100),('SUP_STAY',80,85)]
rows=[]
for label,trigger,confirm in examples:
 x=[100]*21+[trigger,confirm]+[100]*8
 _,plans=S.plan(ctx,x);ck(plans[0]['event_category']==label and plans[0]['decision_index']==22)
 rows+=x
_,plans=S.plan(ctx,rows)
ck({x['event_category'] for x in plans}==set(S.M.LABELS))
ck(all(z['decision_index']>=a['decision_index']+5 for a,z in zip(plans,plans[1:])))
ck(all(x['future_reference_start_index']==x['decision_index']+1 and x['future_reference_end_index']==x['decision_index']+6 for x in plans))
ck(any(x['event_category']!=x['random_category'] for x in plans))
for n in range(23,len(rows)+1):
 _,p=S.plan(ctx,rows[:n]);ck(p==[x for x in plans if x['decision_index']<n])
# Minimum causal contract: exactly 20 prior labels + trigger + confirmation.
x=[100]*20+[120,115]
_,early=S.plan(ctx,x)
ck(len(early)==1 and early[0]['decision_index']==21 and early[0]['future_reference_start_index']==22)
try:S.plan(ctx,x[:-1])
except ValueError as e:ck(str(e)=='SYNTHETIC_CLOSES_ONLY')
else:raise AssertionError('PREWARM_DECISION')
_,later=S.plan(ctx,x+[100]);ck(later[:1]==early)
# The full fixed protocol (risk, seed, holding, etc.) cannot be caller-replaced.
import tempfile
from pathlib import Path
actual_root=S.R
with tempfile.TemporaryDirectory() as t:
 for k,v in [('warmup',23),('reference_plan','FORGED'),('risk','FORGED'),('budget',{'candidate_count_per_arm':4,'seed':0})]:
  m=S.manifest();m[k]=v;Path(t,'protocol.json').write_text(json.dumps(m))
  S.R=Path(t)
  try:S.candidates(ctx)
  except ValueError as e:ck(str(e)=='PROTOCOL_PIN')
  else:raise AssertionError('FORGED_PROTOCOL')
  finally:S.R=actual_root
out={'schema':'df-fr/research-prior-close-confirm-material/v1','entries':cs,'scope':'SYNTHETIC_DAILY_EVENT_MATERIAL_ONLY','live_consumer_connected':False,'economic_scoring':False,'formal_qualification':'NOT_EVALUATED'}
with open('candidate-material.json','x') as f:json.dump(out,f,sort_keys=True)
with open('synthetic-target-plans.json','x') as f:json.dump(plans,f,sort_keys=True)
rec={'status':'PASS_EXISTING_PRICE_CONFIRM_KNOWLEDGE_AUTO_SUPPLY_ONLY','checks':N,'candidate_count_knowledge':4,'candidate_count_random':4,'synthetic_event_plans_per_arm':len(plans),'real_market_rows':0,'economic_scoring':False,'new_get':0,'real_orders':0,'observed_live_candidates':0,'independent_financial_evidence':'NOT_ESTABLISHED'}
with open('technical.json','x') as f:json.dump(rec,f,sort_keys=True)
print(json.dumps(rec,sort_keys=True))

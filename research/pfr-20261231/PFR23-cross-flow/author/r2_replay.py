import json
from fractions import Fraction as F
from pathlib import Path
import study_r1 as old,study_r2 as new
l=600000
t=(l+61000)*1000000
cases={}
for m in (old,new):
 s=m.fact('SPOT',l,-1,offset=4000,wit_ms=400)
 u=m.fact('UM_LINEAR',l,1,offset=4050,wit_ms=500)
 assert s.event*1000000>t and u.event*1000000>t and u.witnessed_ns<t
 try:
  m.feature([s,u],l,t)
  clock='ACCEPTED'
 except m.Hold as e:clock=str(e)
 e=m.quotes(F(10000),t+60_000_000_000,1)
 z=m.quotes(F(10001),e.event_ns+60_000_000_000,1)
 try:
  result=m.mature_outcome(e,z,t,-1)
  fee='ACCEPTED'
  fee_component=str(result[2])
 except m.Hold as e:
  fee=str(e);fee_component=None
 cases[m.__name__]={'future_source_events':clock,'negative_fee':fee,'fee_component':fee_component}
assert cases['study_r1']['future_source_events']=='ACCEPTED' and cases['study_r1']['negative_fee']=='ACCEPTED'
assert cases['study_r2']['future_source_events']=='SYNTHETIC_CLOCK_ORDER' and cases['study_r2']['negative_fee']=='HOLD_FEE_BPS'
a,b=[json.loads((Path(d)/'receipt.json').read_text()) for d in ('run2','run3')]
assert a['worlds']==b['worlds']
x,y=[json.loads((Path(d)/'synthetic_rows.json').read_text()) for d in ('run2','run3')]
assert len(x)==len(y)==3600
for u,v in zip(x,y):
 assert all(u[k]==v[k] for k in u if k not in ('plan_sha256','decision_sha256'))
 assert old.digest({k:v for k,v in u.items() if k in ('label','cut_ns','seed','world','features','intent','plan_sha256')})==u['decision_sha256']
 assert new.digest({k:v for k,v in v.items() if k in ('label','cut_ns','seed','world','features','intent','plan_sha256')})==v['decision_sha256']
with Path('run3/replay.json').open('x') as f:
 json.dump({'status':'AUTHOR_SYNTHETIC_REPLAY','counterexamples':cases,'economic_aggregate_identical':True,
 'matched_rows_ignoring_plan_and_decision_hashes':3600,'decision_hash_recomputed_both_versions':7200,
 'market_requests':0,'real_data_reads':0,'real_orders':0,'production_deployment':False},f,indent=2,sort_keys=True)

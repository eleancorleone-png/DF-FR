from observer import *
from types import SimpleNamespace
n=0
def ck(x):
 global n
 assert x;n+=1
def bad(f):
 try:f()
 except ValueError:ck(True)
 else:ck(False)
orig=subprocess.run
try:
 for out,rc,allowed in [
  ('df-fr-spot-recovery-stage-20270101.service loaded active running',0,True),
  (UNIT+'.service loaded active running',0,True),
  ('df-fr-resident-observer-other.service loaded activating start',0,False),
  (UNIT+'.service loaded active running\ndf-fr-resident-observer-other.service loaded active running',0,False),
  ('',1,False)]:
  subprocess.run=lambda *a,**k:SimpleNamespace(returncode=rc,stdout=out)
  if allowed:no_overlap();ck(True)
  else:bad(no_overlap)
finally:subprocess.run=orig
rel='SAME_HEALTHY_SOURCE_SEPARATE_FRESH_WINDOW'
c=dict(relation=rel,last_authority=dict(source=SOURCE,generation=2,segment=2,boot='b',invocation='i',start_ns=1,namespace='n',db_identity=[1,2]),last_exposure=dict(source_index=320,seq=700,open_ms=9000,received_ns=10,witness_ns=11),last_done_mono_ns=13,terminal_ready_ns=15,cold_complete_mono_ns=16)
z=dict(status=CUT,formal_qualification='NOT_EVALUATED',decision_locks=191,mature_reference_intervals=189,pending_unscored=2,byte_exact_replays=191,source_metadata_rows=241,independent_route_arithmetic_checks=756,shared_proposal_attempts=78,fixed_pins=1,successor_eligibility_relation=rel,splice=False,new_requests=0,actual_orders=0)
tech=dict(status='PASS_RISK_DECOUPLING_LONG_REFERENCE_ONLY',decision_locks=191,mature_reference_intervals=189,pending_unscored=2,formal_qualification='NOT_EVALUATED',new_ws=0,new_get=0,real_orders=0)
final={'status':'FINAL_GUARDED_RISK_DECOUPLING_LONG_REFERENCE_ONLY'}
a=dict(pins={'x':'a'},scope='ONE_STRICT_RISK_DECOUPLING_REFERENCE_191_ONLY',source=SOURCE,generation=2,segment=2,source_epoch=dict(boot='b',invocation='i',start_mono_ns=1),exposure_sha256='x',cost_basis='test')
manifest={'kind':'ACTUAL_FUTURE','unit':'df-fr-resident-observer-risk-decoupling-long-20270102','candidate':str(OP/'observer.py'),'pins':a['pins'],'runtime_s':12090,'fixture_mode':None,'wrapper_sha256':WPIN}
term=dict(started=True,exit_code_kind='exited',service_result='success',exit_status='0',child_final_present=True,child_technical_present=True,child_hold_present=False)
proof=dict(exposure_sha256='x',cost_basis='test',post_arm_readback_ns=9)
prior=dict(boot='b',namespace='n',source_db_identity=[1,2],cold_complete_mono_ns=8)
route_cold_contract(z,c,tech,final,a,manifest,term,proof,prior);ck(True)
for k,v in [('byte_exact_replays',190),('independent_route_arithmetic_checks',755),('shared_proposal_attempts',77),('source_metadata_rows',240),('pending_unscored',1),('fixed_pins',2),('splice',True),('successor_eligibility_relation','HOLD'),('formal_qualification','PASS')]:bad(lambda:route_cold_contract(z|{k:v},c,tech,final,a,manifest,term,proof,prior))
bad(lambda:route_cold_contract(z,c,tech,{},a,manifest,term,proof,prior))
bad(lambda:route_cold_contract(z,c,tech,final,a,manifest|{'runtime_s':0},term,proof,prior))
bad(lambda:route_cold_contract(z,c,tech,final,a,manifest,term,proof|{'post_arm_readback_ns':11},prior))
bad(lambda:route_cold_contract(z,c,tech,final,a|{'segment':1},manifest,term,proof,prior))
last=(240,320,700,10,11,12,13);counts=(191,191,50,240);route_last_contract(c,last,counts);ck(True)
bad(lambda:route_last_contract(c,last[:-1]+(14,),counts))
bad(lambda:route_last_contract(c,last,(191,190,50,240)))
print('PASS_SUPPLY_HOST_R2_FOCUSED_GUARD_SYNTHETIC_ONLY',n)

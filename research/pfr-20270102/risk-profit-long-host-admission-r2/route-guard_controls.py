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
records=[dict(locks=75,mature=73,pending=2,status='PARTIAL_HOLD_PRESERVED',reason='SOURCE_NOT_ACTIVE'),dict(locks=191,mature=189,pending=2,status='SEGMENT_COMPLETE_OPERATIONAL_ONLY',reason='COMPLETE')]
z=dict(status=CUT,formal_qualification='NOT_EVALUATED',qualification='NOT_EVALUATED',fixed_pins=60,records=records,byte_exact_replays=266,source_metadata_rows=366,historical_relations=[rel,'NEW_SOURCE_EPOCH'],successor_eligibility_relation=rel,disjoint=True,splice=False,separate_capital=True,new_requests=0,actual_orders=0)
c={'relation':rel};tech=dict(status='BOUNDED_TWO_ATTEMPTS_OPERATIONAL_ONLY',records=records,aggregate_return='NOT_COMPUTED_NO_SPLICING',qualification='NOT_EVALUATED',new_requests=0,actual_orders=0);fin={'status':'FINAL_OPERATIONAL_LIFECYCLE_ONLY_NOT_FINANCIAL','actual_orders':0}
lifecycle_cold_contract(z,c,tech,fin);ck(True)
for k,v in [('byte_exact_replays',265),('source_metadata_rows',365),('disjoint',False),('splice',True),('successor_eligibility_relation','HOLD'),('formal_qualification','PASS')]:bad(lambda:lifecycle_cold_contract(z|{k:v},c,tech,fin))
bad(lambda:lifecycle_cold_contract(z,c,tech,fin|{'actual_orders':1}))
c|=dict(last_exposure=dict(source_index=320,seq=700,open_ms=9000,received_ns=10,witness_ns=11),last_authority={'a':1},last_done_mono_ns=13,terminal_ready_ns=15,cold_complete_mono_ns=16)
b={'authority':c['last_authority']};t=dict(exposure=c['last_exposure'],status='SEGMENT_COMPLETE_OPERATIONAL_ONLY',reason='COMPLETE',cut_ns=14,native=dict(decision_rows=191,witnessed_locks=191,mature_intervals=189,pending_unscored=2,orphan_rows=0,last_complete_done_ns=13))
seal={'terminal_sha256':digest(t),'ready_ns':15};last=(240,320,700,10,11,12,13);counts=(191,191,50,240)
lifecycle_last_contract(c,b,t,seal,last,counts);ck(True)
bad(lambda:lifecycle_last_contract(c,b,t,seal,last[:-1]+(14,),counts))
bad(lambda:lifecycle_last_contract(c,b,t,seal,last,(191,190,50,240)))
bad(lambda:lifecycle_last_contract(c,b,t,seal|{'terminal_sha256':'wrong'},last,counts))
bad(lambda:lifecycle_last_contract(c|{'last_authority':{}},b,t,seal,last,counts))
bad(lambda:lifecycle_last_contract(c,b,t,seal|{'ready_ns':13},last,counts))
print('PASS_ROUTE_HOST_R2_FOCUSED_GUARD_SYNTHETIC_ONLY',n)

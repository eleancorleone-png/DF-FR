"""Pure synthetic independent cold counterexamples; no market reads."""
from pathlib import Path
import sys,types,math,json,copy
H=Path.home();sys.path.insert(0,str(H/'df-fr-pfr02-c-refused-prospective-20270101-synthetic-r1'))
sys.path.insert(0,str(H/'df-fr-pfr02-e01-c-attribution-20270101-synthetic-r1'))
import passive as P,diagnostic as D
native=D.mod(D.PFROBS).build_consumer(False)
spec=P.scope(cohort='SYN-COLD',source='SYN',session='SYN',boot='SYN',first_preheat_open_ms=60000,prior_last_open_ms=0,locks=30,fee=.0025)
s=None;passive=None;duplicate_accepted=False;fictional_accepted=False;n=0
for i in range(1,80):
 rx=10000000+i*100000;closing=100+.07*i+2*math.sin(i*.4)+1.3*math.cos(i*.13);v=f'{closing:.10f}';op=60000*i
 e={'session_id':'SYN','record_index':i,'received_mono_ns':rx,'open_ms':op,'event_ms':op+59999,'open':v,'high':f'{closing+.5:.10f}','low':f'{closing-.5:.10f}','close':v,'base_qty':str(30+i%17),'source':'SYN','prior_witness':None if i==1 else rx-100000+10}
 native.time=types.SimpleNamespace(monotonic_ns=lambda:rx+5)
 prior=s;out=native.advance(s,e);s=json.loads(json.dumps(out['state'],allow_nan=False));r=json.loads(json.dumps(out['receipt'],allow_nan=False))
 if i<50:continue
 base,receipt=P.advance(passive,spec,prior,s,r,e,native)
 if i>=52:
  old=passive['pending'][str(i-2)]
  if old['eligible_reasons'] and not duplicate_accepted:
   forged=copy.deepcopy(passive);p=forged['pending'][str(i-2)]
   d=next(x for x in p['details'] if x['signal'] is True and x['complete_before_lock'] and x['reason'] in p['eligible_reasons'])
   p['details'].append(copy.deepcopy(d));p['plan_id']=P.dig({k:v for k,v in p.items() if k!='plan_id'})
   x,_=P.advance(forged,spec,prior,s,r,e,native)
   assert x['candidate_reference_count']==base['candidate_reference_count']+1
   assert x['risk_action_count']==base['risk_action_count'] and x['books']==base['books']
   duplicate_accepted=True
  if not old['native_target'] and not fictional_accepted:
   fake_reason=next((k for k in P.POLICIES if k not in old['eligible_reasons']),None)
   if fake_reason:
    forged=copy.deepcopy(passive);p=forged['pending'][str(i-2)]
    p['details'].append({'candidate':'SYNTHETIC-NONEXISTENT','signal':True,'complete_before_lock':True,'reason':fake_reason,'matched_support':0})
    p['eligible_reasons']=sorted(set(p['eligible_reasons'])|{fake_reason});p['targets'][fake_reason]=True
    p['risk_action_id']=P.dig({'scope':spec['scope_id'],'origin':p['origin'],'action':True,'same_book':p['asof_risk_weight']})
    p['plan_id']=P.dig({k:v for k,v in p.items() if k!='plan_id'})
    x,_=P.advance(forged,spec,prior,s,r,e,native)
    assert x['opportunity_counts'][fake_reason]==base['opportunity_counts'][fake_reason]+1
    assert x['books']['original']==base['books']['original'] and x['books']['cash']==base['books']['cash']
    fictional_accepted=True
 passive=base;n+=1
 assert receipt['plan']['native_target'] is r['decision']['lock']['target']
assert duplicate_accepted and fictional_accepted
print(json.dumps({'status':'HOLD_REHASHED_PLAN_DETAIL_IDENTITY_NOT_BOUND','synthetic_locks':n,'duplicate_reference_accepted':duplicate_accepted,'fictional_refusal_accepted':fictional_accepted,'actual_reads':0,'actual_runs':0,'real_orders':0},sort_keys=True))

"""Focused independent R2 typed event-label and outstanding/order correction."""
from pathlib import Path
import sys,runpy,json,hashlib,dataclasses,copy
from fractions import Fraction as F
R=Path.home()/'df-fr-um-causal-reference-admission-20270101-synthetic-r2'
n=0
def ck(v):
 global n
 if not v:raise AssertionError('COLD_CHECK')
 n+=1
def reject(f):
 try:f()
 except (ValueError,TypeError,KeyError):ck(True)
 else:raise AssertionError('EXPECTED_HOLD')
for name,h in {'admission.py':'e36bc008b88d68c2c527e75246ba9faf0601f7c7a7f9c1aa6b78c6a82d16f510','controls.py':'cf52cb146a1962067a2f0646af03f6c972f746a9516bdb2f995ca2c42ccf3345'}.items():ck(hashlib.sha256((R/name).read_bytes()).hexdigest()==h)
sys.path.insert(0,str(R));g=runpy.run_path(str(R/'controls.py'));A=g['A'];c=g['c'];active=g['active']
for p,h in A.PINS.items():ck(hashlib.sha256(p.read_bytes()).hexdigest()==h)
ck(A.MARK_SCHEDULE_INTERVAL_MS==3000 and A.MARK_AGE==15_000_000_000 and A.BOUNDARY_GUARD_MS==15000)
# Original exact independent R1 counterexamples now fail.
reject(lambda:A.prior_mark(c,g['k'],[g['mm'](30000,99_000_000_000,180000)],active,g['cut']))
reject(lambda:A.history(g['hh'](30000,160_000_000_000),c,active['HISTORY'],161_000_000_000))
late=g['km'](180000,151_000_000_000)
reject(lambda:A.settle_no_boundary(g['d2'],g['args2'],end_k=late,marks=g['seq'],coverage=g['cv2'],active=active,cut=152_000_000_000))
# Default mark cadence 3s inclusive event-label gap, both endpoints, and
# every internal mark update; independent local monotonic age remains.
def with_label(k,t):
 wire=copy.deepcopy(k.wire);wire['E']=t
 return dataclasses.replace(k,event_ms=t,wire=wire,wire_digest=A.dig(wire))
end=with_label(g['end'],183000)
ck(A.settle_no_boundary(g['d2'],g['args2'],end_k=end,marks=g['seq'],coverage=g['cv2'],active=active,cut=152_000_000_000)['funding_input']['kind']=='NO_BOUNDARY_IN_WITNESSED_SYNTHETIC_WINDOW')
reject(lambda:A.settle_no_boundary(g['d2'],g['args2'],end_k=with_label(g['end'],183001),marks=g['seq'],coverage=g['cv2'],active=active,cut=152_000_000_000))
start=with_label(g['k'],123000);args={**g['args2'],'k':start};d=A.decision_admission(**args)
ck(A.settle_no_boundary(d,args,end_k=g['end'],marks=g['seq'],coverage=g['cv2'],active=active,cut=152_000_000_000)['funding_input']['kind']=='NO_BOUNDARY_IN_WITNESSED_SYNTHETIC_WINDOW')
args={**g['args2'],'k':with_label(g['k'],123001)};d=A.decision_admission(**args)
reject(lambda:A.settle_no_boundary(d,args,end_k=g['end'],marks=g['seq'],coverage=g['cv2'],active=active,cut=152_000_000_000))
reject(lambda:g['nb'](marks=g['seq'][:5]+g['seq'][6:]))
# Future final funding not in decision; future malformed mark ignored.
m=g['m'];future=dataclasses.replace(m,witness_ns=g['cut']+1,wire={'FUTURE':'MALFORMED'})
ck(A.decision_admission(**{**g['args'],'marks':[m,future]})==g['d'])
ck('funding_input' not in g['d'] and F(g['d']['book_input']['mark']['indicative_rate'])!=F(g['hist'].wire['fundingRate']))
# Off-lot outstanding position bound to exact record ID and coverage is valid
# synthetic funding evidence, not a legal venue order or actual eligibility.
odd={**g['pos'],'quantity':'-0.013'};odd['position_id']=A.dig({k:v for k,v in odd.items() if k!='position_id'})
z=g['settle'](p_=odd,c_={**g['cv'],'position_id':odd['position_id']})
ck(z['funding_input']['signed_quantity']=='-13/1000' and z['funding_input']['funding_eligibility']=='SYNTHETIC_MODEL_ONLY_ACTUAL_UNKNOWN')
reject(lambda:g['settle'](p_=odd))
reject(lambda:A.hypothetical_order_delta(c,old_quantity='-0.013',new_quantity='0',reference_price='100',order_type='MARKET_MODEL_ONLY'))
ck(A.hypothetical_order_delta(c,old_quantity='-0.013',new_quantity='0.087',reference_price='100',order_type='MARKET_MODEL_ONLY')['actual_order_eligibility']=='UNKNOWN')
ck(A.hypothetical_order_delta(c,old_quantity='-0.06',new_quantity='0.04',reference_price='100.1',order_type='LIMIT_MODEL_ONLY')['status']=='HYPOTHETICAL_FILTER_DIAGNOSTIC_ONLY')
reject(lambda:A.hypothetical_order_delta(c,old_quantity='0',new_quantity='0.02',reference_price='100',order_type='MARKET_MODEL_ONLY'))
reject(lambda:A.hypothetical_order_delta(c,old_quantity='0',new_quantity='0.1',reference_price='100.03',order_type='LIMIT_MODEL_ONLY'))
ck(g['d']['actual_admission'].startswith('HOLD') and z['actual_admission'].startswith('HOLD') and g['d']['formal_qualification']=='NOT_EVALUATED')
print(json.dumps({'status':'GO_R2_SYNTHETIC_TYPED_INPUT_ONLY','checks':n,'author_replay_checks':59,'r1_counterexamples_rejected':2,'actual_admission':'HOLD_UNCHANGED','actual_reads':0,'actual_requests':0,'account_endpoints':0,'real_orders':0,'economic_values_output':0,'formal_qualification':'NOT_EVALUATED'}))

"""Independent UM R1 typed causal review using only supplied synthetic fixtures."""
from pathlib import Path
from fractions import Fraction as F
import sys,runpy,json,hashlib,dataclasses,copy
R=Path.home()/'df-fr-um-causal-reference-admission-20270101-synthetic-r1'
PINS={'admission.py':'76e90e28137669261beba79acba9e9617d8694857c1c4e911037ed764ffa96b4','controls.py':'8eea0a329ef0f57f1e4e99ae7428d037363e5b1fffd2cb570236ca58eb706417','README.md':'8e9ab2ea165bb2036e724fe048cda96b339dd9ed27e875b6de0a1130f97d6bbe','safe-technical.json':'8de951425c69cf9d5ea55923e80f838aab5678447419ac48eb05c6d791cac94c'}
n=0
def ck(v):
 global n
 if not v:raise AssertionError('COLD_CHECK')
 n+=1
def reject(f):
 try:f()
 except (ValueError,TypeError,KeyError):ck(True)
 else:raise AssertionError('EXPECTED_HOLD')
for p,h in PINS.items():ck(hashlib.sha256((R/p).read_bytes()).hexdigest()==h)
sys.path.insert(0,str(R));g=runpy.run_path(str(R/'controls.py'));A=g['A'];c=g['c']
for p,h in A.PINS.items():ck(hashlib.sha256(p.read_bytes()).hexdigest()==h)
a=g['args'];active=g['active'];k=g['k'];m=g['m'];hist=g['hist'];d=g['d'];cut=g['cut']
ck(c['quantity_unit']=='SIGNED_BASE' and c['multiplier']=='1' and [F(v) for v in c['lot_filter']]==[F(1,100),F(100),F(1,100)] and [F(v) for v in c['market_lot_filter']]==[F(1,50),F(50),F(1,50)])
ck(c['actual_trading_eligibility']=='UNKNOWN' and c['quote']==c['settle']=='USDT')
ck(d['book_input']['mark']['kind']=='INDICATIVE_ONLY_NOT_FUNDING_SETTLEMENT' and F(d['book_input']['mark']['indicative_rate'])!=F(hist.wire['fundingRate']) and 'funding_input' not in d)
ck(d['actual_admission'].startswith('HOLD') and d['model_assumptions']['actual_fee']=='UNKNOWN_ACCOUNT_SPECIFIC' and d['model_assumptions']['actual_maintenance_bracket']=='UNKNOWN_ACCOUNT_SPECIFIC')
# Future malformed payload cannot be seen by original decision, exact same
# decision digest when appended to source list.
f=dataclasses.replace(m,witness_ns=cut+10,wire={'future':'invalid'})
ck(A.decision_admission(**{**a,'marks':[m,f]})==d)
# Current actual availability only strictly witnessed before receive.
reject(lambda:A.decision_admission(**{**a,'marks':[dataclasses.replace(m,witness_ns=k.received_ns)]}))
reject(lambda:A.decision_admission(**{**a,'cut_mono':k.witness_ns}))
# Separate mark and kline invocations, exact source role, same boot and epoch.
bad=copy.deepcopy(active);bad['MARK']['invocation']=bad['KLINE']['invocation']
f=dataclasses.replace(m,invocation=bad['MARK']['invocation']);reject(lambda:A.prior_mark(c,k,[f],bad,cut))
reject(lambda:A.prior_mark(c,k,[dataclasses.replace(m,source_role='UM_KLINE_CLOSED')],active,cut))
# Final history rate distinct from indicative schedule; no final input at
# decision cut, realized sign passed as typed signed base only.
z=g['settle']();ck(z['funding_input']['final_rate']=='1/1000' and z['funding_input']['signed_quantity']=='-2' and z['funding_input']['associated_mark']=='103')
ck(z['funding_input']['funding_eligibility']=='SYNTHETIC_MODEL_ONLY_ACTUAL_UNKNOWN' and z['funding_input']['actual_funding_payment']=='UNKNOWN_NO_ACCOUNT_EVENT')
for key,val in [('venue_from_ms',165000),('venue_through_ms',195000),('known_at_ns',hist.received_ns)]:
 reject(lambda:g['settle'](p_={**g['pos'],key:val}))
# Remains existing signed-position reference, not actual lot/order admission.
z=g['settle'](p_={**g['pos'],'quantity':'-1/1000'})
ck(z['funding_input']['funding_eligibility']=='SYNTHETIC_MODEL_ONLY_ACTUAL_UNKNOWN')
# Directed R1 typed-time proof gaps.
prelisting=A.prior_mark(c,k,[g['mm'](30000,99_000_000_000,180000)],active,cut)
ck(prelisting['mark']['event_ms']<c['listing_event_ms'])
end=g['km'](180000,151_000_000_000)
gap=A.settle_no_boundary(g['d2'],g['args2'],end_k=end,marks=g['seq'],coverage=g['cv2'],active=active,cut=152_000_000_000)
ck(gap['funding_input']['kind']=='NO_BOUNDARY_IN_WITNESSED_SYNTHETIC_WINDOW' and end.event_ms-g['seq'][-1].event_ms==60100)
print(json.dumps({'status':'HOLD_R1_TYPED_EVENT_LABEL_COVERAGE_CORRECTION_REQUIRED','checks':n,'author_checks':49,'synthetic_counterexamples':['MARK_EVENT_BEFORE_LISTING_ACCEPTED','NO_BOUNDARY_END_LABEL_GAP_ACCEPTED'],'actual_admission':'HOLD_UNCHANGED','actual_reads':0,'actual_requests':0,'account_endpoints':0,'economic_values_output':0,'real_orders':0}))

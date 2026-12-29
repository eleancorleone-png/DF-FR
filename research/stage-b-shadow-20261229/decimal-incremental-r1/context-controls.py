import consumer_decimal as c,json,copy
from pathlib import Path
from decimal import Context,localcontext,ROUND_UP,ROUND_DOWN,ROUND_HALF_EVEN,InvalidOperation,DivisionByZero,Overflow,Underflow,Subnormal,Clamped,FloatOperation,Inexact,Rounded
contexts=[Context(prec=28,rounding=ROUND_HALF_EVEN,Emin=-999999,Emax=999999),Context(prec=2,rounding=ROUND_DOWN,Emin=0,Emax=10,clamp=1,flags=[],traps=[]),Context(prec=7,rounding=ROUND_UP,Emin=-10,Emax=10,clamp=1,flags=[Inexact,Rounded],traps=[InvalidOperation,DivisionByZero,Overflow,Underflow,Subnormal,Clamped,FloatOperation,Inexact,Rounded])]
def fixture(values):
 events=[]
 for i,v in enumerate(values):
  t=120000+i*60000
  events.append({'session_id':'SYNTHETIC-CONTEXT','record_index':i+1,'received_mono_ns':100+i*100,'open_ms':t,'event_ms':t+60000,'open':v[0],'close':v[1]})
 return events
checks=0
# Reuse independent tiny-price counterexample; new explicit domain rejects under all contexts.
bad=fixture([('1e-200','2e-200')]*6)
for ctx in contexts:
 with localcontext(ctx):
  try:c.advance(None,bad[0])
  except ValueError as e:assert str(e)=='PILOT_PRICE_DOMAIN';checks+=1
  else:raise AssertionError('counterexample not rejected')
# Accepted near-domain-boundary tiny prices with nonzero sign and exact small differences.
valid=fixture([('1e-64','2e-64'),('2e-64','1e-64'),('1e-64','1e-64'),('1e-64','2e-64'),('2e-64','2e-64'),('2e-64','1e-64'),('1e-64','2e-64'),('2e-64','1e-64'),('1e-64','2e-64')])
results=[]
for ctx in contexts:
 with localcontext(ctx):
  st=None;seq=[]
  for e in valid:
   z=c.advance(st,e);st=z['state'];seq.append(z['receipt'])
  results.append((st,seq))
assert results[0]==results[1]==results[2];checks+=2
# Boundary price domain: 64 digits, exponent -128, adjusted -64 minimum, +64 maximum.
accepted=['1e-64','1e64','1.'+'0'*61+'1','1e-63','9.999e63']
rejected=['1e-65','1e65','1e-129','1e200','0','NaN']
for ctx in contexts:
 with localcontext(ctx):
  for p in accepted:
   assert c.price(p).is_finite();checks+=1
  for p in rejected:
   try:c.price(p)
   except (ValueError,ArithmeticError):checks+=1
   else:raise AssertionError('domain')
out={'status':'PASS_SYNTHETIC_CONTEXT_COUNTEREXAMPLE_R1','checks':checks,'contexts':len(contexts),'accepted_sequence_exactly_identical':True,'old_counterexample_rejected':True,'source_requests':0,'real_orders':0}
with Path('context-controls.json').open('x') as f:json.dump(out,f,sort_keys=True);f.write('\n')
print(json.dumps(out))

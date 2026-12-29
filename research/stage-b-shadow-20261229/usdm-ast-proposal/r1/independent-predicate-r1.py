import sys,copy,decimal,json,hashlib
from pathlib import Path
sys.dont_write_bytecode=True
import proposal as P
R=Path(__file__).parent;n=0
def ck(x):
 global n
 assert x
 n+=1
ck(P.sha(R/'proposal.py')=='d87e62022ba6476c097ff440a4622f112f9533926e76a30cf1bb767e49744fd2')
ck(P.sha(P.DEC)==P.DEC_PIN=='88b22f172202031356043350cfe54424fc926652b84435523a25773744dab37a')
rows=[dict(label=i*60000,index=i+1,rx=i*10+1,witness=i*10+2,bar={'o':str(i+1),'c':str(i+2),'x':True}) for i in range(6)]
def scaled(exp):
 z=copy.deepcopy(rows)
 for row in z:
  for k in ('o','c'):row['bar'][k]+=exp
 return z
a=P.propose(rows,100);ck(len(a)==12 and all(x['position_target'] is None and x['risk_budget'] is None for x in a))
for exp in ('e-64','e63'):
 z=scaled(exp);ck(P.propose(z,100)==a)
 with decimal.localcontext() as c:
  c.prec=2;c.Emin=0;c.Emax=5;c.rounding=decimal.ROUND_UP;c.traps[decimal.Inexact]=True;c.traps[decimal.Rounded]=True
  ck(P.propose(z,100)==a)
try:P.propose(scaled('e-2000000'),100)
except ValueError as e:ck(str(e)=='PILOT_PRICE_DOMAIN')
else:ck(False)
bad=copy.deepcopy(rows);bad[-1]['witness']=101
try:P.propose(bad,100)
except ValueError:ck(True)
else:ck(False)
ck(not any((R/name).exists() for name in ('authorized.json','reservation.json','proposal.private.json','commit-witness.private.json','technical.json')))
out=dict(status='PASS_INDEPENDENT_PREDICATE_R1_DELTA_ONLY',checks=n,old_extreme_rejected=True,ambient_context_invariant=True,actual_source_reads=0,economic_scoring=0,market_requests=0,future_observation='NOT_RUN')
(R/'independent-predicate-r1-receipt.json').write_text(json.dumps(out,sort_keys=True)+'\n')
print(json.dumps(out,sort_keys=True))

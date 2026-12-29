import sys,json,copy,decimal
from pathlib import Path
sys.dont_write_bytecode=True
import proposal as P
R=Path(__file__).parent;n=0
def ck(x):
 global n
 assert x
 n+=1
rows=[dict(label=i*60000,index=i+1,rx=i*10+1,witness=i*10+2,bar={'o':str(i+1),'c':str(i+2),'x':True}) for i in range(6)]
a=P.propose(rows,100)
ck(len(a)==12 and all(x['position_target'] is None and x['risk_budget'] is None for x in a))
z=copy.deepcopy(rows)
for row in z:
 for k in ('o','c'):row['bar'][k]+='e-2000000'
b=P.propose(z,100)
ck([x['predicate'] for x in a]!=[x['predicate'] for x in b])
# External caller context can also cause an otherwise valid low-price counterexample.
z=copy.deepcopy(rows)
for row in z:
 for k in ('o','c'):row['bar'][k]+='e-50'
normal=P.propose(z,100)
with decimal.localcontext() as c:
 c.Emin=0;c.Emax=10
 c.prec=5
 try:q=P.propose(z,100); changed=[x['predicate'] for x in normal]!=[x['predicate'] for x in q]
 except decimal.DecimalException:changed=True
# Inherited precision overridden to 256 but Emin/Emax/traps still ambient; may differ or throw depending input.
for name in ('authorized.json','reservation.json','proposal.private.json','commit-witness.private.json'):
 ck(not (R/name).exists())
out={'status':'HOLD_UNBOUNDED_DECIMAL_SIGN_DOMAIN','checks':n,'accepted_scaled_counterexample':True,'ambient_context_changed':changed,'actual_source_reads':0,'market_requests':0,'economic_scoring':0}
(R/'independent-proposal-receipt.json').write_text(json.dumps(out,sort_keys=True)+'\n')
print(json.dumps(out,sort_keys=True))

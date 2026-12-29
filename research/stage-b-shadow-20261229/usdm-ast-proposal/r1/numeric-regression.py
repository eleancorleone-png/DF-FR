"""Minimal numerical-domain regression against preserved v0. No market data."""
import os,copy,json,decimal,importlib.util
from pathlib import Path
import proposal as P
os.umask(0o077)
R=Path(__file__).parent;N=0
def ck(v):
 global N
 assert v;N+=1
def reject(f):
 try:f()
 except Exception:return True
 return False
old=R.parent/'df-fr-usdm-ast-proposal-20261229-private/proposal.py'
spec=importlib.util.spec_from_file_location('old_proposal',old);v=importlib.util.module_from_spec(spec);spec.loader.exec_module(v)
rows=[dict(label=i*60000,index=i+1,rx=i*10+1,witness=i*10+2,bar={'o':str(i+1),'c':str(i+2),'x':True}) for i in range(6)]
a=P.propose(rows,100);ck(a==v.propose(rows,100))
for suffix in ('e-2000000','e2000000','e-129','e65'):
 z=copy.deepcopy(rows)
 for row in z:
  for k in ('o','c'):row['bar'][k]+=suffix
 ck(reject(lambda:P.propose(z,100)))
 if suffix=='e-2000000':ck(v.propose(z,100)!=a)
# Valid scaled inputs remain stable against deliberately hostile ambient context.
for suffix in ('e-50','e-64','e63'):
 z=copy.deepcopy(rows)
 for row in z:
  for k in ('o','c'):row['bar'][k]+=suffix
 normal=P.propose(z,100);ck(normal==a)
 with decimal.localcontext() as c:
  c.Emin=0;c.Emax=10;c.prec=5;c.rounding=decimal.ROUND_FLOOR;c.traps[decimal.Inexact]=True
  ck(P.propose(z,100)==a)
ck(all(x['position_target'] is None and x['risk_budget'] is None for x in a))
ck(not any((R/p).exists() for p in ('authorized.json','reservation.json','proposal.private.json','commit-witness.private.json')))
out={'status':'PASS_SHARED_DECIMAL_R1_PREDICATE_DOMAIN_SYNTHETIC','checks':N,'actual_source_reads':0,'network_requests':0,'economic_scoring':0,'positions_proposed':0,'old_counterexample_preserved':True}
P.store(R/'numeric-regression-technical.json',out);print(json.dumps(out,sort_keys=True))

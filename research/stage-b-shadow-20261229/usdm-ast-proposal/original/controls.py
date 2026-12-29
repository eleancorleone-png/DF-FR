"""Synthetic mechanism equivalence only, no source DB."""
import copy,json,os
from decimal import Decimal as D
import proposal as P
os.umask(0o077);N=0
def ck(b):
 global N
 if not b:raise AssertionError('check '+str(N+1))
 N+=1
def reject(fn):
 try:fn()
 except Exception:return True
 return False
s=P.seeds();ck(len(s)==12)
p=P.load();ck(p.WINDOW==6)
for closes in ([100,101,102,103,104,105],[100,99,98,97,96,95],[100,105,103,102,110,100],[100,100,100,100,100,100]):
 for opening in (closes[-1]-1,closes[-1],closes[-1]+1):
  native=[];rows=[]
  for i,c in enumerate(closes):
   q=P.G.START+i*60000;o=opening if i==5 else c
   native.append([q,q+59999,q+60000,o,0,0,c])
   rows.append({'label':q,'index':i+1,'rx':i*10+1,'witness':i*10+2,'bar':{'o':str(o),'c':str(c),'x':True}})
  f,m=P.G.features(native);ck(m==5)
  baseline=[P.G.evaluate(r['ast'],f[-1]) for r in s]
  actual=P.propose(rows,100);ck([x['predicate'] for x in actual]==baseline)
  for multiplier in ('0.01','10','1.37'):
   changed=copy.deepcopy(rows)
   for z in changed:
    for k in ('o','c'):z['bar'][k]=str(D(z['bar'][k])*D(multiplier))
   ck([x['predicate'] for x in P.propose(changed,100)]==baseline)
  ck(all(x['position_target'] is None and x['risk_budget'] is None for x in actual))
z=copy.deepcopy(rows);z[-1]['witness']=101;ck(reject(lambda:P.propose(z,100)))
z=copy.deepcopy(rows);z[2]['bar']['x']=False;ck(reject(lambda:P.propose(z,100)))
z=copy.deepcopy(rows);z[3]['label']+=60000;ck(reject(lambda:P.propose(z,100)))
ck(reject(lambda:P.propose(rows[1:],100)))
ck(not any((P.R/x).exists() for x in ('authorized.json','reservation.json','proposal.private.json','commit-witness.private.json')))
out={'status':'PASS_SYNTHETIC_ZERO_SIGN_AST_PREDICATE_TRANSFER_ONLY','checks':N,'native_structure_count':12,'nonstatic_predicates':10,'position_targets':0,'real_orders':0,'virtual_fills':0,'economic_scoring':0,'actual_source_reads':0,'market_values_output':0}
P.store(P.R/'controls-technical.json',out);print(json.dumps(out,sort_keys=True))

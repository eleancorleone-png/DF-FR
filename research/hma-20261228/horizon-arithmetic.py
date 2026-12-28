from fractions import Fraction as F
import json
cases=[('short_decay',F(8),F(1,2),F(10)),('long_decay',F(8),F(9,10),F(10)),('total_edge_equals_cost',F(8),F(1,2),F(16)),('constant_edge',F(8),F(1),F(10)),('insufficient_total',F(1,2),F(9,10),F(10))]
out=[];checks=0
for name,a,r,c in cases:
 g=F(0);v=[];T=[]
 for h in range(1,201):
  g+=a*r**(h-1);v.append((g-c)/h);T.append(h*a*r**h-g+c)
 for h in range(1,200):
  assert v[h]-v[h-1]==T[h-1]/(h*(h+1));checks+=1
  assert T[h]-T[h-1]==(h+1)*a*r**h*(r-1);checks+=1
 best=max(v);i=v.index(best)+1
 out.append(dict(case=name,a=float(a),rho=float(r),roundtrip_cost=float(c),finite_scan_best_h=i,finite_scan_mean=float(best),cash_dominates=best<=0,interior_optimum=(i<200 and best>0),break_even_total=None if r==1 else float(a/(1-r))))
print(json.dumps(dict(checks=checks,failures=0,rows=out,scope='Closed-form arithmetic fixture; no financial data, simulation or calibrated parameter'),indent=2))

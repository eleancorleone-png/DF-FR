from decimal import Decimal as D
from fractions import Fraction as F
import json, sys, pathlib
from itertools import pairwise
source=json.loads(pathlib.Path("published-tables.json").read_text())
checks=0
def eq(a,b):
 global checks
 checks+=1
 assert F(str(a))==b,(a,str(b))
def num(s):return s.rstrip("*")
def norm(s, u):
 v=num(s); k=10000 if u=="ratio" else 1
 d=D(v)*k
 eq(d,F(v)*k)
 return d
def dlist(s):return [D(num(v)) for v in s.split()]
def serialize(v):
 if isinstance(v,D):return str(v)
 raise TypeError
t1={name:(unit,stats.split()) for name,unit,stats in source["table1"]["rows"]}
assert len(t1)==14
for name,(unit,stats) in t1.items():
 assert len(stats)==5
 q1,med,q3=map(D,stats[2:])
 assert q1<=med<=q3
 checks+=1
spreads={name:[norm(s,unit) for s in stats] for name,(unit,stats) in t1.items() if name.startswith(("Q_","E_","R_","I_"))}
t2={name:[norm(s,unit) for s in stats.split()] for name,unit,stats,ts in source["table2_cost_context"]["rows"]}
assert len(t2)==6 and all(len(x)==8 for x in t2.values())
table3=source["table3"]
r3={name:[norm(s,u) for s,u in zip(coeff.split(),table3["units"],strict=True)] for name,coeff,ts in table3["rows"]}
table8=source["table8"]
r8={name:[norm(s,"ratio") for s in coeff.split()] for name,coeff,ts in table8["rows"]}
assert len(r3)==7 and len(r8)==4
def residual(e,r,i):
 d=e-r-i;eq(d,F(str(e))-F(str(r))-F(str(i)));return d
res={"table1_mean":residual(spreads["E_TAQ"][0],spreads["R_TAQ"][0],spreads["I_TAQ"][0]),"table2_group_period":[residual(*vals) for vals in zip(t2["E_TAQ"],t2["R_TAQ"],t2["I_TAQ"])],"table3_interactions":{g:residual(row[3],row[4],row[5]) for g,row in r3.items() if g in ("G1","G2","G3")}}
rounding=[]
for a,b in [("G1","G2"),("G1","G3"),("G2","G3")]:
 for j,(first,second,printed) in enumerate(zip(r3[a],r3[b],r3[a+"_vs_"+b])):
  diff=second-first
  eq(diff,F(str(second))-F(str(first)))
  error=diff-printed
  eq(error,F(str(second))-F(str(first))-F(str(printed)))
  tol=D(".2") if j<2 else D(".0006")
  assert abs(error)<=tol,(a,b,j,error)
  rounding.append(dict(pair=a+"_vs_"+b,column=table3["columns"][j],error_bp=error,tolerance_bp=tol))
def scenario(e):
 one=e/2; rt=e; wrong=2*e
 eq(one,F(str(e))/2);eq(rt,F(str(one))*2);eq(wrong,F(str(e))*2)
 fees={}
 for c in map(D,[0,5,10]):
  value=rt+2*c; doubled=wrong+2*c
  eq(value,F(str(rt))+2*F(str(c)));eq(doubled,2*F(str(e))+2*F(str(c)))
  fees[str(c)]={"roundtrip_correct":value,"roundtrip_wrong_doubled":doubled}
 return dict(published_double_midpoint_bp=e,one_side_proxy_bp=one,roundtrip_spread_only_bp=rt,wrong_double_charge_bp=wrong,hypothetical_additional_fee_per_side_bp=fees,actual_all_in="UNKNOWN")
groups={}
assert len(r8["Pilot"])==6
base_lo,base_hi=spreads["E_Pilot"][2],spreads["E_Pilot"][4]
eq(base_lo,F("5.9"));eq(base_hi,F("30.4"))
for k,g in enumerate(("Control","G1","G2","G3")):
 i=2*k
 row={"table2_author_unadjusted_observation":{"Pilot":{"pre":scenario(t2["E_Pilot"][i]),"post":scenario(t2["E_Pilot"][i+1])},"TAQ":{"pre":scenario(t2["E_TAQ"][i]),"post":scenario(t2["E_TAQ"][i+1])}}}
 if g!="Control":
  s=r8[g]; assert len(s)==6 and all(v>0 for v in s)
  source_row=next(r for r in table8["rows"] if r[0]==g)
  assert all(v.endswith("***") for v in source_row[1].split())
  checks+=2
  lo,hi=min(s),max(s)
  eq(lo,min(F(num(v))*10000 for v in source_row[1].split()))
  eq(hi,max(F(num(v))*10000 for v in source_row[1].split()))
  blo,bhi=base_lo+lo,base_hi+hi
  eq(blo,F(str(base_lo))+F(str(lo)));eq(bhi,F(str(base_hi))+F(str(hi)))
  row.update(table3_adjusted_increment_bp=dict(zip(table3["columns"],r3[g])),table8_adjusted_increment_by_size_bp=s,table8_increment_range_bp=[lo,hi],hypothetical_common_baseline_plus_increment_range={"low":scenario(blo),"high":scenario(bhi),"not_measured_or_CI":True})
 groups[g]=row
out={"status":"PASS_SCOPED_PUBLIC_SUMMARY_ARITHMETIC_ONLY","fraction_and_structure_checks":checks,"table1_spread_columns_bp":spreads,"table2_spread_means_bp":t2,"table3_coefficients_bp":r3,"table8_coefficients_bp":r8,"taq_decomposition_residual_bp_not_forced_to_zero":res,"pairwise_print_rounding":rounding,"group_scenarios":groups,"actual_all_in":"UNKNOWN","research_limits":{"no_refit":True,"no_vendor_raw_or_frozen_data":True,"no_strategy_test":True,"not_exact_execution_cost":True}}
print(json.dumps(out,default=serialize,indent=2))

import hashlib,json,math,sys
from fractions import Fraction as Q
from pathlib import Path
import importlib.util

KERNEL_SHA="8a08aee2f557e99db9123348bc79145bcfab5c2c6002e38c5757c64ebdab1697"
MODE="MONTHLY_FULL_OUTER_L1_INCLUDES_RF"
SCOPE="F05_SYNTHETIC_CASH_SEMANTICS_ONLY"
ROLES={"LOSER":"FIXED_NEGATIVE_MECHANISM","NEUTRAL":"FIXED_COMPARATOR"}
W={"LOSER":(1,0,0,1,0,0,0,0),"NEUTRAL":(0,1,0,0,1,0,0,0)}
R=[(1000,500,0,-1000,500,0,400,100),(500,-500,0,500,-500,0,200,100)]
MONTHS=(202001,202002)
def canonical(x):return json.dumps(x,sort_keys=True,separators=(",",":")).encode()
def dig(x):return hashlib.sha256(canonical(x)).hexdigest()
def check(ok,reason):
 if not ok:raise ValueError(reason)
def spec(a):
 return {"scope":SCOPE,"candidate":a,"role":ROLES[a],"source_kind":"ARTIFICIAL_ONLY","source_fixture_sha":dig(R),"kernel_sha":KERNEL_SHA,"mode":MODE,"budget":{"periods":2,"cost_bp":25,"evaluation_slots":1},"months":list(MONTHS),"weights_twice":list(W[a])}
def validate(s,ret):
 check(type(s) is dict and s.get("candidate") in ROLES and s==spec(s.get("candidate")),"scope/role/target/budget/identity")
 check(s["mode"]==MODE,"CASH_MODE")
 check(len(ret)==2 and all(len(z)==8 and all(type(v) is int and v>-10000 for v in z) for z in ret),"return_domain")
 check(dig(ret)==s["source_fixture_sha"],"FIXTURE_IDENTITY")
 return dig(s)
def eval_pair(s,kernel,ret):
 identity=validate(s,ret);w=[v/2 for v in s["weights_twice"]];prev=[0.]*7+[1.];wealth=1.;records=[]
 for m,t in zip(MONTHS,ret):
  rr=[v/10000 for v in t];n,T,drift=kernel.step(w,prev,rr,.0025,False);wealth*=1+n
  records.append({"month":m,"L1":T,"net":n,"wealth":wealth,"drift":drift})
  prev=drift
 return identity,records
def independent(s,ret):
 w=[Q(v,2) for v in s["weights_twice"]];prev=[Q(0)]*7+[Q(1)];wealth=Q(1);ans=[]
 for m,t in zip(MONTHS,ret):
  rr=[Q(v,10000) for v in t];T=sum(abs(x-y) for x,y in zip(w,prev));g=sum(x*y for x,y in zip(w,rr));n=(1-Q(25,10000)*T)*(1+g)-1
  prev=[x*(1+y)/(1+g) for x,y in zip(w,rr)];wealth*=1+n;ans.append((T,n,wealth,prev))
 return ans
def main(root):
 p=root/"faber_kernel.py";check(hashlib.sha256(p.read_bytes()).hexdigest()==KERNEL_SHA,"KERNEL_PIN");sp=importlib.util.spec_from_file_location("fixed_kernel",p);k=importlib.util.module_from_spec(sp);sp.loader.exec_module(k)
 ncheck=0;maxdiff=0.;out={}
 for a in ROLES:
  s=spec(a);identity,records=eval_pair(s,k,R);expected=independent(s,R)
  for z,(T,n,we,d) in zip(records,expected):
   for x,y in [(z["L1"],T),(z["net"],n),(z["wealth"],we)]+list(zip(z["drift"],d)):
    delta=abs(x-float(y));maxdiff=max(maxdiff,delta);check(delta<1e-12,"FRACTION_ORACLE");ncheck+=1
  check(records[0]["L1"]==2.,"full_cash_entry");ncheck+=1
  out[a]={"identity":identity,"role":s["role"],"records":records}
 check(out["LOSER"]["identity"]!=out["NEUTRAL"]["identity"],"distinct identity");ncheck+=1
 check(spec("LOSER")["budget"]==spec("NEUTRAL")["budget"],"equal budget");ncheck+=1
 rejects=[]
 for field,value in [("mode","FULL_RISK_L1_FIRST_ENTRY_ONE"),("role","FIXED_COMPARATOR"),("scope","REAL"),("budget",{"periods":2,"cost_bp":25,"evaluation_slots":2}),("weights_twice",[0,1,0,0,1,0,0,0])]:
  s=spec("LOSER");s[field]=value
  try:validate(s,R)
  except ValueError:rejects.append(field);ncheck+=1
  else:raise AssertionError("accepted wrong "+field)
 try:validate(spec("LOSER"),[R[0][:-1],R[1]])
 except ValueError:rejects.append("dimension");ncheck+=1
 else:raise AssertionError("wrong dimension")
 r_bad=[list(r) for r in R];r_bad[0][0]+=1
 try:validate(spec("LOSER"),r_bad)
 except ValueError:rejects.append("fixture_pin");ncheck+=1
 else:raise AssertionError("accepted unbound fixture")
 n,T,_=k.step([v/2 for v in W["LOSER"]],[0.]*7+[1.],[r/10000 for r in R[0]],.0025,True);check(T==1 and T!=out["LOSER"]["records"][0]["L1"],"first flag negative control");ncheck+=1
 receipt={"status":"PASS_SCOPED_SYNTHETIC_F05_CASH_KERNEL_ONLY","checks":ncheck,"max_abs_delta":maxdiff,"rejects":rejects,"arms":out,"kernel_sha":KERNEL_SHA,"prototype_sha":hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),"worker":"NOT_RUN","historical":"NOT_RUN","economic_improvement":"NOT_TESTED","raw_market_rows":0}
 with (root/"receipt.json").open("x") as f:json.dump(receipt,f,indent=2)
 print(json.dumps(receipt))
if __name__=="__main__":main(Path(__file__).parent)

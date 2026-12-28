#!/usr/bin/env python3
"""Artificial-only preflight for the exact scoped DGU formula trial."""
import sys,hashlib,importlib.util,itertools,json,math
from pathlib import Path
import numpy as np
p=Path(sys.argv[1]);assert hashlib.sha256(p.read_bytes()).hexdigest()=="a3df980305a4561776454908632234008da4638375a2fc9ec73e22cd09f23242"
s=importlib.util.spec_from_file_location("dgu_fixed",p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
checks=[]
def check(k,ok):assert ok,k;checks.append(k)
def exhaustive(c,floor):
 # Independent enumerate every nonempty free support for tiny n.
 n=len(c);best=None
 for mask in range(1,1<<n):
  f=[i for i in range(n) if mask>>i&1];b=[i for i in range(n) if not(mask>>i&1)]
  inv=np.linalg.inv(c[np.ix_(f,f)]);one=np.ones(len(f))
  v=-floor*(inv@c[np.ix_(f,b)].sum(axis=1))
  z=v+inv@one*((1-floor*len(b)-v.sum())/(one@inv@one))
  w=np.full(n,floor);w[f]=z
  if w.min()<floor-1e-10:continue
  val=float(w@c@w)
  if best is None or val<best[0]:best=(val,w)
 return best
rng=np.random.default_rng(2026122809)
for n in (2,3,4,5):
 for i in range(8):
  a=rng.normal(size=(n,n));c=a@a.T+np.eye(n)*.1
  for floor in (0.,1/(2*n)):
   w,*_=m.optimize(c,floor);v,other=exhaustive(c,floor)
   check("EXHAUSTIVE_"+str(n)+"_"+str(i)+"_"+str(floor),abs(float(w@c@w)-v)<=1e-9 and float(np.max(np.abs(w-other)))<=1e-8)
w,*_=m.optimize(np.diag([1.,4.]),0.)
check("ANALYTIC_DIAGONAL",np.max(np.abs(w-np.array([.8,.2])))<1e-10)
w,*_=m.optimize(np.diag([1.,4.]),.25)
check("ANALYTIC_FLOOR",np.max(np.abs(w-np.array([.75,.25])))<1e-10)
try:m.optimize(np.ones((2,2)),0.)
except ValueError:checks.append("SINGULAR_REFUSED")
else:raise AssertionError("SINGULAR_REFUSED")
# Artificial exact two-period drift across both lanes.
x=np.array([[.10,-.05],[.02,.04]]);rf=np.array([.01,.01]);w=np.array([[.5,.5],[.5,.5],[.4,.6]])
for mode in (False,True):
 r=x+(rf[:,None] if mode else 0);g=(w[:-1]*r).sum(axis=1)
 dr=np.array([[w[t,j]*(1+r[t,j])/(1+g[t]) for j in range(2)] for t in range(2)])
 l1=np.abs(w[1:]-dr).sum(axis=1)
 net=(1+g)*(1-.005*l1)-1-(rf if mode else 0)
 out=m.path_metrics(w,x,rf,mode)
 check("DRIFT_COST_"+str(mode),abs(out["mean_turnover_l1"]-l1.mean())<1e-12 and abs(out["net_excess_proxy"]["mean_month_fraction"]-net.mean())<1e-12 and out["charged_transitions"]==2)
months=m.months();ff=",Mkt-RF,SMB,HML,RF\n"+"".join(f"{t},2,0,0,1\n" for t in months)+"\nAnnual Factors:\n,Mkt-RF,SMB,HML,RF\n"
portfolio="Average Value Weighted Returns -- Monthly\n"+",".join(m.header25())+"\n"+"".join(str(t)+","+",".join(["2"]*20+["-99.99"]*5)+"\n" for t in months)+"\nAverage Equal Weighted Returns -- Monthly\n"
check("EXACT_PORTFOLIO_20_PLUS_MKT",len(m.rows_25(portfolio))==497 and len(m.rows_25(portfolio)[months[0]])==20 and len(m.rows_ff3(ff))==497)
for name,text,fn in [("WRONG_HEADER",portfolio.replace("SMALL LOBM","UNKNOWN",1),m.rows_25),("MISSING_MONTH",ff.replace(str(months[10])+",2,0,0,1\n","",1),m.rows_ff3),("SELECTED_SENTINEL",portfolio.replace(",2,",",-99.99,",1),m.rows_25)]:
 try:fn(text)
 except ValueError:checks.append(name)
 else:raise AssertionError(name)
# Fully artificial 497x21, common covariance and independent idiosyncratic noise.
common=rng.normal(.005,.03,size=(497,1));panel=common+rng.normal(.001,.02,size=(497,21));rr=np.full(497,.002)
result=m.run(panel,rr)
check("377_MONTHS_378_NEXT_WEIGHTS",result["evaluation_months"]==377 and result["covariances"]==378 and result["qp_calls"]==756)
changed=panel.copy();changed[120:]*=-2
for floor in (0.,1/42):
 a=m.optimize(m.covariance(panel[:120]),floor)[0];b=m.optimize(m.covariance(changed[:120]),floor)[0]
 check("FUTURE_FIRST_TARGET_INVARIANT_"+str(floor),np.array_equal(a,b))
print(json.dumps({"status":"PASS_SYNTHETIC_CONTROLS","count":len(checks),"checks":checks,"max_full_panel_kkt_gap":result["kkt_max_gap"],"no_market_data":True},sort_keys=True))

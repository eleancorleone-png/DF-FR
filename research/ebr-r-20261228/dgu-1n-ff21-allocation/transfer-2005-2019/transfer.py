#!/usr/bin/env python3
"""Distinct exposed historical time-transfer of fixed DGU allocation formulas."""
import argparse,csv,datetime,hashlib,importlib.util,io,json,math,re,random,zipfile
from pathlib import Path
import numpy as np

REF="a3df980305a4561776454908632234008da4638375a2fc9ec73e22cd09f23242"
PORT="001192d749700f39c423477a8c3202b0a486f9ab875f41143362e6158d40690f"
FF3="fc9e41cc3b66c62fa8f565a01fb4c8c0d7962c777303c46b8ab7102190b98ea2"
MONTHS=[y*100+m for y in range(1995,2020) for m in range(1,13)]
M=120;T=300;N=21;B=2000;SEED=2026122817
def sha(b):return hashlib.sha256(b).hexdigest()
def require(ok,r):
 if not ok:raise ValueError(r)
def old(path):
 require(sha(path.read_bytes())==REF,"REFERENCE_PIN")
 spec=importlib.util.spec_from_file_location("dgu_fixed_reference",path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
 return m
def rows_ff3(text,m):
 out={};header=False;seen=False;ended=False;previous=0
 for row in csv.reader(io.StringIO(text)):
  if not row or not any(x.strip() for x in row):
   if seen:ended=True
   continue
  r=[x.strip() for x in row]
  if r==["","Mkt-RF","SMB","HML","RF"]:
   if not header:header=True
   else:ended=True
   continue
  if not re.fullmatch(r"[0-9]{6}",r[0]):
   if seen:ended=True
   continue
  key=int(r[0]);require(header and not ended and len(r)==5 and key>previous,"FF3_ROW_STRUCTURE")
  datetime.date(key//100,key%100,1);previous=key;seen=True
  if MONTHS[0]<=key<=MONTHS[-1]:out[key]=(m.decimal(r[1]),m.decimal(r[4]))
 require(sorted(out)==MONTHS,"FF3_COVERAGE");return out
def rows_25(text,m):
 out={};section=False;header=False;seen=False;previous=0
 for row in csv.reader(io.StringIO(text)):
  if not row or not any(x.strip() for x in row):
   if seen:break
   continue
  r=[" ".join(x.strip().upper().split()) for x in row]
  if not section:
   if len(r)==1 and r[0]=="AVERAGE VALUE WEIGHTED RETURNS -- MONTHLY":section=True
   continue
  if not header:require(r==m.header25(),"PORTFOLIO_25_HEADER");header=True;continue
  require(re.fullmatch(r"[0-9]{6}",r[0]) is not None and len(r)==26,"PORTFOLIO_25_ROW_STRUCTURE")
  key=int(r[0]);require(key>previous,"PORTFOLIO_25_ORDER");datetime.date(key//100,key%100,1);previous=key;seen=True
  if MONTHS[0]<=key<=MONTHS[-1]:out[key]=[m.decimal(x) for x in r[1:21]]
 require(section and header and sorted(out)==MONTHS,"PORTFOLIO_25_COVERAGE");return out
def own_net(w,x,rf):
 # Independent row-loop total-return reconstruction of B net; no path emitted.
 out=[]
 for t,r in enumerate(x):
  total=[float(v+rf[t]) for v in r]
  pg=math.fsum(float(a)*b for a,b in zip(w[t],total))
  require(1+pg>0 and all(1+v>0 for v in total),"RETURN_DOMAIN")
  drift=[float(a)*(1+b)/(1+pg) for a,b in zip(w[t],total)]
  require(abs(math.fsum(drift)-1)<=1e-10,"DRIFT_CONSERVATION")
  l1=math.fsum(abs(float(a)-b) for a,b in zip(w[t+1],drift))
  out.append((1+pg)*(1-.005*l1)-1-float(rf[t]))
 return np.array(out)
def metric_columns(x):
 mu=x.mean(axis=-1);var=x.var(axis=-1,ddof=1)
 require(bool(np.all(var>0)) and bool(np.all(np.isfinite(var))),"BOOTSTRAP_VARIANCE")
 return {"mean":mu,"ceq":mu-var/2,"sharpe":mu/np.sqrt(var)}
def interval(x):
 values=np.sort(x);return [float(values[math.ceil(.025*B)-1]),float(values[math.ceil(.975*B)-1])]
def run(m,x,rf):
 require(x.shape==(T,N) and rf.shape==(T,) and np.isfinite(x).all() and np.isfinite(rf).all(),"PANEL")
 weights={"equal":[],"min_c":[],"g_min_c":[]};maxcert=[0.,0.,0.];maxiter=0;maxcond=0.;calls=0
 for t in range(M,T+1):
  c=m.covariance(x[t-M:t]);weights["equal"].append(np.full(N,1/N))
  for k,floor in (("min_c",0.),("g_min_c",1/(2*N))):
   w,it,cert,cond=m.optimize(c,floor);weights[k].append(w);calls+=1
   maxcert=[max(a,b) for a,b in zip(maxcert,cert)];maxiter=max(it,maxiter);maxcond=max(cond,maxcond)
 require(calls==362,"QP_CALLS")
 weights={k:np.array(w) for k,w in weights.items()}
 out={}
 for mode in (False,True):
  lane="B_total_return_cash_proxy" if mode else "A_paper_literal_excess_proxy"
  out[lane]={k:m.path_metrics(w,x[M:],rf[M:],mode) for k,w in weights.items()}
  base=out[lane]["equal"]
  for k,r in out[lane].items():
   r["turnover_relative_to_equal"]=r["mean_turnover_l1"]/base["mean_turnover_l1"]
   y=r["net_excess_proxy"];r["return_loss_month_fraction"]=base["net_excess_proxy"]["sharpe_monthly"]*y["sd_month_fraction"]-y["mean_month_fraction"]
 # Independently reconstruct B net rows, verify 12 original aggregate statistics.
 net={k:own_net(w,x[M:],rf[M:]) for k,w in weights.items()};checks=0;maxdiff=0.
 for k,v in net.items():
  a=m.metrics(v);b=out["B_total_return_cash_proxy"][k]["net_excess_proxy"]
  for q in a:
   d=abs(a[q]-b[q]);maxdiff=max(d,maxdiff);checks+=1
   require(math.isclose(a[q],b[q],abs_tol=1e-12,rel_tol=1e-12),"NET_AGGREGATE_PARITY")
 rng=random.Random(SEED);draws=np.array([[(s+j)%180 for s in [rng.randrange(180) for _ in range(15)] for j in range(12)] for _ in range(B)])
 equal=metric_columns(net["equal"][draws]);actual_equal=metric_columns(net["equal"])
 contrasts={}
 for k in ("min_c","g_min_c"):
  arm=metric_columns(net[k][draws]);actual=metric_columns(net[k])
  contrasts[k]={q:{"difference":float(actual[q]-actual_equal[q]),"paired_circular_95_interval":interval(arm[q]-equal[q])} for q in ("ceq","sharpe","mean")}
 return {"status":"EXPOSED_HISTORICAL_TRANSFER_ONLY","months":T,"assets":N,"rolling_estimation_months":M,"evaluation_months":180,"next_weight_only_terminal":True,"covariances":181,"qp_calls":calls,"max_kkt_primal":maxcert[0],"max_kkt_gap":maxcert[1],"max_kkt_stationarity":maxcert[2],"max_iterations":maxiter,"max_cov_condition":maxcond,"B_net_independent_aggregate_checks":checks,"B_net_max_abs_difference":maxdiff,"lanes":out,"B_paired_net_differences":contrasts,"bootstrap_draws":B,"bootstrap_block_months":12,"bootstrap_seed":SEED,"bootstrap_scope":"one common exposed historical period; conditional descriptive intervals","first_availability":"UNKNOWN","genuine_oos":False,"actual_cost":"UNKNOWN","actual_trade":False,"original_author_package":"HOLD","old_period_rerun":False}
def main():
 p=argparse.ArgumentParser(allow_abbrev=False)
 for k in ("reference","ff3","portfolios"):p.add_argument("--"+k,type=Path,required=True)
 a=p.parse_args()
 try:
  require(np.__version__=="2.3.5","NUMPY_VERSION")
  m=old(a.reference);f,fp=m.source(a.ff3,FF3);s,sp=m.source(a.portfolios,PORT);ff=rows_ff3(f,m);pr=rows_25(s,m)
  rf=np.array([ff[t][1] for t in MONTHS]);x=np.column_stack([np.array([pr[t] for t in MONTHS])-rf[:,None],np.array([ff[t][0] for t in MONTHS])])
  result=run(m,x,rf);require(sha(a.ff3.read_bytes())==FF3 and sha(a.portfolios.read_bytes())==PORT,"SOURCE_CHANGED")
  result["sources"]={"ff3":fp,"portfolios25":sp};result["reference_sha256"]=REF;result["numpy"]=np.__version__
  print(json.dumps(result,sort_keys=True,allow_nan=False,separators=(",",":")));return 0
 except (ValueError,OSError,KeyError,TypeError,UnicodeError,ArithmeticError,ImportError,zipfile.BadZipFile,np.linalg.LinAlgError):
  print('{"status":"HOLD_TRANSFER_SOURCE_OR_CERTIFICATE_NO_MORE_ACTION"}');return 2
if __name__=="__main__":raise SystemExit(main())

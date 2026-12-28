#!/usr/bin/env python3
"""DeMiguel-Garlappi-Uppal 2009 scoped later-vintage FF-1-factor historical formula trial."""
import argparse,csv,datetime,hashlib,io,json,math,re,zipfile
from pathlib import Path
from fractions import Fraction
import numpy as np
FF3="fc9e41cc3b66c62fa8f565a01fb4c8c0d7962c777303c46b8ab7102190b98ea2"
N=21;M=120;T=497
LO,HI=196307,200411
PAPER={"equal":{"sr":.1623,"ceq":.0073,"turnover":.0162},"min_c":{"sr":.1546,"ceq":.0060,"relative_turnover":3.93,"return_loss":.0006},"g_min_c":{"sr":.1615,"ceq":.0067,"relative_turnover":1.78,"return_loss":.0001}}
def require(ok,r):
 if not ok:raise ValueError(r)
def sha(b):return hashlib.sha256(b).hexdigest()
def months():
 return [y*100+m for y in range(1963,2005) for m in range(1,13) if LO<=y*100+m<=HI]
def source(path,pin):
 require(path.is_file() and not path.is_symlink(),"PRIVATE_FILE")
 raw=path.read_bytes();require(sha(raw)==pin and 0<len(raw)<=8*1024*1024,"SOURCE_PIN")
 with zipfile.ZipFile(io.BytesIO(raw)) as z:
  infos=z.infolist();require(len(infos)==1 and not infos[0].is_dir() and 0<infos[0].file_size<=32*1024*1024,"ZIP_STRUCTURE")
  member=z.read(infos[0])
 return member.decode("ascii"),{"sha256":pin,"bytes":len(raw),"member_sha256":sha(member)}
def decimal(s):
 x=Fraction(s.strip());require(x not in (Fraction("-99.99"),Fraction(-999)),"MISSING_SELECTED_RETURN");return float(x/100)
def rows_ff3(text):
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
  k=r[0]
  if not re.fullmatch(r"[0-9]{6}",k):
   if seen:ended=True
   continue
  key=int(k);require(header and not ended and len(r)==5 and key>previous,"FF3_ROW_STRUCTURE")
  datetime.date(key//100,key%100,1);previous=key;seen=True
  if LO<=key<=HI:out[key]=(decimal(r[1]),decimal(r[4]))
 require(sorted(out)==months(),"FF3_MONTH_COVERAGE");return out
def header25():
 return [""]+[("SMALL LOBM" if s==1 and b==1 else "SMALL HIBM" if s==1 and b==5 else "BIG LOBM" if s==5 and b==1 else "BIG HIBM" if s==5 and b==5 else f"ME{s} BM{b}") for s in range(1,6) for b in range(1,6)]
def rows_25(text):
 out={};section=False;header=False;seen=False;previous=0
 for row in csv.reader(io.StringIO(text)):
  if not row or not any(x.strip() for x in row):
   if seen:break
   continue
  r=[" ".join(x.strip().upper().split()) for x in row]
  if not section:
   if len(r)==1 and r[0]=="AVERAGE VALUE WEIGHTED RETURNS -- MONTHLY":section=True
   continue
  if not header:
   require(r==header25(),"PORTFOLIO_25_HEADER");header=True;continue
  k=r[0]
  require(re.fullmatch(r"[0-9]{6}",k) is not None and len(r)==26,"PORTFOLIO_25_ROW_STRUCTURE")
  key=int(k);require(key>previous,"PORTFOLIO_25_ORDER");datetime.date(key//100,key%100,1);previous=key;seen=True
  if LO<=key<=HI:out[key]=[decimal(v) for v in r[1:21]]
 require(section and header and sorted(out)==months(),"PORTFOLIO_25_COVERAGE");return out
def covariance(x):
 c=np.cov(x,rowvar=False,ddof=1);require(c.ndim==2 and np.isfinite(c).all(),"COVARIANCE")
 return c
def kkt(c,w,floor):
 # Scale-independent convex certificate: linear minimization gap over the feasible simplex.
 scale=float(np.max(np.diag(c)));require(scale>0,"COVARIANCE_SCALE")
 q=c/scale;g=q@w;n=len(w)
 primal=max(abs(float(w.sum())-1),max(0.,floor-float(w.min())))
 gap=float(w@g-(floor*g.sum()+(1-n*floor)*g.min()))
 free=w>floor+1e-8
 require(free.any(),"NO_FREE_WEIGHT")
 lam=float(g[free].mean())
 station=max(float(np.max(np.abs(g[free]-lam))),max(0.,float(np.max(lam-g[~free]))) if (~free).any() else 0.)
 require(primal<=1e-10 and -1e-10<=gap<=1e-9 and station<=1e-8,"KKT_CERTIFICATE")
 return primal,abs(gap),station
def optimize(c,floor):
 n=len(c);require(c.shape==(n,n) and 0<=floor<1/n,"QP_STRUCTURE")
 scale=float(np.max(np.diag(c)));require(scale>0,"COVARIANCE_SCALE")
 q=c/scale;ev=np.linalg.eigvalsh(q);require(ev[0]>ev[-1]*1e-12,"COVARIANCE_NOT_STRICT_PD")
 w=np.full(n,1/n);active=np.zeros(n,dtype=bool)
 for it in range(1000):
  free=np.flatnonzero(~active);fixed=np.flatnonzero(active);require(len(free)>0,"NO_FREE_WEIGHT")
  cf=q[np.ix_(free,free)];b=-floor*q[np.ix_(free,fixed)].sum(axis=1)
  k=len(free);target=np.full(n,floor)
  mat=np.zeros((k+1,k+1));mat[:k,:k]=cf;mat[:k,k]=-1;mat[k,:k]=1
  rhs=np.r_[b,1-floor*len(fixed)]
  sol=np.linalg.solve(mat,rhs);target[free]=sol[:k]
  if np.any(target[free]<floor-1e-12):
   bad=[i for i in free if target[i]<floor-1e-12]
   alpha,i=min(((float((w[i]-floor)/(w[i]-target[i])),int(i)) for i in bad),key=lambda x:(x[0],x[1]))
   require(-1e-10<=alpha<=1+1e-10,"QP_STEP")
   w+=min(1.,max(0.,alpha))*(target-w);w[i]=floor;active[i]=True
   continue
  w=target;g=q@w;lam=float(sol[-1])
  viol=[int(i) for i in fixed if g[i]<lam-1e-10]
  if viol:
   j=min(viol,key=lambda i:(float(g[i]-lam),i));active[j]=False;continue
  cert=kkt(c,w,floor);return w,it+1,cert,float(ev[-1]/ev[0])
 raise ValueError("QP_ITERATION_LIMIT")
def metrics(x):
 v=float(np.var(x,ddof=1));mu=float(np.mean(x));require(v>0 and math.isfinite(v),"METRIC_VARIANCE")
 return {"mean_month_fraction":mu,"sd_month_fraction":math.sqrt(v),"sharpe_monthly":mu/math.sqrt(v),"ceq_month_fraction_gamma1":mu-v/2}
def path_metrics(w,excess,rf,total_mode):
 # t+1 rebalance charged at each of 377 post-return boundaries; first entry and liquidation excluded.
 gross=np.einsum("ij,ij->i",w[:-1],excess)
 r=excess+rf[:,None] if total_mode else excess
 pg=np.einsum("ij,ij->i",w[:-1],r)
 require(np.all(1+r>0) and np.all(1+pg>0),"RETURN_DOMAIN")
 drift=w[:-1]*(1+r)/(1+pg[:,None])
 require(float(np.max(np.abs(drift.sum(axis=1)-1)))<=1e-10,"DRIFT_CONSERVATION")
 l1=np.sum(np.abs(w[1:]-drift),axis=1);require(np.all((0<=l1)&(l1<=2+1e-10)),"L1_RANGE")
 net=(1+pg)*(1-.005*l1)-1
 if total_mode:net=net-rf
 return {"gross_excess":metrics(gross),"net_excess_proxy":metrics(net),"mean_turnover_l1":float(l1.mean()),"terminal_rebalance_count":1,"charged_transitions":len(l1)}
def run(x,rf):
 require(x.shape==(T,N) and rf.shape==(T,) and np.isfinite(x).all() and np.isfinite(rf).all(),"PANEL")
 weights={"equal":[],"min_c":[],"g_min_c":[]};certmax=[0.,0.,0.];maxiter=0;maxcond=0.;calls=0
 for t in range(M,T+1): # final next weight uses only observed through November; no December return
  c=covariance(x[t-M:t]);weights["equal"].append(np.full(N,1/N))
  for key,floor in (("min_c",0.),("g_min_c",1/(2*N))):
   w,it,cert,cond=optimize(c,floor);weights[key].append(w);calls+=1
   certmax=[max(a,b) for a,b in zip(certmax,cert)];maxiter=max(maxiter,it);maxcond=max(maxcond,cond)
 require(calls==756,"QP_CALLS")
 out={}
 for mode in (False,True):
  lane="B_total_return_cash_proxy" if mode else "A_paper_literal_excess_proxy"
  out[lane]={key:path_metrics(np.array(w),x[M:],rf[M:],mode) for key,w in weights.items()}
  base=out[lane]["equal"]
  for key,r in out[lane].items():
   r["turnover_relative_to_equal"]=r["mean_turnover_l1"]/base["mean_turnover_l1"]
   n=r["net_excess_proxy"];r["gross_mean_difference_vs_equal"]=r["gross_excess"]["mean_month_fraction"]-base["gross_excess"]["mean_month_fraction"]
   r["return_loss_month_fraction"]=base["net_excess_proxy"]["sharpe_monthly"]*n["sd_month_fraction"]-n["mean_month_fraction"]
 return {"status":"HISTORICAL_LATER_VINTAGE_FORMULA_TRIAL","months":T,"assets":N,"rolling_estimation_months":M,"evaluation_months":T-M,"next_weight_only_terminal":True,"covariances":T-M+1,"qp_calls":calls,"kkt_max_primal":certmax[0],"kkt_max_gap":certmax[1],"kkt_max_stationarity":certmax[2],"max_iterations":maxiter,"max_cov_condition":maxcond,"lanes":out,"paper_published_scope_comparison":PAPER,"first_availability":"UNKNOWN","genuine_oos":False,"actual_cost":"UNKNOWN","actual_trade":False,"author_original_package":"HOLD"}
def main():
 p=argparse.ArgumentParser(allow_abbrev=False);p.add_argument("--ff3",required=True,type=Path);p.add_argument("--portfolios",required=True,type=Path);p.add_argument("--portfolios-sha256",required=True)
 a=p.parse_args()
 try:
  require(np.__version__=="2.3.5","NUMPY_VERSION")
  f,fp=source(a.ff3,FF3);s,sp=source(a.portfolios,a.portfolios_sha256);ff=rows_ff3(f);pr=rows_25(s)
  rf=np.array([ff[t][1] for t in months()]);x=np.column_stack([np.array([pr[t] for t in months()])-rf[:,None],np.array([ff[t][0] for t in months()])])
  result=run(x,rf);require(sha(a.ff3.read_bytes())==FF3 and sha(a.portfolios.read_bytes())==a.portfolios_sha256,"SOURCE_CHANGED")
  result["sources"]={"ff3":fp,"portfolios25":sp};result["numpy"]=np.__version__
  print(json.dumps(result,sort_keys=True,allow_nan=False,separators=(",",":")));return 0
 except (ValueError,OSError,KeyError,TypeError,UnicodeError,ArithmeticError,zipfile.BadZipFile,np.linalg.LinAlgError):
  print('{"status":"HOLD_SOURCE_OR_NUMERICAL_CERTIFICATE_NO_MORE_ACTION"}');return 2
if __name__=="__main__":raise SystemExit(main())

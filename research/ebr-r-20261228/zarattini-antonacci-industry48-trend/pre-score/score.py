#!/usr/bin/env python3
"""Scoped historical industry timing portfolio mechanism, no real execution."""
import argparse,csv,datetime,hashlib,io,json,math,re,zipfile
from collections import deque
from pathlib import Path
from decimal import Decimal
import numpy as np
RF_SHA="2ea687afb4b1b8f75c67bcb8b414a6bc5510e42d36b8671335b0fced2ae3b985"
RF_MEMBER="405edd66965f6a70d4956091fc37787faad85e86597c76ecad4bfb607253a05d"
NAMES="agric food soda beer smoke toys fun books hshld clths hlth medeq drugs chems rubbr txtls bldmt cnstr steel fabpr mach elceq autos aero ships guns gold mines coal oil util telcm persv bussv comps chips labeq paper boxes trans whlsl rtail meals banks insur rlest fin other".split()
COSTS=(0,5,10,25)
WARMUP=41
START,END=19260701,20240328
def require(ok,why):
 if not ok:raise ValueError(why)
def sha(b):return hashlib.sha256(b).hexdigest()
def source(path,pin,limit=32*1024*1024):
 require(path.is_file() and not path.is_symlink(),"SOURCE_FILE")
 raw=path.read_bytes();require(sha(raw)==pin and 0<len(raw)<=limit,"SOURCE_PIN")
 with zipfile.ZipFile(io.BytesIO(raw)) as z:
  inf=z.infolist();require(len(inf)==1 and not inf[0].is_dir() and inf[0].file_size<=128*1024*1024 and inf[0].filename.lower().endswith(".csv"),"ZIP_STRUCTURE")
  member=z.read(inf[0])
 return member.decode("utf-8-sig"),{"sha256":pin,"bytes":len(raw),"member_sha256":sha(member)}
def val(s,missing):
 x=Decimal(s.strip());require(x.is_finite(),"NONFINITE_SOURCE")
 if x in (Decimal("-99.99"),Decimal("-999")):
  require(missing,"MISSING_RF_MARKET");return math.nan
 require(x>=-100,"RETURN_DOMAIN")
 return float(x/100)
def valid_date(k):
 d=int(k);datetime.date(d//10000,d//100%100,d%100);return d
def parse_rf(text):
 dates=[];values=[];header=False;previous=0
 for row in csv.reader(io.StringIO(text)):
  r=[x.strip() for x in row]
  if r==["","Mkt-RF","SMB","HML","RF"]:header=True;continue
  if not r or re.fullmatch(r"\d{8}",r[0]) is None:continue
  require(header and len(r)==5,"RF_COLUMNS");d=valid_date(r[0]);require(d>previous,"RF_ORDER");previous=d
  if d>END:break
  if d<START:continue
  excess=val(r[1],False);rf=val(r[4],False);require(excess+rf>-1 and rf>-1,"RF_RETURN_DOMAIN")
  dates.append(d);values.append((excess+rf,rf))
 require(len(dates)==25710 and dates[0]==START and dates[-1]==END,"RF_CALENDAR")
 return dates,np.array(values)
def parse_industry(text):
 dates=[];values=[];marker=False;header=False;previous=0
 for line in text.splitlines():
  s=line.strip()
  if not marker:
   if re.search(r"average\s+value\s+weighted\s+returns\s*[-\u2013]+\s*daily",s,re.I):marker=True
   continue
  r=[x.strip() for x in next(csv.reader([line]))]
  if not header:
   if len(r)==49 and [x.lower() for x in r[1:]]==NAMES:header=True
   elif s and len(r)>1:raise ValueError("INDUSTRY48_HEADER")
   continue
  if len(r)!=49 or re.fullmatch(r"\d{8}",r[0]) is None:
   if dates:break
   continue
  d=valid_date(r[0]);require(d>previous,"INDUSTRY_ORDER");previous=d
  if d>END:break
  if d<START:continue
  dates.append(d);values.append([val(x,True) for x in r[1:]])
 require(marker and header and len(dates)==25710 and dates[0]==START and dates[-1]==END,"INDUSTRY_CALENDAR")
 return dates,np.array(values)
class Signal:
 def __init__(self):self.reset()
 def reset(self):
  self.price=1.;self.ema20=None;self.ema40=None;self.p=deque(maxlen=40);self.d=deque(maxlen=40);self.r=deque(maxlen=14);self.n=0;self.upper=None;self.trailing=None;self.active=False
 def update(self,r):
  # This update receives only the just-observed close-to-close return;
  # prior upper/trailing state is the only state used for crossing decisions.
  if not math.isfinite(r) or r==-1:
   self.reset();return False,0.,False,False
  require(r>-1,"RETURN_DOMAIN")
  old=self.price;self.price*=1+r;require(math.isfinite(self.price) and self.price>0,"PRICE_INDEX")
  self.p.append(self.price);self.d.append(abs(self.price-old));self.r.append(r);self.n+=1
  self.ema20=self.price if self.ema20 is None else self.ema20+2/21*(self.price-self.ema20)
  self.ema40=self.price if self.ema40 is None else self.ema40+2/41*(self.price-self.ema40)
  old_upper=self.upper
  if len(self.p)>=20:
   pp=list(self.p)[-20:];dd=list(self.d)[-20:]
   self.upper=min(max(pp),self.ema20+2.8*math.fsum(dd)/20)
  lower=max(min(self.p),self.ema40-2.8*math.fsum(self.d)/40) if len(self.p)==40 else None
  if self.n<41:
   return False,0.,False,False
  mu=math.fsum(self.r)/14;sig=math.sqrt(math.fsum((a-mu)**2 for a in self.r)/13)
  if not math.isfinite(sig) or sig<=0:
   exited=self.active;self.active=False;self.trailing=None;return False,0.,False,exited
  entry=exit=False
  if self.active:
   require(self.trailing is not None and lower is not None,"TRAILING_STATE")
   if self.price<self.trailing:
    self.active=False;self.trailing=None;exit=True
   else:
    prev=self.trailing;self.trailing=max(prev,lower);require(self.trailing>=prev,"TRAILING_MONOTONE")
  elif old_upper is not None and self.price>=old_upper:
   self.active=True;self.trailing=lower;entry=True
  return True,sig if self.active else 0.,entry,exit
def targets(states,row):
 eligible=[];vol=[];entries=exits=0
 for s,r in zip(states,row):
  ok,sig,en,ex=s.update(float(r));eligible.append(ok);vol.append(sig);entries+=en;exits+=ex
 n=sum(eligible);w=np.zeros(len(states));ew=np.zeros(len(states));capped=False
 if n:
  for j,(ok,sig) in enumerate(zip(eligible,vol)):
   if ok:ew[j]=1/n
   if sig>0:w[j]=.015/n/sig
  total=float(w.sum())
  if total>2:w*=2/total;capped=True
 require(np.isfinite(w).all() and np.all(w>=0) and w.sum()<=2+1e-10,"RISK_CAP")
 return w,ew,n,entries,exits,capped
class Account:
 def __init__(self,n):
  self.drift=np.zeros(n);self.gross=[];self.l1=[];self.exposure=[];self.hold=None;self.cash=[];self.max_conservation=0.
 def step(self,w,r,rf):
  if self.hold:return
  require(np.all(w>=0) and w.sum()<=2+1e-10,"INVALID_TARGET")
  held=w>0
  if np.any(held & ~np.isfinite(r)):
   self.hold={"reason":"HELD_RETURN_UNKNOWN","completed_sessions_before_hold":len(self.gross)};return
  # No missing value converted to a return. Only finite held coordinates enter PnL.
  g=float(np.dot(w[held],r[held]))+(1-float(w.sum()))*rf
  if not math.isfinite(g) or 1+g<=0:
   self.hold={"reason":"NONPOSITIVE_MODEL_EQUITY","completed_sessions_before_hold":len(self.gross)};return
  l1=float(np.abs(w-self.drift).sum())
  drift=np.zeros(len(w));drift[held]=w[held]*(1+r[held])/(1+g)
  cash=(1-float(w.sum()))*(1+rf)/(1+g)
  error=abs(float(drift.sum())+cash-1)
  require(error<=1e-10 and np.isfinite(drift).all(),"CASH_CONSERVATION")
  self.max_conservation=max(self.max_conservation,error)
  self.gross.append(g);self.l1.append(l1);self.exposure.append(float(w.sum()));self.cash.append(1-float(w.sum()));self.drift=drift
def metric(net,rf,years,l1,exposure,cash):
 wealth=np.cumprod(1+net);require(np.all(np.isfinite(wealth)) and np.all(wealth>0),"WEALTH_DOMAIN")
 peak=np.maximum.accumulate(np.r_[1.,wealth]);dd=float(np.min(np.r_[1.,wealth]/peak-1))
 ex=net-rf
 sig=float(np.std(ex,ddof=1));vol=float(np.std(net,ddof=1))
 return {"sessions":len(net),"cagr_calendar":float(wealth[-1]**(1/years)-1),"ann_vol_252":vol*math.sqrt(252),"sharpe_excess_252":float(np.mean(ex))/sig*math.sqrt(252) if sig>0 else None,"max_daily_close_dd":dd,"worst_daily_total":float(net.min()),"ann_target_drift_l1_calendar":float(l1.sum())/years,"mean_gross_exposure":float(np.mean(exposure)),"max_gross_exposure":float(np.max(exposure)),"positive_cash_days":sum(x>1e-12 for x in cash),"borrow_days":sum(x<-1e-12 for x in cash)}
def daydate(d):return datetime.date(d//10000,d//100%100,d%100)
def run(dates,x,mrf,warmup=WARMUP):
 require(x.shape==(len(dates),48) and mrf.shape==(len(dates),2) and len(dates)>warmup+1,"PANEL")
 states=[Signal() for _ in range(48)];accounts={k:Account(n) for k,n in [("trend",48),("eligible_equal",48),("market",1),("cash",1)]}
 w=np.zeros(48);ew=np.zeros(48);n=0;entry=exit=capdays=0;elig=[];active=[];missing=int(np.isnan(x).sum())
 for i,row in enumerate(x):
  market,rf=map(float,mrf[i])
  if i>=warmup:
   accounts["trend"].step(w,row,rf);accounts["eligible_equal"].step(ew,row,rf)
   accounts["market"].step(np.ones(1),np.array([market]),rf);accounts["cash"].step(np.zeros(1),np.array([market]),rf)
   elig.append(n);active.append(int(np.count_nonzero(w)))
  w,ew,n,en,ex,cap=targets(states,row)
  if i>=warmup-1 and i<len(dates)-1:entry+=en;exit+=ex;capdays+=int(cap)
 years=(daydate(dates[-1])-daydate(dates[warmup-1])).days/365.2425
 require(years>0,"CALENDAR_YEARS")
 out={}
 for k,a in accounts.items():
  if a.hold:
   out[k]={"status":"HOLD_UNKNOWN_PATH",**a.hold};continue
  require(len(a.gross)==len(dates)-warmup,"SCORE_COUNT")
  gross=np.array(a.gross);l1=np.array(a.l1);rf=mrf[warmup:,1]
  costs={}
  for bp in COSTS:
   mult=1-bp/10000*l1
   if np.any(mult<=0):
    costs[str(bp)]={"status":"HOLD_COST_FACTOR_NONPOSITIVE"};continue
   net=gross.copy() if bp==0 else np.where(l1==0,gross,(1+gross)*mult-1)
   costs[str(bp)]=metric(net,rf,years,l1,a.exposure,a.cash)
  out[k]={"status":"FULL_OBSERVED_MODEL_PATH","costs":costs,"max_weight_cash_conservation_error":a.max_conservation}
 return {"status":"HISTORICAL_PORTFOLIO_MECHANISM_SCOPED" if accounts["trend"].hold is None else "HOLD_TREND_PATH_UNKNOWN","input_sessions":len(dates),"warmup_sessions":warmup,"scheduled_evaluation_sessions":len(dates)-warmup,"evaluation_first_date":dates[warmup],"evaluation_last_date":dates[-1],"calendar_years":years,"industry_count":48,"missing_cells":missing,"eligible_count_min":min(elig),"eligible_count_max":max(elig),"mean_eligible_count":float(np.mean(elig)),"mean_active_count":float(np.mean(active)),"model_signal_entries":entry,"model_signal_exits":exit,"model_target_cap_days":capdays,"arms":out,"actual_cost":"UNKNOWN","actual_funding":"UNKNOWN","first_availability":"UNKNOWN","original_vintage":"UNKNOWN","paper_1_4_is_later_research_constant":True,"independent_oos":False,"ETF_replication":False,"real_execution":False}
def main():
 p=argparse.ArgumentParser(allow_abbrev=False);p.add_argument("--rf",type=Path,required=True);p.add_argument("--industries",type=Path,required=True);p.add_argument("--industries-sha256",required=True)
 a=p.parse_args()
 try:
  require(np.__version__=="2.3.5","NUMPY_VERSION")
  rf,rm=source(a.rf,RF_SHA);require(rm["member_sha256"]==RF_MEMBER,"RF_MEMBER_PIN")
  industry,im=source(a.industries,a.industries_sha256)
  dates,mrf=parse_rf(rf);dd,x=parse_industry(industry);require(dd==dates,"CALENDAR_MISMATCH")
  out=run(dates,x,mrf);require(sha(a.rf.read_bytes())==RF_SHA and sha(a.industries.read_bytes())==a.industries_sha256,"SOURCE_CHANGED")
  out["sources"]={"rf":rm,"industries":im};out["numpy"]=np.__version__
  print(json.dumps(out,sort_keys=True,separators=(",",":"),allow_nan=False))
  return 0 if out["status"]=="HISTORICAL_PORTFOLIO_MECHANISM_SCOPED" else 2
 except (ValueError,OSError,TypeError,KeyError,UnicodeError,ArithmeticError,zipfile.BadZipFile):
  print('{"status":"HOLD_SOURCE_OR_ACCOUNT_NO_MORE_ACTION"}');return 2
if __name__=="__main__":raise SystemExit(main())

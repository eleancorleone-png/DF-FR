#!/usr/bin/env python3
"""Historical exposed-market comparison; fixed private inputs, no network or orders."""
import argparse,csv,datetime,hashlib,io,json,math,random,re,struct,time,zipfile
from collections import defaultdict,Counter
from fractions import Fraction
from pathlib import Path
from itertools import product

DAILY="2ea687afb4b1b8f75c67bcb8b414a6bc5510e42d36b8671335b0fced2ae3b985"
MONTHLY="fc9e41cc3b66c62fa8f565a01fb4c8c0d7962c777303c46b8ab7102190b98ea2"
SEEDS=(104729,104759,104761,104773,104779,104789,104801,104803,104827,104831,104849,104851)
K=8
COSTS=(0,1,10,14)
BOOT_SEED=2026122807
BOOT_N=2000
def mid(s):return int(s[:4])*12+int(s[4:6])-1
LO,HI=mid("196209"),mid("201912")
TRAIN=list(range(mid("196301"),mid("199912")+1))
EVAL=list(range(mid("200001"),mid("201912")+1))
FAMILY=tuple((p,lag,cap) for p,lag,cap in product((0.,.5,1.,1.5,2.),(1,2,3),(.5,.75,1.)) if p!=0 or lag==1)
AUTHOR=(1.,1,1.)
def sha(b):return hashlib.sha256(b).hexdigest()
def require(ok,reason):
 if not ok:raise ValueError(reason)
def load(path,pin,daily):
 require(path.is_file() and not path.is_symlink(),"PRIVATE_SOURCE_REQUIRED")
 raw=path.read_bytes();require(sha(raw)==pin and 0<len(raw)<=8*1024*1024,"SOURCE_PIN")
 with zipfile.ZipFile(io.BytesIO(raw)) as z:
  infos=z.infolist();require(len(infos)==1 and not infos[0].is_dir() and 0<infos[0].file_size<=16*1024*1024,"ZIP_STRUCTURE")
  text=z.read(infos[0]).decode("ascii");member_sha=sha(text.encode("ascii"))
 rows=csv.reader(io.StringIO(text));out=defaultdict(list) if daily else {}
 header=False;seen=False;ended=False;previous=None;selected=0
 for row in rows:
  if not row or not any(x.strip() for x in row):
   if seen:ended=True
   continue
  col=[x.strip() for x in row]
  if col==["","Mkt-RF","SMB","HML","RF"]:
   if not header:header=True
   else:ended=True
   continue
  k=col[0]
  if not re.fullmatch(r"[0-9]{8}" if daily else r"[0-9]{6}",k):
   if seen:ended=True
   continue
  require(header and not ended and len(col)==5,"SOURCE_ROW_STRUCTURE")
  require(previous is None or k>previous,"SOURCE_DATE_ORDER");previous=k;seen=True
  datetime.date(int(k[:4]),int(k[4:6]),int(k[6:]) if daily else 1)
  m=mid(k);v=Fraction(col[1])
  if LO<=m<=HI:
   require(v not in (Fraction("-99.99"),Fraction(-999)),"MISSING_MARKET_RETURN")
   if daily:out[m].append(v)
   else:out[m]=v
   selected+=1
 require(header and seen and sorted(out)==list(range(LO,HI+1)),"EXACT_MONTH_COVERAGE")
 if daily:require(all(2<=len(x)<=31 for x in out.values()),"DAILY_MONTH_COVERAGE")
 return out,{"sha256":pin,"bytes":len(raw),"member_sha256":member_sha,"selected_rows":selected,"selected_months":len(out)}
def rv(x):
 mu=sum(x,Fraction(0))/len(x)
 r=float(sum(((v-mu)**2 for v in x),Fraction(0)))
 require(r>0 and math.isfinite(r),"NONPOSITIVE_VARIANCE");return r
def mean(x):return math.fsum(x)/len(x)
def sd(x):
 m=mean(x);return math.sqrt(math.fsum((v-m)**2 for v in x)/(len(x)-1))
def coord(x):return (x[0]/2,(x[1]-1)/2,(x[2]-.5)/.5)
def distance(a,b):return sum((x-y)**2 for x,y in zip(coord(a),coord(b)))
def behavior(targets):
 return sha(b''.join(struct.pack('>d',x) for x in targets))
def costs(weights):
 return [abs(b-a) for a,b in zip(weights,weights[1:])]
def net(gross,l1,bps):return [x-bps*.01*y for x,y in zip(gross,l1)]
def metrics(gross,w,bps):
 l1=costs(w);x=net(gross,l1,bps);vol=sd(x)
 return {"mean_annualized_percent":12*mean(x),"vol_annualized_percent":math.sqrt(12)*vol,"sharpe_annualized":math.sqrt(12)*mean(x)/vol if vol>0 else None,"mean_exposure":mean(w[1:]),"target_l1_sum":math.fsum(l1),"gross_mean_annualized_percent":12*mean(gross)}
def training(monthly,variance):
 out={}
 f=[float(monthly[m]) for m in TRAIN]
 for k in FAMILY:
  p,lag,cap=k
  raw=[float(monthly[m])/variance[m-lag]**p for m in TRAIN]
  c=sd(f)/sd(raw)
  require(c>0 and math.isfinite(c),"INVALID_SCALE")
  w=[min(cap,c/variance[m-lag]**p) for m in [TRAIN[0]-1]+TRAIN]
  require(all(0<=v<=1 for v in w),"EXPOSURE_BOUND")
  gross=[v*y for v,y in zip(w[1:],f)]
  out[k]={"c":c,"w":w,"gross":gross,"hash":behavior(w)}
 return out
def choose_order(arm,priority,dev):
 rank={k:i for i,k in enumerate(priority)}
 if arm=="E":ordered=priority
 elif arm=="D":ordered=sorted(FAMILY,key=lambda k:(distance(k,AUTHOR),rank[k],k))
 else:
  # Neutral coverage; distances depend only on canonical coordinate and chosen
  # training-behavior identities, never on any score or result.
  selected=[];seen=set();remaining=set(FAMILY);skips=0
  while remaining and len(selected)<K:
   k=min(remaining,key=lambda k:(-min((distance(k,q) for q in selected),default=0),rank[k],k))
   remaining.remove(k)
   if dev[k]["hash"] in seen:skips+=1;continue
   seen.add(dev[k]["hash"]);selected.append(k)
  require(len(selected)==K,"UNIQUE_DEVELOPMENT_BUDGET")
  return selected,skips
 selected=[];seen=set();skips=0
 for k in ordered:
  if dev[k]["hash"] in seen:skips+=1;continue
  seen.add(dev[k]["hash"]);selected.append(k)
  if len(selected)==K:break
 require(len(selected)==K,"UNIQUE_DEVELOPMENT_BUDGET")
 return selected,skips
def select(candidates,dev):
 scored=[]
 for k in candidates:
  s=metrics(dev[k]["gross"],dev[k]["w"],10)
  if s["mean_annualized_percent"]>0 and s["sharpe_annualized"] is not None:scored.append((s["sharpe_annualized"],k))
 return min(scored,key=lambda x:(-x[0],x[1]))[1] if scored else None
def evaluate(k,dev,monthly,variance,mode=None):
 if mode=="market":w=[1.]*(len(EVAL)+1)
 elif k is None:w=[0.]*(len(EVAL)+1)
 else:
  p,lag,cap=k;c=dev[k]["c"]
  w=[min(cap,c/variance[m-lag]**p) for m in [EVAL[0]-1]+EVAL]
 require(all(0<=v<=1 for v in w),"EXPOSURE_BOUND")
 return [v*float(monthly[m]) for v,m in zip(w[1:],EVAL)],w
def interval(v,draws):
 vals=sorted(mean([v[i] for i in draw]) for draw in draws)
 return [vals[math.ceil(.025*len(vals))-1],vals[math.ceil(.975*len(vals))-1]]
def run(monthly,daily):
 require(len(FAMILY)==39 and len(TRAIN)==444 and len(EVAL)==240,"SAMPLE_COUNT")
 variance={m:rv(daily[m]) for m in range(LO,TRAIN[-1]+1)}
 development_monthly={m:monthly[m] for m in TRAIN}
 dev=training(development_monthly,variance)
 locks=[];scores=Counter();skips=Counter()
 for seed in SEEDS:
  priority=list(FAMILY);random.Random(seed).shuffle(priority)
  for arm in ("C_prime","D","E"):
   candidates,skip=choose_order(arm,priority,dev)
   require(len(set(dev[k]["hash"] for k in candidates))==K,"DUPLICATE_DEVELOPMENT_BEHAVIOR")
   nominee=select(candidates,dev)
   locks.append({"seed":seed,"arm":arm,"candidates":[list(k) for k in candidates],"development_behavior_sha256":[dev[k]["hash"] for k in candidates],"nominee":None if nominee is None else list(nominee),"skipped_duplicates":skip})
   scores[arm]+=K;skips[arm]+=skip
 # All nominations locked before any evaluation outcome is calculated.
 lock_hash=sha(json.dumps(locks,sort_keys=True,separators=(",",":")).encode())
 variance.update({m:rv(daily[m]) for m in range(EVAL[0],EVAL[-1])})
 evaluation_monthly={m:monthly[m] for m in EVAL}
 held={a:[] for a in ("C_prime","D","E","A_cap","market","cash")}
 for x in locks:
  k=tuple(x["nominee"]) if x["nominee"] is not None else None
  held[x["arm"]].append(evaluate(k,dev,evaluation_monthly,variance))
 for _ in SEEDS:
  held["A_cap"].append(evaluate(AUTHOR,dev,evaluation_monthly,variance))
  held["market"].append(evaluate(None,dev,evaluation_monthly,variance,"market"))
  held["cash"].append(evaluate(None,dev,evaluation_monthly,variance))
 aggregate={}
 for arm,paths in held.items():
  aggregate[arm]={}
  for bps in COSTS:
   mm=[metrics(g,w,bps) for g,w in paths]
   aggregate[arm][str(bps)]={k:(mean([x[k] for x in mm]) if all(x[k] is not None for x in mm) else None) for k in mm[0]}
   aggregate[arm][str(bps)]['defined_sharpe_seed_count']=sum(x['sharpe_annualized'] is not None for x in mm)
 # Common observed historical months, seed averages, NOT independent market draws.
 rng=random.Random(BOOT_SEED)
 draws=[]
 for _ in range(BOOT_N):
  starts=[rng.randrange(len(EVAL)) for _ in range(len(EVAL)//12)]
  draws.append([(s+j)%len(EVAL) for s in starts for j in range(12)])
 comparisons={}
 for bps in COSTS:
  net_paths={a:[net(g,costs(w),bps) for g,w in paths] for a,paths in held.items()}
  avg={a:[mean([path[t] for path in paths]) for t in range(len(EVAL))] for a,paths in net_paths.items()}
  comparisons[str(bps)]={}
  for b in ("C_prime","E","A_cap"):
   v=[100*(x-y) for x,y in zip(avg["D"],avg[b])] # percent return *100 -> bps
   comparisons[str(bps)]["D_minus_"+b]={"mean_bp_month":mean(v),"paired_circular_95_interval_bp_month":interval(v,draws)}
 return {"status":"HISTORICAL_DESCRIPTIVE_ONLY","train_months":len(TRAIN),"evaluation_months":len(EVAL),"candidate_parameterizations":len(FAMILY),"unique_development_behavior_hashes":len(set(x["hash"] for x in dev.values())),"seed_blocks":len(SEEDS),"score_calls_by_arm":dict(scores),"duplicate_skips_by_arm":dict(skips),"nomination_lock_sha256":lock_hash,"nominations":locks,"aggregate_seed_mean_metrics":aggregate,"paired_monthly_comparisons":comparisons,"no_actual_trade":True,"oos":False,"first_availability":"UNKNOWN","actual_cost":"UNKNOWN","turnover_is_target_l1_proxy":True}
def main():
 p=argparse.ArgumentParser(allow_abbrev=False)
 p.add_argument("--daily",type=Path,required=True);p.add_argument("--monthly",type=Path,required=True)
 a=p.parse_args()
 try:
  mo,mp=load(a.monthly,MONTHLY,False);da,dp=load(a.daily,DAILY,True)
  result=run(mo,da);require(sha(a.monthly.read_bytes())==MONTHLY and sha(a.daily.read_bytes())==DAILY,"SOURCE_CHANGED")
  result["sources"]={"monthly":mp,"daily":dp}
  print(json.dumps(result,sort_keys=True,separators=(",",":"),allow_nan=False));return 0
 except (ValueError,OSError,KeyError,TypeError,UnicodeError,ArithmeticError,zipfile.BadZipFile):
  print('{"status":"HOLD_SOURCE_OR_COMPARISON_NO_MORE_ACTION"}');return 2
if __name__=="__main__":raise SystemExit(main())

"""Independent synthetic cold arithmetic and causal support reconstruction."""
import sys,copy,math,statistics as stats,json
from pathlib import Path
C=Path.home()/'df-fr-pfr01-native-paired-observer-20270101'
sys.path.insert(0,str(C))
import adapter,sidecar
import numpy as np
n=0
def ck(x):
 global n
 if not x:raise AssertionError("INDEPENDENT_CHECK")
 n+=1
def close(a,b):return math.isclose(a,b,rel_tol=1e-12,abs_tol=1e-12)
def rejects(f):
 try:f()
 except (ValueError,KeyError):ck(True)
 else:raise AssertionError("EXPECTED_REJECTION")
def distance(a,b):
 if a["status"]!="VALID" or b["status"]!="VALID" or a["recipe"]!=b["recipe"]:return None
 c=a["calibration"]
 v=[b["raw"][k] for k in c["columns"]]
 if any(x is None for x in v):return None
 z=np.asarray([(x-m)/d for x,m,d in zip(v,c["center"],c["scale"])])
 return float(np.linalg.norm(np.asarray(c["coords"])-np.asarray(c["basis"])@z)/math.sqrt(len(c["coords"])))
def economic(w,target,r,fee):
 tw=[float(target),float(not target)]
 turn=sum(abs(x-y) for x,y in zip(tw,w));gross=tw[0]*r
 net=(1-fee*turn)*(1+gross)-1
 drift=[tw[0]*(1+r)/(1+gross),tw[1]/(1+gross)]
 return net,turn,drift
def independent_forecast(weights,fee,origin,rows):
 if len(rows)<12:return None
 ck(all(a[0]<b[0] for a,b in zip(rows,rows[1:])))
 ck(all(50<=j<=origin-3 for j,_ in rows))
 def estimate(values):
  up=[r for _,r in values if r>0];down=[r for _,r in values if r<=0]
  if min(len(up),len(down))<2:return None
  p=(len(up)+1)/(len(values)+2)
  def d(r):return economic(weights,True,r,fee)[0]-economic(weights,False,r,fee)[0]
  return p,stats.fmean(up),stats.fmean(down),p*stats.fmean(map(d,up))+(1-p)*stats.fmean(map(d,down))
 a,b,c=estimate(rows),estimate(rows[:len(rows)//2]),estimate(rows[len(rows)//2:])
 if None in (a,b,c):return None
 low=min(b[-1],c[-1])
 return {"origin":origin,"origins":[j for j,_ in rows],"n":len(rows),"p_up":a[0],"up_mean":a[1],"nonup_mean":a[2],"increment_vs_cash":a[3],"min_split_increment":low,"eligible":a[3]>0 and low>0,"uncertainty":"UNKNOWN_NO_INDEPENDENT_VALIDATION"}
author=sys.argv[1:]==["author"]
def event(row,i):
 return {"source":"SYNTHETIC-PFR" if author else "COLD_SYNTHETIC","session_id":"SYNTHETIC-PFR-1" if author else "COLD_SYNTHETIC","record_index":i,"received_mono_ns":10000*i,"open_ms":60000*i,"event_ms":60000*i+60000,"prior_witness":10000*(i-1)+1 if i>1 else None,**{k:str(row[k]) for k in ("open","high","low","close","base_qty")}}
m=adapter.consumer(120);rows=m.r3.fixture(3031,120);state=None
route=[0.,1.];wealth=1.;locks={};origins=0;count=0;settled_origins=0;settled_forecasts=0
for i,r in enumerate(rows,1):
 before=copy.deepcopy(state);out=m.advance(state,event(r,i));state=out["state"];rec=out["receipt"]
 if i<50:continue
 a=rec["decision"]["pfr01"];base=rec["decision"]["lock"];f=a["forecasts"]
 ck(a["base_lock_id"]==base["id"] and a["origin"]==i and a["source_receive_mono"]==10000*i)
 current_rows=[{k:v for k,v in x.items() if k!="event_ms"} for x in state["rows"]]
 snap=m.feature_snapshot(current_rows,m.bank_features(current_rows),before["priority"],before["recipe"])
 expected={}
 for cid,target in base["candidates"].items():
  if target is not True or not before["book"].get(cid,{"complete":True}).get("complete",True):continue
  past=[]
  for h in before["feedback"]:
   if h["candidate_id"]!=cid or h["target"] is not True:continue
   d=distance(snap,before["snapshots"][str(h["origin"])])
   if d is not None and d<=2:past.append((h["origin"],h["movement"]))
  x=independent_forecast(route,base["cost"],i,past)
  if x is not None:expected[cid]=x
 ck(set(expected)==set(f))
 for cid,val in expected.items():
  for k,v in val.items():ck(close(v,f[cid][k]) if type(v)is float else v==f[cid][k])
 ranks={cid:min(v["increment_vs_cash"],v["min_split_increment"]) for cid,v in expected.items() if v["eligible"]}
 ck(a["selected"]==max(ranks,key=lambda cid:(ranks[cid],cid),default=None))
 ck(a["target"]==(a["selected"] is not None))
 origins+=bool(f);count+=len(f);locks[i]=copy.deepcopy(a)
 if i==79:
  ck(origins==count==0)
 if i>=52:
  q=rec["settlement"];x=q["pfr01"];old=locks[i-2]
  ck(x["id"]==old["id"] and x["witness"]==10000*(i-2)+1)
  movement=float(r["close"])/float(rows[i-2]["close"])-1
  ck(close(movement,q["movement"]))
  net,turn,route=economic(route,old["target"],movement,old["cost"]);wealth*=1+net
  ck(close(net,x["arm"]["net"]) and close(turn,x["arm"]["turn"]) and close(wealth,x["arm"]["wealth"]))
  ck(x["arm"]["target"]==old["target"] and set(x["scores"])==set(old["forecasts"]))
  for cid,pred in old["forecasts"].items():
   p=pred["p_up"];y=int(movement>0);s=x["scores"][cid]
   ck(close(s["direction_brier"],(p-y)**2) and close(s["direction_logloss"],-math.log(p if y else 1-p)))
  settled_origins+=bool(x["scores"]);settled_forecasts+=len(x["scores"])
report=sidecar.report(state,m.paired)
ck(report["forecast_locked"]==count and report["forecast_mature"]==settled_forecasts)
if author:ck(count==settled_forecasts==28 and origins==settled_origins==7)
else:ck(count==settled_forecasts==34 and origins==settled_origins==7)
ck(report["forecast_lock_origins"]==origins and report["forecast_mature_origins"]==settled_origins)
ck(report["closed"]==69 and report["pending"]==2)
# Directed policy: forbid current, i-2, repeated and unordered origins; no forecast below support.
fee=0.0025;w=[0.,1.];past=[{"origin":50+j,"movement":.02 if j%2 else -.005} for j in range(12)]
p=m.pfr
ck(p.forecast(m.env["economic"]["step"],w,fee,64,past) is not None)
ck(p.forecast(m.env["economic"]["step"],w,fee,64,past[:11]) is None)
for bad in (past+[{"origin":62,"movement":.1}],past+[past[-1]],list(reversed(past))):
 rejects(lambda:p.forecast(m.env["economic"]["step"],w,fee,64,bad))
# A changed future settlement cannot overwrite prior committed forecast q.
first=locks[112];bad=copy.deepcopy(first);bad["target"]=not first["target"];ck(sidecar.identity(bad,m.dig)!=first["id"])
rejects(lambda:p.score(next(v for a in locks.values() for v in a["forecasts"].values()),50,.05))
print(json.dumps({"status":"PASS_INDEPENDENT_SYNTHETIC_FORECAST_AND_ECONOMICS","fixture":"AUTHOR_IDENTITY" if author else "ALTERNATE_SYNTHETIC_IDENTITY","checks":n,"full_locks":71,"mature_intervals":69,"forecast_instances":count,"distinct_forecast_origins":origins,"actual_reads":0,"actual_requests":0,"economic_values_output":0,"formal_qualification":"NOT_EVALUATED"}))

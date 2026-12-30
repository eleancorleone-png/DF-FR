"""Scoped current-state research selector, reusing exact R3 daily bank and Faber step.
No forecast, no financial validation, no production, no orders."""
import hashlib,json,math
from decimal import Decimal
SCOPE={"venue":"SYNTHETIC_ONLY","instrument":"SYNTHETIC.R3.DAILY","product":"SYNTHETIC_SPOT_BASE_QUANTITY_DAILY_ONLY","timeframe_seconds":86400,"cost":0.0025}
STATE_FEATURES=("sma_rel.10","roc.10","ta_adx14","ta_rsi14","hist_vol.10","ta_cmf20","ta_donchian_prior_width","ta_obv_delta_fraction20","donchian20_state")
MODELS=("trend_momentum","strength_flow")
ARMS=("no_state","fixed_state","adaptive_state")
DAY=86400000
MIN=3 # declared fixture readiness only; not a financial evidence threshold
def need(ok,msg):
 if not ok:raise ValueError(msg)
def canon(x):return json.dumps(x,sort_keys=True,separators=(",",":"),allow_nan=False).encode()
def dig(x):return hashlib.sha256(canon(x)).hexdigest()
def scope_check(scope):
 need(canon(scope)==canon(SCOPE),"SCOPE")
def state(bank,entries,rows,i,scope,decision):
 scope_check(scope)
 need(type(i)is int and 27<=i<len(rows),"WARMUP")
 need(type(decision)is int and all(type(r["available_ms"])is int and r["close_ms"]<r["available_ms"]<decision for r in rows[:i+1]),"FUTURE_RECEIPT")
 need(decision<rows[i]["close_ms"]+DAY,"STALE")
 out={"scope":dict(scope),"decision":decision,"available":max(r["available_ms"] for r in rows[:i+1]),"index":i,"features":{}}
 for k in STATE_FEATURES:
  d=entries[k];v=bank[k][i]
  need(d["timeframe_seconds"]==scope["timeframe_seconds"] and d["product"]==scope["product"],"FEATURE_SCOPE")
  need(v is None or (type(v) is float and math.isfinite(v)),"FEATURE_VALUE")
  m=d.get("identity");need(m==dig({a:v for a,v in d.items() if a!="identity"}),"FEATURE_BIND")
  out["features"][k]={"id":m,"unit":d["unit"],"value":v}
 f={k:v["value"] for k,v in out["features"].items()}
 def sign(v):return None if v is None else 1 if v>0 else -1 if v<0 else 0
 # Overlapping causal states from distinct typed units: signs compare only native zero;
 # ADX threshold fixed comparison constant already declared in R3, not economic calibration.
 out["states"]={"trend_momentum":None if f["sma_rel.10"] is None or f["roc.10"] is None else [sign(f["sma_rel.10"]),sign(f["roc.10"])],
                 "strength_flow":None if f["ta_adx14"] is None or f["ta_cmf20"] is None else [int(f["ta_adx14"]>25),sign(f["ta_cmf20"])]}
 out["unavailable"]={"microstructure":"HOLD_NO_TRADES_DEPTH","derivatives":"HOLD_NO_FUNDING_OI_BASIS","options":"HOLD_NO_OPTION_QUOTES","cross_asset":"HOLD_NO_ALIGNED_PANEL"}
 out["identity"]=dig(out);return out
def candidates(r3,entries,env,bank):
 t=r3.term; b=["term","b",True]
 a={"cash":["term","b",False],"hold":b,"trend":["gt",t("sma_rel.10"),t("ema_rel.10")],"flow":["gt",t("ta_cmf20"),t("threshold.cmf0")]}
 out={}
 for name,expr in a.items():
  cid=r3.identity(expr,entries,env["ast"]["PRIM"])
  vals=r3.eval_series(expr,bank,entries,env)
  out[name]={"id":cid,"expr":expr,"signal":vals}
 need(len(set(x["id"] for x in out.values()))==len(out),"DUPLICATE_CANDIDATE")
 return out
def choose(history,scope,snapshot,plans,prev,arm):
 scope_check(scope); need(snapshot["scope"]==scope and snapshot["identity"]==dig({k:v for k,v in snapshot.items() if k!="identity"}),"STATE_BIND")
 dec=snapshot["decision"];ids={p["id"] for p in plans.values()}; seen=set(); accepted=[]
 # History comes only from the local program below (no generic trust for arbitrary externally supplied feedback).
 for e in history:
  need(type(e["available"]) is int,"FEEDBACK_AVAILABILITY")
  if e["available"]>=dec:continue
  need(e["scope"]==scope and e["id"] in ids and e["identity"]==dig({k:v for k,v in e.items() if k!="identity"}),"FEEDBACK_BIND")
  key=(e["id"],e["origin"])
  need(key not in seen,"DUP_FEEDBACK");seen.add(key)
  need(type(e["state_identity"]) is str and len(e["state_identity"])==64,"STATE_EVIDENCE_ID")
  need(e["origin_decision"]<e["reference"]<e["outcome"]<e["available"],"FEEDBACK_CLOCK")
  need(type(e["net"]) in (int,float) and math.isfinite(e["net"]),"NET")
  accepted.append(e)
 def score(name,model):
  q=plans[name]
  if q["signal"] is None:return None
  rows=[e for e in accepted if e["id"]==q["id"] and (model is None or snapshot["states"][model] is not None and e["states"][model]==snapshot["states"][model])]
  if len(rows)<MIN:return None
  # R3/Faber mature shadow path net includes ordinary actual prior target transitions for each candidate.
  # Penalize proposed route switching separately as conservative current-path increment, not infer profitability.
  return sum(e["net"] for e in rows)/len(rows)-scope["cost"]*abs(int(q["signal"])-int(prev))
 def best(model):
  # Compare same candidate and cash roster with known signal. Cash always permitted.
  scores={n:score(n,model) for n in plans}
  ranked=sorted(((-v,n) for n,v in scores.items() if n!="cash" and plans[n]["signal"] is not None and v is not None and v>0))
  n=ranked[0][1] if ranked else "cash"
  return n,scores
 if arm=="fixed_state":
  s=snapshot["states"]["trend_momentum"]
  # deterministic fixed state family, not L1 hourly; no economic fit
  n="hold" if s==[1,1] else "cash"
  return n,None,[],len(accepted)
 if arm=="no_state":
  n,s=best(None);return n,"unconditional",s,len(accepted)
 need(arm=="adaptive_state","ARM")
 # Autonomous choice among two preset current-state expressions, evidence required for each.
 # Meta-ranking is based on prior mature context-matched candidate feedback only.
 # No forecast or new unknown state label filling.
 options=[]
 for m in MODELS:
  if snapshot["states"][m] is None:continue
  n,s=best(m)
  if n!="cash":options.append((-s[n],m,n,s))
 if not options:return "cash",None,{},len(accepted)
 _,m,n,s=min(options,key=lambda q:(q[0],q[1],q[2]))
 return n,m,s,len(accepted)
def run(r3,sources,desc):
 env,pins=r3.load(sources);entries=r3.catalog(pins,r3.source_descriptors(desc));step=env["economic"]["step"]
 runs=[];control={}
 def check(v,k):
  need(v,k);control[k]=control.get(k,0)+1
 for seed in (2027,2028):
  rows=r3.fixture(seed,85);bank=r3.bank(rows,env,entries);cand=candidates(r3,entries,env,bank)
  history=[];cweights={n:[0.,1.] for n in cand};aweights={a:[0.,1.] for a in ARMS};wealth={a:1. for a in ARMS};prev_targets={a:False for a in ARMS};records=[]
  for i in range(28,83):
   dec=rows[i]["available_ms"]+1
   # Validate prefix at actual decision; earlier R3 bank's full-panel future-invariance checked again at two points only.
   snap=state(bank,entries,rows,i,SCOPE,dec)
   if i in (28,56):
    pref=r3.bank(rows[:i+1],env,entries)
    check(all(pref[k][-1]==bank[k][i] for k in STATE_FEATURES),"prefix_state")
   plans={n:{"id":o["id"],"signal":o["signal"][i]} for n,o in cand.items()}
   need(all(type(q["signal"]) is bool for q in plans.values()),"UNKNOWN_CANDIDATE")
   # All algorithms call same bounded candidate bank, same decision, same feedback availability.
   # We compute the next two-close proxy only after selection. It is strictly unavailable until outcome receipt.
   decision={}
   for arm in ARMS:
    prev=prev_targets[arm] # preceding locked target, never unsettled future inventory
    n,m,s,available=choose(history,SCOPE,snap,plans,prev,arm)
    decision[arm]={"candidate":n,"model":m,"scores":s,"accepted":available,"target":plans[n]["signal"]}
    prev_targets[arm]=plans[n]["signal"]
   check(len({d["accepted"] for d in decision.values()})==1,"equal_mature_budget")
   r=rows[i+2]["close"]/rows[i+1]["close"]-1
   for n,q in plans.items():
    target=[float(q["signal"]),float(not q["signal"])]
    val,turn,cweights[n]=step(target,cweights[n],[r,0.],SCOPE["cost"],first=False)
    e={"scope":dict(SCOPE),"id":q["id"],"origin":i,"origin_decision":dec,"reference":rows[i+1]["close_ms"],"outcome":rows[i+2]["close_ms"],"available":rows[i+2]["available_ms"],"states":snap["states"],"state_identity":snap["identity"],"net":val}
    e["identity"]=dig(e);history.append(e)
   for arm,d in decision.items():
    target=[float(d["target"]),float(not d["target"])]
    val,turn,aweights[arm]=step(target,aweights[arm],[r,0.],SCOPE["cost"],first=False)
    wealth[arm]*=1+val;d.update(net=val,turnover=turn)
   check(all(e["available"]>dec for e in history if e["origin"]==i),"new_feedback_unmatured")
   records.append({"decision":dec,"snapshot":snap,"routes":decision})
  for arm in ARMS:
   val,turn,_=step([0.,1.],aweights[arm],[0.,0.],SCOPE["cost"],first=False);wealth[arm]*=1+val
  runs.append({"seed":seed,"records":records,"candidate_ids":{n:q["id"] for n,q in cand.items()},"terminal_wealth":wealth,"candidate_observations":len(history),"shared_intervals":len(records)})
  # Targeted negative controls after rounds; no same-time, cross-scope, duplicated or hashed spoof feedback.
  import copy
  i=56;dec=rows[i]["available_ms"]+1;snapshot=state(bank,entries,rows,i,SCOPE,dec)
  plans={n:{"id":o["id"],"signal":o["signal"][i]} for n,o in cand.items()}
  past=[e for e in history if e["available"]<dec]
  late=[e for e in history if e["available"]>=dec]
  check(choose(past,SCOPE,snapshot,plans,0,"adaptive_state")==choose(past+late,SCOPE,snapshot,plans,0,"adaptive_state"),"future_feedback_invariance")
  for bad in ([past[0],past[0]],[{**past[0],"scope":{**SCOPE,"timeframe_seconds":3600}}],[{**past[0],"net":1e6}]):
   try:choose(bad,SCOPE,snapshot,plans,0,"adaptive_state")
   except ValueError:check(True,"bad_feedback")
   else:raise ValueError("bad accepted")
  try:state(bank,entries,rows,i,SCOPE,rows[i]["available_ms"])
  except ValueError:check(True,"same_time_rejected")
  else:raise ValueError("same accepted")
  try:state(bank,entries,rows,i,{**SCOPE,"timeframe_seconds":3600},dec)
  except ValueError:check(True,"hourly_rejected")
  else:raise ValueError("scope accepted")
  check(choose([],SCOPE,snapshot,plans,0,"adaptive_state")[0]=="cash","no_evidence_cash")
 return {"schema":"DF_FR_STATE_ROUTER_DAILY_R0","scope":"SYNTHETIC_ONLY_NO_FINANCIAL_INFERENCE","source_pins":pins,"controls":control,"runs":runs,"real_orders":0,"native_worker_runs":0,"real_market_consumers":0,"financial_inference":False,"qualification":"NOT_EVALUATED","prediction":"NOT_IMPLEMENTED"}

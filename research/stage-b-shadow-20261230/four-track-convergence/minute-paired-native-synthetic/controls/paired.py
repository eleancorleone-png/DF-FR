"""Local paired controls for source-bound reference-only shadow decisions.

Pure state transition; caller persists the returned state in its existing
transaction. It does NOT establish source authority or order/fill status.
No exchange, network, credentials, data export, or qualification.
"""
import hashlib,json,math,copy,random
from pathlib import Path

SCHEMA="DF_FR_PAIRED_REFERENCE_V1"
PIN="8a08aee2f557e99db9123348bc79145bcfab5c2c6002e38c5757c64ebdab1697"
ARMS=("adaptive","fixed","static","random","cash")
def initial_metric():
    return {"wealth":1.,"peak":1.,"max_drawdown":0.,"turnover":0.,"risk_sum":0.,"count":0}
def metric_add(a,net,turn,risk):
    a["wealth"]*=1+net;need(finite(a["wealth"]) and a["wealth"]>0,"WEALTH")
    a["peak"]=max(a["peak"],a["wealth"]);a["max_drawdown"]=min(a["max_drawdown"],a["wealth"]/a["peak"]-1)
    a["turnover"]+=turn;a["risk_sum"]+=risk;a["count"]+=1
def metric_summary(a):
    n=a["count"];return {"intervals":n,"net_compounded":a["wealth"]-1 if n else None,"max_period_end_drawdown":a["max_drawdown"] if n else None,"turnover_l1_sum":a["turnover"] if n else None,"mean_target_risk":a["risk_sum"]/n if n else None}
def need(ok,why):
    if not ok: raise ValueError(why)
def canon(x): return json.dumps(x,sort_keys=True,separators=(",",":"),allow_nan=False).encode()
def digest(x): return hashlib.sha256(canon(x)).hexdigest()
def finite(x): return type(x) in (float,int) and math.isfinite(x)
def step_loader(path):
    # Exact shared economic function; no alternative cost model.
    raw=Path(path).read_bytes()
    need(hashlib.sha256(raw).hexdigest()==PIN,"ECON_PIN")
    env={};exec(compile(raw,"pinned_faber_economic","exec"),env)
    return env["step"]
def new(scope,fee,risk_cap,seed):
    need(type(scope)is dict and set(scope)=={"source","session","cadence_seconds","product","evidence"},"SCOPE")
    need(all(type(scope[k])is str and scope[k] for k in ("source","session","product")),"SCOPE_ID")
    need(type(scope["cadence_seconds"])is int and scope["cadence_seconds"]>=60,"CADENCE")
    need(scope["evidence"] in ("SYNTHETIC_ONLY","REFERENCE_ONLY"),"EVIDENCE")
    need(finite(fee) and 0<=fee<0.5 and finite(risk_cap) and 0<risk_cap<=1,"RISK_COST")
    need(type(seed)is int,"SEED")
    return {"schema":SCHEMA,"scope":copy.deepcopy(scope),"fee":fee,"cap":risk_cap,"seed":seed,
        "fixed_id":None,"last_locked":None,"last_settled":None,"pending":{},
        "arms":{k:{"weights":[0.,1.],**initial_metric(),"complete":True} for k in ARMS},
        "closed_count":0,"joint":{k:initial_metric() for k in ARMS},"pairwise":{k:{"adaptive":initial_metric(),k:initial_metric()} for k in ARMS if k!="adaptive"},"source_authority":"EXTERNAL_CALLER_REQUIRED","qualification":"NOT_EVALUATED"}
def _verify(s):
    need(s["schema"]==SCHEMA and set(s["arms"])==set(ARMS),"STATE")
    need(s["qualification"]=="NOT_EVALUATED","QUALIFICATION")
def prepare_lock(s,d):
    # Caller must provide already validated source scope, immutable upstream ID,
    # and later actual pre-outcome commit witness. This pure function cannot invent it.
    _verify(s)
    need(set(d)=={"scope","origin","lock_id","target","plans","fee","cap"},"LOCK_FIELDS")
    need(d["scope"]==s["scope"] and d["fee"]==s["fee"] and d["cap"]==s["cap"],"LOCK_SCOPE_COST_RISK")
    i=d["origin"]
    need(type(i)is int and i>=0,"LOCK_CLOCK")
    need(type(d["lock_id"])is str and len(d["lock_id"])==64 and all(c in "0123456789abcdef" for c in d["lock_id"]),"LOCK_ID")
    need(s["last_locked"] is None or i==s["last_locked"]+1,"LOCK_SEQUENCE")
    need(str(i) not in s["pending"],"DUP_LOCK")
    need(d["target"] in (False,True) and type(d["target"])is bool,"ROUTE_TARGET")
    plans=d["plans"]
    need(type(plans)is dict and all(type(k)is str and len(k)==64 and all(c in "0123456789abcdef" for c in k) and (v is None or type(v)is bool) for k,v in plans.items()),"PLANS")
    # Random and fixed pick only among candidate identities known before outcome.
    # Fixed is pre-declared first sorted known candidate at first admitted lock,
    # remains unchanged; missing later is unknown and breaks its return path.
    # Random draws uniformly from ordered known candidates + independent cash arm.
    valid=sorted(k for k,v in plans.items() if v is not None)
    t=copy.deepcopy(s)
    if t["last_locked"] is None and valid:t["fixed_id"]=valid[0]
    rng=random.Random(digest({"seed":s["seed"],"scope":s["scope"],"origin":i}))
    choice=rng.choice([None]+valid)
    cap=s["cap"]
    fixed=plans.get(t["fixed_id"])
    targets={"adaptive":cap if d["target"] else 0.,
      "fixed":None if fixed is None else (cap if fixed else 0.),
      "static":cap,"random":0. if choice is None or not plans[choice] else cap,"cash":0.}
    p={"origin":i,"lock_id":d["lock_id"],"commit_mono_ns":None,"first_next_receive_mono_ns":None,"targets":targets,
       "random_id":choice,"fixed_id":t["fixed_id"],"scope":copy.deepcopy(s["scope"])}
    t["pending"][str(i)]=p;t["last_locked"]=i
    return t,copy.deepcopy(p)
def witness_lock(s,origin,lock_id,witness_mono_ns,first_next_receive_mono_ns):
    _verify(s);need(type(origin)is int and str(origin) in s["pending"],"WITNESS_ORIGIN")
    p=s["pending"][str(origin)]
    need(p["lock_id"]==lock_id and p["commit_mono_ns"] is None,"WITNESS_BIND")
    need(type(witness_mono_ns)is int and type(first_next_receive_mono_ns)is int and 0<witness_mono_ns<first_next_receive_mono_ns,"WITNESS_CLOCK")
    t=copy.deepcopy(s);z=t["pending"][str(origin)];z["commit_mono_ns"]=witness_mono_ns;z["first_next_receive_mono_ns"]=first_next_receive_mono_ns
    return t,copy.deepcopy(z)
def lock(s,d):
    # Convenience only where existing upstream lock is already actually witnessed.
    need(s["scope"]["evidence"]=="SYNTHETIC_ONLY" and "commit_mono_ns" in d,"SYNTHETIC_ALREADY_WITNESSED_ONLY")
    m=d["commit_mono_ns"];need(type(m)is int and m>0,"LOCK_CLOCK")
    t,z=prepare_lock(s,{k:v for k,v in d.items() if k!="commit_mono_ns"})
    t["pending"][str(d["origin"])]["commit_mono_ns"]=m;z["commit_mono_ns"]=m
    return t,z
def settle(s,o,step):
    _verify(s)
    need(set(o)=={"scope","origin","lock_id","start","end","start_receive_mono_ns","end_receive_mono_ns","mature_mono_ns","movement","adaptive_net","adaptive_turn","fee","cap"},"OUTCOME_FIELDS")
    need(o["scope"]==s["scope"] and o["fee"]==s["fee"] and o["cap"]==s["cap"],"OUTCOME_SCOPE_COST_RISK")
    i=o["origin"];need(type(i)is int and str(i) in s["pending"] and i==min(map(int,s["pending"])),"SETTLE_SEQUENCE")
    need(s["last_settled"] is None or i==s["last_settled"]+1,"SETTLE_GAP")
    p=s["pending"][str(i)]
    need(o["lock_id"]==p["lock_id"] and o["start"]==i+1 and o["end"]==i+2,"OUTCOME_BIND")
    clocks=(o["start_receive_mono_ns"],o["end_receive_mono_ns"],o["mature_mono_ns"])
    need(p["commit_mono_ns"] is not None and all(type(x)is int for x in clocks) and p["commit_mono_ns"]<clocks[0]<clocks[1]<clocks[2] and (p["first_next_receive_mono_ns"] is None or p["first_next_receive_mono_ns"]==clocks[0]),"OUTCOME_CLOCK")
    need(all(finite(o[k]) for k in ("movement","adaptive_net","adaptive_turn")) and o["movement"]>-1,"OUTCOME_VALUE")
    t=copy.deepcopy(s);row={"origin":i,"lock_id":p["lock_id"],"arms":{},"scope":s["scope"]}
    for k in ARMS:
        a=t["arms"][k];target=p["targets"][k]
        if not a["complete"] or target is None:
            a["complete"]=False;row["arms"][k]=None;continue
        net,turn,w=step([target,1-target],a["weights"],[o["movement"],0.],s["fee"],first=False)
        need(all(finite(x) for x in [net,turn,*w]) and net>-1 and 0<=turn<=2+1e-12,"ECON_DOMAIN")
        if k=="adaptive":
            need(math.isclose(net,o["adaptive_net"],rel_tol=1e-10,abs_tol=1e-12) and math.isclose(turn,o["adaptive_turn"],rel_tol=1e-10,abs_tol=1e-12),"ADAPTIVE_PARITY")
        metric_add(a,net,turn,target);a["weights"]=list(w)
        row["arms"][k]={"net":net,"turn":turn,"target":target,"wealth":a["wealth"]}
    row["all_paired"]=all(row["arms"][k] is not None for k in ARMS)
    if row["all_paired"] and t["joint"]["adaptive"]["count"]==t["closed_count"]:
        for k,v in row["arms"].items():metric_add(t["joint"][k],v["net"],v["turn"],v["target"])
    for k,m in t["pairwise"].items():
        if row["arms"]["adaptive"] is not None and row["arms"][k] is not None and m["adaptive"]["count"]==t["closed_count"]:
            for z in ("adaptive",k):
                v=row["arms"][z];metric_add(m[z],v["net"],v["turn"],v["target"])
    t["closed_count"]+=1;del t["pending"][str(i)];t["last_settled"]=i
    return t,copy.deepcopy(row)
def report(s):
    _verify(s)
    # Matched complete contiguous prefix only. Never average unmatched candidate
    # lifetimes, cost arms or market sessions. No annualization or claim of skill.
    n=s["joint"]["adaptive"]["count"]
    arms={k:metric_summary(v) for k,v in s["joint"].items()}
    pairwise={}
    for k,m in s["pairwise"].items():
        q={z:metric_summary(v) for z,v in m.items()}
        count=q["adaptive"]["intervals"]
        pairwise[k]={"paired_prefix":count,"arms":q,"adaptive_minus_control_compounded":q["adaptive"]["net_compounded"]-q[k]["net_compounded"] if count else None}
    return {"scope":copy.deepcopy(s["scope"]),"fee":s["fee"],"cap":s["cap"],
       "closed_decisions":s["closed_count"],"all_arm_paired_prefix":n,
       "unpaired_tail":s["closed_count"]-n,"pending":len(s["pending"]),"arms":arms,"pairwise":pairwise,
       "adaptive_minus_control_compounded":{k:(arms["adaptive"]["net_compounded"]-arms[k]["net_compounded"] if n else None) for k in ARMS if k!="adaptive"},
       "admission":"REFERENCE_ONLY_NO_FILLS_NO_QUALIFICATION","interpretation":"DESCRIPTIVE_NO_ECONOMIC_EFFECT_ESTABLISHED"}
def technical(s):
    # Only fixed-schema counters. Keep economic values, private IDs and scope local.
    r=report(s)
    return {"status":"PAIRED_REFERENCE_RECEIPTS_ONLY","arm_count":len(ARMS),
      "closed_decisions":r["closed_decisions"],"all_arm_paired_prefix":r["all_arm_paired_prefix"],
      "unpaired_tail":r["unpaired_tail"],"pending":r["pending"],
      "actual_market_requests":0,"actual_fills":0,"economic_values_output":0,
      "raw_market_values_output":0,"formal_qualification":"NOT_EVALUATED"}

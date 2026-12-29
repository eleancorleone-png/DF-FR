"""Synthetic contract exercise, not market evidence. No raw data/network."""
import json,hashlib,math,sys
from pathlib import Path
from fractions import Fraction as Q
ROOT=Path(__file__).resolve().parent
DESIGN_HASH="34554367f9b2d2ad1deabd2ffb82803e3238d43efec4b25128d3783ebaa0045b"
CANDIDATE=Path.home()/"df-fr-ket-reviewed-pair-20261229-private/candidate/src"
def sha(x):return hashlib.sha256(x).hexdigest()
assert sha((ROOT/"design.json").read_bytes())==DESIGN_HASH
design=json.loads((ROOT/"design.json").read_bytes())
assert sha((CANDIDATE/"df_fr_runtime/faber_kernel.py").read_bytes())==design["kernel_sha256"]
sys.path.insert(0,str(CANDIDATE))
from df_fr_runtime.faber_kernel import step
def h(x):return sha(json.dumps(x,sort_keys=True,separators=(",",":")).encode())
def make(policy,phase,strength):return {"scope":design["scope"],"design_sha256":DESIGN_HASH,"policy":policy,"condition":phase,"risk_fraction":strength,"parent_sha256":None}
parent=make("PARENT","ALL",1)
cash=make("CASH","ALL",0)
def child(state,strength):
    return {**make("CHILD",state,strength),"parent_sha256":h(parent)}
# The artificial development fixtures intentionally show a bad global parent
# with one favorable domain. State is an explicit pre-period synthetic label,
# not inferred from that period's return. No independent market facts.
dev=[("A",150),("B",-220),("A",180),("B",-250),("A",130),("B",-210),("A",190),("B",-240),("A",160),("B",-260),("A",200),("B",-230)]
def score(c,rows,bp):
    wealth=1.; prev=[0.,1.]; exact=Q(1); ex=[Q(0),Q(1)]; result=[]
    for state,tick in rows:
        strength=Q(str(c["risk_fraction"]))
        w=[strength if c["condition"] in ("ALL",state) else Q(0),Q(0)]
        w[1]=1-w[0]
        r=[Q(tick,10000),Q(0)]
        n,z,d=step(list(map(float,w)),prev,list(map(float,r)),bp/10000,False)
        g=sum(a*b for a,b in zip(w,r)); et=sum(abs(a-b) for a,b in zip(w,ex))
        en=(1-Q(bp,10000)*et)*(1+g)-1; ex=[a*(1+b)/(1+g) for a,b in zip(w,r)]
        exact*=1+en;wealth*=1+n
        assert math.isclose(n,float(en),abs_tol=1e-12) and math.isclose(z,float(et),abs_tol=1e-12) and all(math.isclose(a,float(b),abs_tol=1e-12) for a,b in zip(d,ex)) and math.isclose(wealth,float(exact),abs_tol=1e-12)
        result.append({"state":state,"net":n,"turn":z,"gross":float(g),"wealth":wealth})
        prev=d
    return {"log_wealth":math.log(wealth),"path":result,"wealth":wealth,"actual_kernel_oracle_checks":5*len(rows)}
def evaluate(c,rows):return {str(bp):score(c,rows,bp) for bp in design["fee_bp"]}
# Parent path already paid evaluation budget. Extract development-only
# realized state contribution; no additional candidate scoring or future input.
p=evaluate(parent,dev);q=evaluate(cash,dev)
state_margin={s:sum(math.log1p(r["net"]) for r in p["25"]["path"] if r["state"]==s) for s in design["conditions"]}
active=sorted(state_margin,key=lambda s:(-state_margin[s],s))[0]
arms={"targeted":[parent,cash,child(active,.5),child(active,1)],"blind":[parent,cash,child("B",.5),child("B",1)]}
cache={h(parent):p,h(cash):q}; results={}; nominees={}; never=[]
for arm,candidates in arms.items():
    assert len({h(c) for c in candidates})==4
    for c in candidates:
        if h(c) not in cache:cache[h(c)]=evaluate(c,dev)
    nominee=sorted(candidates,key=lambda c:(-cache[h(c)]["25"]["log_wealth"],h(c)))[0]
    nominees[arm]=nominee
    results[arm]={"candidate_ids":[h(c) for c in candidates],"effective_candidate_budget":4,"dev_metrics":[{"id":h(c),"scores":{bp:x["log_wealth"] for bp,x in cache[h(c)].items()}} for c in candidates],"nominee_sha256":h(nominee)}
# Freeze candidates, parent/child identities and selection before constructing
# the next synthetic segment. This one process is not a custody proof.
lock={"design_sha256":DESIGN_HASH,"dev_fixture_sha256":h(dev),"parent":{"id":h(parent),"retention":"RESEARCH_RETAINED","qualification":"NOT_EVALUATED"},"state_margin_from_existing_parent_path":state_margin,"arm_candidates":arms,"nominees":nominees,"qualification":"NOT_EVALUATED"}
with (ROOT/"pre_eval_lock.json").open("x") as f:json.dump(lock,f,sort_keys=True,indent=2);f.write("\n")
lock_digest=sha((ROOT/"pre_eval_lock.json").read_bytes())
# Artificial independent segment created after child locks, not statistically independent
# financial data; deliberate conflicting returns test that failure can be retained.
evaluation=[("B",100),("A",-80),("B",160),("A",-30),("B",110),("A",-100),("A",-50),("B",130),("A",-120),("B",90),("A",-60),("B",140)]
assert h(evaluation)!=h(dev)
eval_cache={}
for arm,nominee in nominees.items():
    slots=[parent,cash,nominee]
    for c in slots:
        if h(c) not in eval_cache:eval_cache[h(c)]=evaluate(c,evaluation)
    results[arm]["evaluation_slots"]=[h(c) for c in slots]
    results[arm]["evaluation_unique_candidates"]=len({h(c) for c in slots})
    results[arm]["evaluation_metrics"]=[{"id":h(c),"scores":{bp:x["log_wealth"] for bp,x in eval_cache[h(c)].items()}} for c in slots]
receipt={"scope":design["scope"],"status":"ARTIFICIAL_CULTIVATION_CONTRACT_ONLY","design_sha256":DESIGN_HASH,"pre_eval_lock_sha256":lock_digest,"engine_kernel_sha256":design["kernel_sha256"],"development_unique_evaluations":len(cache),"development_effective_budget_per_arm":4,"evaluation_unique_evaluations":len(eval_cache),"economic_kernel_oracle_field_checks":sum(x["actual_kernel_oracle_checks"] for v in [*cache.values(),*eval_cache.values()] for x in v.values()),"parent_net_dev_negative":p["25"]["log_wealth"]<0,"parent_research_retained":True,"results":results,"synthetic_evaluation_fixture_sha256":h(evaluation),"stage_a_access":False,"real_orders":0,"formal_qualification":"NOT_EVALUATED","independent_financial_evidence":"HOLD_NO_NEW_DATA","worker_taskstore_connected":False}
with (ROOT/"receipt.json").open("x") as f:json.dump(receipt,f,sort_keys=True,indent=2);f.write("\n")
print(json.dumps({k:v for k,v in receipt.items() if k not in ("results",)},sort_keys=True))


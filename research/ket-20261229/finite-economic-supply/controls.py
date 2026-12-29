"""One artificial full development; fallback is cached prefix-only control."""
import json,hashlib,copy,sys
from pathlib import Path
from unittest.mock import patch
from df_fr_runtime import monthly_declared as M
import finite_supply as S
ROOT=Path(__file__).resolve().parent
assert hashlib.sha256((ROOT/"finite_supply.py").read_bytes()).hexdigest()=="b7bf5b75e6d9ea38c9085f827b1a8ad29f6e96bf0fb3a34cb305cb34452ae789"
assert hashlib.sha256((ROOT/"fixture.json").read_bytes()).hexdigest()=="c0fccecd9aba956eaa1f6e47f9f594d744c39beae68e595b8fd77c1abe3e0721"
f=json.loads((ROOT/"fixture.json").read_bytes())
checks=[]
def check(label,b):assert b,label;checks.append(label)
actual=M._actual;exact=M._exact;ca={};ce={}
def key(w,t,b):return (tuple(tuple(x) for x in w),tuple(tuple(x) for x in t),b)
def aa(w,t,b):
    v=actual(w,t,b);ca[key(w,t,b)]=v;return v
def ee(w,t,b):
    v=exact(w,t,b);ce[key(w,t,b)]=v;return v
with patch.object(M,"_actual",aa),patch.object(M,"_exact",ee):
    p,r=S.supply(f["review"],f["review_sha256"],f["context"],f["panel"])
check("exact_two_common_prefix",len(ca)==len(ce)==2 and r["shared_prefix"]["actual_month_steps"]==4)
check("review_context_pin",r["review_sha256"]==f["review_sha256"] and r["context_sha256"]==M.digest(f["context"]))
check("profile_digest",r["profile_sha256"]==M.digest(p))
check("four_arms",len(p["arms"])==4)
check("same_risk_plus_cash_budget",all(v["candidate_ids"]==v["unique_target_paths"]==4 and v["logical_candidate_month_steps"]==48 for v in r["declared_budgets"].values()))
check("matched_soft_prior",r["knowledge_supply"]=="MATCHED_SOFT_OFFER" and r["supplied_labels"]["KNOWLEDGE_SUPPLY"]==["C","AC","BC"])
check("one_child",len(r["lineage"])==1)
by={c["id"]:c for c in p["candidates"]}
for c,v in r["lineage"].items():
    check("parent_bound",by[c]["body"]["role"]=="CHILD" and by[c]["body"]["parent_id"]==v["parent_id"] and by[v["parent_id"]]["body"]["role"]=="BASELINE")
    check("lineage_before_child",list(by).index(v["parent_id"])<list(by).index(c))
check("explicit_cash_shared",len(p["observation_policy"]["reference_ids"])==1 and all(p["observation_policy"]["reference_ids"][0] in a["candidate_ids"] for a in p["arms"]))
check("no_observation_panel",p["panel"]["months"]==p["context"]["development_months"] and max(p["panel"]["months"])<min(p["context"]["observation_months"]))
# Only one full M.calculate, which includes its own existing independent exact oracle.
res=M.calculate(p);cash=p["observation_policy"]["reference_ids"][0]
check("M_complete_dev",res["status"]=="DEVELOPMENT_RESEARCH_ONLY")
check("equivalent_target_budget",res["behavioral_budget_equal"] and set(res["arm_behavioral_path_counts"].values())=={4})
check("physical_dedupe",res["unique_economic_paths"]==r["physical_final_unique_target_paths"] and res["economics_evaluations"]==2*res["unique_economic_paths"])
check("cash_selected_all",all(x["winner_id"]==cash for x in res["lock"]["selection_evidence"]))
check("cash_explicit_positive",next(x for x in res["results"] if x["candidate_id"]==cash)["metrics"]["25"]["net_log"]>0)
check("negative_risk_retained",all(x["metrics"]["25"]["net_log"]<0 for x in res["results"] if x["candidate_id"]!=cash))
check("risk_outer_initial_l1_two",all(x["metrics"]["25"]["gross_l1"]>=2-1e-12 for x in res["results"] if x["candidate_id"]!=cash))
check("no_formal_or_obs",res["formal_qualification"]=="NOT_EVALUATED" and res["observation_status"]=="UNKNOWN_UNOBSERVED" and not res["real_orders"])
# Scope-mismatch control uses previously computed exact same prefix outputs, NOT a second score run.
q=copy.deepcopy(f["review"]);q["knowledge"]["scope_sha256"]="f"*64
with patch.object(M,"_actual",lambda w,t,b:ca[key(w,t,b)]),patch.object(M,"_exact",lambda w,t,b:ce[key(w,t,b)]):
    alt,ar=S.supply(q,M.digest(q),f["context"],f["panel"])
check("knowledge_scope_neutral_fallback",ar["knowledge_supply"]=="NEUTRAL_COMMON_OFFER" and ar["supplied_labels"]["KNOWLEDGE_SUPPLY"]==ar["common_labels"])
def reject(name,q,h):
    try:S.supply(q,h,f["context"],f["panel"])
    except ValueError:checks.append(name)
    else:raise AssertionError(name)
reject("wrong_review_pin",f["review"],"f"*64)
q=copy.deepcopy(f["review"]);q["grammar"][1]["weights"]=q["grammar"][0]["weights"]
reject("duplicate_structural_grammar_rejected",q,M.digest(q))
out={"status":"PASS_SYNTHETIC_SUPPLY_INTERFACE_ONLY","checks":checks,"passed":len(checks),"fail":0,"full_development_M_calculate_calls":1,"new_prefix_actual_calls":2,"new_prefix_exact_calls":2,"fallback_cached_prefix_replay":True,"worker_db":False,"observation_values":0,"real_GET":0,
    "review_sha256":f["review_sha256"],"profile_sha256":M.digest(p),"declared_module_sha256":S.MODULE_SHA,
    "generator_receipt":r,"profile":p,"M_result":res}
with (ROOT/"result.json").open("x") as file:json.dump(out,file,sort_keys=True,indent=2);file.write("\n")
print(json.dumps({k:v for k,v in out.items() if k not in ("profile","generator_receipt","M_result")},sort_keys=True))

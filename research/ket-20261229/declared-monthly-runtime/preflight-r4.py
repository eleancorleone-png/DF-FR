"""Prepare a fixed artificial interface control; no scoring, Worker or actual market read."""
import copy,hashlib,json,sys
from pathlib import Path
from df_fr_runtime import monthly_declared as M,research_catalog as C,batch_worker as B, contract
from df_fr_runtime.contract import canonical,digest
root=Path(sys.argv[1])
root.mkdir(mode=0o700,exist_ok=False)
def save(n,obj):
 b=canonical(obj)
 with (root/n).open("xb") as f:f.write(b)
 return hashlib.sha256(b).hexdigest()
def mk_context(dev,obs,sleeves):
 return {"source":{"dataset_id":"SYNTHETIC_DECLARED_INTERFACE","source_contract_sha256":"1"*64,"license_evidence_sha256":"2"*64,"review_evidence_sha256":"3"*64,"data_mode":"SYNTHETIC_ONLY","sleeves":sleeves,"cash_sleeve":sleeves[-1],"return_unit":M.RETURN_UNIT},"development_months":dev,"observation_months":obs,"fee_bp":[0,25],"primary_fee_bp":25,"cost_unit":M.COST_UNIT,"initial_state":"RESET_TO_EXPLICIT_CASH_PER_SEGMENT","kernel_sha256":M.KERNEL_SHA,"information_clock":"PRECEDING_MONTH_LABEL_NOT_AVAILABILITY"}
def pack(v):
 d=[];ix=[]
 for w in v:
  if w not in d:d.append(w)
  ix.append(d.index(w))
 return {"dictionary":d,"indices":ix}
def mk_candidate(role,parent,tag,ctx,dev,obs):
 b={"mechanism_sha256":digest([role,parent,tag]),"role":role,"parent_id":parent,"development_targets":pack(dev),"observation_targets":pack(obs)}
 return {"id":M.candidate_id(b,ctx),"body":b}
def mk_panel(ctx,phase,ticks,raw):
 return {"source_contract_sha256":ctx["source"]["source_contract_sha256"],"raw_capture_sha256":raw*64,"availability":"SYNTHETIC_LOGICAL_CLOCK_ONLY","months":ctx[phase+"_months"],"ticks":ticks}
def review(p):
 m,b=M.metadata(p);v=p["research_id"] if p["role"]=="development" else p["lock"]["research_id"]
 return {"experiment_id":v+("_DEV" if p["role"]=="development" else "_OBS"),"family":M.FAMILY,"scope":M.SCOPE,"seed":0,"seed_version":M.SEED_VERSION,"budget_version":M.BUDGET_VERSION,"budget":b,"parameters":m}
def manifest(p,release):
 return {"schema":C.CAT_SCHEMA_V2,"release":release,"scope":C.CAT_SCOPE_V2,"profiles":[review(p)]}
ctx=mk_context([203001,203002,203003,203004],[203005,203006,203007],["SYNTHETIC.RISK","SYNTHETIC.CASH"])
base=mk_candidate("BASELINE",None,"base",ctx,[["1/1","0/1"]]*4,[["1/1","0/1"]]*3)
cash=mk_candidate("CASH_REFERENCE",None,"cash",ctx,[["0/1","1/1"]]*4,[["0/1","1/1"]]*3)
duplicate=mk_candidate("CHILD",base["id"],"same_dev_different_observation",ctx,[["1/1","0/1"]]*4,[["1/2","1/2"]]*3)
half=mk_candidate("CHILD",base["id"],"half",ctx,[["1/2","1/2"]]*4,[["1/2","1/2"]]*3)
dev={"family":M.FAMILY,"role":"development","research_id":"DECLARED_INTERFACE_A","context":ctx,"panel":mk_panel(ctx,"development",[[400,10],[-100,10],[250,10],[-50,10]],"4"),"candidates":[base,cash,duplicate,half],
"arms":[{"name":"duplicate_arm","candidate_ids":[base["id"],cash["id"],duplicate["id"]]},{"name":"diverse_arm","candidate_ids":[base["id"],cash["id"],half["id"]]}],
"observation_policy":{"mode":"PER_ARM_MAX_PRIMARY_NET_LOG_12DP","ids":[],"reference_ids":[cash["id"]]}}
opanel=mk_panel(ctx,"observation",[[-250,10],[150,10],[-100,10]],"5")
M.validate_dev(dev);mp=manifest(dev,"1.0.1");C.manifest(mp);spec_obj=C.data_obj_for(mp,mp["profiles"][0],dev);spec=contract.parse(canonical(spec_obj))
assert spec.source_sha256==spec.plan()["source_sha256"]==ctx["source"]["source_contract_sha256"] and B.dependency(spec) is None
assert mp["profiles"][0]["budget"]=={"candidates":4,"unique_paths":3,"months":4,"fee_points":2,"economics_evaluations":6}
for f in (C.FAMILY,C.MINI_FAMILY,C.FB.FAMILY,C.FC.FAMILY,M.FAMILY):C.verify_family(f)
negative=[]
def setv(x,path,v):
 for k in path[:-1]:x=x[k]
 x[path[-1]]=v
def reject(name,data,path,v,fn):
 x=copy.deepcopy(data);setv(x,path,v)
 try:fn(x)
 except (ValueError,TypeError,KeyError,ArithmeticError):negative.append(name)
 else:raise AssertionError(name)
for name,path,v in (
 ("overlap_clock",["context","observation_months"],[203004,203005]),
 ("future_values_in_DEV",["observation_panel"],opanel),
 ("mismatched_source",["panel","source_contract_sha256"],"8"*64),
 ("wrong_units",["context","source","return_unit"],"FUTURES_EXCESS_RETURN"),
 ("wrong_availability",["panel","availability"],"INDEPENDENT_OOS"),
 ("missing_cash",["panel","ticks",0],[10]),
 ("missing_value",["panel","ticks",0,0],-9999),
 ("off_grid_cost",["context","primary_fee_bp"],10),
 ("wrong_index",["candidates",0,"body","development_targets","indices",0],1),
 ("leveraged_weight",["candidates",0,"body","development_targets","dictionary",0],["1/1","1/1"]),
 ("false_parent",["candidates",2,"body","parent_id"],"a"*64),
 ("duplicate_candidate",["candidates",2],base),
 ("unequal_declared_budget",["arms",0,"candidate_ids"],[base["id"]]),
 ("posthoc_ids_under_economic_policy",["observation_policy","ids"],[base["id"]]),
 ("missing_cash_reference",["observation_policy","reference_ids"],[])):
 reject(name,dev,path,v,M.validate)
reject("reviewed_capture_wrong_digest",mp["profiles"][0],["parameters","capture_sha256"],"9"*64,lambda p:M.match_review(p,dev))
reject("reviewed_capture_wrong_budget",mp["profiles"][0],["budget","unique_paths"],4,lambda p:M.match_review(p,dev))
# Separate predeclared control: no scores needed to obtain a lock, no DB claim.
pred=copy.deepcopy(dev);pred["observation_policy"]={"mode":"PREDECLARED_IDS_NOT_OUTCOME_SELECTION","ids":[base["id"]],"reference_ids":[]}
lock=M.lock_from_dev(pred,[])
obs={"family":M.FAMILY,"role":"observation","parent":{"task_key":digest(["DECLARED_INTERFACE_A_DEV","B","catalog-declared_interface_a_dev"]),"spec_sha256":"b"*64,"receipt_sha256":"c"*64,"result_sha256":"d"*64,"generation":1},"lock":lock,"lock_sha256":digest(lock),"panel":opanel}
M.validate_obs(obs)
for name,path,v in (
 ("changed_cost",["lock","context","fee_bp"],[0,50]),
 ("wrong_observation_month",["panel","months"],[203001,203002,203003]),
 ("wrong_observation_source",["panel","source_contract_sha256"],"9"*64),
 ("changed_locked_candidate",["lock","observation_candidates",0,"body","observation_targets","dictionary",0],["0/1","1/1"]),
 ("false_independence",["lock","independent_financial_evidence"],"VERIFIED_OOS")):
 reject(name,obs,path,v,M.validate)
# Size proof only. 516 developed months x six risk + explicit cash, no computation.
def months(y,m,n):return [(y+(m-1+i)//12)*100+(m-1+i)%12+1 for i in range(n)]
bigctx=mk_context(months(1970,1,516),months(2013,1,12),["R"+str(i) for i in range(6)]+["CASH"])
risk=["1/6"]*6+["0/1"];cashw=["0/1"]*6+["1/1"];big=[]
for j in range(12):
 ds=[risk if (i+j)%13<6 else cashw for i in range(516)];os=[risk if (i+j)%13<6 else cashw for i in range(12)]
 big.append(mk_candidate("BASELINE",None,str(j),bigctx,ds,os))
large={"family":M.FAMILY,"role":"development","research_id":"DECLARED_SIZE_CONTROL","context":bigctx,"panel":mk_panel(bigctx,"development",[[((i*37+j*101)%8000)-4000 for j in range(7)] for i in range(516)],"6"),"candidates":big,"arms":[{"name":"size","candidate_ids":[x["id"] for x in big]}],"observation_policy":{"mode":"PREDECLARED_IDS_NOT_OUTCOME_SELECTION","ids":[big[0]["id"]],"reference_ids":[]}}
large_manifest=manifest(large,"1.0.2");obj=C.data_obj_for(large_manifest,large_manifest["profiles"][0],large)
size={"months_development":516,"risk_sleeves":6,"explicit_cash_sleeves":1,"structural_candidates":12,"metadata_manifest_bytes":len(canonical(large_manifest)),"private_capture_bytes":len(canonical(large)),"TaskStore_envelope_bytes":len(canonical(obj)),"scores_executed":0}
assert size["metadata_manifest_bytes"]<=C.MAX_CATALOG_BYTES and size["TaskStore_envelope_bytes"]<=contract.LIMIT_BYTES
r={"status":"PRE_RUN_INTERFACE_CONTROLS_ONLY","negative_controls":negative,"negative_count":len(negative),"dev_data_sha256":save("development.json",dev),"dev_manifest_sha256":save("development-catalog.json",mp),"observation_panel_sha256":save("observation-panel.json",opanel),"spec_sha256":spec.spec_sha256,"metadata_budget":mp["profiles"][0]["budget"],"size_control":size,"old_catalog_families_pinned":True,"stdlib_dependency_pass":True,"actual_economic_scores":0,"actual_worker_runs":0,"real_market_reads":0,"frozen_reads":0,"formal_qualification":"NOT_EVALUATED"}
print(json.dumps({"receipt":r,"receipt_sha256":save("preflight-receipt.json",r)}))

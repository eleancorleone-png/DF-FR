from types import SimpleNamespace
from copy import deepcopy
def fixture(nscore,neleg,nom):
    ids=[format(i+1,"064x") for i in range(nscore)]
    rows=[{"candidate_id":x,"metric_status":"STORED_RECEIPT_ONLY","ranking":{"eligible":i<neleg}} for i,x in enumerate(ids)]
    noms={k:None if j is None else ids[j] for k,j in zip(("D","P"),nom)}
    f={"status":"OBSERVED_VERIFIED_PREPARE_RECEIPT_ONLY","rows":rows,"eligible_research_only":neleg,"nominations":noms}
    scenes={n:[[i]] for i,n in enumerate((CAL,*TEST))}
    panel=[]
    for cid in dict.fromkeys(x for x in noms.values() if x):
        for n in (CAL,*TEST):
            case={"scene":n,"candidate":cid,"rows_sha":digest(scenes[n]),"signal_sha":digest([False])}
            case["case_id"]=digest(case)
            panel.append(case)
    return f,{"status":"PREPARED_SYNTHETIC_RANK_ONLY","nominations":noms,"scenes":scenes,"panel":panel}
checks={}
def ck(name,cond):
    checks[name]=bool(cond)
    if not cond:raise AssertionError(name)
f,r=fixture(5,3,(0,0)); v=typed_label_coverage(f,r)
ck("same_nominee_dedup",v["unique_nominees"]==1 and v["selected_test_paths"]==2 and v["calibration_paths"]==1)
ck("partial_scored",v["scored_scope"]=={"candidates":5,"complete_independent_fast_paths":1,"without_independent_fast_paths":4,"coverage":"PARTIAL"})
ck("partial_eligible",v["eligible_scope"]["without_independent_fast_paths"]==2 and v["eligible_scope"]["coverage"]=="PARTIAL")
ck("unknown_economic",v["economic_opportunity"]=="UNKNOWN" and v["native_outcome_coverage"]=="UNKNOWN_PARENT_ONLY")
f2,r2=fixture(2,2,(0,1));v2=typed_label_coverage(f2,r2)
ck("full_eligible_and_scored_not_economic",v2["eligible_scope"]["coverage"]==v2["scored_scope"]["coverage"]=="COMPLETE" and v2["economic_opportunity"]=="UNKNOWN")
f3,r3=fixture(3,0,(None,None));v3=typed_label_coverage(f3,r3)
ck("cash_no_test",v3["scored_scope"]["coverage"]=="NONE" and v3["eligible_scope"]["coverage"]=="EMPTY" and v3["unique_nominees"]==0)
f4,r4=fixture(3,1,(0,0));v4=typed_label_coverage(f4,r4)
ck("complete_eligible_partial_scored",v4["eligible_scope"]["coverage"]=="COMPLETE" and v4["scored_scope"]["coverage"]=="PARTIAL")
x=deepcopy(r);x["panel"].pop()
ck("missing_path",typed_label_coverage(f,x)["reason"]=="MISSING_SELECTED_PATH")
x=deepcopy(r);x["panel"].append(x["panel"][0])
ck("duplicate_path",typed_label_coverage(f,x)["reason"]=="DUPLICATE_PATH")
x=deepcopy(r);x["panel"][0]["candidate"]=f["rows"][2]["candidate_id"]
ck("nonselected_path",typed_label_coverage(f,x)["reason"]=="PANEL_NOT_SELECTED_OR_SCOPE")
x=deepcopy(r);x["panel"][0]["rows_sha"]="0"*64
ck("wrong_context",typed_label_coverage(f,x)["reason"]=="PATH_CONTEXT_MISMATCH")
x=deepcopy(r);x["panel"][0]["case_id"]="0"*64
ck("wrong_caseid",typed_label_coverage(f,x)["reason"]=="CASE_ID_MISMATCH")
x=deepcopy(r);x["nominations"]={"D":None,"P":None}
ck("lock_mismatch",typed_label_coverage(f,x)["reason"]=="NOMINATION_BINDING")
x=deepcopy(f);x["status"]="HOLD_FUNNEL_SHAPE"
ck("hold_parent",typed_label_coverage(x,r)["reason"]=="PREPARE_NOT_VERIFIED_OR_INCOMPLETE")
print(json.dumps({"status":"PASS_SYNTHETIC_READ_SIDE_CONTRACT_ONLY","checks":checks,"scenarios":{k:z for k,z in zip(("partial","complete","cash","eligible_only"),(v,v2,v3,v4))},"main_runs":0,"new_scores":0,"market_data":False,"native_executions":0},sort_keys=True))

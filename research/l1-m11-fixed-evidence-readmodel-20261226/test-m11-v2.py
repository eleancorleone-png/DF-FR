import json,copy,importlib.util,hashlib
from pathlib import Path
P=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location("read",P/"m11-readmodel-v2.py");M=importlib.util.module_from_spec(spec);spec.loader.exec_module(M)
data=json.loads((P/"pinned-sources.json").read_bytes());a=M.project(data);b=M.project(data);assert a==b==json.loads((P/"status-v2.json").read_bytes())
assert len(a["prospective"]["pending"])==3 and a["latest_joint_market"]["decision"]=="NO_ELIGIBLE_STRATEGY" and a["new_research"]["carry_cases"]==120
controls=[]
def negative(name,key,field,val,rehash=True):
    j=copy.deepcopy(data);d=json.loads(j[key]["data"]);d[field]=val;j[key]["data"]=json.dumps(d)
    if rehash:j[key]["sha"]=M.git_blob(j[key]["data"])
    try:M.project(j)
    except ValueError as e:controls.append({"case":name,"reason":str(e)})
    else:raise AssertionError(name)
negative("actual evidence tamper","joint","actual_completed_hourly_candles",199,False)
negative("joint candle mismatch","joint","actual_completed_hourly_candles",199)
negative("scope qualification falsely promoted","carry","qualified_strategies",1)
negative("wrong transfer binding","transfer","prior_result_ref","0"*40)
negative("fake positive capital hurdle","carry","annual_after_hypothetical_1pct_hurdle",{"BTC":0.04,"ETH":0.02})
negative("future early score","carryforecast","actual_future_target_fetched",True)
negative("incorrect forecast lineage","carryforecast","prior_carry_ref","0"*40)
negative("real orders conflict","joint","real_orders",1)
negative("baseline native rerun mismatch","catalog","completed_exact",99)
x=json.loads(data["index"]["data"]);x["active"]=[i for i in x["active"] if i.get("ref")!=data["carryforecast"]["ref"]];negative("carry forecast omitted from pending index","index","active",x["active"])
j=copy.deepcopy(data);j.pop("joint_actual")
try:M.project(j)
except ValueError as e:controls.append({"case":"missing current joint observation","reason":str(e)})
else:raise AssertionError("missing")
r={"status":"L1_UPDATED_FIXED_EVIDENCE_READMODEL","verified_fixed_source_records":len(data),"exact_repeat":a==b,"negative_controls":controls,"actual_pending_targets":len(a["prospective"]["pending"]),"summary_sha256":hashlib.sha256((P/"status-v2.json").read_bytes()).hexdigest(),"real_orders":0,"raw_rows_public":0,"qualified_strategies":0,"scope":"Actual fixed local read-only projection extends previous snapshot; not true live console, remote controls or formal M11."}
(P/"readmodel-v2-validation.json").write_text(json.dumps(r,sort_keys=True,indent=2));(P/"source-manifest-v2.json").write_text(json.dumps({k:{x:y for x,y in v.items() if x!="data"} for k,v in data.items()},sort_keys=True,indent=2))
print(r["status"],r["verified_fixed_source_records"],len(controls),r["actual_pending_targets"])

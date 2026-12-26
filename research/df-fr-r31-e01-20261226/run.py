import json,pathlib,hashlib,copy
from ir import compile_candidate,evaluate,activate
P=pathlib.Path(__file__).parent
f=json.loads((P/"freeze.json").read_text())
assert hashlib.sha256((P/"freeze.json").read_bytes()).hexdigest()=="74b88e5e41a850c7540749e4a99a80571740047de6cbb332f1ab3d526d850bd5"
assert hashlib.sha256((P/"bounded_ast.py").read_bytes()).hexdigest()=="2332e393dced8df2590ffc925d4eda48d2a453729524505bb063c99cacfb0857"
base={"version":f["version"],"claim_id":"SYNTH-PLANTED-PREDICATE","domain":"SYNTHETIC_ONLY","decision_ms":f["decision_ms"],"allocation":f["allocation"],"max_age_ms":f["max_age_ms"],"feature_unit":"synthetic_quote_delta","ast":f["noncash_ast"],"qualification":f["qualification"],"parent_source_sha256":f["parent_source_sha256"]}
a=compile_candidate(base);c=compile_candidate({**base,"claim_id":"SYNTH-CASH-CONTROL","ast":f["cash_ast"]})
cut=600000
good={"value":"2","unit":"synthetic_quote_delta","closed_ms":540000,"observed_ms":540001,"published_ms":540000,"recorded_ms":540002}
cases={"positive":{"delta1":good},"negative":{"delta1":{**good,"value":"-2"}},"zero":{"delta1":{**good,"value":"0"}},"missing":{},"observed_at_cutoff":{"delta1":{**good,"observed_ms":cut,"recorded_ms":cut}},"publication_future":{"delta1":{**good,"published_ms":cut+1,"recorded_ms":cut+1}},"recorded_future":{"delta1":{**good,"recorded_ms":cut+1}},"stale":{"delta1":{**good,"closed_ms":cut-120001}},"wrong_unit":{"delta1":{**good,"unit":"BTC"}},"unknown_extra_feature":{"delta1":good,"delta5":None}}
rows=[]
for name,expected in f["expected"]:
    r=evaluate(a,cut,cases[name]);assert r["status"]==expected
    cash=evaluate(c,cut,cases[name]);assert cash["status"]=="CASH_RESEARCH_INTENT" and not cash["active_virtual_eligible"]
    if r["status"].endswith("_INTENT") and r["status"]!="UNKNOWN_NO_INTENT":assert r["active_virtual_eligible"] is False
    else:assert "target_fraction" not in r
    rows.append({"case":name,"intent":r["status"],"reason":r.get("reason"),"cash_control":cash["status"],"active_eligible":False})
neg=[]
def reject(name,fn):
    try:fn()
    except (ValueError,TypeError,ArithmeticError):neg.append(name)
    else:raise AssertionError(name)
for name,change in [("59s",{"decision_ms":59000}),("above_1x",{"allocation":"1.1"}),("wrong_units",{"feature_unit":"BTC"}),("active_esa",{"qualification":"ACTIVE_VIRTUAL"}),("wrong_parent",{"parent_source_sha256":"0"*64}),("unexpected_field",{"exec":"forbidden"}),("unknown_node",{"ast":["future"]}),("wrong_type",{"ast":["gt",["term","b",True],["term","n","0"]]})]:
    reject(name,lambda change=change:compile_candidate({**base,**change}))
reject("tampered_compiled_id",lambda:evaluate({**a,"ir_id":"0"*64},cut,cases["positive"]))
reject("compiler_cannot_activate",lambda:activate(a,approved=True))
assert compile_candidate(dict(reversed(list(base.items()))))==a
assert compile_candidate({**base,"allocation":"0.1"})==a
assert compile_candidate({**base,"max_age_ms":60000})["ir_id"]!=a["ir_id"]
# Future correction is a separate record which is not visible at the cutoff.
assert evaluate(a,cut,cases["positive"])==evaluate(a,cut,cases["unknown_extra_feature"])
print(json.dumps({"status":"PASS_SCOPED_R31_SYNTHETIC_CANDIDATE_IR","cases":rows,"negative_controls":neg,"cash_control_cases":len(rows),"candidate_ir_id":a["ir_id"],"cash_ir_id":c["ir_id"],"formal_activation":"REFUSED","orders_created":0,"actual_real_data":False,"formal_stage_A":"HOLD"},sort_keys=True))

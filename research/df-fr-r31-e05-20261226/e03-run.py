"""Fixed offline test harness, not an active strategy registry or authorized execution gateway."""
import pathlib,json,hashlib,copy
from decimal import Decimal as D
import ir
import fr006b_runner as native
P=pathlib.Path(__file__).parent
raw=(P/"freeze.json").read_bytes();assert hashlib.sha256(raw).hexdigest()=="219c2dba512df5a1a1567258b32ff91a98694ed149309f3c0e4b55301cb9109b"
f=json.loads(raw)
assert hashlib.sha256((P/"ir-freeze.json").read_bytes()).hexdigest()==f["ir_freeze_sha"]
assert hashlib.sha256((P/"ir.py").read_bytes()).hexdigest()=="4311ad43ed41f944d7485f8a8e6a10924a9bc0cec04f53db346f36fb2b56bdcf"
assert hashlib.sha256((P/"bounded_ast.py").read_bytes()).hexdigest()=="2332e393dced8df2590ffc925d4eda48d2a453729524505bb063c99cacfb0857"
assert hashlib.sha256((P/"fr006b_runner.py").read_bytes()).hexdigest()==f["runner_sha"]
old=json.loads((P/"ir-freeze.json").read_text())
base={"version":old["version"],"claim_id":"SYNTH-PLANTED-PREDICATE","domain":"SYNTHETIC_ONLY","decision_ms":old["decision_ms"],"allocation":old["allocation"],"max_age_ms":old["max_age_ms"],"feature_unit":"synthetic_quote_delta","ast":old["noncash_ast"],"qualification":old["qualification"],"parent_source_sha256":old["parent_source_sha256"]}
a=ir.compile_candidate(base);c=ir.compile_candidate({**base,"claim_id":"SYNTH-CASH-CONTROL","ast":old["cash_ast"]})
assert a["ir_id"]==f["candidate_id"] and c["ir_id"]==f["cash_id"]
compiled={"noncash":a,"cash":c}
cut=600000;good={"value":"2","unit":"synthetic_quote_delta","closed_ms":540000,"observed_ms":540001,"published_ms":540000,"recorded_ms":540002}
signals={"positive":{"delta1":good},"negative":{"delta1":{**good,"value":"-2"}},"future":{"delta1":{**good,"recorded_ms":cut+1}},"missing":{}}
allowed={x["id"]:x for x in f["cases"]}
m=native.load();invocations=0
def reject(fn,why):
    try:fn()
    except ValueError as e:assert str(e)==why
    else:raise AssertionError(why)
def execute(case,requested_compiled):
    global invocations
    if type(case)is not dict or allowed.get(case.get("id"))!=case:raise ValueError("UNBOUND_SYNTHETIC_FIXTURE")
    if requested_compiled!=compiled[case["rule"]]:raise ValueError("WRONG_CANDIDATE_BINDING")
    decision=ir.evaluate(requested_compiled,cut,signals[case["signal"]])
    # IR remains research-only even when an explicitly frozen synthetic test harness
    # uses its output. Never use this diagnostic to authorize an active strategy.
    reject(lambda:ir.activate(requested_compiled),"COMPILER_CANNOT_GRANT_QUALIFICATION")
    if decision["status"]=="UNKNOWN_NO_INTENT":
        return {"case":case["id"],"classification":"UNKNOWN_NO_ORDER","native_invoked":False,"orders":0,"active_eligible":False}
    if decision["status"]=="CASH_RESEARCH_INTENT":
        return {"case":case["id"],"classification":"CASH_NO_ORDER","native_invoked":False,"orders":0,"active_eligible":False}
    assert decision["status"]=="LONG_RESEARCH_INTENT" and not decision["active_virtual_eligible"]
    w=D(case["wallet"]);q=w*D(decision["target_fraction"])/D(f["mid"])
    assert q==D(case["expected_q"]) and q>0
    invocations+=1
    v=native.run(m,1,w,q,f["depth"],"ratio")
    assert v["status"]=="ENGINE_MATCH" and D(v["actual"]["filled"])==D(case["expected_fill"])
    return {"case":case["id"],"classification":"VIRTUAL_TEST_ONLY","native_invoked":True,"orders":1,"active_eligible":False,"engine":v}
rows=[execute(x,compiled[x["rule"]]) for x in f["cases"]]
assert [x["classification"] for x in rows]==[x["expected"] for x in f["cases"]] and invocations==f["native_expected_invocations"]
controls=[]
for label,fn,why in [
 ("wallet_tamper",lambda:execute({**f["cases"][0],"wallet":"1000000"},a),"UNBOUND_SYNTHETIC_FIXTURE"),
 ("wrong_candidate",lambda:execute(f["cases"][0],c),"WRONG_CANDIDATE_BINDING"),
 ("wrong_context",lambda:execute({**f["cases"][4],"signal":"positive"},a),"UNBOUND_SYNTHETIC_FIXTURE"),
 ("activate_refused",lambda:ir.activate(a),"COMPILER_CANNOT_GRANT_QUALIFICATION")]:
    reject(fn,why);controls.append(label)
assert invocations==2
print(json.dumps({"status":"PASS_SCOPED_SYNTHETIC_RESEARCH_INTENT_TO_NATIVE_IOC","cases":rows,"expected_negative_controls":controls,"native_engine_invocations":invocations,"formal_active_esa":0,"real_orders":0,"raw_real_data":False,"formal_stage_A":"HOLD"},sort_keys=True,separators=(",",":")))

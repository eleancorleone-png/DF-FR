import json,hashlib,pathlib,sys
from decimal import Decimal as D
from importlib.metadata import version
import fr006b_runner as original
P=pathlib.Path(__file__).parent
f=json.loads((P/"freeze.json").read_text());old=(P/"old-receipt.json").read_bytes()
assert hashlib.sha256(old).hexdigest()==f["old_receipt_sha256"]
assert hashlib.sha256((P/"fr006b_runner.py").read_bytes()).hexdigest()=="07283c902afbee294b1c623703ec9ed051be8d4639021cd200afae33f0bd713d"
assert version("nautilus-trader")=="2.0.0rc11"
oldrows=json.loads(old)["actual"]["main_cases"];assert len(oldrows)==32
for x in oldrows:
    c=x["case"]
    assert x["status"]=="ENGINE_MATCH" and x["actual"]==original.oracle(c["side"],D(c["W"]),D(c["q"]),c["depth"])
m=original.load();rows=[]
for s in f["sides"]:
    for w in f["new_tiers"]:
        for dep in f["depths"]:
            for mode in f["modes"]:
                q=D(w)/D(10000) if mode=="ratio" else D(".350")
                rows.append(original.run(m,s,D(w),q,dep,mode))
assert len(rows)==64 and all(x["status"]=="ENGINE_MATCH" for x in rows)
allrows=oldrows+rows
ids={(x["case"]["side"],x["case"]["W"],x["case"]["depth"],x["case"]["size_mode"]) for x in allrows}
assert len(ids)==96
fields=("fills","filled","remaining","terminal","position","notional","fee","spread","depth_cost","total_cost","fill_rate","cancel_count")
for s in f["sides"]:
    for dep in f["depths"]:
        xs=[x for x in allrows if x["case"]["side"]==s and x["case"]["depth"]==dep and x["case"]["size_mode"]=="fixed"]
        assert len(xs)==12 and len({original.enc({k:x["actual"][k] for k in fields}) for x in xs})==1
summary={}
for dep in f["depths"]:
    xs=sorted([x for x in allrows if x["case"]["side"]==1 and x["case"]["depth"]==dep and x["case"]["size_mode"]=="ratio"],key=lambda x:D(x["case"]["W"]))
    summary[dep]=[{"virtual_equity":int(D(x["case"]["W"])),"requested":x["case"]["q"],"filled":x["actual"]["filled"],"terminal":x["actual"]["terminal"],"filled_fraction":x["actual"]["fill_rate"]["decimal_12dp"],"source":"historical_anchor" if int(D(x["case"]["W"])) in f["old_anchors"] else "new_native_case"} for x in xs]
out={"status":"PASS_SCOPED_SYNTHETIC_SUPPLEMENT","new_engine_invocations":sum(x["engine_invoked"] for x in rows),"new_rows":rows,"old_anchor_rechecked":len(oldrows),"combined_cases":len(allrows),"combined_virtual_equity_tiers":sorted(f["old_anchors"]+f["new_tiers"]),"fixed_size_invariance_groups":4,"long_relative_size_summary":summary,"engine_version":version("nautilus-trader"),"actual_strategy_return":"NOT_RUN","M10_B":"HOLD","real_funds":False}
print(json.dumps(out,sort_keys=True,separators=(",",":")))

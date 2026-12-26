import pathlib,json,hashlib
P=pathlib.Path(__file__).parent
f=json.loads((P/"freeze.json").read_text());r=json.loads((P/"result.json").read_text())
# Independent closed-form oracle for the planted delta1 > 0 fixture, without FR015 or IR imports.
vals={"positive":2,"negative":-2,"zero":0,"unknown_extra_feature":2}
for x in r["cases"]:
    c=x["case"]
    expected=("LONG_RESEARCH_INTENT" if vals[c]>0 else "CASH_RESEARCH_INTENT") if c in vals else "UNKNOWN_NO_INTENT"
    assert x["intent"]==expected and x["cash_control"]=="CASH_RESEARCH_INTENT" and x["active_eligible"] is False
assert len(r["cases"])==10 and len(set(x["case"] for x in r["cases"]))==10
assert set(r["negative_controls"])=={"59s","above_1x","wrong_units","active_esa","wrong_parent","unexpected_field","unknown_node","wrong_type","tampered_compiled_id","compiler_cannot_activate"}
assert r["formal_activation"]=="REFUSED" and r["orders_created"]==0 and r["actual_real_data"] is False
assert r["candidate_ir_id"]!=r["cash_ir_id"]
print(json.dumps({"status":"PASS_SEPARATE_PLANTED_RULE_ORACLE","noncash_rows":10,"cash_rows":10,"negative_controls":10,"active_candidates":0,"raw_market_data":False},sort_keys=True))

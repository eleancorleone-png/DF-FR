# Independent audit of source IDs and record categories, not a second registry implementation.
import json,base64,gzip,pathlib,hashlib,sys,collections
root=pathlib.Path(sys.argv[1])/"research/financial-lab";p=pathlib.Path(__file__).parent
def get(n):return json.loads((root/f"DF-FR-{n}.json").read_bytes())
a=get("015-receipt")["actual"]["ledger"]["attempts"]
z=json.loads(gzip.decompress(base64.b64decode(get("034-evidence")["payload"])))
e=json.loads(base64.b64decode(z["files"]["evolution-a.json"]))["ledger"]
raw=gzip.decompress(base64.b64decode((p/"result.json.gz.b64").read_bytes()))
v=json.loads(raw)
assert len(v["ledger"])==len(a)+len(e)==111
old={r["id"]:r for r in a if r["outcome"]=="ACCEPTED"}
init={r["id"]:r for r in e if r["op"]=="INITIAL"}
assert old.keys()==init.keys()
allgen=a+[r for r in e if r["op"]!="INITIAL"]
assert len(allgen)==80 and len({r["id"] for r in allgen if r["outcome"]=="ACCEPTED"})==56
assert collections.Counter(r["outcome"] for r in allgen)==v["generation_outcomes"]
am={r["attempt"]:r["id"] for r in a if r["outcome"]=="ACCEPTED"}
for r,s in zip(v["ledger"],a+e,strict=True):
    assert r["structure_id"]==s["id"] and r["outcome"]==s["outcome"] and r["parent_refs_raw"]==s["parents"]
    assert r["parents"]==([am[x] for x in s["parents"]] if r["source"]=="FR015" else s["parents"])
    assert r["valid_financial_p_value"] is None
assert v["effective_independent_trial_count"] is None and v["formal_financial_hypothesis_family"]=="HOLD_NO_VALID_P_VALUES"
assert len(v["fr016_evidence"])==124 and len(v["fr035_evidence"])==32
assert v["formal_M9"]=="HOLD" and v["real_requests"]==v["real_orders"]==0
print(json.dumps({"status":"PASS_INDEPENDENT_SOURCE_INVENTORY_AUDIT","generation_attempts":80,"initial_reuses":31,"structures":56,"ledger_occurrences":111,"raw_sha256":hashlib.sha256(raw).hexdigest()},sort_keys=True))

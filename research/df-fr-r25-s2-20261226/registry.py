import pathlib,json,hashlib,base64,gzip,sys
from collections import Counter
ROOT="research/financial-lab/"
PINS={
"015-receipt":"66199a90984399f44e90ebb3c8d2d5bf56ec16825bb2b2e508cb81bba67a852f",
"016-receipt":"1e4131cb5e54d5477a9bcf0be65d69c9d7d018a75274098e091343a62a3617b2",
"034-receipt":"442860c74caf1af253fb82ab13dee91c79b4862553f5c82506bcee97d34eaa1e",
"034-evidence":"dae4ce8a27f070b59f6e2382cbd580e356836d3855ff7639405da8f16a9a6cbe",
"035-receipt":"09bb70971cbb72cd724a78cb21d98510da0deb89daac6759f1e6255405309cf8",
"035-source-evidence":"466eb66ea0223ab87ccaeb67cea5c19cf8b656f300304dfd5a3197b2dff36c5b"}
def sha(b):return hashlib.sha256(b).hexdigest()
def canon(o):return json.dumps(o,sort_keys=True,separators=(",",":"),allow_nan=False).encode()
def need(ok,msg):
    if not ok:raise ValueError(msg)
def load(repo,k):
    b=(repo/(ROOT+"DF-FR-"+k+".json")).read_bytes()
    need(sha(b)==PINS[k],"SOURCE_PIN:"+k)
    return json.loads(b)
def unpack(obj,key):
    b=gzip.decompress(base64.b64decode(obj[key],validate=True))
    need(sha(b)==obj["sha256"],"INNER_PIN")
    return json.loads(b)
def compile_sources(repo):
    a=load(repo,"015-receipt")["actual"]
    b=load(repo,"016-receipt")["actual"]
    c=load(repo,"034-receipt")
    z=unpack(load(repo,"034-evidence"),"payload")
    def member(n):
        v=base64.b64decode(z["files"][n],validate=True);need(sha(v)==z["sha256"][n],"MEMBER_PIN");return json.loads(v)
    e=member("evolution-a.json");ev=member("evaluation.json");h=member("heldout.json")
    need(c["manifest_sha256"]==z["sha256"]["evolution-a.json"] and c["evaluation_sha256"]==z["sha256"]["evaluation.json"] and ev["manifest_sha256"]==c["manifest_sha256"],"FR034_BINDING")
    d=load(repo,"035-receipt")
    x=unpack(load(repo,"035-source-evidence"),"data")
    raw=base64.b64decode(x["manifest.json"],validate=True);need(sha(raw)==d["manifest_sha"],"FR035_BINDING")
    m=json.loads(raw)
    return a,b,c,e,ev,h,d,m
def registry(a,b,c,e,ev,h,d,m):
    rows=[];seen={};seen_attempts=set();old_parent={}
    def add(r,source,kind):
        loc=source+":"+str(r["attempt"])
        need(loc not in seen_attempts,"DUPLICATE_OCCURRENCE");seen_attempts.add(loc)
        identity=r["id"];ast=r["ast"];status=r["outcome"]
        if source=="FR015":
            need(all(type(p) is int and p in old_parent for p in r["parents"]),"PARENT_ATTEMPT_UNKNOWN")
            parents=[old_parent[p] for p in r["parents"]]
        else:parents=r["parents"]
        need(all(p in seen for p in parents),"PARENT_UNKNOWN")
        need(status in ("ACCEPTED","DUPLICATE"),"UNEXPECTED_STATUS")
        if kind=="REUSED_INITIAL":
            need(status=="ACCEPTED" and identity in seen and seen[identity]==ast,"INITIAL_BINDING")
        elif status=="ACCEPTED":
            need(identity not in seen,"DUPLICATE_ACCEPTED");seen[identity]=ast
        else:
            need(identity in seen and seen[identity]==ast,"DUPLICATE_BINDING")
        if source=="FR015" and status=="ACCEPTED":old_parent[r["attempt"]]=identity
        rows.append({"occurrence":loc,"source":source,"kind":kind,"structure_id":identity,"ast_sha256":sha(canon(ast)),"outcome":status,"parent_refs_raw":r["parents"],"parents":parents,"generation":r["generation"],"operation":r["op"],"seed":r["seed"],"valid_financial_p_value":None,"statistical_eligibility":"NOT_ESTABLISHED"})
    old=a["ledger"]["attempts"]
    need([r["attempt"] for r in old]==list(range(1,49)),"FR015_ORDER")
    for r in old:add(r,"FR015","GENERATION")
    oldids=set(seen);need(len(oldids)==31,"FR015_STRUCTURES")
    l=e["ledger"];need([r["attempt"] for r in l]==list(range(1,64)),"FR034_ORDER")
    initial=[r for r in l if r["op"]=="INITIAL"]
    need(len(initial)==31 and {r["id"] for r in initial}==oldids and l[:31]==initial,"FR034_INITIAL_SET")
    for r in l:add(r,"FR034","REUSED_INITIAL" if r["op"]=="INITIAL" else "GENERATION")
    actual=c["actual"];need(len(seen)==ev["all_accepted_count"]==56 and len(seen)-len(oldids)==actual["accepted_children"]==25,"STRUCTURAL_UNIVERSE")
    gen=[r for r in rows if r["kind"]=="GENERATION"];counts=Counter(r["outcome"] for r in gen)
    need(len(gen)==80 and counts=={"ACCEPTED":56,"DUPLICATE":24},"GENERATION_COUNTS")
    pairs=b["pairs"];scenes={r["scene"] for r in pairs}
    need(len(pairs)==len({(r["id"],r["scene"]) for r in pairs})==124 and {(r["id"],r["scene"]) for r in pairs}=={(i,s) for i in oldids for s in scenes},"FR016_PAIRS")
    final=set(e["final"]);need(len(final)==16 and final<=set(seen) and final==set(m["ids"]),"FR035_FINAL")
    cases=m["cases"];need(len(cases)==len(set(r["case_id"] for r in cases))==d["actual"]["pass"]==32 and all(r["cohort"]=="FR034_FINAL" for r in cases),"FR035_CASES")
    pairset={(r["candidate"],r["scene"]) for r in cases}
    need(pairset=={(i,s) for i in final for s in h},"REUSED_HELDOUT")
    need(m["synthetic_only"] is True and a["actual_market_data"] is False and b["actual_market_data"] is False and ev["actual_market_data"] is False and d["actual"]["real_data"] is False,"NO_REAL_DATA")
    need(a["ledger"]["pnl"]=="NOT_RUN" and b["pnl"]=="NOT_RUN" and ev["pnl"]=="NOT_RUN","FINANCIAL_SCOPE")
    return {"status":"PASS_SCOPED_TRIAL_INVENTORY","source_pins":PINS,"ledger_occurrences":len(rows),"generation_attempts":len(gen),"generation_outcomes":dict(counts),"initial_reused_evaluations":len(initial),"unique_structures":len(seen),"fr015_fixture_behavior_fingerprints":a["distinct_behavior_fingerprints"],"fr016_scene_evaluations":len(pairs),"fr016_combined_behavior":b["distinct_combined_behavior"],"fr034_final_pool":len(final),"fr035_native_replays_of_existing_heldout_scenes":len(cases),"formal_financial_hypothesis_family":"HOLD_NO_VALID_P_VALUES","effective_independent_trial_count":None,"holdout_claim":"FR035_REUSED_FR034_SYNTHETIC_EVALUATION_SCENES_NOT_FRESH_BLIND","ledger":rows,"fr016_evidence":[{"candidate":r["id"],"scene":r["scene"],"signal_sha":r["signal_sha"],"dynamic":r["dynamic"]} for r in pairs],"fr035_evidence":[{"candidate":r["candidate"],"scene":r["scene"],"case_id":r["case_id"]} for r in cases],"real_requests":0,"real_orders":0,"formal_M9":"HOLD"}
def main(repo):
    s=compile_sources(repo);v=registry(*s)
    import copy
    neg=[]
    for name,kind in [("duplicate_occurrence",0),("wrong_initial",1),("missing_native_case",2)]:
        x=copy.deepcopy(s)
        if kind==0:x[0]["ledger"]["attempts"][1]["attempt"]=1
        if kind==1:x[3]["ledger"][0]["id"]="0"*64
        if kind==2:x[7]["cases"].pop()
        try:registry(*x)
        except ValueError as ex:neg.append({"name":name,"reason":str(ex)})
        else:raise AssertionError(name)
    import tempfile
    with tempfile.TemporaryDirectory() as t:
        p=pathlib.Path(t)/(ROOT+"DF-FR-015-receipt.json");p.parent.mkdir(parents=True);p.write_bytes(b"{}")
        try:load(pathlib.Path(t),"015-receipt")
        except ValueError as ex:need(str(ex)=="SOURCE_PIN:015-receipt","PIN_REASON");neg.append({"name":"wrong_source","reason":str(ex)})
        else:raise AssertionError("wrong_source")
        p.unlink()
        try:load(pathlib.Path(t),"015-receipt")
        except FileNotFoundError:neg.append({"name":"missing_source","reason":"ABSENT"})
        else:raise AssertionError("missing_source")
    v["negative_controls"]=neg;return v
if __name__=="__main__":print(canon(main(pathlib.Path(sys.argv[1]).resolve())).decode())

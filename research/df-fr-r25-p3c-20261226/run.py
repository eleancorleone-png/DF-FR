import pathlib, json, hashlib, base64, gzip, copy, tempfile, shutil, subprocess, importlib.util, sys
from collections import Counter
from importlib.metadata import version
def sha(b):return hashlib.sha256(b).hexdigest()
def need(x,m):
    if not x:raise ValueError(m)
def pin(p,h):
    b=p.read_bytes();need(sha(b)==h,"PIN:"+p.name);return b
R="research/df-fr-r25-"
def run(repo):
    need(version("jsonschema")=="4.26.0","VERSION")
    p0=repo/(R+"p0-20261226")
    freeze=pin(p0/"freeze.json","7195e995bdff4690116e8025e9a507c9b94d694532985fd60acccaff1de78bf9")
    plan=json.loads(freeze)
    program=pin(p0/"probe.py","5ce76537ebbfa4262b7ab903d0edbc3ae81a0b79807c8b43e0c8ba4a3f98247f")
    pb=repo/(R+"p3b-20261226")
    pin(pb/"replay.py","333da6a2925be7b7410faf251c7763b7d125d5b43fef193e63c38972ff40e77f")
    fixed=gzip.decompress(base64.b64decode(pin(pb/"result.json.gz.b64","86ffbabfa6630f08041035bb065b7eaca2e16c283b9099692997a97ad2380498").strip(),validate=True))
    need(sha(fixed)=="1a025779cc97742e061425b4e24e0d913f0af263594826000762226c855ab2d1","P3B_RAW")
    replay=subprocess.run([sys.executable,"-I","-B",str(pb/"replay.py")],capture_output=True,timeout=30,check=True)
    need(replay.stdout.rstrip(b"\n")==fixed.rstrip(b"\n"),"P3B_REPLAY")
    queue=json.loads(fixed)["baseline"]
    d7=json.loads(pin(repo/(R+"d7-20261226/result1.json"),"5f335e28563215f24bac670d2a63a2b1bae2ad5986c2c4a447ca77f4a2aa4b33"))
    need(all(x["historical_available"] is None and x["strategy_eligible"] is False for x in d7["rows"]),"D7_ELIGIBILITY")
    need(len(queue)==93 and all(x["research_only"] is True and x["real_execution_authorized"] is False and x["decision"]["research_only"] is True for x in queue),"QUEUE_SCOPE")
    ids=sorted({x["decision"]["candidate"] for x in queue});need(len(ids)==31,"CANDIDATES")
    with tempfile.TemporaryDirectory() as t:
        w=pathlib.Path(t);(w/"probe.py").write_bytes(program);(w/"freeze.json").write_bytes(freeze)
        for name,s in plan["inputs"].items():(w/name).write_bytes(pin(repo/s["path"],s["sha256"]))
        sp=importlib.util.spec_from_file_location("p0fixed",w/"probe.py");p=importlib.util.module_from_spec(sp);sp.loader.exec_module(p)
        ref=p.approved;ctx=p.plan["context"]
        def wire(a):return p.canonical(dict(a,content_hash=p.sha(p.canonical(a))))
        cash=wire(ref)
        outcomes=[]
        # A queue item is not an admitted strategy. Test the strongest possible copied
        # self-report: a structurally valid positive fixture with candidate identity
        # substituted and a fresh correct content hash. The original remains unchanged.
        for x in ids:
            a=copy.deepcopy(ref);a["asset_id"]=x
            result=p.qualify(wire(a),ctx)
            need(result=="UNBOUND","UNEXPECTED_CANDIDATE_QUALIFICATION")
            related=[y["decision"]["action"] for y in queue if y["decision"]["candidate"]==x]
            outcomes.append({"candidate":x,"research_decisions":related,"qualification":result,"virtual_selection":"ABSTAIN"})
        controls={}
        def check(n,v,expected):
            need(v==expected,n+":"+str(v));controls[n]=v
        check("fixed_cash",p.qualify(cash,ctx),"ALLOW_CASH")
        check("real_mode",p.qualify(cash,dict(ctx,mode="real")),"SCOPE")
        check("future",p.qualify(cash,dict(ctx,available="2026-12-26T12:00:01Z")),"FUTURE")
        check("capital",p.qualify(cash,dict(ctx,capital=1000000000)),"CAPACITY")
        a=copy.deepcopy(ref);a["strategy"]["decision_frequency_seconds"]=59
        check("sub_minute",p.qualify(wire(a),ctx),"FREQUENCY")
        a=copy.deepcopy(ref);a["review_refs"]=[]
        check("no_review",p.qualify(wire(a),ctx),"REVIEW")
        a=copy.deepcopy(ref);a["real_execution_authorized"]=True
        check("self_report_real",p.qualify(wire(a),ctx),"LIVE")
        holder=p.revocation(w/"revocation.sqlite")
        check("stale",holder["reopen"][0],"STALE");check("revoked",holder["reopen"][1],"REVOKED")
        check("cycle",holder["reopen"][2],"BROKEN");check("missing_parent",holder["reopen"][3],"BROKEN")
        need(holder["revoked_effects"]==0,"REVOKED_EFFECT")
    return {"status":"PASS_SCOPED_SYNTHETIC_QUALIFICATION_HANDOFF","p3b_raw_sha256":sha(fixed),"research_candidate_count":len(ids),"research_decision_counts":dict(Counter(x["decision"]["action"] for x in queue)),"eligible_strategy_count":0,"selection":"ABSTAIN","cash_control_only":"ALLOW_CASH","D7_strategy_eligible":0,"D7_selection":"ABSTAIN_MISSING_HISTORICAL_AVAILABILITY","controls":controls,"candidate_results":outcomes,"real_requests":0,"real_orders":0,"formal_P3":"HOLD","formal_stage_A":"HOLD"}
if __name__=="__main__":print(json.dumps(run(pathlib.Path(sys.argv[1]).resolve()),sort_keys=True,separators=(",",":")))

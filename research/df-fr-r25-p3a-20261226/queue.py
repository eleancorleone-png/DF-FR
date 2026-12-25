"""Source-pinned synthetic research queue, never execution authorization."""
import hashlib, json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
FILES={
 "FR015":("research/financial-lab/DF-FR-015-receipt.json","66199a90984399f44e90ebb3c8d2d5bf56ec16825bb2b2e508cb81bba67a852f"),
 "FR016":("research/financial-lab/DF-FR-016-receipt.json","1e4131cb5e54d5477a9bcf0be65d69c9d7d018a75274098e091343a62a3617b2"),
 "P2B":("research/df-fr-r25-p2b-20261226/paired-receipt.json","1a640bde415cce978b84f6f83c481c901937b977df73692431dc8d02f0a01d91"),
}
# Logical test epochs, not market availability timestamps.
EPOCH={"FR015":1,"FR016":2,"P2B":3}

def require(ok,msg):
    if not ok: raise ValueError(msg)

def read_verified(key, raw=None):
    p,digest=FILES[key]
    if raw is None: raw=(ROOT/p).read_bytes()
    require(hashlib.sha256(raw).hexdigest()==digest,"SOURCE_HASH_MISMATCH")
    return json.loads(raw)

def compile_facts(a,b,p):
    a=a["actual"]; b=b["actual"]
    require(a["actual_market_data"] is False and b["actual_market_data"] is False and p["real_data"] is False and type(p["real_orders"]) is int and p["real_orders"]==0,"NOT_SYNTHETIC")
    l=a["ledger"]; attempts=l["attempts"]; accepted=[x for x in attempts if x["outcome"]=="ACCEPTED"]
    ids={x["id"]:x for x in accepted}
    require(len(attempts)==48 and len(accepted)==len(ids)==31,"FR015_COUNTS")
    require(all(x["true_count"] in (0,a["fixture_rows"]-x["warmup"]) and 0<=x["warmup"]<a["fixture_rows"] for x in accepted),"FR015_CONSTANT_CONTRADICTION")
    require(len({x["behavior_sha"] for x in accepted})==a["distinct_behavior_fingerprints"]==2 and a["nonconstant_behaviors"]==0,"FR015_SUMMARY")
    pairs=b["pairs"]; scenes={x["scene"] for x in pairs}
    require(len(scenes)==4 and len(pairs)==len({(x["id"],x["scene"]) for x in pairs})==124,"FR016_COUNTS")
    require({(x["id"],x["scene"]) for x in pairs}=={(i,s) for i in ids for s in scenes},"FR016_COVERAGE")
    for x in pairs:
        require(x["true"]>=0 and x["false"]>=0 and x["true"]+x["false"]==x["valid"] and x["dynamic"] is (x["true"]>0 and x["false"]>0),"FR016_PAIR_CONTRADICTION")
    dynamic={x["id"] for x in pairs if x["dynamic"]}
    require(sum(x["dynamic"] for x in pairs)==b["dynamic_pair_count"]==28 and len(dynamic)==b["unique_dynamic_candidates"]==11 and len(ids)-len(dynamic)==b["constant_in_all_scenes"]==20,"FR016_SUMMARY")
    require(p["mismatch_count"]==0,"P2B_PARITY")
    return {"grammar":l["grammar"],"fixture":l["fixture"],"pack":b["scene_pack_sha"],"ids":set(ids),"dynamic":dynamic}

def decide(f,*,candidate,grammar,context,epoch,revoked=(),revalidate=False):
    base={"candidate":candidate,"context":context,"research_only":True,"real_execution_authorized":False}
    def out(action,reason,evidence=()):
        return dict(base,action=action,reason=reason,evidence=[{"source":key,"sha256":FILES[key][1]} for key in evidence])
    if type(epoch) is not int or epoch<0 or type(revalidate) is not bool:
        return out("NEED_REVALIDATION","INVALID_QUALIFICATION_INPUT")
    if grammar!=f["grammar"] or candidate not in f["ids"]:
        return out("NEED_REVALIDATION","UNKNOWN_CANDIDATE_OR_GRAMMAR")
    if context==f["fixture"]: source="FR015"
    elif context==f["pack"]: source="FR016"
    else: return out("NEED_REVALIDATION","UNKNOWN_CONTEXT")
    dependencies=("FR015",) if source=="FR015" else ("FR015","FR016")
    if any(key in revoked or EPOCH[key]>epoch for key in dependencies):
        return out("NEED_REVALIDATION","EVIDENCE_UNAVAILABLE")
    if revalidate: return out("CONTINUE_RESEARCH_ONLY","EXPLICIT_REVALIDATION",dependencies)
    if source=="FR015": return out("REUSE_SCOPED_NEGATIVE","OBSERVED_CONSTANT_ON_FIXED_FIXTURE",dependencies)
    if candidate in f["dynamic"]: return out("CONTINUE_RESEARCH_ONLY","OBSERVED_DYNAMIC_IN_CHANGED_PACK",dependencies)
    return out("REUSE_SCOPED_NEGATIVE","OBSERVED_CONSTANT_IN_FIXED_SCENE_PACK",dependencies)

def main():
    import copy
    records=[read_verified(k) for k in FILES]
    f=compile_facts(*records); ids=sorted(f["ids"]); d=sorted(f["dynamic"])[0]; c=sorted(f["ids"]-f["dynamic"])[0]
    checks=[]
    def check(name,cond):
        require(cond,name); checks.append(name)
    def run(candidate=d,context=f["fixture"],epoch=3,grammar=f["grammar"],**kw):
        return decide(f,candidate=candidate,context=context,epoch=epoch,grammar=grammar,**kw)
    cases=[("fixed-negative",run(),"REUSE_SCOPED_NEGATIVE"),
           ("changed-dynamic",run(context=f["pack"]),"CONTINUE_RESEARCH_ONLY"),
           ("changed-constant",run(candidate=c,context=f["pack"]),"REUSE_SCOPED_NEGATIVE"),
           ("unknown-fixture",run(context="unseen"),"NEED_REVALIDATION"),
           ("unknown-id",run(candidate="unknown"),"NEED_REVALIDATION"),
           ("wrong-grammar",run(grammar="other"),"NEED_REVALIDATION"),
           ("future-evidence",run(context=f["pack"],epoch=1),"NEED_REVALIDATION"),
           ("revoked-parent",run(context=f["pack"],revoked=("FR015",)),"NEED_REVALIDATION"),
           ("revoked-pack",run(context=f["pack"],revoked=("FR016",)),"NEED_REVALIDATION"),
           ("explicit-revalidation",run(revalidate=True),"CONTINUE_RESEARCH_ONLY"),
           ("future-revalidation",run(epoch=0,revalidate=True),"NEED_REVALIDATION"),
           ("invalid-epoch",run(epoch=True),"NEED_REVALIDATION")]
    for n,r,expected in cases: check(n,r["action"]==expected and not r["real_execution_authorized"])
    for key in FILES:
        try: read_verified(key,b"{}")
        except ValueError: check("tampered-"+key,True)
        else: raise AssertionError("tamper accepted")
    bad=copy.deepcopy(records); bad[1]["actual"]["pairs"][0]["dynamic"]=True
    try: compile_facts(*bad)
    except ValueError: check("contradictory-pair-rejected",True)
    else: raise AssertionError("contradiction accepted")
    queue=[run(candidate=i,context=ctx) for ctx in (f["fixture"],f["pack"],"unseen") for i in ids]
    counts={action:sum(x["action"]==action for x in queue) for action in ("REUSE_SCOPED_NEGATIVE","CONTINUE_RESEARCH_ONLY","NEED_REVALIDATION")}
    check("queue-93",len(queue)==93 and counts=={"REUSE_SCOPED_NEGATIVE":51,"CONTINUE_RESEARCH_ONLY":11,"NEED_REVALIDATION":31})
    check("none-authorized",all(x["research_only"] and not x["real_execution_authorized"] for x in queue))
    print(json.dumps({"status":"PASS_SCOPED_SYNTHETIC_QUEUE","controls":checks,"counts":counts,"cases":[{"name":n,"result":r} for n,r,_ in cases],"queue":queue,"source_pins":FILES,"logical_epochs":EPOCH,"formal_strategy_qualification":"HOLD","real_data":False,"real_orders":False,"actual_research_savings":"NOT_MEASURED"},sort_keys=True,separators=(",",":")))
if __name__=="__main__": main()

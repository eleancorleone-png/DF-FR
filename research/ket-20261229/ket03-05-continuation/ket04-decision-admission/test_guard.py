import argparse,copy,hashlib,json,os,pathlib,sys
from unittest.mock import patch
from time import perf_counter
import ket04_consumer as G
from df_fr_runtime import portfolio_target as P,contract as C,task_store as T,worker as W,batch_worker as B
def sha(b):return hashlib.sha256(b).hexdigest()
def main(root,out):
    if os.getuid()==0:raise RuntimeError("NONROOT_REQUIRED")
    pins=json.loads((out/"fixed-pins.json").read_bytes())
    def checked(path,h):
        b=path.read_bytes()
        if sha(b)!=h:raise AssertionError("INPUT_PIN")
        return b
    before=perf_counter()
    originals={k:checked(root/k,h) for k,h in pins["original_artifacts"].items()}
    for k,h in pins["source_map"].items():checked(root/"candidate"/k,h)
    refs=G.resolve(root/"reference")
    lock=originals["actual-run/decision-lock.json"]
    locksha=sha(lock);o=json.loads(lock);admission=json.loads(originals["actual-run/admission.json"])
    checks=[];captured=0
    def check(name,ok):
        if not ok:raise AssertionError(name)
        checks.append(name)
    def forbidden(*a,**k):raise AssertionError("DB_OR_PRIMARY_EXECUTION")
    original_capture=P.capture
    def spy(*a,**kw):
        nonlocal captured
        captured+=1
        return original_capture(*a,**kw)
    def propose(arm):
        d=o["controls"][arm];return d["expression"],"ket01-"+C.digest(d)
    def reject(name,b,pin,rr,arm,x,rid,reason):
        n=captured
        try:G.capture_locked(b,pin,rr,arm,x,rid)
        except ValueError as e:
            check(name,str(e)==reason and captured==n)
        else:raise AssertionError(name+"_ACCEPTED")
    def mutation(fn):
        q=copy.deepcopy(o);fn(q);b=C.canonical(q);return b,sha(b)
    with patch.object(T,"init",forbidden),patch.object(T,"submit",forbidden),patch.object(T,"_open",forbidden),patch.object(W,"init",forbidden),patch.object(W,"run_claimed",forbidden),patch.object(B,"run",forbidden),patch.object(P,"actual",forbidden),patch.object(P,"capture",spy):
        for a in ("neutral","matched"):
            x,rid=propose(a);raw=G.capture_locked(lock,locksha,refs,a,x,rid)
            s=C.parse(raw)
            check(a+"_EXACT_ORIGINAL_SPEC",raw==originals["actual-run/"+a+"-spec.json"])
            check(a+"_EXACT_TASK_ID",T.task_key(s)==admission[a]["task_key"] and s.spec_sha256==admission[a]["spec_sha256"] and s.run_id==rid)
        x,rid=propose("matched");other,_=propose("neutral");n=captured
        # A different valid old fixture expression with copied run ID can exist as a generic PortfolioSpec.
        # This demonstrates contract scope; never admits or computes that alternative.
        probe=C.parse(original_capture(other,rid))
        check("OTHER_TARGET_VALID_AS_GENERIC_NOT_BOUND",probe.run_id==rid and probe.expression()==other and other!=x and captured==n)
        reject("WRONG_TARGET_BEFORE_CAPTURE",lock,locksha,refs,"matched",other,rid,"KET_LOCK_TARGET")
        reject("WRONG_RUN_ID_BEFORE_CAPTURE",lock,locksha,refs,"matched",x,propose("neutral")[1],"KET_LOCK_RUN_ID")
        reject("BAD_LOCK_PIN",lock,"0"*64,refs,"matched",x,rid,"KET_LOCK_PIN")
        reject("NONCANONICAL_LOCK",lock+b"\n",sha(lock+b"\n"),refs,"matched",x,rid,"KET_LOCK_CANONICAL")
        b,h=mutation(lambda a:a.update({"manifest_sha256":"0"*64}))
        reject("REHASHED_WRONG_MANIFEST",b,h,refs,"matched",x,rid,"KET_LOCK_SOURCE")
        b,h=mutation(lambda a:a["controls"]["matched"].update({"selected_ordinal":2}))
        reject("REHASHED_BAD_WINNER",b,h,refs,"matched",x,rid,"KET_LOCK_DECISIONS")
        b,h=mutation(lambda a:a["controls"]["unknown"].update({"reason":"MATCHED_ARTIFICIAL_MATURE_PRIOR"}))
        reject("REHASHED_BAD_FALLBACK",b,h,refs,"matched",x,rid,"KET_LOCK_DECISIONS")
        rr=copy.deepcopy(refs);rr[next(iter(rr))]["role"]="WRONG"
        reject("BAD_KNOWLEDGE_ROLE",lock,locksha,rr,"matched",x,rid,"REF_HASH_OR_ROLE")
        rr=copy.deepcopy(refs);rr[next(iter(rr))]["content_hash"]="0"*64
        reject("BAD_KNOWLEDGE_HASH",lock,locksha,rr,"matched",x,rid,"REF_HASH_OR_ROLE")
        reject("FALLBACK_NOT_ADMISSION_ARM",lock,locksha,refs,"unknown",x,rid,"KET_ARM")
        check("ONLY_TWO_GUARDED_CAPTURES",captured==2)
    for k,h in pins["original_artifacts"].items():checked(root/k,h)
    for k,h in pins["source_map"].items():checked(root/"candidate"/k,h)
    check("ORIGINAL_PINS_UNCHANGED",True)
    check("NO_NEW_DATABASE",not any(out.glob("*.sqlite*")))
    res={"status":"PASS_SCOPED_SYNTHETIC_DECISION_ADMISSION_GUARD","checks":checks,"count":len(checks),"guarded_capture_calls":captured,"generic_valid_parse_control":1,"database_calls":0,"worker_calls":0,"economic_calls":0,"original_artifacts_verified":len(pins["original_artifacts"]),"original_candidate_files_verified":len(pins["source_map"]),"reference_assets_lookup":len(refs),"lock_sha256":locksha,"guard_source_sha256":sha((out/"ket04_consumer.py").read_bytes()),"test_source_sha256":sha(pathlib.Path(__file__).read_bytes()),"elapsed_seconds":perf_counter()-before,"scope":"Trusted local synthetic KET admission guard; no Worker or old DB access; no real market/qualification"}
    with (out/"actual.json").open("xb") as f:f.write(C.canonical(res))
    print(json.dumps(res,sort_keys=True))
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--root",type=pathlib.Path,required=True);p.add_argument("--out",type=pathlib.Path,required=True);a=p.parse_args();main(a.root,a.out)

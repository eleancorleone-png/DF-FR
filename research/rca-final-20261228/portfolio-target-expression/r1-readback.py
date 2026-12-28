"""R1 read-only verification of two existing committed artificial tasks.
No worker, no task creation, no lifecycle/finance rerun.
"""
from pathlib import Path
import argparse,json,hashlib,copy
from df_fr_runtime import portfolio_target as P,contract as C,task_store as T,projection
def main(root):
    root=Path(root);db=root/"actual-run"/"tasks.sqlite";checks=[]
    def sha(b):return hashlib.sha256(b).hexdigest()
    def check(k,x):assert x,k;checks.append(k)
    before=sha(db.read_bytes())
    original=json.loads((root/"actual-process.json").read_text());check("ORIGINAL_EXIT1_PRESERVED",original["exit"]==1 and original["stdout_bytes"]==0 and sha((root/"actual.stderr").read_bytes())==original["stderr_sha256"] and b"KeyError: 'research_task_details'" in (root/"actual.stderr").read_bytes())
    worker_raw=(root/"actual-run"/"worker.stdout").read_bytes();w=json.loads(worker_raw)
    check("TWO_ORIGINAL_COMMITTED",w["attempted"]==2 and len(w["outcomes"])==2 and all(x["status"]=="COMMITTED" and x["generation"]==1 for x in w["outcomes"]))
    check("WORKER_STDERR_EMPTY",(root/"actual-run"/"worker.stderr").read_bytes()==b"")
    raw=[(root/"actual-run"/n).read_bytes() for n in ("spec-mixed.json","spec-cash.json")]
    s=[C.parse(x) for x in raw];check("LOCKED_TWO_PROFILES",s[0].expression()==P.profile(True) and s[1].expression()==P.profile(False))
    def no_primary(*a,**kw):raise AssertionError("PRIMARY_CALCULATION_REPLAY")
    P.actual=no_primary
    results=[T.inspect(db,T.task_key(x)) for x in s];receipts=[x["receipt"] for x in results]
    check("VERIFIED_RECEIPTS_AND_RESULTS",all(x["state"]=="COMPLETED" and P.verified_receipt(spec,x["receipt"]) for spec,x in zip(s,results)))
    check("RESULTS_MATCH_WORKER",{x["result_sha256"] for x in receipts}=={x["result_sha256"] for x in w["outcomes"]})
    exact=P.expected(s[0].expression())
    check("LITERAL_FIRST",exact[0]["gross"]=="1/40" and exact[0]["l1_including_cash"]=="3/2" and exact[0]["net"]=="1877/80000" and exact[0]["drift"]==["22/41","9/41","10/41"])
    check("LITERAL_SECOND",exact[1]["l1_including_cash"]=="62/41" and exact[1]["net"]=="-31/20500")
    check("LITERAL_FINAL",exact[2]["l1_including_cash"]=="0" and exact[2]["net"]=="0" and exact[2]["wealth"]=="40876593/40000000")
    check("ALL_CASH_LITERAL",all(x["l1_including_cash"]==0 and x["net"]==0 and x["wealth"]==1 for x in receipts[1]["result"]["rows"]))
    bad=copy.deepcopy(receipts[0]);bad["result"]["rows"][0]["net"]+=.01;bad["result_sha256"]=C.digest(bad["result"])
    check("RESEALED_TAMPER_REFUSED",not P.verified_receipt(s[0],bad))
    with T._open(db,"ro") as con:
        counts=[con.execute("SELECT COUNT(*) FROM "+k).fetchone()[0] for k in ("tasks","receipts","fixture_worker_claims","research_assets")]
    check("SAME_TWO_NO_REGISTRY",counts==[2,2,2,0])
    p=projection.project(db);details=p["research_task_details"]
    check("SEVEN_DOMAINS_TWO_DETAILS",len(p["domains"])==7 and len(details)==2)
    check("DETAIL_SCOPE",all(x["classification"]==P.SCOPE and x["receipt_status"]=="VERIFIED_LOCAL_RECEIPT" and x["decision_eligible"] is False and x["esa_granted"] is False and x["result_summary"]["scientific_result"] is False for x in details))
    check("NEW_ROW_COUNT",any(x["key"]=="portfolio-target-expression-receipts" and x["value"]==2 for x in p["domains"]["research"]))
    check("FIXTURE_VS_PROTOCOL_PIN_EXPLICIT",all(x["source_sha256"]==s[0].fixture_sha256 for x in details) and all(r["fixture_sha256"]==spec.fixture_sha256 and r["source_sha256"]==spec.protocol_sha256 for spec,r in zip(s,receipts)))
    check("DB_UNCHANGED",sha(db.read_bytes())==before)
    out={"status":"PASS_SCOPED_SYNTHETIC_TARGET_EXPRESSION_R1_READBACK","checks":checks,"check_count":len(checks),"db_sha256":before,"counts":counts,"original_process":original,"original_worker_stdout_sha256":sha(worker_raw),"original_worker_stdout_bytes":len(worker_raw),"original_worker":w,"spec_sha256":[sha(x) for x in raw],"receipts":receipts,"independent_literal":exact,"projection":p,"primary_worker_calls":1,"r1_worker_calls":0,"r1_lifecycle_runs":0,"real_orders":0}
    (root/"r1-readback-receipt.json").write_text(json.dumps(out,sort_keys=True,indent=2)+"\n")
    print(json.dumps({"status":out["status"],"checks":checks,"check_count":len(checks),"counts":counts,"db_sha256":before,"receipt_sha256":sha((root/"r1-readback-receipt.json").read_bytes())},sort_keys=True))
if __name__=="__main__":
    a=argparse.ArgumentParser();a.add_argument("--root",required=True);main(a.parse_args().root)

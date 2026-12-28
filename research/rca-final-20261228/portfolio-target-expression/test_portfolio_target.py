"""Run once, new isolated synthetic target-expression workflow only."""
import argparse,copy,hashlib,json,os,subprocess,sys
from pathlib import Path
from df_fr_runtime import portfolio_target as P,contract as C,task_store as T,worker as W,registry as R,batch_worker as B,projection
def main(root):
    root=Path(root);os.umask(0o077);root.mkdir(mode=0o700)
    checks=[]
    def check(k,x):assert x,k;checks.append(k)
    def refused(k,f):
        try:f()
        except ValueError:checks.append(k)
        else:raise AssertionError(k)
    def sha(b):return hashlib.sha256(b).hexdigest()
    mixed=P.profile(True);cash=P.profile(False)
    # Predeclared expression targets, independent of all fixture return values.
    target_before=P.targets(mixed);fixture=P.fixture
    def no_fixture():raise AssertionError("TARGET_READ_RETURNS")
    P.fixture=no_fixture
    check("TARGET_PRODUCER_NO_FIXTURE_ACCESS",P.targets(mixed)==target_before)
    P.fixture=fixture
    raw1=P.capture(mixed,"mixed-cash-cash");raw2=P.capture(cash,"all-cash")
    s1,s2=map(C.parse,(raw1,raw2))
    check("TWO_EXPRESSION_DISTINCT_ID",s1.spec_sha256!=s2.spec_sha256 and s1.source_sha256==s2.source_sha256)
    check("SCOPE_STDLIB",all(s.plan()["scope"]==P.SCOPE and not s.plan()["decision_eligible"] and B.dependency(s) is None for s in (s1,s2)))
    def badfield(k,v):
        obj=json.loads(raw1);obj[k]=v;return C.parse(C.canonical(obj))
    refused("WRONG_SCOPE",lambda:badfield("scope","REAL_MARKET"))
    refused("WRONG_SOURCE",lambda:badfield("fixture_sha256","0"*64))
    refused("ARBITRARY_PANEL_FIELD",lambda:badfield("panel",{"data":"SYNTHETIC"}))
    def badexpr(k,v):
        exp=copy.deepcopy(mixed);exp["targets"][0][k]=v;return P.capture(exp,"bad")
    refused("WRONG_CLOCK",lambda:badexpr("known",202001))
    refused("WRONG_DIMENSION",lambda:badexpr("risk_weights",["1/2"]))
    refused("NEGATIVE_WEIGHT",lambda:badexpr("risk_weights",["-1/2","1/4"]))
    refused("OVER_ALLOCATED",lambda:badexpr("risk_weights",["3/4","1/2"]))
    refused("NONCANONICAL_RATIONAL",lambda:badexpr("risk_weights",["2/4","1/4"]))
    refused("UNBOUNDED_DENOM",lambda:badexpr("risk_weights",["1/17","1/4"]))
    db=root/"tasks.sqlite";T.init(db);W.init(db);R.init(db)
    refused("GENERIC_ADMISSION_REFUSED",lambda:T.submit(db,raw1))
    a1=T.submit(db,raw1,_captured_experiment=True);a2=T.submit(db,raw2,_captured_experiment=True)
    keys=[a1["task_key"],a2["task_key"]];check("TWO_TASKS_DISTINCT",len(set(keys))==2)
    repeat=T.submit(db,raw1,_captured_experiment=True)
    check("DUPLICATE_PENDING_STABLE",repeat["status"]=="ALREADY_ADMITTED" and repeat["task_key"]==keys[0])
    refused("SAME_RUN_CHANGED_EXPRESSION",lambda:T.submit(db,P.capture(cash,"mixed-cash-cash"),_captured_experiment=True))
    refused("DIRECT_EXEC_REFUSED",lambda:T.execute(db,keys[0]))
    def counts():
        with T._open(db,"ro") as con:return [con.execute("SELECT COUNT(*) FROM "+k).fetchone()[0] for k in ("tasks","receipts","fixture_worker_claims","research_assets")]
    check("PRE_WORKER_COUNTS",counts()==[2,0,0,0])
    # Persist frozen synthetic specs before invoking the one actual worker.
    (root/"spec-mixed.json").write_bytes(raw1);(root/"spec-cash.json").write_bytes(raw2)
    r=subprocess.run([sys.executable,"-B","-m","df_fr_runtime.cli","worker-batch",str(db),"portfolio-fixture-worker","--max-tasks","2"],capture_output=True,timeout=60)
    (root/"worker.stdout").write_bytes(r.stdout);(root/"worker.stderr").write_bytes(r.stderr)
    check("WORKER_ACTUAL_EXIT",r.returncode==0 and not r.stderr)
    result=json.loads(r.stdout)
    check("TWO_COMMITTED_GEN1",result["attempted"]==2 and len(result["outcomes"])==2 and all(x["status"]=="COMMITTED" and x["generation"]==1 for x in result["outcomes"]))
    check("POST_COUNTS",counts()==[2,2,2,0])
    before=sha(db.read_bytes());receipts=[T.inspect(db,k)["receipt"] for k in keys]
    check("RECEIPTS_DISTINCT",receipts[0]["result_sha256"]!=receipts[1]["result_sha256"] and all(p["scope"]==P.SCOPE for p in receipts))
    expect=P.expected(mixed);check("LITERAL_FIRST",expect[0]["gross"]=="1/40" and expect[0]["l1_including_cash"]=="3/2" and expect[0]["net"]=="1877/80000" and expect[0]["drift"]==["22/41","9/41","10/41"])
    check("LITERAL_RETURN_TO_CASH",expect[1]["l1_including_cash"]=="62/41" and expect[1]["net"]=="-31/20500" and expect[2]["l1_including_cash"]=="0")
    check("ALL_CASH_ZERO_PROXY",all(x["l1_including_cash"]==0 and x["net"]==0 and x["wealth"]==1 for x in receipts[1]["result"]["rows"]))
    check("MATURE_AND_ORACLE_PARITY",P.verified_receipt(s1,receipts[0]) and P.verified_receipt(s2,receipts[1]))
    bad=copy.deepcopy(receipts[0]);bad["result"]["rows"][0]["net"]+=.01;bad["result_sha256"]=C.digest(bad["result"])
    check("TAMPER_RESEALED_REFUSED",not P.verified_receipt(s1,bad))
    def no_compute(*a,**k):raise AssertionError("REPLAY_PRIMARY_COMPUTED")
    P.actual=no_compute
    for i,k in enumerate(keys):
        replay=W.run_claimed(db,k,"portfolio-fixture-worker",1)
        check("REPLAY_NO_PRIMARY_"+str(i),replay["status"]=="REPLAY" and replay["receipt"]==receipts[i])
    refused("REGISTRY_REFUSED",lambda:R.register(db,"PORTFOLIO-FIXTURE",1,keys[0],1,1,2))
    p=projection.project(db);details=p["research_task_details"]
    check("SEVEN_DOMAINS_AND_SCOPE",len(p["domains"])==7 and len(details)==2 and all(x["classification"]==P.SCOPE and x["receipt_status"]=="VERIFIED_LOCAL_RECEIPT" and x["decision_eligible"] is False and x["esa_granted"] is False and x["result_summary"]["scientific_result"] is False for x in details))
    check("READBACK_DB_UNCHANGED",sha(db.read_bytes())==before)
    again=B.run(db,"portfolio-fixture-worker",2);check("REPEAT_DRAIN_ZERO",again["attempted"]==0 and sha(db.read_bytes())==before)
    out={"status":"PASS_SCOPED_SYNTHETIC_TARGET_EXPRESSION","checks":checks,"check_count":len(checks),"fixture_sha256":P.fixture() and C.digest(P.fixture()),"spec_sha256":[sha(raw1),sha(raw2)],"db_sha256":before,"counts":counts(),"worker_exit":r.returncode,"worker_stdout_sha256":sha(r.stdout),"worker_stdout_bytes":len(r.stdout),"worker_stderr_bytes":len(r.stderr),"receipts":receipts,"independent_literal":expect,"no_market_requests":True,"real_orders":0,"production_install":False,"primary_worker_calls":1}
    (root/"receipt.json").write_text(json.dumps(out,sort_keys=True,indent=2)+"\n")
    print(json.dumps({"status":out["status"],"check_count":out["check_count"],"counts":out["counts"],"worker_exit":r.returncode,"db_sha256":before,"result_sha256":[r["result_sha256"] for r in receipts],"receipt_sha256":sha((root/"receipt.json").read_bytes())},sort_keys=True))
if __name__=="__main__":
    a=argparse.ArgumentParser();a.add_argument("--workdir",required=True);main(a.parse_args().workdir)

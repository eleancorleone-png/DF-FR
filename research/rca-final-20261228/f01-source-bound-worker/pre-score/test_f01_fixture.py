"""New F01 synthetic adapter preflight; no historical input access."""
import argparse,copy,hashlib,json,os,subprocess,sys
from pathlib import Path
from df_fr_runtime import f01_transfer as E,f01_capture as A,contract as C,task_store as T,worker as W,registry as R,batch_worker as B,projection
def main(root):
    root=Path(root);os.umask(0o077);root.mkdir(mode=0o700)
    checks=[]
    def ck(k,x):assert x,k;checks.append(k)
    def refused(k,f):
        try:f()
        except ValueError:checks.append(k)
        else:raise AssertionError(k)
    sha=lambda b:hashlib.sha256(b).hexdigest()
    raw=E.capture(E.fixture());s=C.parse(raw)
    ck("FIXTURE_SCOPE_STDLIB",s.fixture and s.plan()["scope"]==E.FIXTURE_SCOPE and B.dependency(s) is None and not s.plan()["historical_data_access"])
    def bad(k,v):
        o=json.loads(raw);o[k]=v;return C.parse(C.canonical(o))
    refused("WRONG_SCOPE",lambda:bad("scope",E.SCOPE))
    refused("WRONG_PANEL_PIN",lambda:bad("panel_sha256","0"*64))
    p=E.fixture();p["kind"]=E.SCOPE;p["source"]=E.SOURCE
    refused("SYNTHETIC_RELABEL_REFUSED",lambda:E.capture(p))
    row={"quarter":E.Q0,"survey_quarter":E.Q0-1,"release":"1996-01-01","w":[.6,.4]}
    refused("LATE_RELEASE_REFUSED",lambda:E.target_row(row,E.Q0))
    row["release"]="1995-11-15";row["w"]=[.6,.3]
    refused("NONSIMPLEX_REFUSED",lambda:E.target_row(row,E.Q0))
    fake=root/"invalid-source";fake.write_bytes(b"synthetic invalid")
    refused("BAD_SOURCE_BEFORE_MARKET_OPEN",lambda:A.capture_private(fake,fake,fake,fake,root/"market-must-not-open",root/"capture-hold"))
    ck("NO_TARGET_OR_PANEL_ON_SOURCE_FAILURE",not (root/"capture-hold"/"targets-locked-private.json").exists() and not (root/"capture-hold"/"panel-private.json").exists())
    db=root/"fixture.sqlite";T.init(db);W.init(db);R.init(db)
    refused("GENERIC_ADMISSION_REFUSED",lambda:T.submit(db,raw))
    a=T.submit(db,raw,_captured_experiment=True);k=a["task_key"];rep=T.submit(db,raw,_captured_experiment=True)
    ck("PENDING_DUPLICATE",rep["task_key"]==k and rep["status"]=="ALREADY_ADMITTED")
    refused("DIRECT_EXECUTE_REFUSED",lambda:T.execute(db,k))
    r=subprocess.run([sys.executable,"-B","-m","df_fr_runtime.cli","worker-batch",str(db),"f01-fixture-worker","--max-tasks","1"],capture_output=True,timeout=45)
    (root/"worker.stdout").write_bytes(r.stdout);(root/"worker.stderr").write_bytes(r.stderr)
    ck("ACTUAL_FIXTURE_WORKER_EXIT",r.returncode==0 and not r.stderr)
    z=json.loads(r.stdout);ck("ONE_COMMITTED_GEN1",z["attempted"]==1 and z["outcomes"][0]["status"]=="COMMITTED" and z["outcomes"][0]["generation"]==1)
    before=sha(db.read_bytes());receipt=T.inspect(db,k)["receipt"]
    ck("VERIFIED_FIXTURE",E.verified_receipt(s,receipt) and receipt["result"]["quarters"]==2 and not receipt["result"]["new_scientific_result"])
    bad=copy.deepcopy(receipt);bad["result"]["metrics"]["terminal_wealth"]+=.1;bad["result_sha256"]=C.digest(bad["result"])
    ck("RESEALED_TAMPER_REFUSED",not E.verified_receipt(s,bad))
    def no_compute(*a,**kw):raise AssertionError("PRIMARY_COMPUTED_ON_REPLAY")
    E.actual=no_compute
    rep=W.run_claimed(db,k,"f01-fixture-worker",1)
    ck("REPLAY_NO_PRIMARY",rep["status"]=="REPLAY" and rep["receipt"]==receipt)
    refused("REGISTRY_REFUSED",lambda:R.register(db,"F01-FIXTURE",1,k,1,1,2))
    proj=projection.project(db);details=proj["research_task_details"]
    ck("SEVEN_DOMAINS_FIXTURE_ONLY",len(proj["domains"])==7 and len(details)==1 and details[0]["classification"]==E.FIXTURE_SCOPE and details[0]["decision_eligible"] is False and details[0]["esa_granted"] is False and not details[0]["result_summary"]["scientific_result"])
    ck("NEW_PROJECTION_COUNT",any(x["key"]=="f01-pit25-transfer-receipts" and x["value"]==1 for x in proj["domains"]["research"]))
    with T._open(db,"ro") as con:counts=[con.execute("SELECT COUNT(*) FROM "+x).fetchone()[0] for x in ("tasks","receipts","fixture_worker_claims","research_assets")]
    ck("ONE_LOCAL_RECEIPT_ONLY",counts==[1,1,1,0])
    ck("DB_READBACK_UNCHANGED",sha(db.read_bytes())==before)
    ck("REPEAT_DRAIN_ZERO",B.run(db,"f01-fixture-worker",1)["attempted"]==0 and sha(db.read_bytes())==before)
    out={"status":"PASS_SCOPED_F01_SYNTHETIC_PREFLIGHT","checks":checks,"check_count":len(checks),"db_sha256":before,"worker_stdout_sha256":sha(r.stdout),"worker_stdout_bytes":len(r.stdout),"worker_exit":r.returncode,"source_gets":0,"historical_reads":0,"historical_scores":0,"fixture_receipt":receipt}
    (root/"receipt.json").write_text(json.dumps(out,sort_keys=True,indent=2)+"\n");print(json.dumps({"status":out["status"],"count":len(checks),"sha256":sha((root/"receipt.json").read_bytes())}))
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--workdir",required=True);main(p.parse_args().workdir)

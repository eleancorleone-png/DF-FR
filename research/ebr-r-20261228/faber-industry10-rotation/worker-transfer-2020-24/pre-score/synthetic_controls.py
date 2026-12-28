"""Actual synthetic engineering preflight; no historical file read."""
import argparse,copy,hashlib,json,os,subprocess,sys
from pathlib import Path
from df_fr_runtime import faber_fixed as e,faber_compute as science,faber_capture,contract as c,task_store as ts,worker as w,registry as reg,batch_worker as bw,projection
def main(root):
 root=Path(root);root.mkdir(mode=0o700);os.umask(0o077)
 checks=[]
 def check(k,ok):assert ok,k;checks.append(k)
 def refused(k,f):
  try:f()
  except ValueError:checks.append(k)
  else:raise AssertionError(k)
 panel=science.fixture();payload=e.capture_panel(panel);spec=c.parse(payload)
 check("FIXTURE_SCOPE",type(spec) is e.FaberSpec and spec.fixture and spec.plan()["scope"]==e.FIXTURE_SCOPE and not spec.plan()["historical_data_access"])
 check("STDLIB_DEPENDENCY",bw.dependency(spec) is None)
 wrong=json.loads(payload);wrong["scope"]=e.SCOPE
 refused("WRONG_SCOPE",lambda:c.parse(c.canonical(wrong)))
 bad=copy.deepcopy(panel);bad["kind"]="FIXED_EXPOSED_HISTORICAL_ONLY";bad["source_sha256"]=e.SOURCE
 refused("FIXTURE_RELABEL_REFUSED",lambda:e.capture_panel(bad))
 bad=copy.deepcopy(panel);bad["dates"].pop()
 refused("MISSING_MONTH_REFUSED",lambda:e.capture_panel(bad))
 fake=root/"wrong-source.zip";fake.write_bytes(b"not a source")
 refused("WRONG_SOURCE_REFUSED",lambda:faber_capture.private_capture(fake,root/"never.json"))
 check("NO_CAPTURE_OUTPUT",not (root/"never.json").exists())
 db=root/"fixture.sqlite";ts.init(db);w.init(db);reg.init(db)
 refused("GENERIC_ADMISSION_REFUSED",lambda:ts.submit(db,payload))
 a=ts.submit(db,payload,_captured_experiment=True);repeat=ts.submit(db,payload,_captured_experiment=True)
 check("DUPLICATE_PENDING_STABLE",a["task_key"]==repeat["task_key"] and repeat["status"]=="ALREADY_ADMITTED")
 key=a["task_key"];refused("DIRECT_EXECUTE_REFUSED",lambda:ts.execute(db,key))
 with ts._open(db,"ro") as con:check("PRE_MAIN_COUNTS",[con.execute("SELECT COUNT(*) FROM "+n).fetchone()[0] for n in ("tasks","receipts","fixture_worker_claims","research_assets")]==[1,0,0,0])
 r=subprocess.run([sys.executable,"-B","-m","df_fr_runtime.cli","worker-batch",str(db),"faber-fixture-worker","--max-tasks","1"],capture_output=True,timeout=60)
 (root/"worker.stdout").write_bytes(r.stdout);(root/"worker.stderr").write_bytes(r.stderr)
 check("ACTUAL_WORKER_EXIT",r.returncode==0 and r.stderr==b"")
 result=json.loads(r.stdout);check("ONE_COMMITTED_GEN1",result["attempted"]==1 and result["outcomes"][0]["status"]=="COMMITTED" and result["outcomes"][0]["generation"]==1)
 before=hashlib.sha256(db.read_bytes()).hexdigest()
 found=ts.inspect(db,key);receipt=found["receipt"]
 check("FIXTURE_RECEIPT",found["state"]=="COMPLETED" and receipt["scope"]==e.FIXTURE_SCOPE and receipt["result"]["checks"]==1620)
 badr=copy.deepcopy(receipt);badr["result"]["arms"]["strict"]["25"]["cagr"]+=.01
 badr["result_sha256"]=c.digest(badr["result"])
 check("TAMPER_RESEALED_REFUSED",not e.verified_receipt(spec,badr))
 # Verify by separate reopened DB access, with in-process primary compute sentinel.
 def no_compute(*a,**k):raise AssertionError("REPLAY_COMPUTED")
 science.compute=no_compute
 replay=w.run_claimed(db,key,"faber-fixture-worker",1)
 check("REOPEN_REPLAY_NO_COMPUTE",replay["status"]=="REPLAY" and replay["receipt"]==receipt)
 refused("REGISTRY_REFUSED",lambda:reg.register(db,"FABER-FIXTURE",1,key,1,1,2))
 m=projection.project(db);details=m["research_task_details"]
 check("PROJECTION_FIXTURE_ONLY",len(details)==1 and details[0]["classification"]==e.FIXTURE_SCOPE and details[0]["receipt_status"]=="VERIFIED_LOCAL_RECEIPT" and details[0]["decision_eligible"] is False and details[0]["esa_granted"] is False and not details[0]["result_summary"]["scientific_result"])
 check("SEVEN_DOMAINS",len(m["domains"])==7)
 with ts._open(db,"ro") as con:check("POST_MAIN_COUNTS",[con.execute("SELECT COUNT(*) FROM "+n).fetchone()[0] for n in ("tasks","receipts","fixture_worker_claims","research_assets")]==[1,1,1,0])
 check("READBACK_DB_UNCHANGED",hashlib.sha256(db.read_bytes()).hexdigest()==before)
 again=bw.run(db,"faber-fixture-worker",1);check("REPEAT_DRAIN_ZERO",again["attempted"]==0)
 check("REPEAT_DB_UNCHANGED",hashlib.sha256(db.read_bytes()).hexdigest()==before)
 out={"status":"PASS_SCOPED_FABER_SYNTHETIC_WORKER_PREFLIGHT","checks":checks,"count":len(checks),"worker_stdout_sha256":hashlib.sha256(r.stdout).hexdigest(),"worker_stdout_bytes":len(r.stdout),"worker_exit":r.returncode,"fixture_result_sha256":receipt["result_sha256"],"fixture_db_sha256":before,"historical_source_reads":0,"historical_scoring_runs":0,"no_real_orders":True}
 (root/"receipt.json").write_text(json.dumps(out,sort_keys=True)+"\n");print(json.dumps(out,sort_keys=True))
if __name__=="__main__":
 p=argparse.ArgumentParser();p.add_argument("--workdir",required=True);main(p.parse_args().workdir)

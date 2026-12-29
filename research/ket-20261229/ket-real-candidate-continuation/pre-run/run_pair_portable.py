"""One-time approved engineering-only admission of Hold5 and Equal10.
Run only after pre-run fixed independent review. No strict rerun, no new data."""
import argparse,json,os,hashlib,subprocess,sys,time
from pathlib import Path
from df_fr_runtime import contract as C,task_store as T,worker as W,registry as R,batch_worker as B,source_bound_portfolio as S
from df_fr_runtime import __version__
ap=argparse.ArgumentParser();ap.add_argument("--root",type=Path,required=True);ap.add_argument("--base",type=Path,required=True);args=ap.parse_args()
ROOT=args.root;BASE=args.base
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(x):return hashlib.sha256(x).hexdigest()
def readpin(p,h):need(p.is_file() and not p.is_symlink(),"PATH");raw=p.read_bytes();need(sha(raw)==h,"PIN");return raw
def write(p,obj):
 raw=C.canonical(obj)
 with p.open("xb") as f:f.write(raw);f.flush();os.fsync(f.fileno())
 need(p.read_bytes()==raw,"READBACK");return sha(raw)
def refuses(fn):
 try:fn()
 except (ValueError,TypeError,KeyError):return True
 return False
def main():
 os.umask(0o077)
 need(S.module_sha()=="b5d01d2d572d49772a68f96d271666f5f42a59ee889b1a8f1992f3e8287edc57","MODULE_PIN")
 expected=json.loads(readpin(ROOT/"source-map.json","2fae04e18b33b792c11f0dde46b2c7309309d653ea2f182c4b0b3d831efc52bb"))["new"]
 need(all(sha((ROOT/"candidate"/n).read_bytes())==h for n,h in expected.items()),"CANDIDATE_TREE_PIN")
 out=ROOT/"actual-run";out.mkdir(mode=0o700,exist_ok=False)
 panel=readpin(BASE/"ket03-run/panel-private.json",S.PROFILE["panel_sha256"])
 specs=[];meta=[]
 for label,policy in (("hold5","COMBO_TOP3_HOLD5"),("equal","EQUAL10_COMPARATOR")):
  p=S.PROFILES[policy];tr=BASE/"ket-target-run"/(label+"-targets-private.json")
  raw=S.capture(readpin(tr,p["target_file_sha256"]),panel);spec=C.parse(raw)
  need(spec.plan()["decision_eligible"] is False and B.dependency(spec) is None,"SPEC_SCOPE")
  need(spec.profile()==p and spec.spec_sha256==sha(raw),"PROFILE_BIND")
  specs.append((label,raw,spec))
  meta.append({"policy":label,"profile_id":S.PROFILE_IDS[policy],"profile_sha256":C.digest(p),"target_file_sha256":p["target_file_sha256"],"target_expression_sha256":p["target_expression_sha256"],"spec_sha256":spec.spec_sha256,"run_id":spec.run_id})
 need(len({s.spec_sha256 for _,_,s in specs})==2 and len({x["run_id"] for x in meta})==2,"DISTINCT_CANDIDATES")
 lock=write(out/"pre-main-lock.json",{"scope":"TWO_REVIEWED_EXPOSED_ENGINEERING_PATHS_ONLY","candidates":meta,"common_cost_bp":25,"common_months":60,"common_panel_sha256":S.PROFILE["panel_sha256"],"strict_worker_runs":0,"new_financial_science":False})
 db=out/"tasks.sqlite";T.init(db);W.init(db);R.init(db);admissions=[]
 for label,raw,s in specs:
  need(refuses(lambda:T.submit(db,raw)),"GENERIC_REFUSAL")
  r=T.submit(db,raw,_captured_experiment=True);d=T.submit(db,raw,_captured_experiment=True)
  need(r["status"]=="ADMITTED" and d["status"]=="ALREADY_ADMITTED" and r["task_key"]==d["task_key"],"ADMIT_ONCE")
  admissions.append({"policy":label,"first":r,"duplicate":d})
 write(out/"admission.json",{"lock_sha256":lock,"admissions":admissions})
 run=subprocess.run([sys.executable,"-B","-m","df_fr_runtime.cli","worker-batch",str(db),"ket-reviewed-pair-worker","--max-tasks","2"],capture_output=True,timeout=90,check=False)
 (out/"worker.stdout").write_bytes(run.stdout);(out/"worker.stderr").write_bytes(run.stderr)
 need(run.returncode==0 and run.stderr==b"","WORKER_EXIT")
 w=json.loads(run.stdout);need(w["attempted"]==2 and len(w["outcomes"])==2,"TWO_WORKER_ATTEMPTS")
 need(all(x["status"]=="COMMITTED" and x["generation"]==1 for x in w["outcomes"]),"TWO_COMMITTED_GENERATION_ONE")
 results=[]
 for (label,raw,s),a in zip(specs,admissions):
  key=a["first"]["task_key"];f=T.inspect(db,key);r=f["receipt"];m=r["result"]["metrics"];prior=S.PRIORS[s.profile()["policy_id"]]
  need(f["state"]=="COMPLETED" and S.verified_receipt(s,r),"VERIFIED_RECEIPT")
  need(r["decision_eligible"] is False and r["result"]["real_orders"]==0,"RESEARCH_SCOPE")
  delta=max(abs(m[k]-prior[k]) for k in prior)
  need(S.close(m,prior) and m==prior,"ARCHIVE_EXACT_PARITY")
  results.append({"policy":label,"task_key":key,"profile_sha256":C.digest(s.profile()),"spec_sha256":s.spec_sha256,"result_sha256":r["result_sha256"],"receipt_sha256":C.digest(r),"max_absolute_prior_metric_difference":delta,"old_exact_numeric_metrics":m==prior})
 with T._open(db,"ro") as con:counts=[con.execute("SELECT COUNT(*) FROM "+z).fetchone()[0] for z in ("tasks","receipts","fixture_worker_claims","research_assets")]
 need(counts==[2,2,2,0],"COUNTS")
 before=sha(db.read_bytes())
 # Replay verification may recompute independent oracle; no primary execution.
 def forbidden(*a,**kw):raise AssertionError("NO_PRIMARY_ON_REPLAY")
 S.actual=forbidden
 for a in admissions:
  rep=W.run_claimed(db,a["first"]["task_key"],"ket-reviewed-pair-worker",1);need(rep["status"]=="REPLAY","REPLAY")
 need(B.run(db,"ket-reviewed-pair-worker",2)["attempted"]==0 and sha(db.read_bytes())==before,"REOPEN_IMMUTABLE")
 need(sha((BASE/"ket03-run/panel-private.json").read_bytes())==S.PROFILE["panel_sha256"],"PANEL_UNCHANGED")
 for label,_,s in specs:need(sha((BASE/"ket-target-run"/(label+"-targets-private.json")).read_bytes())==s.profile()["target_file_sha256"],"TARGET_UNCHANGED")
 result={"status":"PASS_TWO_REVIEWED_EXPOSED_ENGINEERING_WORKER_PATHS","version":__version__,"scope":"Exposed historical prior fixed engineering parity only","lock_sha256":lock,"results":results,"task_counts":counts,"private_db_sha256":before,"actual_worker_runs":2,"strict_worker_runs":0,"new_scientific_results":0,"real_orders":0,"old_strict_r2_is_separate":True}
 h=write(out/"receipt.json",result)
 print(json.dumps({"status":result["status"],"receipt_sha256":h,"actual_worker_runs":2,"old_exact":[x["old_exact_numeric_metrics"] for x in results],"max_prior_delta":[x["max_absolute_prior_metric_difference"] for x in results],"task_counts":counts}))
if __name__=="__main__":main()


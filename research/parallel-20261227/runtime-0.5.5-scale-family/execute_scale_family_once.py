"""One fixed small engineering profile on a copy of prior DB, same local task store."""
from pathlib import Path
import hashlib,json,sqlite3,shutil,subprocess,sys,time
HERE=Path(__file__).resolve().parent
OLD=HERE.parent/"stage-b-research-catalog-20261227/catalog-contract.sqlite"
DB=HERE/"family-engineering.sqlite";LOG=HERE/"scale-family-actual-commands.jsonl"
CLI=HERE/"venv/bin/df-fr";PY=HERE/"venv/bin/python"
C1="074fdf8aabe03fce465fbdd670aff35e5c0e36bba0f4a0f1deb88cfc8db7b834"
C2="0e51a7f306cc91e19b842d0fa6fb4eb72d64d89ec4f79c1cf4f447644b36a354"
P1="7c47d1a90e30df0b0c64204bfc6dc1f30e9a3c21fd13a8c93edcb633cf8a6ce6"
P2="e15eabb6ed5f702b196706efa3a997a2f65dfd3e7be2aefe97e3361885d13baa"
CORE=HERE/"wheelhouse/df_fr_runtime-0.5.5-py3-none-any.whl";CORE_SHA="f69d7607865c0cab1b3e881aec8e699b760d7d803e6dea3aa2531ca5150391fe"
W2=HERE/"wheelhouse/df_fr_fixed_research_catalog-0.5.0-py3-none-any.whl";W2_SHA="b2f779a672057b78623eb74009b45674ddc3a40c6d5385f49d85cdd913a5781a"
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
if DB.exists() or LOG.exists():raise RuntimeError("EXISTING_FIXED_FAMILY_RUN")
old_sha=sha(OLD)
with sqlite3.connect(OLD.as_uri()+"?mode=ro",uri=True) as c:
 old_keys=[r[0] for r in c.execute("SELECT task_key FROM tasks ORDER BY task_key")]
 assert len(old_keys)==2 and c.execute("SELECT count(*) FROM receipts").fetchone()==(2,)
shutil.copyfile(OLD,DB)
assert sha(DB)==old_sha
with LOG.open("x") as log:
 def call(label,args,expected=0):
  t=time.perf_counter();r=subprocess.run(list(map(str,args)),capture_output=True,text=True)
  row={"label":label,"exit_code":r.returncode,"seconds":time.perf_counter()-t}
  try:row["output"]=json.loads(r.stdout if not r.returncode else r.stderr)
  except ValueError:row["stdout"]=r.stdout;row["stderr"]=r.stderr
  log.write(json.dumps(row,sort_keys=True)+"\n");log.flush()
  if r.returncode!=expected:raise RuntimeError("COMMAND_EXIT_"+label)
  return row.get("output")
 def cli(label,*args,expected=0):return call(label,[CLI,*args],expected)
 def sub(label,id,cat,pin,expected=0):return cli(label,"research-catalog-submit",DB,id,"--catalog-sha256",cat,"--profile-sha256",pin,expected=expected)
 def read(label,key):return cli(label,"task-status",DB,key)
 def batch(label):return cli(label,"worker-batch",DB,"scale-family-small-fixed","--max-tasks",1)
 before=[read("old_fixture_read_before",k) for k in old_keys]
 assert all(r["state"]=="COMPLETED" and r["receipt"]["scientific_result"] is False for r in before)
 assert cli("catalog_v04_list","research-catalog-list","--catalog-sha256",C1)["catalog_release"]=="0.4.0"
 assert sub("wrong_profile_pin","SCALE_PRIOR_CHECK_01",C1,P2,expected=2)["reason"]=="CATALOG_PROFILE_PIN_MISMATCH"
 a=sub("admit_one_small_profile","SCALE_PRIOR_CHECK_01",C1,P1);key=a["task_key"];assert a["state"]=="PENDING"
 assert cli("direct_run_denied","task-run",DB,key,expected=2)["reason"]=="RESEARCH_EXPERIMENT_WORKER_REQUIRED"
 # The single new engineering computation.
 r=batch("one_small_fixed_worker_compute")
 assert r["attempted"]==1 and len(r["outcomes"])==1 and r["outcomes"][0]["status"]=="COMMITTED"
 complete=read("mini_profile_read",key)
 rc=complete["receipt"]["result"]["resource_counters"]
 assert rc["candidate_scoring_calls"]==432 and complete["receipt"]["result"]["scientific_result"] is False
 assert sha(CORE)==CORE_SHA and sha(W2)==W2_SHA
 call("data_only_catalog_version_upgrade",[sys.executable,"-m","pip","--python",PY,"install","--no-index","--no-deps",W2])
 assert sha(CORE)==CORE_SHA
 listed=cli("catalog_v05_list","research-catalog-list","--catalog-sha256",C2)
 assert listed["catalog_release"]=="0.5.0" and len(listed["profiles"])==4
 assert read("mini_old_captured_version_read",key)==complete
 same=sub("same_profile_new_catalog_replay","SCALE_PRIOR_CHECK_01",C2,P1)
 assert same["status"]=="ALREADY_ADMITTED" and same["spec_sha256"]==a["spec_sha256"]
 old_repeat=sub("old_integer_profile_replay","PROBE_ALPHA",C2,"ec8770665d8bf33e4adbc9343e75e4c4e40df65b7524dc3190f36d39ca06b4f4")
 assert old_repeat["status"]=="ALREADY_ADMITTED"
 assert batch("no_repeat_compute")["attempted"]==0
 assert [read("old_fixture_read_after",k) for k in old_keys]==before
 assert cli("registry_qualification_denied","registry-register",DB,"small-family-check",1,key,1,1,2,expected=2)["reason"]=="RESEARCH_EXPERIMENT_NOT_ASSET_ADMISSION"
 v=cli("projection","runtime-status",DB)
 assert len(v["task_history"])==3
 assert next(r["value"] for r in v["domains"]["research"] if r["key"]=="catalog-scale-family-engineering-receipts")==1
 assert next(r["value"] for r in v["domains"]["research"] if r["key"]=="catalog-contract-fixture-receipts")==2
 with sqlite3.connect(DB.as_uri()+"?mode=ro",uri=True) as c:
  counts=[c.execute("SELECT count(*) FROM "+n).fetchone()[0] for n in ("tasks","receipts","fixture_worker_claims","research_assets")]
 assert counts==[3,3,3,0] and sha(OLD)==old_sha
 print(json.dumps({"task_key":key,"result_sha256":complete["receipt"]["result_sha256"],"counters":rc,
                   "counts":counts,"old_db_sha256":old_sha,"core_wheel_sha256":sha(CORE)}))

"""One local engineering fixture DB across reviewed data catalog upgrades."""
import hashlib,json,os,sqlite3,subprocess,sys,time
from pathlib import Path
HERE=Path(__file__).resolve().parent
CLI=HERE/"venv/bin/df-fr";PY=HERE/"venv/bin/python"
DB=HERE/"catalog-contract.sqlite";LOG=HERE/"catalog-actual-commands.jsonl"
C1="14f6108ef2efcf716562a3067f9aa4176b7270ff5a04be402b36617b34639883"
C2="78e6e1c9fb160349c9b6f5bb8d0939035e55fabf88f94e5990750de48efbf704"
C3="a5ed34a87e97ee2a8fb80c05798cb8b294fe7c8610db9d7e85dea261778a3615"
A="ec8770665d8bf33e4adbc9343e75e4c4e40df65b7524dc3190f36d39ca06b4f4"
B="528c29323d788df860eee89242f3691f81f441bc21020e26cfacebfb7bd37c9e"
BAD="30f7b8233a013563b2088b908df27d14081468177f954097411e8296291d2c80"
WHEEL_PINS={"0.1.0":"57b1bd59d397baf86719733505c665b837e77e46d8962d4fe76b3a5bae45bc48",
 "0.2.0":"c0a9d35ca63d7d5daa534fda850151303ea31235bbf10e29fb25cb9ed265da49",
 "0.3.0":"15a78bccced87dae73219beb47aa47a0972d8703ec4189d10df8992b94def175"}
CORE_PATH=HERE/"wheelhouse/df_fr_runtime-0.5.4-py3-none-any.whl"
CORE_SHA="7868ffbb8504c3577f6348fad97b523c2afe8b9b250c6028e4e24949ead251e6"
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(CORE_PATH)==CORE_SHA
if DB.exists() or LOG.exists():raise RuntimeError("NO_DUPLICATE_FIXTURE_RUN")
with LOG.open("x") as log:
 def call(label,args,expected=0):
  t=time.perf_counter();p=subprocess.run(list(map(str,args)),capture_output=True,text=True)
  row={"label":label,"exit_code":p.returncode,"seconds":time.perf_counter()-t}
  try:row["output"]=json.loads(p.stdout if not p.returncode else p.stderr)
  except ValueError:row["stdout"]=p.stdout;row["stderr"]=p.stderr
  log.write(json.dumps(row,sort_keys=True)+"\n");log.flush()
  if p.returncode!=expected:raise RuntimeError("COMMAND_EXIT_"+label)
  return row.get("output",None)
 def cli(label,*args,expected=0):return call(label,[CLI,*args],expected)
 def install(v):
  wheel=HERE/f"wheelhouse/df_fr_fixed_research_catalog-{v}-py3-none-any.whl"
  assert sha(wheel)==WHEEL_PINS[v]
  call("data_only_offline_upgrade_"+v,[sys.executable,"-m","pip","--python",PY,"install","--no-index","--no-deps",wheel])
  assert sha(CORE_PATH)==CORE_SHA
 def sub(label,id,cp,pp,expected=0):
  return cli(label,"research-catalog-submit",DB,id,"--catalog-sha256",cp,"--profile-sha256",pp,expected=expected)
 def batch(label):
  return cli(label,"worker-batch",DB,"catalog-fixture","--max-tasks",1)
 def status(label,key):return cli(label,"task-status",DB,key)
 def listed(label,pin):return cli(label,"research-catalog-list","--catalog-sha256",pin)
 assert listed("v1_read_only_listing",C1)["catalog_release"]=="0.1.0"
 assert cli("wrong_catalog_pin","research-catalog-list","--catalog-sha256","0"*64,expected=2)["reason"]=="CATALOG_INSTALLED_PIN_MISMATCH"
 cli("init_one_db","task-init",DB);cli("worker_init_same_db","worker-init",DB)
 assert sub("unknown_profile","PROBE_UNKNOWN",C1,A,expected=2)["reason"]=="CATALOG_PROFILE_NOT_FOUND"
 assert sub("wrong_profile_pin","PROBE_ALPHA",C1,B,expected=2)["reason"]=="CATALOG_PROFILE_PIN_MISMATCH"
 a=sub("admit_A_v1","PROBE_ALPHA",C1,A);key_a=a["task_key"];assert a["status"]=="ADMITTED"
 assert cli("direct_run_refused","task-run",DB,key_a,expected=2)["reason"]=="RESEARCH_EXPERIMENT_WORKER_REQUIRED"
 r=batch("compute_A_once");assert r["attempted"]==1 and r["outcomes"][0]["status"]=="COMMITTED"
 a1=status("read_A_v1",key_a);assert a1["receipt"]["result"]["sum"]==6
 install("0.2.0");assert listed("v2_read_only_listing",C2)["catalog_release"]=="0.2.0"
 assert status("read_A_after_catalog_upgrade",key_a)==a1
 again=sub("same_profile_v2_no_readmission","PROBE_ALPHA",C2,A)
 assert again["status"]=="ALREADY_ADMITTED" and again["spec_sha256"]==a["spec_sha256"]
 assert batch("no_duplicate_A_compute")["attempted"]==0
 b=sub("admit_B_new_profile","PROBE_BETA",C2,B);key_b=b["task_key"];assert b["status"]=="ADMITTED"
 r=batch("compute_B_once");assert r["attempted"]==1 and r["outcomes"][0]["status"]=="COMMITTED"
 b1=status("read_B_v2",key_b);assert b1["receipt"]["result"]["sum"]==10
 install("0.3.0");assert listed("v3_NEGATIVE_CONTROL_listing",C3)["catalog_release"]=="0.3.0"
 assert sub("same_name_changed_profile_conflict","PROBE_ALPHA",C3,BAD,expected=2)["reason"]=="TASK_SPEC_CONFLICT"
 assert status("read_A_with_replaced_profile",key_a)==a1
 assert status("read_B_with_replaced_profile",key_b)==b1
 assert batch("no_run_for_conflict")["attempted"]==0
 install("0.2.0") # restore intended additive catalog, not the negative-control version
 assert status("read_A_restored_catalog",key_a)==a1
 assert status("read_B_restored_catalog",key_b)==b1
 cli("registry_init_same_db","registry-init",DB)
 assert cli("registry_fixture_qualification_refusal","registry-register",DB,"probe-ref",1,key_a,1,1,2,expected=2)["reason"]=="RESEARCH_EXPERIMENT_NOT_ASSET_ADMISSION"
 view=cli("projection","runtime-status",DB)
 assert "PLUS_FIXED_CATALOG_CONTRACT_FIXTURE" in view["scope"]
 assert all(t["scope"]=="FIXED_DECLARATIVE_RESEARCH_CONTRACT_FIXTURE" for t in view["task_history"])
 assert next(x["value"] for x in view["domains"]["research"] if x["key"]=="catalog-contract-fixture-receipts")==2
 with sqlite3.connect(DB.as_uri()+"?mode=ro",uri=True) as c:
  counts=[c.execute("select count(*) from "+n).fetchone()[0] for n in ("tasks","receipts","fixture_worker_claims","research_assets")]
 assert counts==[2,2,2,0]
 print(json.dumps({"A":a1["receipt"],"B":b1["receipt"],"counts":counts,"core_wheel_sha256":sha(CORE_PATH)}))

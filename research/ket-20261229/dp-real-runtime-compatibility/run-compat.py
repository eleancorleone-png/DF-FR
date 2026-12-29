"""One private real-data compatibility phase per explicit command.
Development command never opens observation economic cells. OBS requires external exact lock pin.
All full values/paths/results/logs stay local. Only safe phase receipt is printed.
"""
import argparse,base64,csv,hashlib,json,os,sqlite3,subprocess,sys,time,zipfile
from datetime import datetime,timezone
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument("phase",choices=("development","observation"))
for k in ("prepared","prior","runtime-wheel","runtime-source-map","build-cache","science-cache","out"):p.add_argument("--"+k,type=Path,required=True)
p.add_argument("--expected-lock-sha");v=p.parse_args();os.umask(0o077)
def sha(b):return hashlib.sha256(b).hexdigest()
def canon(x):return json.dumps(x,sort_keys=True,separators=(",",":")).encode()
def h(p):return sha(p.read_bytes())
def pin(p,d):assert p.is_file() and not p.is_symlink();b=p.read_bytes();assert sha(b)==d;return b
def save(root,n,x):
 b=canon(x);f=root/n
 with f.open("xb") as g:g.write(b);g.flush();os.fsync(g.fileno())
 assert f.read_bytes()==b;return sha(b)
proto=json.loads(pin(v.prepared/"protocol.json","51989dd510c5c31784dbd246440125df53cb8727ab73be2208dfa35273c4c5f4"))
pin(v.prepared/"capture-producer.py","4194c8b3ece9603aeffeeaa377fdb5d6138961e24d659e05e6a1c3289aabb789")
pin(v.prepared/"finite_supply.py",proto["finite_supply_sha256"])
m=json.loads(pin(v.runtime_source_map,proto["runtime_source_map_sha256"]));expected=m["new"]
pin(v.runtime_wheel,proto["runtime_wheel_sha256"])
assert sys.version_info[:2]==(3,12)
build_deps={"pip-26.3.1-py3-none-any.whl":"5a08f47025d7d2502ca1434017098ba9ad26ab253cbfde8065aa4accc0d22afb","setuptools-84.2.1-py3-none-any.whl":"ca140b45d5325a9478f880e351484f62fef15f336462e449ca0c03c873d589c2","wheel-0.48.0-py3-none-any.whl":"3217dcc807155e45db462d7ef2431f5ddda0d7273b700d05a67b271ceb1287ab","packaging-26.3-py3-none-any.whl":"d7193f7c8e4e93f444fde0262bf90af30e16fa0ad0ad44cb553c87339b23cd1c"}
science_deps={"numpy-2.3.5-cp312-cp312-manylinux_2_27_x86_64.manylinux_2_28_x86_64.whl":"0d8163f43acde9a73c2a33605353a4f1bc4798745a8b1d73183b28e5b435ae28","deap-1.4.3-cp312-cp312-manylinux_2_5_x86_64.manylinux1_x86_64.manylinux_2_17_x86_64.manylinux2014_x86_64.whl":"c34f5d132ac23f7554c3a71b6e9c0c402505c0e0b3bcacabd211ddc6283043b8"}
assert all(h(v.build_cache/n)==z for n,z in build_deps.items()) and all(h(v.science_cache/n)==z for n,z in science_deps.items())
out=v.out;py=out/"venv/bin/python";cli=out/"venv/bin/df-fr";db=out/"task.sqlite"
phaseout=out/v.phase
if v.phase=="development":
 assert v.expected_lock_sha is None and not out.exists();out.mkdir(mode=0o700,exist_ok=False)
else:
 assert type(v.expected_lock_sha) is str and out.is_dir() and not phaseout.exists()
 assert len(v.expected_lock_sha)==64 and all(c in "0123456789abcdef" for c in v.expected_lock_sha)
phaseout.mkdir(mode=0o700,exist_ok=False)
env=dict(os.environ,PIP_NO_INDEX="1",PIP_DISABLE_PIP_VERSION_CHECK="1",PIP_CONFIG_FILE="/dev/null",PYTHONDONTWRITEBYTECODE="1",OMP_NUM_THREADS="1",OPENBLAS_NUM_THREADS="1");env.pop("PYTHONPATH",None)
timings=[]
def run(*args,inp=None,refused=False,env=env):
 t=time.monotonic();r=subprocess.run(list(map(str,args)),input=inp,env=env,capture_output=True,timeout=120)
 timings.append({"command":Path(str(args[0])).name,"action":str(args[1]) if len(args)>1 else "","wall_seconds":time.monotonic()-t,"returncode":r.returncode})
 with (phaseout/"private-commands.log").open("ab") as f:f.write(r.stdout+r.stderr)
 if refused:
  assert r.returncode==2 and not r.stdout;return json.loads(r.stderr)
 # Avoid leaking private traceback or values if an actual step fails.
 if r.returncode!=0:raise RuntimeError("PRIVATE_PHASE_COMMAND_FAILED_LOG_RETAINED_"+str(r.returncode))
 return r.stdout
def call(*args,inp=None):return json.loads(run(cli,*args,inp=inp))
def refuse(*args,inp=None):return run(cli,*args,inp=inp,refused=True)
packaged={k[4:]:z for k,z in expected.items() if k.startswith("src/df_fr_runtime/")}
if v.phase=="development":
 run(sys.executable,"-m","venv","--without-pip",out/"venv")
 run(py,"-m","pip","install","--no-index","--no-deps",*(v.build_cache/n for n in build_deps),*(v.science_cache/n for n in science_deps),env=dict(env,PYTHONPATH=str(v.build_cache/"pip-26.3.1-py3-none-any.whl")))
 run(py,"-m","pip","install","--no-index","--no-deps",v.runtime_wheel)
 # No rebuild: use exactly previously verified installed-wheel bytes in new isolated venv.
 site=out/"venv/lib/python3.12/site-packages";assert all(h(site/n)==z for n,z in packaged.items())
 recfile,=list(site.glob("df_fr_runtime-*.dist-info/RECORD"));count=0
 for n,d,size in csv.reader(recfile.read_text().splitlines()):
  if not d:continue
  q=(site/n).resolve();assert q.is_relative_to(out.resolve()/"venv")
  b=q.read_bytes();assert d=="sha256="+base64.urlsafe_b64encode(hashlib.sha256(b).digest()).decode().rstrip("=") and int(size)==len(b);count+=1
 deps=json.loads(run(py,"-B","-c",'import numpy,deap,json; from importlib.metadata import version; from df_fr_runtime import typed_rank_contract as T, typed_rank_batch_contract as B; T.pin();B.pin();print(json.dumps({"numpy":version("numpy"),"deap":version("deap"),"typed_prepare_dependency":T.dependency(T.parse_obj(T.obj("prepare","0"*64))),"batch_prepare_dependency":B.dependency(B.parse_obj(B.obj(0,"prepare","0"*64))),"old_primary_runs":0}))'))
 assert deps=={"numpy":"2.3.5","deap":"1.4.3","typed_prepare_dependency":None,"batch_prepare_dependency":None,"old_primary_runs":0}
 save(out,"installation-safe-receipt.json",{"runtime_wheel_sha256":proto["runtime_wheel_sha256"],"source_map_sha256":proto["runtime_source_map_sha256"],"package_source_files":len(packaged),"installed_RECORD":count,"dependencies":deps,"new_builds":0,"formal_deployment":False})
 call("task-init",db);call("worker-init",db);call("registry-init",db)
else:
 site=out/"venv/lib/python3.12/site-packages";assert all(h(site/n)==z for n,z in packaged.items())
 # External independently fixed receipt pin; must match current actual DEV state/claim before any raw OBS access.
 seal=json.loads(pin(out/"pre-observation-lock.json",v.expected_lock_sha))
 key=seal["parent"]["task_key"];d=call("task-status",db,key);w=call("worker-status",db,key)
 assert d["state"]=="COMPLETED" and w["claim"]["state"]=="COMMITTED" and w["claim"]["generation"]==1 and sha(canon(d))==seal["parent_status_sha256"]
 assert sha(canon(d["receipt"]))==seal["parent"]["receipt_sha256"] and d["receipt"]["result"]["lock_sha256"]==seal["selection_lock_sha256"]
# Actual raw adapter invocation. Fixed paths/source identity; no arbitrary runtime script loader.
capargs=[py,"-B",v.prepared/"capture-producer.py",v.phase,"--protocol",v.prepared/"protocol.json","--zip",v.prior/"private.zip","--prior-protocol",v.prior/"protocol-r3.json","--prior-capture",v.prior/"capture.json","--prior-trial",v.prior/"trial-r3.py","--out",phaseout/"capture"]
if v.phase=="observation":
 capargs+=["--parent-status",out/"development/private-task-status.json","--parent-lock",out/"pre-observation-lock.json","--parent-lock-sha",v.expected_lock_sha,"--dev-profile",out/"development/capture/private-profile.json"]
capture=json.loads(run(*capargs));c=capture["receipt"];cap=phaseout/"capture"
assert capture["safe_receipt_sha256"]==h(cap/"safe-capture-receipt.json") and c["phase"]==v.phase and c["raw_values_displayed"]==0
raw=pin(cap/"private-profile.json",c["profile_sha256"]);mr=pin(cap/"catalog-metadata.json",c["catalog_metadata_sha256"]);man=json.loads(mr);q=man["profiles"][0]
assert len(mr)<=16384 and b'"ticks"' not in mr and b'"dictionary"' not in mr and len(raw)<=131072
# Standard wheel builder, identity-only catalog, no data-bearing payload in wheel.
wheel_builder="""
from wheel.wheelfile import WheelFile
import sys
from pathlib import Path
p=Path(sys.argv[1]);v=sys.argv[2];d='df_fr_fixed_research_catalog-'+v+'.dist-info/'
with WheelFile(str(p),'w') as w:
 w.writestr('df_fr_fixed_research_catalog/catalog.json',sys.stdin.buffer.read(16385))
 w.writestr(d+'METADATA','Metadata-Version: 2.1\\nName: df-fr-fixed-research-catalog\\nVersion: '+v+'\\n')
 w.writestr(d+'WHEEL','Wheel-Version: 1.0\\nGenerator: wheel\\nRoot-Is-Purelib: true\\nTag: py3-none-any\\n')
"""
version=man["release"];wheel=phaseout/("df_fr_fixed_research_catalog-"+version+"-py3-none-any.whl")
run(py,"-B","-c",wheel_builder,wheel,version,inp=mr)
with zipfile.ZipFile(wheel) as z:
 assert len(z.namelist())==4 and z.read("df_fr_fixed_research_catalog/catalog.json")==mr and all(not n.endswith(".py") for n in z.namelist())
run(py,"-m","pip","install","--no-index","--no-deps",wheel)
args=("research-catalog-submit",db,q["experiment_id"],"--catalog-sha256",sha(mr),"--profile-sha256",sha(canon(q)),"--data-stdin")
ad=call(*args,inp=raw);assert ad["status"]=="ADMITTED" and ad["state"]=="PENDING"
key=ad["task_key"];adsha=save(phaseout,"admission.json",ad)
# One main worker attempt for this phase only, no retries.
dr=call("worker-batch",db,"dp-compat-"+v.phase+"-1","--max-tasks","1");drsha=save(phaseout,"worker.json",dr)
assert dr["attempted"]==1 and len(dr["outcomes"])==1 and dr["outcomes"][0]["task_key"]==key and dr["outcomes"][0]["generation"]==1 and dr["outcomes"][0]["status"]=="COMMITTED"
d=call("task-status",db,key);w=call("worker-status",db,key)
assert d["state"]=="COMPLETED" and w["claim"]["state"]=="COMMITTED" and w["claim"]["generation"]==1
statussha=save(phaseout,"private-task-status.json",d);r=d["receipt"];z=r["result"]
assert z["formal_qualification"]=="NOT_EVALUATED" and z["independent_financial_evidence"]=="NOT_ESTABLISHED" and r["source_sha256"]==proto["source_contract_sha256"] and r["data_mode"]=="EXPOSED_HISTORICAL_REVIEWED" and r["first_availability"]=="UNKNOWN"
# Only safe identity/budget result summaries; raw values, actual candidate paths, scores and full receipts remain local.
safe={"status":"PASS_EXPOSED_HISTORICAL_DATA_COMPATIBILITY_ONLY","phase":v.phase,"protocol_sha256":sha((v.prepared/"protocol.json").read_bytes()),"runtime_wheel_sha256":proto["runtime_wheel_sha256"],"runtime_source_map_sha256":proto["runtime_source_map_sha256"],"capture_receipt_sha256":capture["safe_receipt_sha256"],"source_contract_sha256":proto["source_contract_sha256"],"catalog_metadata_sha256":sha(mr),"catalog_metadata_wheel_sha256":h(wheel),"catalog_raw_panel_present":False,"task_key":key,"spec_sha256":d["spec_sha256"],"receipt_sha256":sha(canon(r)),"result_sha256":r["result_sha256"],"private_task_status_sha256":statussha,"selection_lock_sha256":z["lock_sha256"],"admission_sha256":adsha,"worker_sha256":drsha,
"structural_candidate_count":z["structural_candidate_count"],"unique_economic_paths":z["unique_economic_paths"],"economic_evaluations":z["economics_evaluations"],"economic_primary_period_steps":z["economic_period_steps"],"one_fraction_verifier_period_steps":z["economic_period_steps"],"producer":c["producer"],"claim_generation":1,"primary_worker_runs_this_phase":1,"old_primary_runs":0,"cash_proxy":"EXPLICIT_ZERO_NOT_SOURCE","cost_unit":proto["cost_unit"],"initial_full_risk_l1":2,"prior_D_P_cost_parity":False,"actual_data_mode":"EXPOSED_HISTORICAL_REVIEWED","first_availability":"UNKNOWN","independent_financial_evidence":"NOT_ESTABLISHED","formal_qualification":"NOT_EVALUATED","raw_values_displayed":0,"new_market_gets":0,"frozen_reads":0,"real_orders":0,"formal_deployment":False}
for k in ("declared_candidate_id_budgets","arm_behavioral_path_counts","arm_behavioral_duplicates","behavioral_budget_equal","arm_observation_coverage"):
 if k in z:safe[k]=z[k]
before=h(db);model=call("runtime-status",db);assert h(db)==before and len(model["domains"])==7
want=1 if v.phase=="development" else 2
assert len(model["research_task_details"])==want and next(e for e in model["domains"]["research"] if e["key"]=="declared-monthly-research-receipts")["value"]==want
for qrow in model["research_task_details"]:
 assert qrow["source_sha256"]==proto["source_contract_sha256"] and qrow["first_availability"]=="UNKNOWN" and qrow["data_mode"]=="EXPOSED_HISTORICAL_REVIEWED" and qrow["esa_granted"] is False
# Do not export full private projection; hash and record only safe state/counts.
safe["private_projection_sha256"]=save(phaseout,"private-projection.json",model)
with sqlite3.connect(db.as_uri()+"?mode=ro",uri=True) as conn:counts=[conn.execute("SELECT count(*) FROM "+k).fetchone()[0] for k in ("tasks","receipts","fixture_worker_claims","research_assets")]
assert counts==[want,want,want,0];safe["db_counts"]=counts;safe["db_sha256"]=h(db)
if v.phase=="development":
 assert z["observation_status"]=="UNKNOWN_UNOBSERVED" and z["behavioral_budget_equal"] is True and all(n==4 for n in z["arm_behavioral_path_counts"].values())
 seal={"status":"ACTUAL_DEV_COMMITTED_LOCK_BEFORE_OBSERVATION_PARSE","generation":1,"claim_state":"COMMITTED","parent":{"task_key":key,"spec_sha256":d["spec_sha256"],"receipt_sha256":sha(canon(r)),"result_sha256":r["result_sha256"],"generation":1},
 "parent_status_sha256":statussha,"dev_profile_sha256":c["profile_sha256"],"selection_lock_sha256":z["lock_sha256"],"created_at_utc":datetime.now(timezone.utc).isoformat().replace("+00:00","Z")}
 safe["external_pre_observation_lock_sha256"]=save(out,"pre-observation-lock.json",seal);safe["observation_status"]="NOT_PARSED_OR_RUN; WAIT_EXTERNAL_LOCK_APPROVAL"
else:
 assert z["parent"]==seal["parent"] and z["lock_sha256"]==seal["selection_lock_sha256"]
 again=call("worker-batch",db,"dp-compat-observation-1","--max-tasks","1");assert again["attempted"]==0
 assert refuse("registry-register",db,"DP-COMPAT-RESEARCH",1,key,1,2,3)["reason"]=="RESEARCH_EXPERIMENT_NOT_ASSET_ADMISSION"
 safe.update(external_pre_observation_lock_sha256=v.expected_lock_sha,observation_status="EXPOSED_DESCRIPTIVE_ONLY",repeat_drain_attempted=0,registry_rejected=True)
safe["timings"]=timings
print(json.dumps({"safe_receipt_sha256":save(phaseout,"safe-receipt.json",safe),"receipt":safe},sort_keys=True))

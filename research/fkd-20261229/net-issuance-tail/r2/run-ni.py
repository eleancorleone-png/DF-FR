"""One FKD NI fixed financing-tail research phase per explicit command.
Development command never opens observation economic cells. OBS requires external exact lock pin.
All full values/paths/results/logs stay local. Only safe phase receipt is printed.
"""
import argparse,base64,csv,hashlib,json,os,sqlite3,subprocess,sys,time,zipfile
from datetime import datetime,timezone
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument("phase",choices=("development","observation"))
for k in ("adapter","source","coverage","metadata","protocol","zip","runtime-wheel","runtime-source-map","build-cache","science-cache","out"):p.add_argument("--"+k,type=Path,required=True)
p.add_argument("--source-sha",required=True);p.add_argument("--expected-lock-sha");v=p.parse_args();os.umask(0o077)
def sha(b):return hashlib.sha256(b).hexdigest()
def canon(x):return json.dumps(x,sort_keys=True,separators=(",",":")).encode()
def h(p):return sha(p.read_bytes())
def pin(p,d):assert p.is_file() and not p.is_symlink();b=p.read_bytes();assert sha(b)==d;return b
def save(root,n,x):
 b=canon(x);f=root/n
 with f.open("xb") as g:g.write(b);g.flush();os.fsync(g.fileno())
 assert f.read_bytes()==b;return sha(b)
proto=json.loads(pin(v.source,v.source_sha))
coverage=json.loads(pin(v.coverage,proto["coverage_sha256"]))
pin(v.metadata,"7b861311c06c4f7c1e02eb507638f978884e62816560fc1d25a7eb7eee6df837")
pin(v.protocol,"c7b13459fec5b1db33ec7eb5e3a1c542a6f557f6bf2d8f2056fed0dd35caa62f")
pin(v.adapter,"23a5ab226da3442cbc0d61f0681a07eca2463f0eaba56316d99c6170dca10375")
source_hash=sha(canon(proto))
runtime_wheel_sha="e06befffe3d0c042e272824697f84ede17536f8a0590d24afd3e0a659d64046a"
runtime_source_map_sha="e0cb7ed4823acc261b8923eb23298780e9d3e8b510f6fee1219fe0b9f22e6631"
m=json.loads(pin(v.runtime_source_map,runtime_source_map_sha));expected=m["new"]
pin(v.runtime_wheel,runtime_wheel_sha)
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
 if r.returncode!=0:
  # Adapter output is an enum-only failure receipt; never expose raw tracebacks.
  allowed={"PIN_FILE","PIN_HASH","RAW_LENGTH","ZIP_OR_CRC","METADATA_SCHEMA","PREAMBLE_IDENTITY","HEADER_IDENTITY","MONTH_ROW_WIDTH_OR_DATE","MONTH_SCOPE","COVERAGE","DECIMAL_FORMAT","MISSING_OR_DOMAIN","TICK_DOMAIN","REQUIRED_MONTHS","SOURCE_CONTRACT","COVERAGE_LOCK","DEV_LOCK","SEAL","LOCK_IDENTITY","TASK_ENVELOPE_LIMIT","WRITE_READBACK"}
  if len(args)>2 and Path(str(args[2])).name=="ni-adapter.py":
   try:er=json.loads(r.stdout)
   except (ValueError,UnicodeError):er={}
   if type(er) is dict and er.get("status")=="HOLD_SOURCE_OR_SCHEMA" and er.get("raw_values_displayed")==0:
    reason=er.get("reason");print(json.dumps({"status":"HOLD_SOURCE_OR_SCHEMA","reason":reason if type(reason) is str and reason in allowed else "GENERIC_SCHEMA_OR_IO","raw_values_displayed":0}));raise SystemExit(1)
  raise RuntimeError("PRIVATE_PHASE_COMMAND_FAILED_LOG_RETAINED_"+str(r.returncode))
 return r.stdout
def call(*args,inp=None):return json.loads(run(cli,*args,inp=inp))
def refuse(*args,inp=None):return run(cli,*args,inp=inp,refused=True)
packaged={k[4:]:z for k,z in expected.items() if k.startswith("src/df_fr_runtime/")}
assert len(packaged)==75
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
 save(out,"installation-safe-receipt.json",{"runtime_wheel_sha256":runtime_wheel_sha,"source_map_sha256":runtime_source_map_sha,"package_source_files":len(packaged),"installed_RECORD":count,"dependencies":deps,"new_builds":0,"formal_deployment":False})
 call("task-init",db);call("worker-init",db);call("registry-init",db)
else:
 site=out/"venv/lib/python3.12/site-packages";assert all(h(site/n)==z for n,z in packaged.items())
 # External independently fixed receipt pin; must match current actual DEV state/claim before any raw OBS access.
 seal=json.loads(pin(out/"seal/pre-observation-lock.json",v.expected_lock_sha))
 key=seal["parent"]["task_key"];d=call("task-status",db,key);w=call("worker-status",db,key)
 assert d["state"]=="COMPLETED" and w["claim"]["state"]=="COMMITTED" and w["claim"]["generation"]==1 and sha(canon(d))==seal["parent_status_sha256"]
 assert sha(canon(d["receipt"]))==seal["parent"]["receipt_sha256"] and d["receipt"]["result"]["lock_sha256"]==seal["selection_lock_sha256"]
# Externally pinned source and non-value date coverage; returns read once per phase.
common=["--source",v.source,"--source-sha",v.source_sha,"--coverage",v.coverage,"--metadata",v.metadata,"--protocol",v.protocol]
cap=phaseout/"capture"
capargs=[py,"-B",v.adapter,v.phase,"--zip",v.zip,"--out",cap,*common]
if v.phase=="observation":
 capargs+=["--parent-status",out/"development/private-task-status.json","--parent-lock",out/"seal/pre-observation-lock.json","--parent-lock-sha",v.expected_lock_sha,"--dev-profile",out/"development/capture/private-profile.json"]
c=json.loads(run(*capargs));assert c["phase"]==v.phase and c["raw_values_displayed"]==0
raw=pin(cap/"private-profile.json",c["profile_sha256"]);mr=pin(cap/"catalog-metadata.json",c["catalog_metadata_sha256"]);man=json.loads(mr);q=man["profiles"][0]
assert len(mr)<=16384 and b'"ticks"' not in mr and b'"dictionary"' not in mr and len(raw)<=131072 and q["budget"]["candidates"]==q["budget"]["unique_paths"]==7
assert q["parameters"]["source_contract_sha256"]==source_hash and q["parameters"]["capture_sha256"]==sha(raw) and q["parameters"]["capture_bytes"]==len(raw)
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
dr=call("worker-batch",db,"fkd-ni-"+v.phase+"-1","--max-tasks","1");drsha=save(phaseout,"worker.json",dr)
assert dr["attempted"]==1 and len(dr["outcomes"])==1 and dr["outcomes"][0]["task_key"]==key and dr["outcomes"][0]["generation"]==1 and dr["outcomes"][0]["status"]=="COMMITTED"
d=call("task-status",db,key);w=call("worker-status",db,key)
assert d["state"]=="COMPLETED" and w["claim"]["state"]=="COMMITTED" and w["claim"]["generation"]==1
statussha=save(phaseout,"private-task-status.json",d);r=d["receipt"];z=r["result"]
assert z["formal_qualification"]=="NOT_EVALUATED" and z["independent_financial_evidence"]=="NOT_ESTABLISHED" and r["source_sha256"]==source_hash and r["data_mode"]=="EXPOSED_HISTORICAL_REVIEWED" and r["first_availability"]=="UNKNOWN"
# Only safe identity/budget result summaries; raw values, actual candidate paths, scores and full receipts remain local.
assert z["structural_candidate_count"]==z["unique_economic_paths"]==7 and len(z["lock"]["observation_ids"])==7 and z["lock"]["selection_mode"]=="PREDECLARED_IDS_NOT_OUTCOME_SELECTION"
safe={"status":"EXPOSED_HISTORICAL_DESCRIPTIVE_ONLY","phase":v.phase,"source_contract_file_sha256":v.source_sha,"runtime_wheel_sha256":runtime_wheel_sha,"runtime_source_map_sha256":runtime_source_map_sha,"source_contract_sha256":source_hash,"catalog_metadata_sha256":sha(mr),"catalog_metadata_wheel_sha256":h(wheel),"catalog_raw_panel_present":False,"task_key":key,"spec_sha256":d["spec_sha256"],"receipt_sha256":sha(canon(r)),"result_sha256":r["result_sha256"],"private_task_status_sha256":statussha,"selection_lock_sha256":z["lock_sha256"],"admission_sha256":adsha,"worker_sha256":drsha,"structural_candidate_count":7,"unique_economic_paths":z["unique_economic_paths"],"economics_evaluations":z["economics_evaluations"],"economic_primary_period_steps":z["economic_period_steps"],"claim_generation":1,"primary_worker_runs_this_phase":1,"actual_data_mode":"EXPOSED_HISTORICAL_REVIEWED","first_availability":"UNKNOWN","independent_financial_evidence":"NOT_ESTABLISHED","formal_qualification":"NOT_EVALUATED","raw_values_displayed":0,"coverage_sha256":proto["coverage_sha256"],"new_market_gets":0,"frozen_reads":0,"real_orders":0,"formal_deployment":False}
for k in ("declared_candidate_id_budgets","arm_behavioral_path_counts","arm_behavioral_duplicates","behavioral_budget_equal","arm_observation_coverage"):
 if k in z:safe[k]=z[k]
before=h(db);model=call("runtime-status",db);assert h(db)==before and len(model["domains"])==7
want=1 if v.phase=="development" else 2
assert len(model["research_task_details"])==want and next(e for e in model["domains"]["research"] if e["key"]=="declared-monthly-research-receipts")["value"]==want
for qrow in model["research_task_details"]:
 assert qrow["source_sha256"]==source_hash and qrow["first_availability"]=="UNKNOWN" and qrow["data_mode"]=="EXPOSED_HISTORICAL_REVIEWED" and qrow["esa_granted"] is False
# Do not export full private projection; hash and record only safe state/counts.
safe["private_projection_sha256"]=save(phaseout,"private-projection.json",model)
with sqlite3.connect(db.as_uri()+"?mode=ro",uri=True) as conn:counts=[conn.execute("SELECT count(*) FROM "+k).fetchone()[0] for k in ("tasks","receipts","fixture_worker_claims","research_assets")]
assert counts==[want,want,want,0];safe["db_counts"]=counts;safe["db_sha256"]=h(db)
# Both fixed periods separately, no winner or ranking selection. Private aggregates only.
labels=json.loads((cap/"private-labels.json").read_bytes());inv={i:k for k,i in labels.items()};metrics={x["candidate_id"]:x["metrics"] for x in z["results"]}
def diff(a,b,fee):return metrics[labels[a]][fee]["net_log"]-metrics[labels[b]][fee]["net_log"]
summary={"primary_policy":"EW6_EX_P5","reference_policy":"EW7","secondary_policy":"P1_4","secondary_reference":"P5_ONLY","periods":180,"all_candidate_aggregate_metrics":{inv[i]:m for i,m in metrics.items()},"primary_minus_reference_net_log_25bp":diff("EW6_EX_P5","EW7","25"),"primary_minus_reference_net_log_0bp":diff("EW6_EX_P5","EW7","0"),"secondary_minus_reference_net_log_25bp":diff("P1_4","P5_ONLY","25"),"secondary_minus_reference_net_log_0bp":diff("P1_4","P5_ONLY","0"),"scope":"EXPOSED_HISTORICAL_DESCRIPTIVE_ONLY"}
safe["private_academic_summary_sha256"]=save(phaseout,"private-academic-summary.json",summary)
if v.phase=="development":
 assert z["observation_status"]=="UNKNOWN_UNOBSERVED" and z["behavioral_budget_equal"] is True and z["arm_behavioral_path_counts"]=={"FULL_FIXED_COHORT":z["unique_economic_paths"]}
 # Actual same-DB COMMITTED generation1 checked above; pin actual stored spec and private profile before sealing.
 assert r["result"]["profile_sha256"]==c["profile_sha256"]
 with sqlite3.connect(db.as_uri()+"?mode=ro",uri=True) as conn:
  ss,payload,state=conn.execute("SELECT spec_sha,payload,state FROM tasks WHERE task_key=?",(key,)).fetchone()
  assert ss==d["spec_sha256"]==sha(payload) and state=="COMPLETED" and canon(json.loads(payload)["data"])==raw
 sealout=json.loads(run(py,"-B",v.adapter,"seal",*common,"--parent-status",phaseout/"private-task-status.json","--dev-profile",cap/"private-profile.json","--out",out/"seal"))
 safe["external_pre_observation_lock_sha256"]=sealout["seal_sha256"];safe["observation_status"]="NOT_PARSED_OR_RUN; WAIT_EXTERNAL_LOCK_APPROVAL"
else:
 assert z["parent"]==seal["parent"] and z["lock_sha256"]==seal["selection_lock_sha256"] and z["arm_observation_coverage"]["FULL_FIXED_COHORT"]=={"offered":7,"observed":7,"unobserved":0}
 again=call("worker-batch",db,"fkd-ni-observation-1","--max-tasks","1");assert again["attempted"]==0
 assert refuse("registry-register",db,"FKD-NI-RESEARCH",1,key,1,2,3)["reason"]=="RESEARCH_EXPERIMENT_NOT_ASSET_ADMISSION"
 safe.update(external_pre_observation_lock_sha256=v.expected_lock_sha,observation_status="EXPOSED_FULL_LABELS_ONLY",repeat_drain_attempted=0,registry_rejected=True)
safe["timings"]=timings
print(json.dumps({"safe_receipt_sha256":save(phaseout,"safe-receipt.json",safe),"receipt":safe},sort_keys=True))

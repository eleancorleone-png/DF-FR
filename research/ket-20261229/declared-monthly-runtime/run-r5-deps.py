"""Single allowed artificial two-task data-interface run; no market/source fetch.
The observation panel remains unopened until verified DEV commit. No primary retries.
"""
import base64,csv,hashlib,json,os,shutil,sqlite3,subprocess,sys,time,zipfile
from pathlib import Path
root=Path(sys.argv[1]);inputs=Path(sys.argv[2]);cache=Path(sys.argv[3]);ura_root=Path(sys.argv[4]);science_cache=Path(sys.argv[5]);os.umask(0o077)
source=root/"candidate";out=root/"actual-run"
def sha(b):return hashlib.sha256(b).hexdigest()
def h(p):return sha(p.read_bytes())
def canon(x):return json.dumps(x,sort_keys=True,separators=(",",":")).encode()
def pinned(p,d):b=p.read_bytes();assert sha(b)==d;return b
def save(n,x):
 b=canon(x)
 with (out/n).open("xb") as f:f.write(b);f.flush();os.fsync(f.fileno())
 assert (out/n).read_bytes()==b;return sha(b)
m=json.loads(pinned(root/"source-map.json","e0cb7ed4823acc261b8923eb23298780e9d3e8b510f6fee1219fe0b9f22e6631"));expected=m["new"]
assert all(h(source/k)==v for k,v in expected.items())
devraw=pinned(inputs/"development.json","1cb611a678d58b9a4e4b759835e263baeb17ba6886915451f11e10f8eb2b0a46")
manifest=pinned(inputs/"development-catalog.json","849b152fd7e35be8022e9753326715ce9aff5a97a250a78f347d349d27d73a8b")
assert sys.version_info[:2]==(3,12) and not out.exists();out.mkdir(mode=0o700,exist_ok=False)
deps={"pip-26.3.1-py3-none-any.whl":"5a08f47025d7d2502ca1434017098ba9ad26ab253cbfde8065aa4accc0d22afb","setuptools-84.2.1-py3-none-any.whl":"ca140b45d5325a9478f880e351484f62fef15f336462e449ca0c03c873d589c2","wheel-0.48.0-py3-none-any.whl":"3217dcc807155e45db462d7ef2431f5ddda0d7273b700d05a67b271ceb1287ab","packaging-26.3-py3-none-any.whl":"d7193f7c8e4e93f444fde0262bf90af30e16fa0ad0ad44cb553c87339b23cd1c"}
science_deps={"numpy-2.3.5-cp312-cp312-manylinux_2_27_x86_64.manylinux_2_28_x86_64.whl":"0d8163f43acde9a73c2a33605353a4f1bc4798745a8b1d73183b28e5b435ae28","deap-1.4.3-cp312-cp312-manylinux_2_5_x86_64.manylinux1_x86_64.manylinux_2_17_x86_64.manylinux2014_x86_64.whl":"c34f5d132ac23f7554c3a71b6e9c0c402505c0e0b3bcacabd211ddc6283043b8"}
assert all(h(cache/n)==v for n,v in deps.items()) and all(h(science_cache/n)==v for n,v in science_deps.items())
env=dict(os.environ,PIP_NO_INDEX="1",PIP_DISABLE_PIP_VERSION_CHECK="1",PIP_CONFIG_FILE="/dev/null",PYTHONDONTWRITEBYTECODE="1",OMP_NUM_THREADS="1",OPENBLAS_NUM_THREADS="1");env.pop("PYTHONPATH",None)
timings=[]
def run(*args,inp=None,refused=False,env=env,record_output=True):
 t=time.monotonic();p=subprocess.run(list(map(str,args)),input=inp,capture_output=True,env=env,timeout=120)
 timings.append({"command":Path(str(args[0])).name,"action":str(args[1]) if len(args)>1 else "","wall_seconds":time.monotonic()-t,"returncode":p.returncode})
 if record_output:
  with (out/"commands.log").open("ab") as f:f.write(p.stdout+p.stderr)
 if refused:
  assert p.returncode==2 and not p.stdout;return json.loads(p.stderr)
 assert p.returncode==0,(p.returncode,p.stderr[-1000:]);return p.stdout
shutil.copytree(source,out/"src-copy");run(sys.executable,"-m","venv","--without-pip",out/"venv")
py=out/"venv/bin/python"
run(py,"-m","pip","install","--no-index","--no-deps",*(cache/n for n in deps),*(science_cache/n for n in science_deps),env=dict(env,PYTHONPATH=str(cache/"pip-26.3.1-py3-none-any.whl")))
run(py,"-m","pip","wheel","--no-index","--no-deps","--no-build-isolation","-w",out/"dist",out/"src-copy")
wheel,=list((out/"dist").glob("df_fr_runtime*.whl"))
packaged={k[4:]:v for k,v in expected.items() if k.startswith("src/df_fr_runtime/")}
with zipfile.ZipFile(wheel) as z:
 rec,=[n for n in z.namelist() if n.endswith(".dist-info/RECORD")]
 records=list(csv.reader(z.read(rec).decode().splitlines()))
 assert len({r[0] for r in records})==len(records) and {r[0] for r in records}==set(z.namelist())
 nrec=0
 for n,d,size in records:
  if not d:assert n==rec and size=="";continue
  b=z.read(n);assert d=="sha256="+base64.urlsafe_b64encode(hashlib.sha256(b).digest()).decode().rstrip("=") and int(size)==len(b);nrec+=1
 assert all(sha(z.read(n))==v for n,v in packaged.items())
run(py,"-m","pip","install","--no-index","--no-deps",wheel)
site=out/"venv/lib/python3.12/site-packages";assert all(h(site/n)==v for n,v in packaged.items())
recfile,=list(site.glob("df_fr_runtime-*.dist-info/RECORD"))
irec=0
for n,d,size in csv.reader(recfile.read_text().splitlines()):
 if not d:continue
 p=(site/n).resolve();assert p.is_relative_to(out.resolve()/"venv")
 b=p.read_bytes();assert d=="sha256="+base64.urlsafe_b64encode(hashlib.sha256(b).digest()).decode().rstrip("=") and int(size)==len(b);irec+=1
# Standard wheel library, data-only manifest in wheel; private capture never in wheel.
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
catalog_hashes=[]
def install_catalog(raw):
 data=json.loads(raw);v=data["release"];assert canon(data)==raw and len(raw)<=16384
 w=out/"dist"/("df_fr_fixed_research_catalog-"+v+"-py3-none-any.whl")
 run(py,"-B","-c",wheel_builder,w,v,inp=raw)
 with zipfile.ZipFile(w) as z:
  names=z.namelist()
  assert len(names)==4 and z.read("df_fr_fixed_research_catalog/catalog.json")==raw and all(not n.endswith(".py") for n in names)
  assert b'"ticks"' not in raw and b'"dictionary"' not in raw
 run(py,"-m","pip","install","--no-index","--no-deps",w)
 catalog_hashes.append({"release":v,"manifest_sha256":sha(raw),"wheel_sha256":h(w),"metadata_bytes":len(raw)})
 return data
# Preserve actual CP312 typed dependencies without old candidate/control computation.
dep_probe=json.loads(run(py,"-B","-c",'import json,numpy,deap; from importlib.metadata import version; from df_fr_runtime import typed_rank_contract as T,typed_rank_batch_contract as B; T.pin();B.pin(); print(json.dumps({"numpy":version("numpy"),"deap":version("deap"),"typed_prepare_dependency":T.dependency(T.parse_obj(T.obj("prepare","0"*64))),"batch_prepare_dependency":B.dependency(B.parse_obj(B.obj(0,"prepare","0"*64))),"old_primary_runs":0}))'))
assert dep_probe=={"numpy":"2.3.5","deap":"1.4.3","typed_prepare_dependency":None,"batch_prepare_dependency":None,"old_primary_runs":0}
save("dependency-probe.json",dep_probe)
cli=out/"venv/bin/df-fr";db=out/"task.sqlite";mixed=out/"mixed-pending.sqlite"
def call(*args,inp=None):return json.loads(run(cli,*args,inp=inp))
def refuse(*args,inp=None):return run(cli,*args,inp=inp,refused=True)
# Installed runtime URA220 lookup; one actual read of already verified public mirror.
# Do not persist the complete asset text or repeat old full-read controls.
ura_pin="e00b85f2f532c4b46f681d42339d33734055190606aa61ac529d07ff41322862"
topic_pin="0dbf234dfe2917464dd10b9062d185f048ab181f3eb2ec7c47b2155a24bfeca0"
selector="URA-KET-DP-CULTIVATION-HISTORICAL-20261229-1"
u=json.loads(run(cli,"ura-reference",ura_root,selector,"--manifest-sha256",ura_pin,"--topic-catalog-sha256",topic_pin,record_output=False))
assert u["scope"]=="RESEARCH_ONLY_NO_ESA" and u["manifest_sha256"]==ura_pin and (u["base_asset_count"],u["additive_asset_count"],u["experiment_count"])==(118,102,10)
assert all(u[k] is False for k in ("esa_granted","real_execution_authorized","registry_admission","task_admission")) and u["real_orders"]==0
topic=u["research_topic_reference"]
assert u["asset"]["content_hash"]=="2829559d542deade768551603b213abf31f4511b0327ce215d753a92c3992340"
assert topic["scope"]=="REFERENCE_ONLY_NOT_EXPERIMENT_POOL" and len(topic["parent_asset_ids"])==3 and topic["result_sha256"]=="2e72ec422e24a7d09d11d8203d951a20bfdba7797111d5d503ee4c7e77529a45" and topic["catalog_sha256"]==topic_pin and all(topic[k] is False for k in ("esa_granted","real_execution_authorized","task_admission"))
ura_safe={"status":"PASS_INSTALLED_URA220_RESEARCH_ONLY_LOOKUP","asset_id":selector,"base_assets":118,"additive_assets":102,"experiment_pool":10,"asset_content_hash":u["asset"]["content_hash"],"result_sha256":topic["result_sha256"],"parent_asset_ids":topic["parent_asset_ids"],"manifest_sha256":ura_pin,"catalog_sha256":topic_pin,"scope":topic["scope"],"esa_granted":False,"task_admission":False,"registry_admission":False,"real_execution_authorized":False,"real_orders":0}
ura_receipt_sha=save("ura220-query-receipt.json",ura_safe)
del u,topic
devman=install_catalog(manifest);dprofile=devman["profiles"][0]
def submit_args(path,man,p):return ("research-catalog-submit",path,p["experiment_id"],"--catalog-sha256",sha(canon(man)),"--profile-sha256",sha(canon(p)),"--data-stdin")
for path in (db,mixed):call("task-init",path);call("worker-init",path)
call("registry-init",db)
ls=call("research-catalog-list","--catalog-sha256",sha(manifest));assert len(ls["profiles"])==1 and ls["profiles"][0]["profile_sha256"]==sha(canon(dprofile))
args=submit_args(db,devman,dprofile)
assert refuse(*args,inp=devraw+b"\n")["reason"]=="DECLARED_PRIVATE_CAPTURE_PIN"
assert refuse(*args,inp=b"{}")["reason"]=="DECLARED_PRIVATE_CAPTURE_PIN"
ad=call(*args,inp=devraw);assert ad["status"]=="ADMITTED" and ad["state"]=="PENDING" and ad["spec_sha256"]=="7d9ba88898c252a755dd8540453a03f280b022e76eff83e7af4c6173c053d334"
key=ad["task_key"];save("development-admission.json",ad)
assert call(*args,inp=devraw)["status"]=="ALREADY_ADMITTED"
call(*submit_args(mixed,devman,dprofile),inp=devraw);call("typed-prepare-submit",mixed,"--control-sha256","4a1208044e42e5080a0522c79295fbad22c07e2c3578fecbbfd8d0ccd44c6963")
mb=h(mixed);mm=call("runtime-status",mixed);assert h(mixed)==mb and mm["domains"]["overview"][0]["value"]=="MIXED_LOCAL_RESEARCH_AND_ENGINEERING_SCOPES" and len(mm["research_task_details"])==2
save("mixed-pending-projection.json",mm)
p=call("runtime-status",db);assert p["research_task_details"][0]["state"]=="PENDING" and p["research_task_details"][0]["source_sha256"]==dprofile["parameters"]["source_contract_sha256"]
# Only one DEV primary dispatch. Do not retry if any subsequent assertion fails.
dr=call("worker-batch",db,"declared-dev-1","--max-tasks","1");save("development-worker.json",dr)
assert dr["attempted"]==1 and len(dr["outcomes"])==1 and dr["outcomes"][0]["status"]=="COMMITTED" and dr["outcomes"][0]["generation"]==1
d=call("task-status",db,key);save("development-task.json",d);assert d["state"]=="COMPLETED"
r=d["receipt"];z=r["result"];assert z["status"]=="DEVELOPMENT_RESEARCH_ONLY" and z["observation_status"]=="UNKNOWN_UNOBSERVED" and z["formal_qualification"]=="NOT_EVALUATED"
assert z["declared_candidate_id_budgets"]=={"duplicate_arm":3,"diverse_arm":3} and z["arm_behavioral_path_counts"]=={"duplicate_arm":2,"diverse_arm":3} and z["behavioral_budget_equal"] is False and z["structural_candidate_count"]==4 and z["unique_economic_paths"]==3 and z["economics_evaluations"]==6 and z["economic_period_steps"]==24
lock=z["lock"];assert sha(canon(lock))==z["lock_sha256"] and lock["selection_mode"]=="PER_ARM_MAX_PRIMARY_NET_LOG_12DP"
for ev in lock["selection_evidence"]:
 ordered=sorted(ev["candidate_scores"],key=lambda x:(-x["primary_net_log_12dp"],x["candidate_id"]))
 assert ev["winner_id"]==ordered[0]["candidate_id"]
assert set(lock["observation_ids"])=={ev["winner_id"] for ev in lock["selection_evidence"]}|set(lock["reference_ids"])
# First read observation values only AFTER actual durable DEV commit above.
opanel=json.loads(pinned(inputs/"observation-panel.json","13af3d7a4acd4f4aa0df12c6c47f88122e40c05b373fe134d9ea79d25e3cb617"))
child={"family":"reviewed_declared_monthly_target_research_v1","role":"observation","parent":{"task_key":key,"spec_sha256":d["spec_sha256"],"receipt_sha256":sha(canon(r)),"result_sha256":r["result_sha256"],"generation":1},"lock":lock,"lock_sha256":z["lock_sha256"],"panel":opanel}
# Generate only reviewed identity metadata using installed module; no scorer here.
metascript="""import sys,json
from df_fr_runtime import monthly_declared as M,research_catalog as C
from df_fr_runtime.contract import canonical
p=json.loads(sys.stdin.buffer.read());v,b=M.metadata(p)
profile={"experiment_id":v["research_id"]+"_OBS","family":M.FAMILY,"scope":M.SCOPE,"seed":0,"seed_version":M.SEED_VERSION,"budget_version":M.BUDGET_VERSION,"budget":b,"parameters":v}
m={"schema":C.CAT_SCHEMA_V2,"scope":C.CAT_SCOPE_V2,"release":sys.argv[1],"profiles":[profile]};C.manifest(m)
sys.stdout.buffer.write(canonical(m))
"""
# One negative reviewed child, hash-consistent but lock differs from actual parent.
forged=json.loads(canon(child));forged["parent"]["receipt_sha256"]="9"*64
badraw=canon(forged);badmanifest=run(py,"-B","-c",metascript,"1.0.2",inp=badraw)
badman=install_catalog(badmanifest);badp=badman["profiles"][0]
assert refuse(*submit_args(db,badman,badp),inp=badraw)["reason"]=="PARENT_RECEIPT_ID"
# Correct child metadata only, not a raw-data wheel.
childraw=canon(child);childmanifest=run(py,"-B","-c",metascript,"1.0.3",inp=childraw)
oman=install_catalog(childmanifest);op=oman["profiles"][0]
save("observation-catalog.json",oman)
assert refuse(*submit_args(mixed,oman,op),inp=childraw)["reason"]=="DECLARED_PARENT_NOT_COMMITTED"
oa=call(*submit_args(db,oman,op),inp=childraw);save("observation-admission.json",oa);assert oa["state"]=="PENDING" and oa["status"]=="ADMITTED"
okey=oa["task_key"]
# Only one observation primary dispatch, old DEV profile is not re-run.
odr=call("worker-batch",db,"declared-observation-1","--max-tasks","1");save("observation-worker.json",odr)
assert odr["attempted"]==1 and len(odr["outcomes"])==1 and odr["outcomes"][0]["task_key"]==okey and odr["outcomes"][0]["status"]=="COMMITTED" and odr["outcomes"][0]["generation"]==1
o=call("task-status",db,okey);save("observation-task.json",o);assert o["state"]=="COMPLETED"
oz=o["receipt"]["result"];assert oz["lock_sha256"]==z["lock_sha256"] and oz["parent"]==child["parent"] and {x["candidate_id"] for x in oz["results"]}==set(lock["observation_ids"]) and oz["formal_qualification"]=="NOT_EVALUATED"
assert call("task-status",db,key)==d
before=h(db);proj=call("runtime-status",db);assert h(db)==before and len(proj["domains"])==7 and len(proj["research_task_details"])==2
assert next(x for x in proj["domains"]["research"] if x["key"]=="declared-monthly-research-receipts")["value"]==2
for v in proj["research_task_details"]:
 assert v["source_sha256"]==dprofile["parameters"]["source_contract_sha256"] and v["first_availability"]=="SYNTHETIC_LOGICAL_CLOCK_ONLY" and v["esa_granted"] is False and v["decision_eligible"] is False
save("projection.json",proj)
again=call("worker-batch",db,"declared-observation-1","--max-tasks","1");assert again["attempted"]==0
assert refuse("registry-register",db,"SYNTHETIC-DECLARED",1,okey,1,2,3)["reason"]=="RESEARCH_EXPERIMENT_NOT_ASSET_ADMISSION"
snap=out/"snapshot";restored=out/"verification-copy.sqlite"
call("snapshot-create",db,snap);call("snapshot-verify",snap);call("snapshot-restore",snap,restored)
assert call("task-status",restored,key)==d and call("task-status",restored,okey)==o
assert refuse("worker-claim",restored,okey,"declared-observation-1")["reason"]=="SNAPSHOT_READ_ONLY"
with sqlite3.connect(db.as_uri()+"?mode=ro",uri=True) as c:counts=[c.execute("SELECT count(*) FROM "+t).fetchone()[0] for t in ("tasks","receipts","fixture_worker_claims","research_assets")]
assert counts==[2,2,2,0]
with sqlite3.connect(mixed.as_uri()+"?mode=ro",uri=True) as c:mc=[c.execute("SELECT count(*) FROM "+t).fetchone()[0] for t in ("tasks","receipts","fixture_worker_claims")]
assert mc==[2,0,0] and all(h(source/n)==v for n,v in expected.items())
receipt={"status":"PASS_SCOPED_DECLARED_MONTHLY_DATA_INTERFACE_SYNTHETIC_ONLY","source_map_sha256":h(root/"source-map.json"),"installed_ura220_query_receipt_sha256":ura_receipt_sha,"installed_ura220_asset_count":220,"installed_ura220_experiment_pool":10,"runtime_wheel_sha256":h(wheel),"wheel_RECORD":nrec,"installed_RECORD":irec,"package_source_files":len(packaged),"offline_build_dependencies":deps,"offline_preserved_science_dependencies":science_deps,"installed_dependency_probe":dep_probe,"catalog_metadata_wheels":catalog_hashes,
"development_task_key":key,"observation_task_key":okey,"development_outer_receipt_sha256":sha(canon(r)),"observation_outer_receipt_sha256":sha(canon(o["receipt"])),"selection_lock_sha256":z["lock_sha256"],
"declared_candidate_id_budgets":z["declared_candidate_id_budgets"],"arm_behavioral_path_counts":z["arm_behavioral_path_counts"],"behavioral_budget_equal":False,"development_structural_candidates":z["structural_candidate_count"],"development_unique_economic_paths":z["unique_economic_paths"],"development_economic_evaluations":z["economics_evaluations"],"development_primary_period_steps":z["economic_period_steps"],"observation_structural_candidates":oz["structural_candidate_count"],"observation_unique_economic_paths":oz["unique_economic_paths"],"observation_primary_period_steps":oz["economic_period_steps"],"one_fraction_verifier_replay_steps_per_receipt": {"DEV":z["economic_period_steps"],"OBS":oz["economic_period_steps"]},
"primary_worker_runs":2,"old_primary_runs":0,"repeat_drain_attempted":0,"parent_pending_refused":True,"forged_parent_receipt_refused":True,"stdin_bad_pin_trailing_refused":True,"main_counts":counts,"mixed_pending_counts":mc,"snapshot_verified_restored":True,"registry_assets":0,"domain_count":7,"declared_input_wheels_contain_no_raw_panel":True,"timings":timings,"actual_data_mode":"SYNTHETIC_ONLY","independent_financial_evidence":"NOT_ESTABLISHED","formal_qualification":"NOT_EVALUATED","new_market_reads":0,"frozen_reads":0,"real_orders":0,"formal_deployment":False}
print(json.dumps({"receipt_sha256":save("receipt.json",receipt),"result":receipt}))

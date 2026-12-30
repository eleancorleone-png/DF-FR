import sys,json,types,importlib.abc,importlib.util,hashlib,sqlite3,copy
p=json.loads(sys.stdin.readline())
sources=p["native"]; rs=p["resources"]; wrapper=p["wrapper"]; patch=p["patch"]
pd={};exec(patch,pd)
sha=lambda s:hashlib.sha256(s.encode()).hexdigest()
assert sha(wrapper)==pd["WRAPPER_SHA"]
base={k:sources[k] for k in pd["BASE"]["KET01_archived"]}
version,changed=pd["patch_sources"](base,sha(wrapper));assert version=="KET01_archived"
sources.update(changed);sources["state_strategy_fixed.py"]=wrapper
for k in ("state_r3_adapter.py","state_core_v3r1.py","state_strategy_coevolution_v4.py"):sources[k]=rs[k]
class Loader(importlib.abc.MetaPathFinder,importlib.abc.Loader):
 def find_spec(self,fullname,*a):
  if fullname in ('df_fr_runtime','df_fr_runtime.legacy'):return importlib.util.spec_from_loader(fullname,self,is_package=True)
  if fullname.startswith('df_fr_runtime.'):
   k=fullname[len('df_fr_runtime.'):].replace('.','/')+'.py'
   if k in sources:return importlib.util.spec_from_loader(fullname,self)
 def create_module(self,spec):return None
 def exec_module(self,m):
  k=m.__name__[len('df_fr_runtime.'):].replace('.','/')+'.py'
  if k in sources:
   m.__file__='/synthetic-source-only/'+k
   if k in ("typed_rank_contract.py","typed_rank_batch_contract.py"):
    # Exact source bytes for the two eager self-hash reads only. No path on actual FS.
    import builtins
    base_builtins=dict(vars(builtins));base_import=builtins.__import__
    class LocalPath:
     def __init__(self,path):assert path==m.__file__;self.path=path
     def read_bytes(self):return sources[k].encode()
    def mem_import(name,*a,**kw):
     if name=="pathlib":return types.SimpleNamespace(Path=LocalPath)
     return base_import(name,*a,**kw)
    base_builtins["__import__"]=mem_import;m.__dict__["__builtins__"]=base_builtins
   exec(compile(sources[k],m.__file__,'exec'),m.__dict__)
sys.meta_path.insert(0,Loader())
from df_fr_runtime import task_store as ts,worker as wk,registry as reg,batch_worker as bw,contract as ct,research_experiment as ex,state_strategy_fixed as fam,state_r3_adapter as r3,state_core_v3r1 as core,state_strategy_coevolution_v4 as strategy
raws={k:v.encode() for k,v in rs.items()}
fam.check_resources(raws)
old_verify=ex._verify_fixed_added_family
def mem_verify(name):
 if name=="state_strategy_fixed.py":
  assert sha(wrapper)==ex._FIXED_ADDED_FAMILIES[name]
 else:old_verify(name)
# Only explicitly designated memory source/resource seams. Every raw pin checked; no disk attempt.
ex._verify_fixed_added_family=mem_verify
fam.module_sha=lambda:sha(wrapper)
def memory_resources():
 fam.check_resources(raws);return dict(raws)
fam.resources=memory_resources
# Call exact candidate via the same pure pinned compute helper; ordinary production run uses fixed package imports and file location check.
def run_m(s):return fam._compute(s,sha(wrapper),memory_resources(),r3,core,strategy)
fam.run=run_m
# Native TaskStore.init is disk-exclusive; seed exactly same SQL in memory for isolated unit-level lifecycle testing.
db=sqlite3.connect(":memory:",isolation_level=None);db.execute("PRAGMA foreign_keys=ON")
db.execute(f"PRAGMA application_id={ts.APP_ID}");db.execute(f"PRAGMA user_version={ts.VERSION}")
db.execute("""CREATE TABLE tasks (task_key TEXT PRIMARY KEY, spec_sha TEXT NOT NULL,
 payload BLOB NOT NULL, state TEXT NOT NULL CHECK(state IN ('PENDING','COMPLETED')))""")
db.execute("""CREATE TABLE receipts (task_key TEXT PRIMARY KEY REFERENCES tasks(task_key),
 result BLOB NOT NULL, result_sha TEXT NOT NULL)""")
class MemoryConnection:
 def execute(self,*a,**kw):return db.execute(*a,**kw)
 def commit(self):return db.commit()
 def close(self):
  if db.in_transaction:db.rollback()
def connection(path,mode):
 assert path=="isolated-memory-test" and mode in ("ro","rw")
 return MemoryConnection()
ts._connect=connection
path="isolated-memory-test"; checks=[]
def check(name,ok):
 assert ok,name
 checks.append(name)
def fail(name,fn,expected):
 try:fn()
 except (ValueError,AssertionError) as e:check(name,str(e)==expected)
 else:raise AssertionError("unexpected acceptance "+name)
check("source_base_guard",version=="KET01_archived")
fail("base_tamper",lambda:pd["patch_sources"]({**base,"contract.py":base["contract.py"]+" "},sha(wrapper)),"DISPATCH_BASE_PIN")
fail("wrapper_tamper",lambda:pd["patch_sources"](base,"0"*64),"STATE_WRAPPER_PIN")
for k in raws:
 fail("resource_tamper_"+k,lambda k=k:fam.check_resources({**raws,k:raws[k]+b" "}),"STATE_RESOURCE_PIN")
check("worker_init",wk.init(path)["status"]=="WORKER_INITIALIZED");check("registry_init",reg.init(path)["status"]=="REGISTRY_INITIALIZED")
o=fam.obj()
args=[o[k] for k in ("experiment_id","protocol_sha256","implementation_sha256","seed","seed_version","budget_version","budget_sha256")]
payload=ex.freeze(*args)
s=ct.parse(payload);check("exact_capture",type(s)is fam.StateStrategySpec and ct.canonical(o)==payload)
bad=list(args);bad[3]=3031.0
fail("seed_type",lambda:ex.freeze(*bad),"STATE_CAPTURE_TYPES")
fail("direct_submit",lambda:ts.submit(path,payload),"FIXED_EXPERIMENT_ADMISSION_REQUIRED")
ad=ts.submit(path,payload,_captured_experiment=True);key=ad["task_key"]
check("admitted",ad["status"]=="ADMITTED")
check("duplicate_submit",ts.submit(path,payload,_captured_experiment=True)["status"]=="ALREADY_ADMITTED")
check("fixed_dependency",bw.dependency(s) is None)
a=wk.claim(path,key,"workerA");check("gen1",a["generation"]==1)
check("fence",wk.fence_fixture(path,key,"workerA",1)["status"]=="PURE_FIXTURE_FENCED")
b=wk.claim(path,key,"workerB");check("gen2",b["generation"]==2)
fail("stale_compute",lambda:wk.compute(path,key,"workerA",1),"CLAIM_NOT_CURRENT")
result=wk.compute(path,key,"workerB",2);check("exact_result_digest",result["result_sha256"]==fam.EXPECTED_RESULT_SHA)
fail("stale_commit",lambda:wk.commit(path,key,"workerA",1,result),"CLAIM_NOT_CURRENT")
bad=copy.deepcopy(result);bad["result"]["wealth"]["adaptive"]+=1;bad["result_sha256"]=ct.digest(bad["result"])
fail("rehashed_tampered_result",lambda:wk.commit(path,key,"workerB",2,bad),"RESULT_ORACLE_MISMATCH")
check("committed",wk.commit(path,key,"workerB",2,result)["status"]=="COMMITTED")
check("replay",wk.run_claimed(path,key,"workerB",2)["status"]=="REPLAY")
check("inspect_receipt",ct.canonical(ts.inspect(path,key)["receipt"])==ct.canonical(result))
check("single_task_receipt",db.execute("SELECT count(*) FROM tasks").fetchone()[0]==db.execute("SELECT count(*) FROM receipts").fetchone()[0]==1)
check("completed_claim",wk.status(path,key)["claim"]["state"]=="COMMITTED")
fail("registry_refusal",lambda:reg.register(path,"synthetic-asset",1,key,1,1,2),"RESEARCH_EXPERIMENT_NOT_ASSET_ADMISSION")
check("no_assets",db.execute("SELECT count(*) FROM research_assets").fetchone()[0]==0)
# Confirm exact native _open snapshot guard, not file readonly semantics.
db.execute("CREATE TABLE fixture_snapshot_role(marker TEXT)")
fail("snapshot_reject",lambda:wk.init(path),"SNAPSHOT_READ_ONLY")
print(json.dumps({"status":"PASS_ARCHIVED_NATIVE_MEMORY_SEAM_ONLY","checks":checks,"check_count":len(checks),"dispatch_base":version,"dispatch_new_sha":{k:sha(v) for k,v in changed.items()},"wrapper_sha":sha(wrapper),"spec_sha":s.spec_sha256,"task_key":key,"result_sha":result["result_sha256"],"receipt_sha":ct.digest(result),"receipt_bytes":len(ct.canonical(result)),"receipt_plan":s.plan(),"actual_candidate_compute_count":1,"task_store_sqlite_memory":True,"disk_native_worker":False,"market":0,"real_orders":0},sort_keys=True),flush=True)

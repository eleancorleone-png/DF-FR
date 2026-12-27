"""Installed CLI/read-only detail checks; never run a completed research task."""
import copy,hashlib,json,os,shutil,sqlite3,subprocess,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from df_fr_runtime import projection,research_projection,engine,research_evidence,research_experiment,research_catalog
from df_fr_runtime.ura_reference import load

HERE=Path(__file__).resolve().parent
CLI=Path(sys.executable).with_name("df-fr")
URA=Path(os.environ["DF_FR_OWNER_URA_ROOT"]) if os.environ.get("DF_FR_OWNER_URA_ROOT") else None
PIN=os.environ.get("DF_FR_OWNER_URA_PIN")
OLDER=Path(os.environ["DF_FR_OWNER_OLDER_URA_ROOT"]) if os.environ.get("DF_FR_OWNER_OLDER_URA_ROOT") else None
OLDERPIN=os.environ.get("DF_FR_OWNER_OLDER_URA_PIN")
X01=Path(os.environ["DF_FR_OWNER_X01_ROOT"]) if os.environ.get("DF_FR_OWNER_X01_ROOT") else None
DBS={n:HERE/f"{n}-projection-copy.sqlite" for n in ("evidence","experiment","family")}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def cli(*args,expected=0):
 r=subprocess.run([str(CLI),*map(str,args)],capture_output=True,text=True)
 if r.returncode!=expected:raise AssertionError((r.returncode,expected,r.stderr))
 return json.loads(r.stdout if r.returncode==0 else r.stderr)
def view(db,*args,root=URA,pin=PIN):
 a=["runtime-status",db,*args]
 if root is not None:a+=["--ura-root",root,"--ura-manifest-sha256",pin]
 return cli(*a)
def low(v):
 if isinstance(v,dict):return {k:low(x) for k,x in v.items() if k!="read_at"}
 if isinstance(v,list):return [low(x) for x in v]
 return v
def kinds(x):return {d["experiment_id"]:d for d in x["research_task_details"]}
def rows(x):return {r["key"]:r for d in x["domains"].values() for r in d}
class OwnerProjection(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  if any(not p.is_file() for p in DBS.values()) or URA is None or PIN is None:raise unittest.SkipTest("explicit copied DBs and current pinned URA required")
  cls.before={p:sha(p) for p in DBS.values()};cls.ura_before=sha(URA/"URA-LIVE-REFERENCE.json")
 @classmethod
 def tearDownClass(cls):
  assert all(sha(p)==h for p,h in cls.before.items())
  assert sha(URA/"URA-LIVE-REFERENCE.json")==cls.ura_before==PIN
 def test_01_exact_binding_and_classification(self):
  e=view(DBS["evidence"]);x=kinds(e)
  self.assertEqual(x["X06a"]["ura_binding"]["asset_id"],"URA-X06A-20261227-1")
  self.assertEqual(x["X01a"]["ura_binding"]["asset_id"],"URA-X01A-20261227-1")
  self.assertEqual(x["X06a"]["classification"],"SYNTHETIC_ARCHIVED_AGGREGATES")
  self.assertEqual(x["X01a"]["classification"],"EXPOSED_HISTORICAL_ARCHIVED_AGGREGATES")
  self.assertEqual(x["X01a"]["result_summary"]["historical_first_availability"],"UNKNOWN")
  self.assertEqual(x["X01a"]["result_summary"]["new_historical_reads"],0)
  self.assertEqual(x["X06a"]["result_summary"]["new_search_attempts"],0)
  self.assertEqual(rows(e)["ura-base-assets"]["value"],118)
  self.assertEqual(rows(e)["ura-additive-assets"]["value"],10)
  for i in e["research_task_details"]:
   self.assertEqual(i["worker"],{"state":"COMMITTED","generation":1})
   self.assertFalse(i["esa_granted"]);self.assertFalse(i["decision_eligible"])
   self.assertEqual(i["qualification"],"NOT_EVALUATED")
   s=e["sources"][i["source"]]
   self.assertEqual((s["task_key"],s["result_sha256"],s["spec_sha256"]),(i["task_key"],i["result_sha256"],i["spec_sha256"]))
 def test_02_pack_binding_and_engineering_isolation(self):
  v=view(DBS["experiment"]);i=v["research_task_details"][0];link=i["ura_binding"]
  self.assertEqual(link["asset_id"],"URA-X06-KNOWLEDGE-20261227-1")
  self.assertEqual(link["binding"],"FIXED_RESULT_PACK_RECEIPT_BINDING")
  self.assertEqual(link["pack_receipt_binding"]["result_sha256"],i["result_sha256"])
  self.assertFalse(i["result_summary"]["joint_conditional_pattern"])
  v2=view(DBS["family"]);self.assertEqual(len(v2["research_task_details"]),3)
  for i in v2["research_task_details"]:
   self.assertEqual(i["ura_binding"]["status"],"ENGINEERING_ONLY_NO_URA_EVIDENCE_LINK")
  self.assertEqual(rows(v2)["current-page-exact-ura-links"]["value"],0)
  self.assertEqual(rows(v)["research-receipt-qualification"]["value"],"RESEARCH_ONLY_NO_ESA")
 def test_03_refresh_without_execution(self):
  self.assertNotIn("df_fr_runtime.knowledge_scale_prior",sys.modules)
  self.assertNotIn("df_fr_runtime.catalog_scale_family",sys.modules)
  with patch.object(engine,"run_adapter",side_effect=AssertionError("NO_COMPUTE")) as ea,patch.object(research_evidence,"run",side_effect=AssertionError("NO_COMPUTE")) as re,patch.object(research_experiment,"run",side_effect=AssertionError("NO_COMPUTE")) as ex,patch.object(research_catalog,"run",side_effect=AssertionError("NO_COMPUTE")) as cat:
   for db in DBS.values():
    a=projection.project(db,ura_root=URA,ura_pin=PIN);b=projection.project(db,ura_root=URA,ura_pin=PIN)
    self.assertEqual(low(a),low(b))
    self.assertNotEqual(a["read_at"],b["read_at"])
   self.assertFalse(ea.called or re.called or ex.called or cat.called)
  self.assertNotIn("df_fr_runtime.knowledge_scale_prior",sys.modules)
  self.assertNotIn("df_fr_runtime.catalog_scale_family",sys.modules)
 def test_04_missing_older_wrong_ura_no_guess(self):
  v=view(DBS["experiment"],root=None,pin=None)
  self.assertEqual(v["research_task_details"][0]["ura_binding"]["status"],"URA_REFERENCE_NOT_PROVIDED")
  if OLDER is not None:
   old=view(DBS["experiment"],root=OLDER,pin=OLDERPIN)
   self.assertEqual(old["research_task_details"][0]["ura_binding"]["status"],"NO_EXACT_URA_EVIDENCE_MATCH")
  bad=cli("runtime-status",DBS["experiment"],"--ura-root",URA,"--ura-manifest-sha256","0"*64,expected=2)
  self.assertEqual(bad["reason"],"MANIFEST_HASH_OR_PATH_MISMATCH")
  i=copy.deepcopy(view(DBS["experiment"])["research_task_details"][0]);i["result_sha256"]="0"*64
  updates=load(URA,PIN)[-1]
  self.assertEqual(research_projection.bind_ura(i,updates,PIN)["status"],"NO_FIXED_URA_IDENTITY_BINDING")
 def test_05_same_page_pagination(self):
  a=view(DBS["evidence"],"--limit",1)
  b=view(DBS["evidence"],"--limit",1,"--after",a["next_cursor"])
  for page in (a,b):
   self.assertEqual(len(page["research_task_details"]),1)
   self.assertEqual(page["research_task_details"][0]["task_key"],page["task_history"][0]["task_key"])
   self.assertEqual(rows(page)["current-page-research-details"]["value"],1)
   self.assertEqual(rows(page)["current-page-exact-ura-links"]["value"],1)
  self.assertNotEqual(a["task_history"][0]["task_key"],b["task_history"][0]["task_key"])
  self.assertIsNone(b["next_cursor"])
 def test_06_existing_pending_claim_fence_controls_only_on_temp_copy(self):
  if X01 is None:self.skipTest("explicit fixed evidence root missing")
  with tempfile.TemporaryDirectory() as td:
   db=Path(td)/"copy.sqlite";shutil.copyfile(DBS["evidence"],db)
   key=cli("research-check-submit",db,X01,"X01a","owner-readonly-control")["task_key"]
   i=next(r for r in view(db)["research_task_details"] if r["task_key"]==key)
   self.assertEqual(i["state"],"PENDING");self.assertEqual(i["worker"]["state"],"UNCLAIMED")
   self.assertEqual(i["ura_binding"]["status"],"WAITING_LOCAL_RECEIPT")
   self.assertIsNone(i["result_sha256"])
   self.assertEqual(i["result_summary"]["status"],"NO_COMPLETED_RECEIPT")
   cli("worker-claim",db,key,"owner-fixture-control")
   i=next(r for r in view(db)["research_task_details"] if r["task_key"]==key)
   self.assertEqual(i["worker"],{"state":"CLAIMED","generation":1});self.assertIsNone(i["result_sha256"])
   cli("worker-fence-fixture",db,key,"owner-fixture-control",1)
   i=next(r for r in view(db)["research_task_details"] if r["task_key"]==key)
   self.assertEqual(i["worker"],{"state":"FENCED","generation":1});self.assertIsNone(i["result_sha256"])
   with sqlite3.connect(db.as_uri()+"?mode=ro",uri=True) as c:self.assertEqual(c.execute("SELECT count(*) FROM receipts").fetchone(),(2,))
 def test_07_old_projection_no_new_research_fields(self):
  with tempfile.TemporaryDirectory() as td:
   db=Path(td)/"fresh.sqlite";cli("task-init",db)
   cli("task-submit",db,HERE/"runtime/fixtures/alpha.json")
   v=view(db,root=None,pin=None)
   self.assertEqual(v["scope"],"LOCAL_SYNTHETIC_RUNTIME_READ_MODEL")
   self.assertNotIn("research_task_details",v)
   self.assertEqual(set(v["domains"]),{"overview","arena","market","research","resources","attention","controls"})
   self.assertEqual(rows(v)["claimed"]["label"],"已领取合成任务")
   self.assertEqual(rows(v)["control-interface"]["status"],"READ_ONLY")
   self.assertEqual(set(v["task_history"][0]),{"task_key","experiment_id","run_id","branch","state","spec_sha256","result_sha256","scope"})
   self.assertEqual(rows(v)["qualified"]["status"],"NOT_ENABLED")
if __name__=="__main__":unittest.main(verbosity=2)

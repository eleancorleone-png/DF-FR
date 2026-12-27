"""Read-only or temporary input controls. No scale-family or old main compute."""
import copy,hashlib,json,os,sqlite3,subprocess,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from df_fr_runtime import task_store,research_catalog as c,research_experiment as e,engine
from df_fr_runtime import catalog_scale_family_contract as oracle
from df_fr_runtime.contract import canonical,digest,parse
ROOT=Path(__file__).resolve().parent
DB=ROOT/"family-engineering.sqlite"
OLD_RESULT=Path(os.environ["DF_FR_LEGACY_RESULT_FILE"]) if os.environ.get("DF_FR_LEGACY_RESULT_FILE") else None
CLI=Path(sys.executable).with_name("df-fr")
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def cli(*args,expected=0):
 r=subprocess.run([str(CLI),*map(str,args)],capture_output=True,text=True)
 if r.returncode!=expected:raise AssertionError((r.returncode,expected,r.stderr))
 return json.loads(r.stdout if not r.returncode else r.stderr)
class Controls(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.dbhash=sha(DB)
  with sqlite3.connect(DB.as_uri()+"?mode=ro",uri=True) as db:
   cls.rows={json.loads(p)["experiment_id"]:(k,p) for k,p in db.execute("SELECT task_key,payload FROM tasks")}
  cls.key,cls.payload=cls.rows["SCALE_PRIOR_CHECK_01"]
  cls.spec=parse(cls.payload);cls.profile=cls.spec.captured_profile()
  cls.receipt=task_store.inspect(DB,cls.key)["receipt"]
 @classmethod
 def tearDownClass(cls):assert sha(DB)==cls.dbhash
 def test_01_read_without_catalog_or_compute(self):
  self.assertNotIn("df_fr_runtime.catalog_scale_family",sys.modules)
  self.assertNotIn("df_fr_runtime.knowledge_scale_prior",sys.modules)
  with patch.object(c,"run",side_effect=AssertionError("RUN_FORBIDDEN")) as run,patch.object(c,"installed",side_effect=AssertionError("CURRENT_CATALOG_FORBIDDEN")) as install,patch.object(engine,"run_adapter",side_effect=AssertionError("ADAPTER_FORBIDDEN")) as adapter:
   r=task_store.inspect(DB,self.key)["receipt"]
   self.assertEqual(r,self.receipt)
   self.assertTrue(e.verified_receipt(self.spec,r))
   self.assertFalse(run.called);self.assertFalse(install.called);self.assertFalse(adapter.called)
  self.assertNotIn("df_fr_runtime.catalog_scale_family",sys.modules)
  self.assertNotIn("df_fr_runtime.knowledge_scale_prior",sys.modules)
 def test_02_profile_bounds_and_scope(self):
  for change in [
    {"seed":2026122799},{"seed":True},{"parameters":{"replicas_per_world":8}},
    {"parameters":{"replicas_per_world":4,"raw_data":"not allowed"}},{"path":"not allowed"},
    {"family":"generic_code"},{"scope":"real_market"},{"budget":{"candidate_scoring_calls":1}},
    {"experiment_id":"SCALE_PRIOR_CHECK_02"}]:
   p=copy.deepcopy(self.profile);p.update(change)
   with self.assertRaises(ValueError):c.profile(p)
  o=json.loads(self.payload);o["branch"]="A"
  with self.assertRaises(ValueError):parse(canonical(o))
 def test_03_compact_result_negatives(self):
  r=self.receipt["result"];mut=[]
  x=copy.deepcopy(r);row=x["replicas"][0]["arms"]["uniform"];row[0][1]=row[0][0];mut.append(x)
  x=copy.deepcopy(r);row=x["replicas"][0]["arms"]["uniform"];row[2]=-1 if row[2]>=0 else row[0][0];mut.append(x)
  x=copy.deepcopy(r);x["world_arm_means"]["NULL"]["uniform"]["test_brier"]+=.01;mut.append(x)
  x=copy.deepcopy(r);x["resource_counters"]["candidate_scoring_calls"]+=1;mut.append(x)
  x=copy.deepcopy(r);x["scientific_result"]=True;mut.append(x)
  x=copy.deepcopy(r);x["esa_granted"]=True;mut.append(x)
  x=copy.deepcopy(r);x["seed"]+=1;mut.append(x)
  for x in mut:self.assertFalse(oracle.validate_result(self.profile,x))
  forged=copy.deepcopy(self.receipt);forged["result"]=mut[0];forged["result_sha256"]=digest(mut[0])
  self.assertFalse(e.verified_receipt(self.spec,forged))
 def test_04_old_catalog_contract_read_only(self):
  for id in ("PROBE_ALPHA","PROBE_BETA"):
   key,p=self.rows[id]
   x=task_store.inspect(DB,key)["receipt"]
   self.assertEqual(x["scope"],c.SCOPE);self.assertFalse(x["scientific_result"])
   self.assertTrue(e.verified_receipt(parse(p),x))
 def test_05_old_053_receipt_contract_no_run(self):
  if OLD_RESULT is None or not OLD_RESULT.is_file():self.skipTest("explicit prior synthetic result missing")
  raw=OLD_RESULT.read_bytes()
  self.assertEqual(hashlib.sha256(raw).hexdigest(),"35246254de083def0ead5ff62af545a281f392fba9fb1149621611e43841a00d")
  spec=e.parse_obj(e.APPROVED);r=e.wrap(spec,json.loads(raw))
  with patch.object(e,"run",side_effect=AssertionError("OLD_RUN_FORBIDDEN")) as run:
   self.assertTrue(e.verified_receipt(spec,r));self.assertFalse(run.called)
  self.assertNotIn("df_fr_runtime.knowledge_scale_prior",sys.modules)
 def test_06_generic_payload_and_claims(self):
  with tempfile.TemporaryDirectory() as td:
   p=Path(td)/"spec.json";p.write_bytes(self.payload)
   self.assertEqual(cli("task-submit",DB,p,expected=2)["reason"],"FIXED_EXPERIMENT_ADMISSION_REQUIRED")
   self.assertEqual(cli("run",p,expected=2)["reason"],"FIXED_EXPERIMENT_ADMISSION_REQUIRED")
  self.assertNotIn("SCALE_PRIOR_CHECK_02",self.rows)
  self.assertFalse(self.receipt["esa_granted"]);self.assertFalse(self.receipt["real_execution_authorized"])
  self.assertEqual(self.receipt["result"]["joint_scientific_criterion"],"NOT_EVALUATED_ENGINEERING_ONLY")
  self.assertEqual(self.receipt["result"]["resource_counters"]["candidate_scoring_calls"],432)
 def test_07_projection_scope_distinct(self):
  x=cli("runtime-status",DB)
  self.assertIn("PLUS_FIXED_CATALOG_SCALE_PRIOR_ENGINEERING_CHECK",x["scope"])
  self.assertIn("PLUS_FIXED_CATALOG_CONTRACT_FIXTURE",x["scope"])
  rows={r["experiment_id"]:r["scope"] for r in x["task_history"]}
  self.assertEqual(rows["SCALE_PRIOR_CHECK_01"],c.MINI_SCOPE)
  self.assertEqual(rows["PROBE_ALPHA"],c.SCOPE)
if __name__=="__main__":unittest.main(verbosity=2)

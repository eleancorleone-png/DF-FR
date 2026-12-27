"""Installed read-only controls. No old research run or second task store."""
import copy,hashlib,json,os,sqlite3,subprocess,sys,tempfile,unittest,zipfile
from pathlib import Path
from unittest.mock import patch
from df_fr_runtime import research_catalog as c, research_experiment as e,task_store,catalog_fixture_family as f
from df_fr_runtime.contract import canonical,digest,parse
ROOT=Path(__file__).resolve().parent
DB=ROOT/"catalog-contract.sqlite"
LEGACY_RESULT=Path(os.environ["DF_FR_LEGACY_RESULT_FILE"]) if os.environ.get("DF_FR_LEGACY_RESULT_FILE") else None
CLI=Path(sys.executable).with_name("df-fr")
def h(p):return hashlib.sha256(p.read_bytes()).hexdigest()
class Controls(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.dbhash=h(DB)
  with sqlite3.connect(DB.as_uri()+"?mode=ro",uri=True) as db:
   cls.rows={json.loads(payload)["experiment_id"]:(key,payload) for key,payload in db.execute("SELECT task_key,payload FROM tasks")}
 @classmethod
 def tearDownClass(cls):assert h(DB)==cls.dbhash
 def test_01_data_only_wheels(self):
  for p in (ROOT/"wheelhouse").glob("df_fr_fixed_research_catalog*.whl"):
   with zipfile.ZipFile(p) as z:
    names=z.namelist()
    self.assertEqual([n for n in names if not ".dist-info/" in n],[c.DATA])
    self.assertFalse(any(n.endswith((".py",".pyc",".pth")) or "entry_points" in n for n in names))
  self.assertNotIn("df_fr_fixed_research_catalog",sys.modules)
 def test_02_read_without_current_catalog_or_compute(self):
  with patch.object(c,"installed",side_effect=AssertionError("CATALOG_READ_FORBIDDEN")) as i,patch.object(f,"calculate",side_effect=AssertionError("RECOMPUTE_FORBIDDEN")) as calc:
   r=task_store.inspect(DB,self.rows["PROBE_ALPHA"][0])
   self.assertEqual(r,task_store.inspect(DB,self.rows["PROBE_ALPHA"][0]))
   self.assertEqual(r["receipt"]["catalog_release"],"0.1.0")
   self.assertFalse(i.called);self.assertFalse(calc.called)
 def test_03_strict_catalog_schema(self):
  old=json.loads(self.rows["PROBE_ALPHA"][1]);m=old["manifest"]
  bad=[]
  x=copy.deepcopy(m);x["profiles"][0]["family"]="arbitrary";bad.append(x)
  x=copy.deepcopy(m);x["profiles"][0]["path"]="/data";bad.append(x)
  x=copy.deepcopy(m);x["profiles"][0]["seed"]=True;bad.append(x)
  x=copy.deepcopy(m);x["profiles"][0]["values"]=[1]*17;bad.append(x)
  x=copy.deepcopy(m);x["profiles"].append(copy.deepcopy(x["profiles"][0]));bad.append(x)
  x=copy.deepcopy(m);x["profiles"][0]["scope"]="live";bad.append(x)
  for v in bad:
   with self.assertRaises(ValueError):c.manifest(v)
  old["branch"]="A"
  with self.assertRaises(ValueError):parse(canonical(old))
 def test_04_forged_result_and_catalog_binding(self):
  key,payload=self.rows["PROBE_ALPHA"]
  r=task_store.inspect(DB,key)["receipt"];spec=parse(payload)
  bad=copy.deepcopy(r);bad["result"]["sum"]+=1;bad["result_sha256"]=digest(bad["result"])
  self.assertFalse(e.verified_receipt(spec,bad))
  bad=copy.deepcopy(r);bad["result"]["search_attempts"]=False;bad["result_sha256"]=digest(bad["result"])
  self.assertFalse(e.verified_receipt(spec,bad))
  p=json.loads(payload);p["manifest"]["release"]="0.2.0"
  with self.assertRaises(ValueError):parse(canonical(p))
 def test_05_no_direct_payload_admission(self):
  with tempfile.TemporaryDirectory() as td:
   p=Path(td)/"payload.json";p.write_bytes(self.rows["PROBE_ALPHA"][1])
   for cmd in [["task-submit",str(DB),str(p)],["run",str(p)]]:
    r=subprocess.run([str(CLI),*cmd],capture_output=True,text=True)
    self.assertEqual(r.returncode,2);self.assertEqual(json.loads(r.stderr)["reason"],"FIXED_EXPERIMENT_ADMISSION_REQUIRED")
 def test_06_old_053_real_receipt_contract_read_only(self):
  if LEGACY_RESULT is None or not LEGACY_RESULT.is_file():self.skipTest("explicit prior synthetic result file not supplied")
  raw=LEGACY_RESULT.read_bytes()
  self.assertEqual(hashlib.sha256(raw).hexdigest(),"35246254de083def0ead5ff62af545a281f392fba9fb1149621611e43841a00d")
  self.assertNotIn("df_fr_runtime.knowledge_scale_prior",sys.modules)
  spec=e.parse_obj(e.APPROVED);r=e.wrap(spec,json.loads(raw))
  with patch.object(e,"run",side_effect=AssertionError("OLD_COMPUTE_FORBIDDEN")) as run:
   self.assertTrue(e.verified_receipt(spec,r));self.assertFalse(run.called)
  self.assertNotIn("df_fr_runtime.knowledge_scale_prior",sys.modules)
 def test_07_catalog_results_no_scientific_or_esa_claim(self):
  for key,payload in self.rows.values():
   r=task_store.inspect(DB,key)["receipt"]
   self.assertFalse(r["scientific_result"]);self.assertFalse(r["esa_granted"]);self.assertFalse(r["real_execution_authorized"])
   self.assertEqual(r["result"]["search_attempts"],0);self.assertEqual(r["real_orders"],0)
if __name__=="__main__":unittest.main(verbosity=2)

"""Installed-runtime controls; never run the research function on this path."""
import copy,hashlib,json,os,sqlite3,subprocess,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from df_fr_runtime import task_store,research_experiment as e,research_result_contract as contract,engine
from df_fr_runtime.contract import canonical,digest,parse
HERE=Path(__file__).resolve().parent
DB=Path(os.environ["DF_FR_EXPERIMENT_DB"]) if os.environ.get("DF_FR_EXPERIMENT_DB") else None
RESULT=Path(os.environ["DF_FR_EXPERIMENT_RESULT"]) if os.environ.get("DF_FR_EXPERIMENT_RESULT") else None
CLI=Path(sys.executable).with_name("df-fr")
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def cli(*args,expected=0):
    r=subprocess.run([str(CLI),*map(str,args)],capture_output=True,text=True)
    if r.returncode!=expected:raise AssertionError((r.returncode,expected,r.stderr))
    return json.loads(r.stdout if expected==0 else r.stderr)
class InstalledControls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if DB is None or RESULT is None or not DB.is_file() or not RESULT.is_file():raise unittest.SkipTest("explicit fixed DB/result files required")
        cls.dbhash=sha(DB);cls.result_hash=sha(RESULT)
        with sqlite3.connect(DB.as_uri()+"?mode=ro",uri=True) as c:
            rows=c.execute("SELECT task_key,payload FROM tasks").fetchall();assert len(rows)==1
            cls.key,cls.payload=rows[0]
        # This is the already committed read path only.
        cls.result=task_store.inspect(DB,cls.key)["receipt"]["result"]
    @classmethod
    def tearDownClass(cls):
        assert sha(DB)==cls.dbhash and sha(RESULT)==cls.result_hash
    def test_01_exact_installed_binding(self):
        spec=parse(self.payload);e.verify_fixed_artifacts(spec)
        self.assertEqual(spec.run_id,"knowledge-prior-scale-001")
        self.assertEqual(canonical(self.result),RESULT.read_bytes())
        self.assertTrue(contract.validate_result(self.result))
    def test_02_read_replay_sentinel(self):
        self.assertNotIn("df_fr_runtime.knowledge_scale_prior",sys.modules)
        with patch.object(e,"run",side_effect=AssertionError("RUN_FORBIDDEN")) as r,patch.object(engine,"run_adapter",side_effect=AssertionError("ADAPTER_FORBIDDEN")) as a:
            first=task_store.inspect(DB,self.key);second=task_store.inspect(DB,self.key)
            self.assertEqual(first,second)
            self.assertTrue(e.verified_receipt(parse(self.payload),first["receipt"]))
            self.assertFalse(r.called);self.assertFalse(a.called)
        self.assertNotIn("df_fr_runtime.knowledge_scale_prior",sys.modules)
    def test_03_reject_fixed_binding_mutants(self):
        for k,v in (("protocol_sha256","0"*64),("implementation_sha256","0"*64),("budget_sha256","0"*64),
                    ("seed",17),("branch","A"),("scope","historical"),("run_id","repeat"),("script","not an input"),("account","not an input")):
            p=copy.deepcopy(e.APPROVED);p[k]=v
            with self.assertRaises(ValueError):parse(canonical(p))
    def test_04_result_contract_mutants(self):
        variants=[]
        x=copy.deepcopy(self.result);a=x["replicas"][0]["arms"]["uniform"];a[0][1]=a[0][0];variants.append(x)
        x=copy.deepcopy(self.result);a=x["replicas"][0]["arms"]["uniform"];a[2]=-1 if a[2]>=0 else a[0][0];variants.append(x)
        x=copy.deepcopy(self.result);x["replicas"][0]["arms"]["uniform"][4]=257;variants.append(x)
        x=copy.deepcopy(self.result);x["worlds"]["ALIGNED_SCALE_INVARIANT"]["uniform_minus_knowledge_brier"]["mean"]+=.01;variants.append(x)
        x=copy.deepcopy(self.result);x["resource_counters"]["candidate_scoring_calls"]+=1;variants.append(x)
        x=copy.deepcopy(self.result);x["esa_granted"]=True;variants.append(x)
        x=copy.deepcopy(self.result);x["no_frozen_oos_read"]=False;variants.append(x)
        x=copy.deepcopy(self.result);x["replicas"][1]["replica"]=0;variants.append(x)
        x=copy.deepcopy(self.result);x["joint_conditional_pattern"]=not x["joint_conditional_pattern"];variants.append(x)
        for v in variants:self.assertFalse(contract.validate_result(v))
    def test_05_forged_consistent_hash_refused(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/"copy.sqlite";p.write_bytes(DB.read_bytes())
            with sqlite3.connect(p) as c:
                raw=c.execute("SELECT result FROM receipts WHERE task_key=?",(self.key,)).fetchone()[0]
                r=json.loads(raw);row=r["result"]["replicas"][0]["arms"]["uniform"];row[0][1]=row[0][0]
                r["result_sha256"]=digest(r["result"])
                c.execute("UPDATE receipts SET result=?,result_sha=? WHERE task_key=?",(canonical(r),digest(r),self.key))
            self.assertEqual(cli("task-status",p,self.key,expected=2)["reason"],"RECEIPT_ORACLE_MISMATCH")
    def test_06_no_generic_submission_or_registry(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/"copy.sqlite";p.write_bytes(DB.read_bytes());spec=Path(td)/"spec.json";spec.write_bytes(self.payload)
            self.assertEqual(cli("task-submit",p,spec,expected=2)["reason"],"FIXED_EXPERIMENT_ADMISSION_REQUIRED")
            self.assertEqual(cli("run",spec,expected=2)["reason"],"FIXED_EXPERIMENT_ADMISSION_REQUIRED")
            cli("registry-init",p)
            self.assertEqual(cli("registry-register",p,"ResearchExperimentRef",1,self.key,1,1,2,expected=2)["reason"],"RESEARCH_EXPERIMENT_NOT_ASSET_ADMISSION")
            with sqlite3.connect(p.as_uri()+"?mode=ro",uri=True) as c:self.assertEqual(c.execute("SELECT count(*) FROM research_assets").fetchone(),(0,))
    def test_07_projection_and_accounting(self):
        p=cli("runtime-status",DB)
        self.assertIn("PLUS_FIXED_SYNTHETIC_RESEARCH_EXPERIMENT",p["scope"])
        self.assertEqual(p["task_history"][0]["scope"],e.SCOPE)
        self.assertEqual(next(x["value"] for x in p["domains"]["research"] if x["key"]=="fixed-research-experiment-receipts"),1)
        r=task_store.inspect(DB,self.key)["receipt"]
        self.assertFalse(r["esa_granted"]);self.assertFalse(r["real_execution_authorized"])
        self.assertEqual(r["real_orders"],0)
        with sqlite3.connect(DB.as_uri()+"?mode=ro",uri=True) as c:
            self.assertEqual([c.execute("SELECT count(*) FROM "+n).fetchone()[0] for n in ("tasks","receipts","fixture_worker_claims")],[1,1,1])
if __name__=="__main__":unittest.main(verbosity=2)

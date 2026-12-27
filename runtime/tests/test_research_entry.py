"""Small scope CLI tests; no old research execution or market input reads."""
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import unittest

BASE=Path(__file__).resolve().parent
CLI=os.environ["DF_FR_TEST_CLI"]
X06=Path(os.environ["DF_FR_X06A_ROOT"]) if os.environ.get("DF_FR_X06A_ROOT") else None
X01=Path(os.environ["DF_FR_X01A_ROOT"]) if os.environ.get("DF_FR_X01A_ROOT") else None
DB=Path(os.environ["DF_FR_RESEARCH_CHECK_DB"]) if os.environ.get("DF_FR_RESEARCH_CHECK_DB") else None
CMD=[CLI]
env={k:v for k,v in os.environ.items() if k!="PYTHONPATH"}
def cli(*args,expect=0):
    r=subprocess.run(CMD+list(map(str,args)),env=env,capture_output=True,text=True)
    if r.returncode!=expect:raise AssertionError(f"unexpected command exit {r.returncode}: {r.stderr}")
    return json.loads(r.stdout if expect==0 else r.stderr)
def h(path):return sha256(Path(path).read_bytes()).hexdigest()

class TestEvidence(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not all(x is not None and x.exists() for x in (X06,X01,DB)):raise unittest.SkipTest("explicit fixed result fixtures and demo DB required")
        cls.sources={p:h(p) for root,names in ((X06,("experiment.py","freeze.json","aggregate-receipt.json","replica-edge.jsonl")),(X01,("experiment.py","freeze.json","result.json"))) for p in (root/n for n in names)}
        cls.dbhash=h(DB)
        with sqlite3.connect(DB.as_uri()+"?mode=ro",uri=True) as db:
            cls.rows={json.loads(payload)["experiment_id"]:(key,payload) for key,payload in db.execute("SELECT task_key,payload FROM tasks")}
    @classmethod
    def tearDownClass(cls):
        assert all(h(p)==v for p,v in cls.sources.items()),"source changed"
        assert h(DB)==cls.dbhash,"actual demo DB changed"
    def test_01_actual_x06_reopened(self):
        key,_=self.rows["X06a"];x=cli("task-status",DB,key)
        self.assertEqual(x["state"],"COMPLETED")
        r=x["receipt"]["result"]
        self.assertEqual((r["checked_edge_replicas"],r["checked_arm_summary_rows"],r["archived_attempt_count"],r["new_search_attempts"]),(32,128,61440,0))
        self.assertFalse(r["supports_joint_increment"])
        self.assertEqual(r["retention_recovery_mean"],.234375)
        self.assertFalse(x["receipt"]["esa_granted"])
    def test_02_actual_x01_reopened(self):
        key,_=self.rows["X01a"];x=cli("task-status",DB,key)["receipt"]
        self.assertEqual(x["source_class"],"EXPOSED_HISTORICAL_ARCHIVED_AGGREGATES")
        self.assertEqual(x["result"]["disposition"],"UNRESOLVED")
        self.assertEqual(x["result"]["new_historical_reads"],0)
        self.assertEqual(x["result"]["historical_first_availability"],"UNKNOWN")
        self.assertAlmostEqual(x["result"]["paired_delta_bps"],-.333445069043,12)
        self.assertFalse(x["real_execution_authorized"])
    def test_03_projection_correct(self):
        x=cli("runtime-status",DB)
        self.assertIn("PLUS_FIXED_RESEARCH_EVIDENCE",x["scope"])
        self.assertTrue(all(item["scope"]=="FIXED_RESEARCH_EVIDENCE_CHECK_ONLY" for item in x["task_history"]))
        self.assertEqual(next(r["value"] for r in x["domains"]["research"] if r["key"]=="fixed-research-evidence-checks"),2)
        self.assertEqual(next(r["label"] for r in x["domains"]["controls"] if r["key"]=="claimed"),"已领取任务")
        self.assertEqual(next(r["label"] for r in x["domains"]["overview"] if r["key"]=="completed"),"已提交任务结果")
    def test_04_refuse_direct_pending_and_wrong_source(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td);db=p/"new.sqlite";cli("task-init",db)
            payload=p/"spec.json";payload.write_bytes(self.rows["X06a"][1])
            self.assertEqual(cli("task-submit",db,payload,expect=2)["reason"],"FIXED_RESEARCH_CAPTURE_REQUIRED")
            self.assertEqual(cli("run",payload,expect=2)["reason"],"FIXED_RESEARCH_CAPTURE_REQUIRED")
            key=cli("research-check-submit",db,X06,"X06a","pending")["task_key"]
            self.assertEqual(cli("task-run",db,key,expect=2)["reason"],"RESEARCH_WORKER_REQUIRED")
            self.assertEqual(cli("task-status",db,key)["state"],"PENDING")
            bad=p/"bad";bad.mkdir()
            for name in ("experiment.py","freeze.json","aggregate-receipt.json","replica-edge.jsonl"):
                shutil.copyfile(X06/name,bad/name)
            with (bad/"aggregate-receipt.json").open("ab") as f:f.write(b" ")
            self.assertEqual(cli("research-check-submit",db,bad,"X06a","tampered",expect=2)["reason"],"FIXED_EVIDENCE_PIN")
            with sqlite3.connect(db.as_uri()+"?mode=ro",uri=True) as c:self.assertEqual(c.execute("select count(*) from tasks").fetchone(),(1,))
    def test_05_no_registry_promotion(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/"clone.sqlite";shutil.copyfile(DB,p);cli("registry-init",p)
            self.assertEqual(cli("registry-register",p,"EvidenceX01",1,self.rows["X01a"][0],1,1,3,expect=2)["reason"],"RESEARCH_CHECK_NOT_ASSET_ADMISSION")
            with sqlite3.connect(p.as_uri()+"?mode=ro",uri=True) as c:self.assertEqual(c.execute("select count(*) from research_assets").fetchone(),(0,))
    def test_06_same_task_no_repeat(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/"clone.sqlite";shutil.copyfile(DB,p)
            x=cli("research-check-submit",p,X01,"X01a","fixed-evidence")
            self.assertEqual((x["status"],x["state"]),("ALREADY_ADMITTED","COMPLETED"))
            self.assertEqual(cli("worker-batch",p,"test-replay","--max-tasks",2)["attempted"],0)
    def test_07_legacy_fixture_unchanged(self):
        old=Path(os.environ["DF_FR_LEGACY_RUNTIME_ROOT"]) if os.environ.get("DF_FR_LEGACY_RUNTIME_ROOT") else None
        if old is None:self.skipTest("explicit legacy runtime path missing")
        a=old/"fixtures/alpha.json"
        if not a.is_file():self.skipTest("legacy fixture missing")
        old_cli=os.environ.get("DF_FR_LEGACY_TEST_CLI")
        if not old_cli:self.skipTest("explicit installed legacy CLI missing")
        p=subprocess.run([old_cli,"run",str(a)],env=env,capture_output=True)
        self.assertEqual(p.returncode,0)
        q=subprocess.run(CMD+["run",str(a)],env=env,capture_output=True)
        self.assertEqual(q.returncode,0);self.assertEqual(p.stdout,q.stdout)
if __name__=="__main__":unittest.main(verbosity=2)

"""Structural boundary tests only. These tests never approve or execute research."""
import json, os, sqlite3, subprocess, sys, tempfile, unittest
from pathlib import Path
BASE=Path(__file__).resolve().parent
SRC=Path(os.environ.get("DF_FR_EXP_RUNTIME_SRC",BASE/"runtime/src"))
CMD=[sys.executable,"-B","-m","df_fr_runtime.cli"]
ENV={**os.environ,"PYTHONPATH":str(SRC)}
def cli(*args,expected=0):
    r=subprocess.run(CMD+list(map(str,args)),env=ENV,capture_output=True,text=True)
    if r.returncode!=expected:raise AssertionError((r.returncode,expected,r.stderr))
    return json.loads(r.stdout if expected==0 else r.stderr)
def packet():
    return {"schema":"df-fr/fixed-synthetic-research-experiment-spec/v0.1","experiment_id":"unapproved-control",
        "run_id":"protocol-"+"1"*40,"branch":"B","scope":"FIXED_SYNTHETIC_RESEARCH_EXPERIMENT_ONLY",
        "adapter":"fixed_synthetic_research_experiment_v1","protocol_sha256":"1"*64,
        "implementation_sha256":"2"*64,"seed":17,"seed_version":"seed-v1","budget_version":"budget-v1","budget_sha256":"3"*64}

class StructuralBoundary(unittest.TestCase):
    def test_01_unknown_experiment_refused(self):
        with tempfile.TemporaryDirectory() as td:
            db=Path(td)/"fresh.sqlite";cli("task-init",db)
            x=cli("research-experiment-submit",db,"unapproved-control","1"*64,"2"*64,17,"seed-v1","budget-v1","3"*64,expected=2)
            self.assertIn(x["reason"],("RESEARCH_EXPERIMENT_NOT_APPROVED","FIXED_RESEARCH_PROTOCOL_NOT_APPROVED"))
            with sqlite3.connect(db.as_uri()+"?mode=ro",uri=True) as c:self.assertEqual(c.execute("SELECT count(*) FROM tasks").fetchone(),(0,))
    def test_02_exact_fields_and_stage_boundary(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/"spec.json"
            cases=[({"branch":"A"},"RESEARCH_EXPERIMENT_SCOPE"),({"scope":"historical"},"RESEARCH_EXPERIMENT_SCOPE"),
                 ({"path":"/nonexistent"},"RESEARCH_EXPERIMENT_FIELDS"),({"script":"not a supported field"},"RESEARCH_EXPERIMENT_FIELDS"),
                 ({"protocol_sha256":"bad"},"RESEARCH_HASH_FORMAT"),({"seed":True},"INVALID_RESEARCH_SEED"),
                 ({"run_id":"chosen-repeat"},"FIXED_RESEARCH_RUN_ID"),({"adapter":"arbitrary"},"RESEARCH_EXPERIMENT_SCOPE")]
            for change,reason in cases:
                o=packet();o.update(change);p.write_text(json.dumps(o))
                self.assertEqual(cli("validate",p,expected=2)["reason"],reason)
    def test_03_unapproved_inline_spec_refused(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/"spec.json";p.write_text(json.dumps(packet()));db=Path(td)/"db.sqlite";cli("task-init",db)
            for args in [("task-submit",db,p),("run",p)]:
                self.assertIn(cli(*args,expected=2)["reason"],("RESEARCH_EXPERIMENT_NOT_APPROVED","FIXED_RESEARCH_PROTOCOL_NOT_APPROVED"))
            with sqlite3.connect(db.as_uri()+"?mode=ro",uri=True) as c:self.assertEqual(c.execute("SELECT count(*) FROM tasks").fetchone(),(0,))
    def test_04_existing_worker_empty_no_compute(self):
        with tempfile.TemporaryDirectory() as td:
            db=Path(td)/"fresh.sqlite";cli("task-init",db);cli("worker-init",db)
            self.assertEqual(cli("worker-batch",db,"structural","--max-tasks",1)["attempted"],0)
    def test_05_existing_fixture_contract_unchanged(self):
        fixture=BASE/"runtime/fixtures/alpha.json"
        self.assertEqual(cli("validate",fixture)["status"],"VALID_SYNTHETIC_SPEC")
if __name__=="__main__":unittest.main(verbosity=2)

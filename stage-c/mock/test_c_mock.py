"""Independent process-based tests of the fixed local mock; no real inputs."""
import hashlib
import json
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from fractions import Fraction
import c_mock

CMD=[sys.executable,"-B",str(Path(c_mock.__file__).resolve())]
def command(*args,expected=0):
    r=subprocess.run(CMD+list(map(str,args)),capture_output=True,text=True)
    if r.returncode!=expected: raise AssertionError((r.returncode,expected,r.stderr))
    return json.loads(r.stdout) if expected==0 else r.stderr
def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()

class MockTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.d=Path(self.temp.name); self.db=self.d/"local-mock.sqlite"
        command("init",self.db)
    def tearDown(self):self.temp.cleanup()
    def step(self,step,*args,expected=0):
        return command("step",self.db,step,*args,expected=expected)
    def audit(self):return command("reconcile",self.db)

    def test_01_fixed_end_to_end(self):
        expected=("ACCEPTED_MOCK","PARTIAL","REFUSED_FIXTURE_EXPOSURE","ACCEPTED_MOCK","FILLED","STOPPED","REFUSED_STOPPED","PARTIAL","CANCELLED")
        names=("admit-a","fill-a-1","admit-over-limit","admit-b","fill-a-2","stop","admit-after-stop","late-fill-b","cancel-b")
        for i,(name,status) in enumerate(zip(names,expected),1):
            got=self.step(name)
            self.assertEqual(got["status"],status)
            self.assertEqual(got["real_orders"],0)
            self.assertEqual(self.audit()["committed_events"],i)
        result=self.audit()
        self.assertEqual(result["ledger_effects"],3)
        self.assertEqual(result["mock_cash_units"],int(Fraction(1000)-Fraction(25)-1-Fraction(75)-1-Fraction(25)-1))
        self.assertEqual(result["mock_coupon_units"],5)
        self.assertEqual(result["synthetic_fee_units"],3)
        self.assertEqual(result["open_mock_orders"],0)
        self.assertTrue(result["halted"])
        self.assertEqual(result["real_orders"],0)
        self.assertFalse(result["real_funds"])
        self.assertEqual(self.step("fill-a-1")["status"],"REPLAY_NO_NEW_EFFECT")
        self.assertEqual(result,self.audit())

    def test_02_crash_before_commit(self):
        self.step("admit-a"); before=self.audit()
        self.step("fill-a-1","--fixture-fault","precommit",expected=72)
        self.assertEqual(self.audit(),before)
        self.assertEqual(self.step("fill-a-1")["status"],"PARTIAL")
        self.assertEqual(self.audit()["ledger_effects"],1)

    def test_03_ack_loss_after_commit(self):
        self.step("admit-a")
        self.step("fill-a-1","--fixture-fault","postcommit",expected=71)
        committed=self.audit()
        self.assertEqual((committed["committed_events"],committed["ledger_effects"],committed["mock_cash_units"]),(2,1,974))
        self.assertEqual(self.step("fill-a-1")["status"],"REPLAY_NO_NEW_EFFECT")
        self.assertEqual(committed,self.audit())

    def test_04_duplicate_conflict_and_reorder(self):
        before=self.audit()
        self.assertIn("MOCK_STEP_OUT_OF_ORDER",self.step("fill-a-1",expected=2))
        self.assertEqual(self.audit(),before)
        self.step("admit-a");self.step("fill-a-1");before=self.audit()
        self.assertIn("MOCK_EVENT_ID_CONFLICT",self.step("conflict-fill-a-1",expected=2))
        self.assertEqual(self.audit(),before)

    def test_05_two_process_duplicate(self):
        self.step("admit-a")
        command_args=CMD+["step",str(self.db),"fill-a-1"]
        ps=[subprocess.Popen(command_args,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True) for _ in range(2)]
        out=[]
        for proc in ps:
            stdout,stderr=proc.communicate(timeout=10)
            self.assertEqual(proc.returncode,0,stderr)
            out.append(json.loads(stdout)["status"])
        self.assertCountEqual(out,["PARTIAL","REPLAY_NO_NEW_EFFECT"])
        self.assertEqual(self.audit()["ledger_effects"],1)

    def test_06_identity_and_no_overwrite(self):
        pin=digest(self.db)
        command("init",self.db,expected=2)
        self.assertEqual(digest(self.db),pin)
        other=self.d/"ab-shaped.synthetic.sqlite"
        with sqlite3.connect(other) as db:
            db.execute("PRAGMA application_id=1145459249")
            db.execute("CREATE TABLE tasks(task_key TEXT)")
        pin=digest(other)
        self.assertIn("MOCK_DATABASE_IDENTITY_MISMATCH",command("step",other,"admit-a",expected=2))
        self.assertIn("MOCK_DATABASE_IDENTITY_MISMATCH",command("reconcile",other,expected=2))
        self.assertEqual(digest(other),pin)
        missing=self.d/"missing.sqlite"
        command("step",missing,"admit-a",expected=2)
        self.assertFalse(missing.exists())

    def test_07_corruption_holds_without_repair(self):
        self.step("admit-a");self.step("fill-a-1")
        with sqlite3.connect(self.db) as db:db.execute("UPDATE ledger SET cash_delta=-25")
        pin=digest(self.db)
        self.assertIn("MOCK_RECONCILIATION_HOLD",command("reconcile",self.db,expected=2))
        self.assertIn("MOCK_RECONCILIATION_HOLD",self.step("admit-over-limit",expected=2))
        self.assertEqual(digest(self.db),pin)

    def test_08_risk_independent_negative(self):
        # Artificial values only; pure check, no execution.
        self.assertEqual(c_mock.risk_decision(5,0,False,0,1),"REFUSED_FIXTURE_CASH")
        self.assertEqual(c_mock.risk_decision(1000,0,False,0,7),"REFUSED_FIXTURE_EXPOSURE")
        self.assertEqual(c_mock.risk_decision(1000,0,True,0,1),"REFUSED_STOPPED")
        self.assertEqual(c_mock.risk_decision(1000,1,False,3,2),"ACCEPTED_MOCK")
        self.assertEqual(c_mock.risk_decision(1000,1,False,3,3),"REFUSED_FIXTURE_EXPOSURE")
    def test_09_malformed_event_refuses(self):
        before=self.audit()
        command("step",self.db,"live",expected=2)
        self.assertEqual(self.audit(),before)
    def test_11_stop_late_fact_settles(self):
        for step in ("admit-a","fill-a-1","admit-over-limit","admit-b","fill-a-2","stop"):
            self.step(step)
        at_stop=self.audit();self.assertTrue(at_stop["halted"]);self.assertEqual(at_stop["open_mock_orders"],1)
        self.assertEqual(self.step("admit-after-stop")["status"],"REFUSED_STOPPED")
        self.assertEqual(self.step("late-fill-b")["status"],"PARTIAL")
        post=self.audit();self.assertTrue(post["halted"]);self.assertEqual(post["open_mock_orders"],1)
        self.assertEqual(post["mock_cash_units"],at_stop["mock_cash_units"]-26)
        self.assertEqual(self.step("late-fill-b")["status"],"REPLAY_NO_NEW_EFFECT")
        self.assertEqual(post,self.audit())
        self.assertEqual(self.step("cancel-b")["status"],"CANCELLED")
        self.assertEqual(self.audit()["open_mock_orders"],0)
    def test_10_independent_sql_totals(self):
        for step in ("admit-a","fill-a-1","admit-over-limit","admit-b","fill-a-2","stop","admit-after-stop","late-fill-b","cancel-b"):
            self.step(step)
        db=sqlite3.connect(self.db.as_uri()+"?mode=ro",uri=True)
        try:
            effect=db.execute("SELECT SUM(cash_delta),SUM(unit_delta),SUM(synthetic_fee),COUNT(*) FROM ledger").fetchone()
            self.assertEqual(effect,(-128,5,3,3))
            self.assertEqual(db.execute("SELECT requested,filled,status FROM orders ORDER BY mock_id").fetchall(),[(4,4,"FILLED"),(2,1,"CANCELLED")])
            self.assertEqual(db.execute("SELECT COUNT(*),COUNT(DISTINCT event_id) FROM events").fetchone(),(9,9))
        finally:db.close()

if __name__=="__main__":unittest.main(verbosity=2)

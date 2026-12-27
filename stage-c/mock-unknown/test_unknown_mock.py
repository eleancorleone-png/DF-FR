"""CLI subprocesses and independent exact totals for the fixed unknown fixture."""
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from fractions import Fraction
import unknown_mock

HERE=Path(__file__).resolve().parent
BASE=Path(os.environ["DF_FR_C_MOCK_BASE"]) if os.environ.get("DF_FR_C_MOCK_BASE") else HERE.parent/"mock/c_mock.py"
CMD=[sys.executable,"-B",str(HERE/"unknown_mock.py"),"--base",str(BASE)]
def cli(*args,expect=0):
    r=subprocess.run(CMD+list(map(str,args)),capture_output=True,text=True)
    if r.returncode!=expect:raise AssertionError((r.returncode,expect,r.stderr))
    return json.loads(r.stdout) if expect==0 else r.stderr
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()

class TestUnknown(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not BASE.is_file():raise unittest.SkipTest("fixed C mock base source unavailable")
        cls.basehash=sha(BASE)
        if cls.basehash!=unknown_mock.BASE_PIN:raise AssertionError("base source hash mismatch")
    @classmethod
    def tearDownClass(cls):assert sha(BASE)==cls.basehash
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name);self.db=self.root/"unknown.sqlite"
        cli("init",self.db)
    def tearDown(self):self.tmp.cleanup()
    def step(self,n,*args,expect=0):return cli("step",self.db,n,*args,expect=expect)
    def state(self):return cli("reconcile",self.db)
    def until_cancel_unknown(self):
        for n in ("record-unknown-intent","missing-evidence","conflicting-evidence","refuse-blind-reissue","refuse-new-risk","unknown-cancel-ack"):
            self.step(n)
    def test_01_unknown_persists_no_ledger(self):
        self.assertEqual(self.step("record-unknown-intent")["status"],"UNKNOWN_RECORDED")
        for _ in range(2):
            s=self.state()
            self.assertEqual((s["phase"],s["unknown"],s["conservative_cash_reserve"],s["available_mock_cash"],s["ledger_effects"]),("UNKNOWN",True,78,922,0))
        self.assertEqual(self.step("record-unknown-intent")["status"],"REPLAY_NO_NEW_EFFECT")
        self.assertEqual(self.state(),s)
    def test_02_absence_conflict_not_authority(self):
        self.step("record-unknown-intent");p=self.state()
        self.assertEqual(self.step("missing-evidence")["status"],"HOLD_MISSING_EVIDENCE")
        self.assertEqual(self.step("conflicting-evidence")["status"],"HOLD_CONFLICTING_EVIDENCE")
        self.assertEqual(self.step("refuse-blind-reissue")["status"],"REFUSED_BLIND_REISSUE")
        r=self.step("refuse-new-risk")
        self.assertEqual(r["status"],"REFUSED_NEW_RISK_UNKNOWN")
        self.assertEqual(r["capacity_control"],{"quantity_1":"ACCEPTED_MOCK","quantity_4":"REFUSED_FIXTURE_EXPOSURE"})
        self.assertEqual(self.step("unknown-cancel-ack")["status"],"HOLD_CANCEL_ACK_UNKNOWN")
        s=self.state();self.assertEqual(s["phase"],"UNKNOWN_CANCEL")
        for k in ("conservative_cash_reserve","available_mock_cash","mock_cash_units","mock_holding_units","ledger_effects","external_dispatches"):
            self.assertEqual(s[k],p[k])
        self.assertTrue(s["unknown"])
    def test_03_late_fact_and_cancel_only_confirmed(self):
        self.until_cancel_unknown()
        self.step("confirmed-late-partial");s=self.state()
        self.assertEqual((s["phase"],s["mock_cash_units"],s["mock_holding_units"],s["unresolved_quantity"],s["conservative_cash_reserve"],s["ledger_effects"]),("PARTIAL_UNKNOWN_REMAINDER",949,2,1,26,1))
        self.assertTrue(s["unknown"])
        self.assertEqual(self.step("confirmed-late-partial")["status"],"REPLAY_NO_NEW_EFFECT")
        self.assertEqual(self.state(),s)
        self.assertEqual(self.step("confirmed-cancel-remainder")["status"],"CONFIRMED_MOCK_CANCEL_REMAINDER")
        end=self.state()
        self.assertEqual((end["mock_cash_units"],end["mock_holding_units"],end["conservative_cash_reserve"],end["unresolved_quantity"],end["ledger_effects"],end["synthetic_fee_units"]), (949,2,0,0,1,1))
        self.assertFalse(end["unknown"]);self.assertEqual(end["available_mock_cash"],949)
        self.assertEqual(self.step("confirmed-cancel-remainder")["status"],"REPLAY_NO_NEW_EFFECT")
        self.assertEqual(end,self.state())
    def test_04_precommit_crash(self):
        self.until_cancel_unknown();old=self.state()
        self.step("confirmed-late-partial","--fixture-fault","precommit",expect=72)
        self.assertEqual(self.state(),old)
        self.step("confirmed-late-partial");self.assertEqual(self.state()["ledger_effects"],1)
    def test_05_postcommit_local_ack_loss(self):
        self.until_cancel_unknown()
        self.step("confirmed-late-partial","--fixture-fault","postcommit",expect=71)
        committed=self.state()
        self.assertEqual((committed["ledger_effects"],committed["conservative_cash_reserve"]),(1,26))
        self.assertEqual(self.step("confirmed-late-partial")["status"],"REPLAY_NO_NEW_EFFECT")
        self.assertEqual(self.state(),committed)
    def test_06_conflicting_id_and_out_of_order(self):
        first=self.state()
        self.assertIn("MOCK_STEP_OUT_OF_ORDER",self.step("confirmed-cancel-remainder",expect=2))
        self.assertEqual(first,self.state())
        self.until_cancel_unknown();self.step("confirmed-late-partial");s=self.state()
        self.assertIn("MOCK_EVENT_ID_CONFLICT",self.step("conflict-confirmed-id",expect=2));self.assertEqual(s,self.state())
    def test_07_concurrent_confirmation(self):
        self.until_cancel_unknown()
        a=CMD+["step",str(self.db),"confirmed-late-partial"]
        procs=[subprocess.Popen(a,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True) for _ in range(2)]
        statuses=[]
        for p in procs:
            o,e=p.communicate(timeout=10);self.assertEqual(p.returncode,0,e);statuses.append(json.loads(o)["status"])
        self.assertCountEqual(statuses,["CONFIRMED_MOCK_PARTIAL","REPLAY_NO_NEW_EFFECT"])
        self.assertEqual(self.state()["ledger_effects"],1)
    def test_08_independent_sql(self):
        self.until_cancel_unknown();self.step("confirmed-late-partial");self.step("confirmed-cancel-remainder")
        con=sqlite3.connect(self.db.as_uri()+"?mode=ro",uri=True)
        try:
            effects=con.execute("SELECT SUM(cash_delta),SUM(quantity_delta),SUM(synthetic_fee),COUNT(*) FROM ledger").fetchone()
            self.assertEqual(effects,(-int(Fraction(25)*2+1),2,1,1))
            self.assertEqual(con.execute("SELECT cash,holding,remainder,reserve FROM state").fetchone(),(949,2,0,0))
            self.assertEqual(con.execute("SELECT COUNT(*),COUNT(DISTINCT event_id) FROM events").fetchone(),(8,8))
        finally:con.close()
    def test_09_tamper_holds(self):
        self.until_cancel_unknown()
        with sqlite3.connect(self.db) as c:c.execute("UPDATE state SET reserve=0")
        h=sha(self.db)
        self.assertIn("MOCK_RECONCILIATION_HOLD",cli("reconcile",self.db,expect=2))
        self.assertIn("MOCK_RECONCILIATION_HOLD",self.step("confirmed-late-partial",expect=2))
        self.assertEqual(sha(self.db),h)
    def test_10_base_pin_and_store_identity(self):
        wrong=self.root/"untrusted.py";wrong.write_text("raise Exception('must not run')")
        p=subprocess.run([sys.executable,"-B",str(HERE/"unknown_mock.py"),"--base",str(wrong),"init",str(self.root/"never.sqlite")],capture_output=True,text=True)
        self.assertEqual(p.returncode,2);self.assertIn("BASE_PIN_MISMATCH",p.stderr);self.assertFalse((self.root/"never.sqlite").exists())
        wrongdb=self.root/"other.sqlite"
        with sqlite3.connect(wrongdb) as db:db.execute("PRAGMA application_id=1145459249")
        pin=sha(wrongdb)
        self.assertIn("UNKNOWN_FIXTURE_DATABASE_IDENTITY_MISMATCH",cli("step",wrongdb,"record-unknown-intent",expect=2))
        self.assertEqual(sha(wrongdb),pin)
        before=sha(self.db);cli("init",self.db,expect=2);self.assertEqual(before,sha(self.db))
    def test_11_no_freeform_router(self):
        s=self.state();cli("step",self.db,"live",expect=2);self.assertEqual(self.state(),s)
if __name__=="__main__":unittest.main(verbosity=2)

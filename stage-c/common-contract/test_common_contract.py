"""Read-only compatibility against fixed synthetic fixtures, plus tiny new marker test."""
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import tempfile
import types
import unittest
import mock_contract as c
import marker_migration as marker

BASE=Path(os.environ["DF_FR_FIXED_C_MOCK_ROOT"]) if "DF_FR_FIXED_C_MOCK_ROOT" in os.environ else None
UNKNOWN=Path(os.environ["DF_FR_FIXED_C_UNKNOWN_ROOT"]) if "DF_FR_FIXED_C_UNKNOWN_ROOT" in os.environ else None
BASE_SHA="4ca5ce8fb8112dfebe53bd5b2f4da03e376c1dbb3ee54a68440fefa9c15c876e"
UNKNOWN_SHA="d3b05d15094bb16a8b11b6966c1b677ce09bf3638c79aa8afc31b04d85fabc46"
BASE_DB_SHA="64b6be71dab02f57fd0bc10495f69c5ed1e152286cfb94d53f7075da5cdce5a4"
UNKNOWN_DB_SHA="e5a424b09b7bc818d66c148d1304f2da614a0dbe2c589e115e8483e3b0791158"
BASE_RECEIPT_SHA="7550272aa73783681b083719452cc83070168f7e350eabcff9bc7f8a159a99c6"
UNKNOWN_RECEIPT_SHA="36860fe6d9bf624861abf506ca55b578fa8b12bd1ea6eeff57b3001c0d71dec1"
def h(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def pinned_module(path,pin,name):
    source=path.read_bytes();assert hashlib.sha256(source).hexdigest()==pin
    mod=types.ModuleType(name);mod.__file__=str(path)
    exec(compile(source,name+".py","exec"),mod.__dict__)
    return mod

@unittest.skipUnless(BASE is not None and UNKNOWN is not None,"Explicit fixed mock sources/DBs not attached")
class LegacyReadOnlyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base_db=BASE/"c_mock_demo.sqlite";cls.unknown_db=UNKNOWN/"unknown-demo.sqlite"
        cls.files={BASE/"c_mock.py":BASE_SHA,UNKNOWN/"unknown_mock.py":UNKNOWN_SHA,
            cls.base_db:BASE_DB_SHA,cls.unknown_db:UNKNOWN_DB_SHA,
            BASE/"c-mock-actual-receipt.json":BASE_RECEIPT_SHA,UNKNOWN/"unknown-mock-actual-receipt.json":UNKNOWN_RECEIPT_SHA}
        assert {p:h(p) for p in cls.files}==cls.files
        cls.normal=pinned_module(BASE/"c_mock.py",BASE_SHA,"archived_normal")
        cls.unknown=pinned_module(UNKNOWN/"unknown_mock.py",UNKNOWN_SHA,"archived_unknown")
    @classmethod
    def tearDownClass(cls):assert {p:h(p) for p in cls.files}==cls.files

    def test_normal_true_stored_prefix_bytes(self):
        m=self.normal
        expect=[]
        for seq,(_,event) in enumerate(m.STEPS,1):
            rec=m._receipt(event,m.STATUSES[seq-1])
            row=c.event_row(seq,event,rec,m.APP_ID)
            self.assertEqual(row,(seq,event["id"],m.canonical(event),m.sha(event),m.canonical(rec)))
            expect.append(row)
        with c.transaction(self.base_db,c.NORMAL_APP) as db:
            c.check_integrity(db)
            rows=db.execute("SELECT seq,event_id,payload,payload_sha256,receipt FROM events ORDER BY seq").fetchall()
            self.assertEqual(c.audit_prefix(rows,expect),9)
            self.assertEqual(db.execute("SELECT COUNT(*),SUM(cash_delta),SUM(unit_delta),SUM(synthetic_fee) FROM ledger").fetchone(),(3,-128,5,3))
            self.assertEqual(c.event_disposition(rows[1],2,9,m.STEPS[1][1],m._receipt(m.STEPS[1][1],m.STATUSES[1]),m.APP_ID),"REPLAY_NO_NEW_EFFECT")
    def test_unknown_true_stored_prefix_bytes(self):
        m=self.unknown;b=self.normal
        expect=[]
        for seq,(_,event) in enumerate(m.STEPS,1):
            rec=m.receipt(event,m.STATUSES[seq-1]);row=c.event_row(seq,event,rec,m.APP_ID)
            self.assertEqual(row,(seq,event["id"],b.canonical(event),b.sha(event),b.canonical(rec)))
            expect.append(row)
        with c.transaction(self.unknown_db,c.UNKNOWN_APP) as db:
            c.check_integrity(db)
            rows=db.execute("SELECT seq,event_id,body,body_sha,receipt FROM events ORDER BY seq").fetchall()
            self.assertEqual(c.audit_prefix(rows,expect),8)
            self.assertEqual(db.execute("SELECT COUNT(*),SUM(cash_delta),SUM(quantity_delta),SUM(synthetic_fee) FROM ledger").fetchone(),(1,-51,2,1))
            self.assertEqual(c.event_disposition(rows[6],7,8,m.STEPS[6][1],m.receipt(m.STEPS[6][1],m.STATUSES[6]),m.APP_ID),"REPLAY_NO_NEW_EFFECT")
    def test_legacy_identities_read_only(self):
        for path,wrong in ((self.base_db,c.UNKNOWN_APP),(self.unknown_db,c.NORMAL_APP)):
            with self.assertRaisesRegex(c.ContractError,"MOCK_DATABASE_IDENTITY_MISMATCH"):
                with c.transaction(path,wrong):pass
            with self.assertRaisesRegex(c.ContractError,"MOCK_DATABASE_IDENTITY_MISMATCH"):
                with c.transaction(path,c.MARKER_APP,"rw"):pass
        for path,app in ((self.base_db,c.NORMAL_APP),(self.unknown_db,c.UNKNOWN_APP)):
            with self.assertRaisesRegex(c.ContractError,"ARCHIVED_MOCK_WRITE_REFUSED"):
                with c.transaction(path,app,"rw"):pass
    def test_exact_unit_compatibility(self):
        old=self.normal
        # Literal old fixture cases, not replay or searched parameters.
        cases=[(1000,0,0,0,4),(974,1,0,3,10),(974,1,0,3,2),
               (898,4,1,2,1),(1000,0,0,3,1),(1000,0,0,3,4),(20,0,0,0,1)]
        for x in cases:self.assertEqual(c.risk_decision(*x),old.risk_decision(*x))
        self.assertEqual((c.coupon_cost(1,1),c.coupon_cost(3,1),c.coupon_cost(2,1)),(26,76,51))
        self.assertEqual((c.coupon_reserve(3),c.coupon_reserve(1),c.coupon_reserve(0)),(78,26,0))
        for bad in (True,1.0,-1,"1",2**63):
            with self.assertRaises(c.ContractError):c.coupon_reserve(bad)

class NewMarkerTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.path=Path(self.tmp.name)/"new-marker.sqlite";marker.init(self.path)
    def test_small_new_marker_replay_conflict_rollback(self):
        self.assertEqual(marker.reconcile(self.path),(0,0))
        with self.assertRaisesRegex(c.ContractError,"MOCK_STEP_OUT_OF_ORDER"):marker.apply(self.path,"second")
        self.assertEqual(marker.apply(self.path,"first"),"MARKER_COMMITTED")
        self.assertEqual(marker.apply(self.path,"first"),"REPLAY_NO_NEW_EFFECT")
        with self.assertRaisesRegex(c.ContractError,"MOCK_EVENT_ID_CONFLICT"):marker.apply(self.path,"conflict")
        with self.assertRaisesRegex(c.ContractError,"SYNTHETIC_LOCAL_ABORT"):marker.apply(self.path,"second",abort=True)
        self.assertEqual(marker.reconcile(self.path),(1,7))
        with c.transaction(self.path,c.MARKER_APP) as db:
            self.assertEqual(db.execute("PRAGMA query_only").fetchone(),(1,))
            self.assertEqual(db.execute("SELECT COUNT(*) FROM events").fetchone(),(1,))
    def test_marker_reconcile_hold_on_tampered_copy(self):
        marker.apply(self.path,"first")
        with sqlite3.connect(self.path) as db:db.execute("UPDATE markers SET units=8")
        before=h(self.path)
        with self.assertRaisesRegex(c.ContractError,"MOCK_RECONCILIATION_HOLD"):marker.reconcile(self.path)
        self.assertEqual(h(self.path),before)
    def test_foreign_mock_identity_denied(self):
        foreign=Path(self.tmp.name)/"foreign-test.sqlite"
        with sqlite3.connect(foreign) as db:
            db.execute("PRAGMA application_id=0x44465231");db.execute("PRAGMA user_version=1");db.execute("CREATE TABLE unrelated(x)")
        before=h(foreign)
        with self.assertRaisesRegex(c.ContractError,"MOCK_DATABASE_IDENTITY_MISMATCH"):
            with c.transaction(foreign,c.MARKER_APP,"rw"):pass
        self.assertEqual(h(foreign),before)
        with self.assertRaisesRegex(c.ContractError,"MOCK_SCOPE_NOT_SUPPORTED"):
            with c.transaction(foreign,0x44465231):pass
if __name__=="__main__":unittest.main()

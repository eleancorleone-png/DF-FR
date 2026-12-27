"""New bounded read-only observation tests, no replay of completed trajectories."""
import hashlib
import json
from pathlib import Path
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import unittest

HERE=Path(__file__).resolve().parent
WORK=HERE.parent
SOURCES={
 "mock/c_mock.py":WORK/"stage-c-mock-20261227/c_mock.py",
 "mock-unknown/unknown_mock.py":WORK/"stage-c-mock-unknown-20261227/unknown_mock.py",
 **{"ledger-binding/"+name:WORK/"stage-c-ledger-binding-20261227"/name for name in ("bound_ledger.py","ledger_mock.py","ledger_oracle.py","mock_contract.py")},
}
DBS=[WORK/"stage-c-mock-20261227/c_mock_demo.sqlite",WORK/"stage-c-mock-unknown-20261227/unknown-demo.sqlite",WORK/"stage-c-ledger-binding-20261227/bound-demo.sqlite"]
def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

class ObservationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.original={str(p):sha(p) for p in list(SOURCES.values())+DBS}
        cls.tmp=tempfile.TemporaryDirectory(dir=HERE)
        cls.root=Path(cls.tmp.name)/"archive"
        for dest,src in SOURCES.items():
            target=cls.root/dest;target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(src,target)
    @classmethod
    def tearDownClass(cls):
        assert {p:sha(Path(p)) for p in cls.original}==cls.original
        cls.tmp.cleanup()
    def call(self,dbs=DBS):
        cmd=[sys.executable,"-B",str(HERE/"mock_observation.py"),"--archive-root",str(self.root)]
        for name,path in zip(("fixed-execution","fixed-unknown","bound-artificial-ledger"),dbs):
            cmd.extend(["--"+name,str(path)])
        result=subprocess.run(cmd,capture_output=True,text=True,check=False)
        self.assertEqual(result.stderr,"")
        value=json.loads(result.stdout)
        self.assertFalse(value["combined_account"])
        self.assertFalse(value["cross_partition_reconciliation"])
        self.assertFalse(value["recovery_authorized"])
        self.assertEqual(value["real_orders"],0)
        return result.returncode,value
    def test_existing_three_completed(self):
        code,out=self.call()
        self.assertEqual(code,0)
        p=out["partitions"]
        self.assertEqual(p["fixed_execution"]["observations"]["committed_events"],9)
        self.assertTrue(p["fixed_execution"]["observations"]["halted"])
        self.assertEqual(p["fixed_unknown"]["observations"]["events"],8)
        self.assertEqual(p["fixed_unknown"]["observations"]["ledger_effects"],1)
        self.assertEqual(p["bound_artificial_ledger"]["observations"]["posting_rows"],12)
        self.assertEqual(p["bound_artificial_ledger"]["observations"]["historical_unknown_facts"],1)
        self.assertEqual(p["bound_artificial_ledger"]["observations"]["unresolved_unknown_facts"],0)
        # A fresh observation of closed databases is byte-deterministic.
        self.assertEqual(self.call(),(code,out))
    def test_missing_and_wrong_identity(self):
        code,out=self.call([DBS[1],Path(self.tmp.name)/"nonexistent.sqlite",DBS[2]])
        self.assertEqual(code,2)
        p=out["partitions"]
        self.assertEqual(p["fixed_execution"]["reason"],"EXISTING_RECONCILIATION_REFUSED")
        self.assertEqual(p["fixed_unknown"]["reason"],"SNAPSHOT_MISSING_OR_NOT_CLOSED")
        self.assertEqual(p["bound_artificial_ledger"]["status"],"CONSISTENT_SCOPED")
    def test_corruption_no_repair(self):
        db=Path(self.tmp.name)/"corrupt.sqlite"
        shutil.copyfile(DBS[2],db)
        with sqlite3.connect(db) as con:con.execute("UPDATE source_facts SET linked_event=NULL WHERE source_id='B03'")
        h=sha(db)
        code,out=self.call([DBS[0],DBS[1],db])
        self.assertEqual(code,2)
        self.assertEqual(out["partitions"]["bound_artificial_ledger"]["reason"],"EXISTING_RECONCILIATION_REFUSED")
        self.assertEqual(sha(db),h)
    def test_unresolved_is_consistent_hold_not_recovery(self):
        db=Path(self.tmp.name)/"fresh-unknown.sqlite"
        cmd=[sys.executable,"-B",str(self.root/"mock-unknown/unknown_mock.py"),"--base",str(self.root/"mock/c_mock.py")]
        for action in [("init",str(db)),("step",str(db),"record-unknown-intent")]:
            subprocess.run(cmd+list(action),check=True,capture_output=True)
        h=sha(db)
        code,out=self.call([DBS[0],db,DBS[2]])
        self.assertEqual(code,2)
        p=out["partitions"]["fixed_unknown"]
        self.assertEqual(p["status"],"CONSISTENT_UNRESOLVED_HOLD")
        self.assertTrue(p["observations"]["unknown"])
        self.assertEqual(p["observations"]["conservative_cash_reserve"],78)
        self.assertEqual(p["observations"]["ledger_effects"],0)
        self.assertEqual(sha(db),h)
    def test_source_pin_failure(self):
        p=self.root/"mock/c_mock.py";original=p.read_bytes()
        try:
            p.write_bytes(original+b"\n# altered\n")
            code,out=self.call()
            self.assertEqual(code,2)
            self.assertTrue(all(v["reason"]=="FIXED_SOURCE_PIN_MISMATCH" for v in out["partitions"].values()))
        finally:p.write_bytes(original)
    def test_open_snapshot_refused(self):
        db=Path(self.tmp.name)/"open.sqlite";shutil.copyfile(DBS[0],db)
        sidecar=Path(str(db)+"-journal");sidecar.write_bytes(b"synthetic marker")
        code,out=self.call([db,DBS[1],DBS[2]])
        self.assertEqual(code,2)
        self.assertEqual(out["partitions"]["fixed_execution"]["reason"],"SNAPSHOT_MISSING_OR_NOT_CLOSED")
        self.assertTrue(sidecar.exists())

if __name__=="__main__":unittest.main(verbosity=2)

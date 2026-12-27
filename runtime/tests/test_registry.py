"""New synthetic RKA evidence and logical-time controls. No true market/research OOS."""
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import tempfile
import unittest
ROOT=Path(__file__).resolve().parent.parent
CLI=os.environ['DF_FR_TEST_CLI']

def invoke(*args): return subprocess.run([CLI,*map(str,args)],capture_output=True,timeout=10)

class Registry(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.db=Path(self.tmp.name)/'data.sqlite';self.ok('task-init',self.db)
        self.key=self.ok('task-submit',self.db,ROOT/'fixtures/alpha.json')['task_key']
    def ok(self,*a):
        r=invoke(*a);self.assertEqual(r.returncode,0,r.stderr);return json.loads(r.stdout)
    def refusal(self,reason,*a):
        r=invoke(*a);self.assertEqual(r.returncode,2,r.stderr);self.assertEqual(r.stdout,b'');self.assertEqual(json.loads(r.stderr)['reason'],reason)
    def initialize(self):self.ok('registry-init',self.db)
    def ready(self):self.initialize();self.ok('task-run',self.db,self.key)
    def register(self,known=3,effective=2,until=10):return self.ok('registry-register',self.db,'fixture-rka',1,self.key,known,effective,until)
    def match(self,epoch,use='research'):return self.ok('registry-match',self.db,'fixture-rka',1,epoch,use)
    def count(self):
        with sqlite3.connect(self.db) as conn:return [conn.execute('SELECT COUNT(*) FROM '+n).fetchone()[0] for n in ('research_assets','research_revocations','tasks','receipts')]
    def test_registry_additive(self):
        self.assertEqual(self.ok('task-status',self.db,self.key)['state'],'PENDING')
        self.assertEqual(self.ok('registry-init',self.db)['status'],'REGISTRY_INITIALIZED')
        self.assertEqual(self.ok('registry-init',self.db)['status'],'ALREADY_INITIALIZED')
        self.assertEqual(self.ok('task-status',self.db,self.key)['state'],'PENDING')
        self.assertEqual(self.count(),[0,0,1,0])
    def test_require_registry(self):
        self.refusal('REGISTRY_NOT_INITIALIZED_OR_INCOMPLETE','registry-register',self.db,'fixture-rka',1,self.key,3,2,10)
    def test_incomplete_evidence(self):
        self.initialize();self.refusal('EVIDENCE_NOT_COMPLETED','registry-register',self.db,'fixture-rka',1,self.key,3,2,10);self.assertEqual(self.count(),[0,0,1,0])
    def test_evidence_binding(self):
        self.ready();a=self.register();d=a['asset'];self.assertEqual(d['qualification'],'RESEARCH_ONLY');self.assertFalse(d['real_execution_authorized']);self.assertEqual(d['task_key'],self.key);self.assertEqual(self.count(),[1,0,1,1]);self.assertEqual(self.match(3)['visible_content_hash'],a['content_hash'])
    def test_duplicate_and_conflict(self):
        self.ready();a=self.register();b=self.register();self.assertEqual(b['status'],'ALREADY_REGISTERED');self.assertEqual(a['content_hash'],b['content_hash']);self.refusal('ASSET_VERSION_CONFLICT','registry-register',self.db,'fixture-rka',1,self.key,3,2,11);self.assertEqual(self.count(),[1,0,1,1])
    def test_known_effective_expiry(self):
        self.ready();self.register(known=3,effective=5,until=10)
        self.assertEqual(self.match(4)['status'],'NOT_AVAILABLE');self.assertIsNone(self.match(4)['visible_content_hash'])
        self.assertEqual(self.match(5)['status'],'AVAILABLE_RESEARCH_ONLY');self.assertEqual(self.match(10)['status'],'EXPIRED')
    def test_late_known_revocation_no_hindsight(self):
        self.ready();self.register();historical=self.match(5)
        self.ok('registry-revoke',self.db,'fixture-rka',1,6,4)
        self.assertEqual(self.match(5),historical);self.assertEqual(self.match(6)['status'],'REVOKED');self.assertEqual(self.count(),[1,1,1,1])
    def test_future_effective_revocation(self):
        self.ready();self.register();before=self.match(6)
        self.ok('registry-revoke',self.db,'fixture-rka',1,5,7)
        self.assertEqual(self.match(6),before);self.assertEqual(self.match(7)['status'],'REVOKED')
    def test_revocation_idempotence_and_conflict(self):
        self.ready();self.register();x=self.ok('registry-revoke',self.db,'fixture-rka',1,6,4);y=self.ok('registry-revoke',self.db,'fixture-rka',1,6,4);self.assertEqual(y['status'],'ALREADY_REVOKED_EVENT');self.assertEqual(x['event_sha256'],y['event_sha256']);self.refusal('REVOCATION_CONFLICT','registry-revoke',self.db,'fixture-rka',1,7,4)
    def test_refuse_esa_at_all_states(self):
        self.ready();self.register();self.ok('registry-revoke',self.db,'fixture-rka',1,6,4)
        for e in [0,3,5,6,10]:
            r=self.match(e,'esa');self.assertEqual(r['status'],'REFUSED_NO_EXECUTABLE_ESA');self.assertEqual(r['eligible_strategy_count'],0);self.assertEqual(r['real_orders'],0)
    def test_corrupt_evidence(self):
        self.ready();self.register()
        with sqlite3.connect(self.db) as d:d.execute('UPDATE receipts SET result_sha=?',('0'*64,))
        self.refusal('ASSET_EVIDENCE_MISMATCH','registry-match',self.db,'fixture-rka',1,3,'research')
    def test_corrupt_asset(self):
        self.ready();self.register()
        with sqlite3.connect(self.db) as d:d.execute('UPDATE research_assets SET body_sha=?',('0'*64,))
        self.refusal('ASSET_EVIDENCE_MISMATCH','registry-match',self.db,'fixture-rka',1,3,'research')
    def test_corrupt_revocation(self):
        self.ready();self.register();self.ok('registry-revoke',self.db,'fixture-rka',1,6,4)
        with sqlite3.connect(self.db) as d:d.execute('UPDATE research_revocations SET body_sha=?',('0'*64,))
        self.refusal('REVOCATION_MISMATCH','registry-match',self.db,'fixture-rka',1,6,'research')
    def test_invalid_window(self):
        self.ready();self.refusal('INVALID_EVIDENCE_WINDOW','registry-register',self.db,'fixture-rka',1,self.key,10,2,10);self.assertEqual(self.count(),[0,0,1,1])
    def test_invalid_revocation_before_evidence(self):
        self.ready();self.register();self.refusal('REVOCATION_BEFORE_EVIDENCE','registry-revoke',self.db,'fixture-rka',1,1,1)
    def test_wrong_identity(self):
        self.ready();self.register();self.refusal('ASSET_NOT_FOUND','registry-match',self.db,'fixture-rka',2,3,'research')
    def test_partial_registry_refused(self):
        with sqlite3.connect(self.db) as d:d.execute('CREATE TABLE research_registry_meta(version INTEGER)')
        self.refusal('REGISTRY_NOT_INITIALIZED_OR_INCOMPLETE','registry-init',self.db)

if __name__=='__main__':unittest.main()

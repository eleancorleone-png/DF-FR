"""Installed-independent fixed mock CLI tests, not actual markets or old full fixtures."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import hashlib,json,sqlite3,subprocess,sys,tempfile,unittest
import mock_contract as c
import ledger_mock as ledger
import bound_ledger as b

CLI=[sys.executable,'-B',str(Path(__file__).resolve().parent/'bound_ledger.py')]
def h(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def call(*args):return subprocess.run(CLI+list(map(str,args)),capture_output=True,text=True,timeout=10)

class Bound(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.db=Path(self.tmp.name)/'bound.sqlite';self.ok('init',self.db)
    def ok(self,*a):
        r=call(*a);self.assertEqual(r.returncode,0,r.stderr);return json.loads(r.stdout)
    def denied(self,reason,*a):
        r=call(*a);self.assertEqual(r.returncode,2,r.stderr);self.assertEqual(r.stdout,'')
        self.assertEqual(json.loads(r.stderr),{'status':'REFUSED','reason':reason,'real_orders':0})
    def step(self,label):return self.ok('step',self.db,label)
    def view(self):return self.ok('reconcile',self.db)
    def unknown(self):
        self.step('opening-source');self.step('unknown-source')
    def full(self):
        self.unknown();self.step('confirmed-source')
    def test_01_real_cli_unknown_then_linked_posting(self):
        self.step('opening-source');opened=self.view()
        self.step('unknown-source');unknown=self.view()
        self.assertEqual((unknown['source_facts'],unknown['ledger_events'],unknown['posting_rows']),(2,1,6))
        self.assertEqual(unknown['balances'],opened['balances'])
        self.assertEqual((unknown['historical_unknown_facts'],unknown['unresolved_unknown_facts']),(1,1))
        self.step('confirmed-source');v=self.view()
        self.assertEqual((v['source_facts'],v['confirmed_links'],v['ledger_events'],v['posting_rows']),(3,2,2,12))
        self.assertEqual((v['historical_unknown_facts'],v['unresolved_unknown_facts']),(1,0))
        self.assertEqual(v['balances']['wallet'],{'COUPON':750,'PAPER':1450,'STAMP':28750})
        self.assertEqual(v['balanced_by_unit'],{'COUPON':0,'PAPER':0,'STAMP':0})
        with c.transaction(self.db,c.BOUND_LEDGER_APP) as db:
            rows=db.execute('SELECT s.source_id,s.payload,s.linked_event,e.payload_sha256 FROM source_facts s LEFT JOIN events e ON s.linked_event=e.event_id ORDER BY s.seq').fetchall()
            self.assertEqual([(r[0],r[2]) for r in rows],[('B01','L01'),('B02',None),('B03','L02')])
            self.assertTrue(all(json.loads(raw)['target_sha256']==pin for _,raw,link,pin in rows if link))
    def test_02_abort_atomic_source_and_ledger(self):
        self.unknown();before=h(self.db)
        self.denied('SYNTHETIC_BOUND_LOCAL_ABORT','step',self.db,'confirmed-source','--fixture-abort')
        self.assertEqual(h(self.db),before)
        v=self.view();self.assertEqual((v['source_facts'],v['ledger_events'],v['posting_rows'],v['unresolved_unknown_facts']),(2,1,6,1))
        self.step('confirmed-source')
        self.assertEqual(self.view()['source_facts'],3)
    def test_03_replay_conflict_and_wrong_identity(self):
        self.full();before=h(self.db)
        self.assertEqual(self.step('confirmed-source')['status'],'REPLAY_NO_NEW_EFFECT')
        for label,why in [('conflicting-source','MOCK_EVENT_ID_CONFLICT'),('wrong-hash','BOUND_TARGET_HASH_MISMATCH'),('wrong-target','BOUND_TARGET_ID_MISMATCH'),('second-confirmation','BOUND_LEDGER_ALREADY_LINKED')]:
            self.denied(why,'step',self.db,label);self.assertEqual(h(self.db),before)
    def test_04_missing_wrong_predecessor(self):
        self.step('opening-source')
        self.denied('MOCK_STEP_OUT_OF_ORDER','step',self.db,'confirmed-source')
        self.step('unknown-source');before=h(self.db)
        self.denied('BOUND_PREDECESSOR_MISMATCH','step',self.db,'wrong-predecessor')
        self.assertEqual(h(self.db),before)
    def test_05_corrupt_evidence_holds_without_repair(self):
        self.unknown()
        with sqlite3.connect(self.db) as db:db.execute("UPDATE source_facts SET payload_sha256=? WHERE source_id='B02'",('0'*64,))
        before=h(self.db)
        self.denied('MOCK_RECONCILIATION_HOLD','reconcile',self.db)
        self.denied('MOCK_RECONCILIATION_HOLD','step',self.db,'confirmed-source')
        self.assertEqual(h(self.db),before)
    def test_06_causal_link_gap_holds(self):
        self.full()
        with sqlite3.connect(self.db) as db:db.execute("UPDATE source_facts SET linked_event=NULL WHERE source_id='B03'")
        before=h(self.db)
        self.denied('BOUND_RECONCILIATION_HOLD','reconcile',self.db)
        self.denied('BOUND_RECONCILIATION_HOLD','step',self.db,'confirmed-source')
        self.assertEqual(h(self.db),before)
    def test_07_duplicate_confirmations_serialized(self):
        self.unknown()
        with ThreadPoolExecutor(max_workers=2) as ex:
            result=list(ex.map(lambda _:self.step('confirmed-source')['status'],range(2)))
        self.assertEqual(sorted(result),['CONFIRMED_MOCK_FACT_LINKED','REPLAY_NO_NEW_EFFECT'])
        v=self.view();self.assertEqual((v['source_facts'],v['ledger_events'],v['posting_rows']),(3,2,12))
    def test_08_bound_identity_blocks_standalone_bypass(self):
        self.unknown();before=h(self.db)
        with self.assertRaisesRegex(c.ContractError,'MOCK_DATABASE_IDENTITY_MISMATCH'):ledger.apply(self.db,'allocation')
        with self.assertRaisesRegex(c.ContractError,'MOCK_DATABASE_IDENTITY_MISMATCH'):ledger.reconcile(self.db)
        self.assertEqual(h(self.db),before)
        other=Path(self.tmp.name)/'standalone.sqlite';ledger.init(other)
        # Minimal old compatibility, only the opening transition on a fresh copy.
        self.assertEqual(ledger.apply(other,'opening'),'ARTIFICIAL_LEDGER_APPENDED')
        self.assertEqual(ledger.reconcile(other)['events'],1);old=h(other)
        self.denied('MOCK_DATABASE_IDENTITY_MISMATCH','step',other,'opening-source')
        self.assertEqual(h(other),old)
if __name__=='__main__':unittest.main(verbosity=2)

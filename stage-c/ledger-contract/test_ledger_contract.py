"""Fixed artificial ledger controls and prior contract compatibility; no market."""
import copy
from fractions import Fraction
from hashlib import sha256
import json
from pathlib import Path
import os
import sqlite3
import tempfile
import types
import unittest
import mock_contract as c
import ledger_mock as l
from ledger_oracle import POSTINGS,BALANCES

def h(path):return sha256(path.read_bytes()).hexdigest()
def pinned(path,pin,name):
    src=path.read_bytes();assert sha256(src).hexdigest()==pin
    m=types.ModuleType(name);m.__file__=str(path);exec(compile(src,name+'.py','exec'),m.__dict__);return m

class LedgerContract(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.db=Path(self.tmp.name)/'ledger.sqlite';l.init(self.db)
    def postfix(self,n):
        for label in ['opening','allocation','reverse','replacement'][:n]:l.apply(self.db,label)
    def test_01_exact_decimal_scale_and_unit(self):
        self.assertEqual([l.ticks('0.250','COUPON'),l.ticks('5.50','PAPER'),l.ticks('0.1250','STAMP')],[250,550,1250])
        for bad in ('-1.00','1e3','+1','NaN','Infinity',1,1.0,True,'01'):
            with self.assertRaisesRegex(c.ContractError,'DECIMAL_TEXT_REQUIRED_NONNEGATIVE'):l.ticks(bad,'PAPER')
        with self.assertRaisesRegex(c.ContractError,'ARTIFICIAL_PRECISION_MISMATCH'):l.ticks('0.125','PAPER')
        with self.assertRaisesRegex(c.ContractError,'ARTIFICIAL_UNIT_INVALID'):l.ticks('1.00','FAKE_OTHER')
        with self.assertRaisesRegex(c.ContractError,'MOCK_INTEGER_UNIT_INVALID'):l.ticks('92233720368547758.08','PAPER')
        self.assertEqual(l.ticks('92233720368547758.07','PAPER'),c.MAX_INT)
    def test_02_independent_fraction_oracle_all_fixed_postings(self):
        # Independent Fraction conversion of literal strings, not Decimal or l.ticks.
        balances={}
        scale={'COUPON':1000,'PAPER':100,'STAMP':10000}
        for i,(ev,expected) in enumerate(zip(l.FIXED,POSTINGS),1):
            oracle=[]
            for row in ev['postings']:
                q=Fraction(row['amount'])*scale[row['unit']]
                self.assertEqual(q.denominator,1)
                n=int(q) if row['side']=='credit' else -int(q)
                k=(row['account'],row['unit']);balances[k]=balances.get(k,0)+n
                oracle.append((*k,n))
            self.assertEqual(oracle,expected);self.assertEqual(l.normalize(ev),expected)
            self.assertEqual({k:v for k,v in balances.items() if v},BALANCES[i])
            for u in scale:self.assertEqual(sum(n for (a,unit),n in balances.items() if unit==u),0)
    def test_03_cross_unit_balance_and_bad_identity_refused(self):
        e=l.entry('L09','allocation',[l.line('wallet','COUPON','debit','0.100'),l.line('storage','PAPER','credit','1.00')])
        # Same numeric ticks 100 do NOT cancel across independent units.
        with self.assertRaisesRegex(c.ContractError,'ARTIFICIAL_UNIT_NOT_BALANCED'):l.normalize(e)
        e=copy.deepcopy(l.ALLOC);e['postings'][0]['account']='OTHER'
        with self.assertRaisesRegex(c.ContractError,'ARTIFICIAL_ACCOUNT_UNIT_INVALID'):l.normalize(e)
        e=copy.deepcopy(l.ALLOC);e['postings'][0]['unit']='OTHER'
        with self.assertRaisesRegex(c.ContractError,'ARTIFICIAL_ACCOUNT_UNIT_INVALID'):l.normalize(e)
        e=copy.deepcopy(l.ALLOC);e['postings'][0]['amount']='0.251'
        with self.assertRaisesRegex(c.ContractError,'ARTIFICIAL_UNIT_NOT_BALANCED'):l.normalize(e)
    def test_04_actual_post_and_exact_append_correction(self):
        for i,label in enumerate(('opening','allocation','reverse','replacement'),1):
            self.assertEqual(l.apply(self.db,label),'ARTIFICIAL_LEDGER_APPENDED')
            v=l.reconcile(self.db);self.assertEqual((v['events'],v['postings']),(i,i*6))
            self.assertTrue(all(x==0 for x in v['balanced_by_unit'].values()))
            self.assertEqual({(a,u):n for a,m in v['balances'].items() for u,n in m.items() if n},BALANCES[i])
        with c.transaction(self.db,c.LEDGER_APP) as db:
            facts=db.execute('SELECT event_id,payload_sha256,reverse_of FROM events ORDER BY seq').fetchall()
            self.assertEqual([(x[0],x[2]) for x in facts],[('L01',None),('L02',None),('L03','L02'),('L04',None)])
            self.assertEqual(facts[1][1],c.sha(l.ALLOC))
            orig=db.execute("SELECT mock_account,unit,delta FROM postings WHERE event_id='L02' ORDER BY ordinal").fetchall()
            rev=db.execute("SELECT mock_account,unit,delta FROM postings WHERE event_id='L03' ORDER BY ordinal").fetchall()
            self.assertEqual(rev,[(a,u,-v) for a,u,v in orig])
    def test_05_replay_conflict_reversal_refusals(self):
        self.postfix(4);before=h(self.db)
        self.assertEqual(l.apply(self.db,'reverse'),'REPLAY_NO_NEW_EFFECT')
        self.assertEqual(h(self.db),before)
        for label,reason in [('conflict','MOCK_EVENT_ID_CONFLICT'),('repeat-reverse','ARTIFICIAL_ALREADY_REVERSED'),('wrong-target','ARTIFICIAL_REVERSE_TARGET'),('wrong-inverse','ARTIFICIAL_REVERSE_NOT_EXACT')]:
            with self.assertRaisesRegex(c.ContractError,reason):l.apply(self.db,label)
            self.assertEqual(h(self.db),before)
    def test_06_negative_and_signed_overflow(self):
        zero={k:0 for k in l.KEYS}
        with self.assertRaisesRegex(c.ContractError,'ARTIFICIAL_BALANCE_NEGATIVE'):
            l.project_balances(zero,[('wallet','COUPON',-1),('storage','COUPON',1)])
        b=l.project_balances(zero,[('wallet','COUPON',c.MAX_INT),('origin','COUPON',-c.MAX_INT)])
        with self.assertRaisesRegex(c.ContractError,'ARTIFICIAL_SIGNED_OVERFLOW'):
            l.project_balances(b,[('wallet','COUPON',1),('origin','COUPON',-1)])
    def test_07_rollback_out_of_order_no_overwrite(self):
        with self.assertRaisesRegex(c.ContractError,'MOCK_STEP_OUT_OF_ORDER'):l.apply(self.db,'allocation')
        self.postfix(2);before=h(self.db)
        with self.assertRaisesRegex(c.ContractError,'SYNTHETIC_LOCAL_ABORT'):l.apply(self.db,'reverse',abort=True)
        self.assertEqual(h(self.db),before);self.assertEqual(l.reconcile(self.db)['events'],2)
        with self.assertRaises(FileExistsError):l.init(self.db)
        self.assertEqual(h(self.db),before)
    def test_08_corrupted_local_copy_read_only_hold(self):
        self.postfix(2)
        with sqlite3.connect(self.db) as db:db.execute("UPDATE balances SET amount=amount+1 WHERE mock_account='wallet' AND unit='PAPER'")
        before=h(self.db)
        with self.assertRaisesRegex(c.ContractError,'MOCK_RECONCILIATION_HOLD'):l.reconcile(self.db)
        self.assertEqual(h(self.db),before)
    def test_09_mock_app_isolation(self):
        foreign=Path(self.tmp.name)/'foreign.sqlite'
        with sqlite3.connect(foreign) as db:
            db.execute('PRAGMA application_id=0x44465231');db.execute('PRAGMA user_version=1');db.execute('CREATE TABLE unrelated(x)')
        before=h(foreign)
        with self.assertRaisesRegex(c.ContractError,'MOCK_DATABASE_IDENTITY_MISMATCH'):l.reconcile(foreign)
        self.assertEqual(h(foreign),before)
        for app in (c.NORMAL_APP,c.UNKNOWN_APP):
            with self.assertRaisesRegex(c.ContractError,'ARCHIVED_MOCK_WRITE_REFUSED'):
                with c.transaction(self.db,app,'rw'):pass

class ExistingCommonCompatibility(unittest.TestCase):
    def test_10_new_identity_only_and_old_marker_compatibility(self):
        root=os.environ.get('DF_FR_C_COMMON_ROOT')
        if not root:self.skipTest('Explicit fixed Stage C common reference root not supplied')
        d=Path(root)
        source=d/'mock_contract.py';pin='d3b7a5f14273b1dd7354c4310cbd7c2b2c2708bd3555c001f53fb19ca86fc552'
        prior=pinned(source,pin,'old_common_contract')
        self.assertEqual({k:v for k,v in c.SCOPES.items() if k!=c.LEDGER_APP},prior.SCOPES)
        marker_source=d/'marker_migration.py';mpin='ead35861f285223076fa2f3ce591310df73f108738c6428a145323df54d96a54'
        m=pinned(marker_source,mpin,'old_fixed_marker')
        self.assertEqual(c.event_row(1,m.EVENT,m.RECEIPT,c.MARKER_APP),prior.event_row(1,m.EVENT,m.RECEIPT,prior.MARKER_APP))
        with tempfile.TemporaryDirectory() as td:
            db=Path(td)/'marker-new.sqlite';m.init(db)
            self.assertEqual(m.apply(db,'first'),'MARKER_COMMITTED')
            self.assertEqual(m.apply(db,'first'),'REPLAY_NO_NEW_EFFECT')
            self.assertEqual(m.reconcile(db),(1,7))
            before=h(db)
            with self.assertRaisesRegex(c.ContractError,'MOCK_DATABASE_IDENTITY_MISMATCH'):l.reconcile(db)
            self.assertEqual(h(db),before)
        self.assertEqual(h(source),pin);self.assertEqual(h(marker_source),mpin)

if __name__=='__main__':unittest.main(verbosity=2)

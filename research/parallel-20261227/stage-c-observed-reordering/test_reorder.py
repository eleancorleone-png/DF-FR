"""Readback and negative controls for the actual new fixed trajectory (not rerun)."""
import hashlib,json,pathlib,sqlite3,subprocess,sys,tempfile,shutil,unittest
import reorder_adapter as R
HERE=pathlib.Path(__file__).resolve().parent; ROOT=HERE/'fixed-source';DB=HERE/'reordered-fixture.sqlite'
OLD=HERE.parent/'stage-c-mock-unknown-20261227/unknown-demo.sqlite'
ACTUAL=json.loads((HERE/'actual-result.json').read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def cli(*args,root=ROOT,expected=0):
    r=subprocess.run([sys.executable,'-B',str(HERE/'reorder_adapter.py'),'--archive-root',str(root),*map(str,args)],capture_output=True,text=True)
    if r.returncode!=expected:raise AssertionError((r.returncode,r.stderr))
    if expected!=0:
        try:return json.loads(r.stderr)
        except ValueError:return {'status':'ARGPARSE_REFUSED'}
    return json.loads(r.stdout)
class Reorder(unittest.TestCase):
 @classmethod
 def setUpClass(cls):cls.old=sha(OLD);cls.new=sha(DB)
 @classmethod
 def tearDownClass(cls):assert sha(OLD)==cls.old and sha(DB)==cls.new
 def test_actual_reopen_exact_and_original_oracle(self):
    self.assertEqual(cli('report',DB),ACTUAL['final'])
    self.assertEqual(cli('report',DB),ACTUAL['final'])
    base,unknown=R.fixed_modules(ROOT)
    self.assertEqual(unknown.reconcile(DB,base),ACTUAL['final']['original_state'])
    self.assertEqual(unknown.reconcile(OLD,base),ACTUAL['final']['original_state'])
    self.assertEqual(ACTUAL['independent_sql']['observation_order'],[['u08'],['u07']])
    self.assertEqual(ACTUAL['independent_sql']['application_order'],[['u07'],['u08']])
    self.assertEqual(ACTUAL['independent_sql']['ledger'],[['u07',-51,2,1]])
 def test_missing_observed_committed_fact_holds_without_effect(self):
    with tempfile.TemporaryDirectory() as t:
        p=pathlib.Path(t)/'missing.sqlite';shutil.copyfile(DB,p)
        with sqlite3.connect(p) as d:d.execute("DELETE FROM observed_fixed_facts WHERE event_id='u07'")
        h=sha(p)
        for action in ('report','drain-one'):
            self.assertEqual(cli(action,p,expected=2)['reason'],'APPLIED_FACT_WITHOUT_OBSERVATION_HOLD')
        self.assertEqual(sha(p),h)
 def test_observation_tamper_refuses(self):
    with tempfile.TemporaryDirectory() as t:
        p=pathlib.Path(t)/'tampered.sqlite';shutil.copyfile(DB,p)
        with sqlite3.connect(p) as d:d.execute("UPDATE observed_fixed_facts SET body_sha=? WHERE event_id='u08'",('0'*64,))
        h=sha(p)
        for args in [('report',p),('drain-one',p),('observe',p,'confirmed-cancel-remainder')]:
            self.assertEqual(cli(*args,expected=2)['reason'],'OBSERVATION_RECONCILIATION_HOLD')
        self.assertEqual(sha(p),h)
 def test_old_unadapted_or_wrong_app_does_not_become_fixture(self):
    with tempfile.TemporaryDirectory() as t:
        p=pathlib.Path(t)/'old.sqlite';shutil.copyfile(OLD,p);h=sha(p)
        self.assertEqual(cli('report',p,expected=2)['reason'],'OBSERVATION_STORE_NOT_INITIALIZED')
        self.assertEqual(cli('drain-one',p,expected=2)['reason'],'OBSERVATION_STORE_NOT_INITIALIZED')
        self.assertEqual(sha(p),h)
        q=pathlib.Path(t)/'wrong-app.sqlite';shutil.copyfile(DB,q)
        with sqlite3.connect(q) as d:d.execute('PRAGMA application_id=0')
        h=sha(q)
        self.assertEqual(cli('report',q,expected=2)['reason'],'UNKNOWN_FIXTURE_DATABASE_IDENTITY_MISMATCH')
        self.assertEqual(sha(q),h)
 def test_tampered_source_pin_and_unsupported_label(self):
    with tempfile.TemporaryDirectory() as t:
        p=pathlib.Path(t)/'fixed';shutil.copytree(ROOT,p)
        f=p/'mock-unknown/unknown_mock.py';f.write_bytes(f.read_bytes()+b'\n')
        self.assertEqual(cli('report',DB,root=p,expected=2)['reason'],'FIXED_SOURCE_PIN_MISMATCH')
    self.assertEqual(cli('observe',DB,'live',expected=2)['status'],'ARGPARSE_REFUSED')
 def test_actual_fault_receipts_and_conservative_intermediate(self):
    r=ACTUAL
    self.assertEqual((r['observation_precommit_exit'],r['observation_postcommit_exit'],r['ledger_precommit_exit'],r['ledger_postcommit_exit']),(82,81,72,71))
    waiting=r['out_of_order_waiting']
    self.assertEqual((waiting['observed_count'],waiting['applied_count'],waiting['original_state']['conservative_cash_reserve'],waiting['original_state']['ledger_effects']),(1,0,78,0))
    post=r['postcommit_reopen'];self.assertEqual((post['observed_count'],post['applied_count'],post['original_state']['conservative_cash_reserve'],post['original_state']['ledger_effects']),(2,1,26,1))
    self.assertEqual(r['final']['original_state']['conservative_cash_reserve'],0)
if __name__=='__main__':unittest.main(verbosity=2)

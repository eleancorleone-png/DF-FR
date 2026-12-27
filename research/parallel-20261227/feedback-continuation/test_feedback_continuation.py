"""Standalone read-only tests; never create another database or execute worker."""
import copy,hashlib,json,pathlib,subprocess,sys,unittest
from unittest.mock import patch
from df_fr_runtime import task_store,worker,engine,contract
from df_fr_runtime import catalog_feedback_family as family
import feedback_continuation as C
HERE=pathlib.Path(__file__).resolve().parent
DB=HERE/'feedback-engineering.sqlite'
EXPORT=HERE/'feedback-continuation-readback.json'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
class Continuation(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
    cls.before=sha(DB)
    with task_store._open(DB,'ro') as db:
        db.execute('BEGIN')
        cls.spec,cls.state,cls.receipt=task_store._load(db,C.PARENT_KEY)
        cls.claim=worker._claim(db,C.PARENT_KEY)
 @classmethod
 def tearDownClass(cls):
    assert sha(DB)==cls.before
 def test_actual_reopen_no_calculation_no_write(self):
    with patch.object(family,'calculate',side_effect=AssertionError('NO_CALCULATION')) as calc,patch.object(engine,'run_adapter',side_effect=AssertionError('NO_CALCULATION')) as adapter:
      a=C.export(DB);b=C.export(DB)
      self.assertEqual(contract.canonical(a),contract.canonical(b))
      self.assertEqual(contract.canonical(a)+b'\n',EXPORT.read_bytes())
      self.assertFalse(calc.called);self.assertFalse(adapter.called)
    self.assertEqual(a['state_fingerprint_sha256'],contract.digest({k:v for k,v in a.items() if k!='state_fingerprint_sha256'}))
    s=a['state']
    self.assertEqual((s['source_logical_cutoff'],s['planned_next_logical_step']),(5,6))
    self.assertEqual((len(s['applied_evidence']),len(s['unobserved_status_records'])),(6,6))
    self.assertEqual(s['last_prior_by_arm']['knowledge']['prior'],self.receipt['result']['steps'][-1]['proposals'][0]['prior'])
    self.assertEqual(s['last_prior_by_arm']['neutral']['prior'],self.receipt['result']['steps'][-1]['proposals'][1]['prior'])
    self.assertEqual((s['new_evidence_applied'],s['new_scoring_calls'],s['new_proposals_generated']),(0,0,0))
    self.assertEqual(s['next_step_observation'],'NOT_OBSERVED_NOT_MATURED')
    self.assertFalse(s['task_admission']);self.assertFalse(s['registry_admission']);self.assertFalse(s['esa_granted'])
 def test_missing_parent_or_database_rejected(self):
    absent=HERE/'no-existing-continuation-db.sqlite';self.assertFalse(absent.exists())
    with self.assertRaisesRegex(ValueError,'DATABASE_UNAVAILABLE'):C.export(absent)
    self.assertFalse(absent.exists())
    # Confirm a genuinely absent task on the existing RO connection, not a new DB.
    with task_store._open(DB,'ro') as db:
      db.execute('BEGIN')
      with self.assertRaisesRegex(ValueError,'TASK_NOT_FOUND'):task_store._load(db,'0'*64)
    with patch.object(task_store,'_load',side_effect=task_store.TaskError('TASK_NOT_FOUND')):
      with self.assertRaisesRegex(ValueError,'TASK_NOT_FOUND'):C.export(DB)
 def test_parent_pending_and_claim_rejected(self):
    # Mock only the parent row read, not an alternative DB or task mutation.
    for st,re in [('PENDING',None),('COMPLETED',None)]:
      with self.subTest(state=st):
        with patch.object(task_store,'_load',return_value=(self.spec,st,re)):
          with self.assertRaisesRegex(ValueError,'PARENT_NOT_COMPLETED'):C.export(DB)
    for claim in (None,(1,'fixture','FENCED'),(2,'fixture','COMMITTED')):
      with self.subTest(claim=claim):
        with patch.object(worker,'_claim',return_value=claim):
          with self.assertRaisesRegex(ValueError,'PARENT_CLAIM_NOT_COMMITTED'):C.export(DB)
 def test_wrong_pin_rejects_before_db_access(self):
    for key,result,receipt in [('0'*64,C.PARENT_RESULT_SHA,C.PARENT_RECEIPT_SHA),(C.PARENT_KEY,'0'*64,C.PARENT_RECEIPT_SHA),(C.PARENT_KEY,C.PARENT_RESULT_SHA,'0'*64)]:
      with self.subTest(key=key,result=result,receipt=receipt):
        with patch.object(task_store,'_open',side_effect=AssertionError('NO_DB_READ')) as db:
          with self.assertRaisesRegex(ValueError,'PARENT_EXPECTED_PIN_MISMATCH'):C.export(DB,key,result,receipt)
          self.assertFalse(db.called)
 def test_tampered_receipt_rejected_even_with_rehashed_result(self):
    r=copy.deepcopy(self.receipt)
    r['result']['steps'][-1]['proposals'][0]['prior']=[.25]*4
    r['result_sha256']=contract.digest(r['result'])
    with patch.object(task_store,'_load',return_value=(self.spec,self.state,r)):
      with self.assertRaisesRegex(ValueError,'PARENT_RECEIPT_PIN'):C.export(DB)
 def test_duplicate_and_unobserved_promotions_rejected(self):
    original=self.receipt['result']
    for idx in (6,8,10):  # one missing origin, two future origins
      e=original['feedback'][idx]
      r=copy.deepcopy(original);r['feedback'].append(copy.deepcopy(e))
      with self.assertRaisesRegex(ValueError,'DUPLICATE_FEEDBACK_IDENTITY'):C.derive_state(r)
      r=copy.deepcopy(original);r['steps'][-1]['applied_feedback_sha256'].append(e['feedback_sha256'])
      with self.assertRaisesRegex(ValueError,'NON_MATURE_FEEDBACK_APPLIED'):C.derive_state(r)
    r=copy.deepcopy(original);r['steps'][-1]['applied_feedback_sha256'].append(r['steps'][2]['applied_feedback_sha256'][0])
    with self.assertRaisesRegex(ValueError,'FEEDBACK_REAPPLICATION_OR_UNKNOWN'):C.derive_state(r)
 def test_no_db_effect_across_cli_reopens(self):
    args=[sys.executable,str(HERE/'feedback_continuation.py'),str(DB),'--parent-task-key',C.PARENT_KEY,'--parent-result-sha256',C.PARENT_RESULT_SHA,'--parent-receipt-sha256',C.PARENT_RECEIPT_SHA]
    h=sha(DB)
    a=subprocess.run(args,capture_output=True,check=True);b=subprocess.run(args,capture_output=True,check=True)
    self.assertEqual(a.stdout,b.stdout);self.assertEqual(a.stdout,EXPORT.read_bytes());self.assertEqual(sha(DB),h)
    print('ACTUAL_DB_SHA256_BEFORE_AFTER',h)
if __name__=='__main__':unittest.main(verbosity=2)

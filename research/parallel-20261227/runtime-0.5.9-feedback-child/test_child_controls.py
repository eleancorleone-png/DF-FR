"""Post-run finite checks only: no worker/calculation invocation."""
import copy,json,hashlib,pathlib,sqlite3,tempfile,shutil,unittest
from unittest.mock import patch
from df_fr_runtime import contract,task_store,engine,projection,research_catalog as RC
from df_fr_runtime import catalog_feedback_child_protocol as P
from df_fr_runtime import catalog_feedback_child_contract as C
from df_fr_runtime import catalog_feedback_child_family as F
from df_fr_runtime import catalog_feedback_family as Parent
HERE=pathlib.Path(__file__).resolve().parent
FREEZE=json.loads((HERE/'protocol-freeze.json').read_bytes());PROFILE=FREEZE['profile']
SUMMARY=json.loads((HERE/'execute-summary.json').read_bytes())
DB=HERE/'feedback-child.sqlite';OLD=HERE.parent/'stage-b-mature-feedback-engineering-20261227/feedback-engineering.sqlite'
RESULT=json.loads((HERE/'child-result.json').read_bytes());KEY=SUMMARY['child_task_key'];PARENT=PROFILE['parameters']['parent']['task_key']
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def rehash(x,k):x[k]=contract.digest({a:b for a,b in x.items() if a!=k})
class Child(unittest.TestCase):
 @classmethod
 def setUpClass(cls):cls.before=sha(DB);cls.old=sha(OLD)
 @classmethod
 def tearDownClass(cls):assert sha(DB)==cls.before and sha(OLD)==cls.old
 def test_actual_result_and_prior_retained(self):
    self.assertTrue(C.validate_result(PROFILE,RESULT));self.assertEqual(contract.digest(RESULT),SUMMARY['result_sha256'])
    self.assertEqual(RESULT['resource_counters'],P.BUDGET)
    self.assertEqual(RESULT['prior_applied_feedback_sha256'],[x['feedback_sha256'] for x in P.PARAMETERS['previously_applied_evidence']])
    self.assertEqual(len(set(RESULT['prior_applied_feedback_sha256'])),6)
    self.assertEqual(len(RESULT['new_feedback']),2)
    self.assertEqual([e['origin_step'] for e in RESULT['new_feedback']],[4,4])
    self.assertEqual([e['available_step'] for e in RESULT['new_feedback']],[6,6])
    self.assertEqual(sum(len(e['dev_errors']) for e in RESULT['new_feedback']),12)
    self.assertEqual(len({e['source_panel_sha256'] for e in RESULT['new_feedback']}),1)
    self.assertEqual(RESULT['remaining_unobserved'],P.PARAMETERS['remaining_unobserved'])
    self.assertEqual(RESULT['new_proposal_status'],'NOT_EVALUATED_NO_FEEDBACK_YET')
 def test_same_db_read_reopen_no_calculation(self):
    with patch.object(F,'calculate',side_effect=AssertionError('NO_RUN')) as f,patch.object(Parent,'calculate',side_effect=AssertionError('NO_PARENT_RUN')) as p,patch.object(engine,'run_adapter',side_effect=AssertionError('NO_RUN')) as e:
      a=task_store.inspect(DB,KEY);b=task_store.inspect(DB,KEY)
      self.assertEqual(a,b);self.assertEqual(a['receipt']['result_sha256'],SUMMARY['result_sha256'])
      local=projection.project(DB);d=next(x for x in local['research_task_details'] if x['task_key']==KEY)
      self.assertEqual(d['classification'],'SYNTHETIC_MATURE_FEEDBACK_CHILD_ENGINEERING_ONLY')
      self.assertEqual(d['ura_binding']['status'],'ENGINEERING_ONLY_NO_URA_EVIDENCE_LINK');self.assertFalse(d['decision_eligible'])
      self.assertFalse(f.called);self.assertFalse(p.called);self.assertFalse(e.called)
 def test_wrong_parent_actual_db_reopen_rejected(self):
    for mode in ('missing','generation','tamper'):
      with self.subTest(mode=mode),tempfile.TemporaryDirectory() as td:
        db=pathlib.Path(td)/'fixture.sqlite';shutil.copyfile(DB,db)
        with sqlite3.connect(db) as c:
          if mode=='missing':
            c.execute('DELETE FROM receipts WHERE task_key=?',(PARENT,));c.execute('DELETE FROM fixture_worker_claims WHERE task_key=?',(PARENT,));c.execute('DELETE FROM tasks WHERE task_key=?',(PARENT,))
          elif mode=='generation':c.execute('UPDATE fixture_worker_claims SET generation=2 WHERE task_key=?',(PARENT,))
          else:c.execute('UPDATE receipts SET result_sha=? WHERE task_key=?',('0'*64,PARENT))
        h=sha(db)
        with self.assertRaisesRegex(ValueError,'MATURE_FEEDBACK_PARENT_NOT_VERIFIED'):task_store.inspect(db,KEY)
        self.assertEqual(sha(db),h)
 def test_wrong_fixed_capture_rejected(self):
    for path in ('state_fingerprint_sha256','parent','previously_applied_evidence','child_logical_step','prior_by_arm'):
      q=copy.deepcopy(PROFILE)
      q['parameters'][path]=None
      with self.subTest(path=path),self.assertRaises(ValueError):RC.profile(q)
    self.assertEqual(RC.profile(PROFILE),PROFILE);RC.verify_family(P.FAMILY)
 def test_duplicate_or_replayed_feedback_rejected(self):
    for mode in ('prior_repeated','new_repeated','old_id_reapplied','old_panel_reused','wrong_origin','wrong_maturity','wrong_parent_proposal','wrong_prior'):
      with self.subTest(mode=mode):
        r=copy.deepcopy(RESULT);f=r['new_feedback'][0]
        if mode=='prior_repeated':r['prior_applied_feedback_sha256'][-1]=r['prior_applied_feedback_sha256'][0]
        elif mode=='new_repeated':r['new_feedback'][1]=copy.deepcopy(f)
        elif mode=='old_id_reapplied':f['feedback_sha256']=r['prior_applied_feedback_sha256'][0]
        elif mode=='old_panel_reused':
          for e in r['new_feedback']:e['source_panel_sha256']=P.PARAMETERS['previously_applied_evidence'][0]['source_panel_sha256'];rehash(e,'feedback_sha256')
        else:
          if mode=='wrong_origin':f['origin_step']=5
          elif mode=='wrong_maturity':f['available_step']=7
          elif mode=='wrong_parent_proposal':f['proposal_sha256']='a'*64
          elif mode=='wrong_prior':f['prior_before']=[.25]*4
          rehash(f,'feedback_sha256')
        self.assertFalse(C.validate_result(PROFILE,r))
 def test_common_candidate_and_new_proposal_not_evaluated(self):
    ids={a:P.PARAMETERS['parent_proposals'][a]['ids'] for a in ('knowledge','neutral')}
    overlap=set(ids['knowledge'])&set(ids['neutral']);self.assertTrue(overlap)
    r=copy.deepcopy(RESULT);f=r['new_feedback'][1]
    j=ids['neutral'].index(next(iter(overlap)));f['dev_errors'][j]=(f['dev_errors'][j]+1)%73;rehash(f,'feedback_sha256')
    self.assertFalse(C.validate_result(PROFILE,r))
    r=copy.deepcopy(RESULT);r['new_proposal_status']='ALREADY_MATURED';self.assertFalse(C.validate_result(PROFILE,r))
    r=copy.deepcopy(RESULT);r['remaining_unobserved'].pop();self.assertFalse(C.validate_result(PROFILE,r))
    r=copy.deepcopy(RESULT);r['resource_counters']['new_proposal_scoring_calls']=12;self.assertFalse(C.validate_result(PROFILE,r))
 def test_old_store_rows_and_prior_receipt_hashes(self):
    with sqlite3.connect(DB.as_uri()+'?mode=ro',uri=True) as child,sqlite3.connect(OLD.as_uri()+'?mode=ro',uri=True) as old:
      for table in ('tasks','receipts','fixture_worker_claims','research_assets'):
        n=old.execute('SELECT COUNT(*) FROM '+table).fetchone()[0]
        actual=child.execute('SELECT COUNT(*) FROM '+table).fetchone()[0]
        self.assertEqual(actual,n+(0 if table=='research_assets' else 1))
        for row in old.execute('SELECT * FROM '+table):
          # Actual exact row membership, including BLOBs and receipt state.
          self.assertIn(row,child.execute('SELECT * FROM '+table).fetchall())
if __name__=='__main__':unittest.main(verbosity=2)

"""Receipt controls only; never invoke calculate or worker."""
import copy,json,hashlib,pathlib,sqlite3,shutil,tempfile,unittest
from unittest.mock import patch
from df_fr_runtime import catalog_feedback_protocol as P
from df_fr_runtime import catalog_feedback_contract as C
from df_fr_runtime import research_catalog as RC
from df_fr_runtime import contract,task_store,projection,engine,registry
from df_fr_runtime import catalog_feedback_family as F
HERE=pathlib.Path(__file__).resolve().parent
FREEZE=json.loads((HERE/'protocol-freeze.json').read_bytes())
SUMMARY=json.loads((HERE/'execute-summary.json').read_bytes())
DB=HERE/'feedback-engineering.sqlite'
RESULT=json.loads((HERE/'feedback-result.json').read_bytes());PROFILE=FREEZE['profile']
KEY=SUMMARY['task_key']
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def rehash(x,k):x[k]=contract.digest({a:b for a,b in x.items() if a!=k})
class FeedbackControls(unittest.TestCase):
 @classmethod
 def setUpClass(cls):cls.before=sha(DB)
 @classmethod
 def tearDownClass(cls):assert sha(DB)==cls.before
 def test_actual_result_and_source_bounds(self):
    self.assertTrue(C.validate_result(PROFILE,RESULT))
    self.assertEqual(contract.digest(RESULT),SUMMARY['result_sha256'])
    self.assertEqual(RESULT['resource_counters'],P.BUDGET)
    mature=[e for e in RESULT['feedback'] if e['status']=='MATURED_EVALUATED']
    self.assertEqual([(e['origin_step'],e['available_step']) for e in mature[::2]],[(0,2),(3,4),(2,5)])
    self.assertEqual(sum(len(e['dev_errors']) for e in mature),36)
    self.assertEqual(len({e['source_panel_sha256'] for e in mature}),3)
    self.assertEqual(len([e for e in RESULT['feedback'] if e['status']!='MATURED_EVALUATED']),6)
 def test_missing_future_cannot_update_or_score(self):
    for idx in [6,7,8,9,10,11]:
      for attr,val in [('dev_errors',[0]*6),('prior_after',[.25]*4),('source_panel_sha256','a'*64)]:
        with self.subTest(index=idx,field=attr):
            r=copy.deepcopy(RESULT);e=r['feedback'][idx];e[attr]=val;rehash(e,'feedback_sha256');self.assertFalse(C.validate_result(PROFILE,r))
    r=copy.deepcopy(RESULT);r['steps'][1]['applied_feedback_sha256']=[r['feedback'][6]['feedback_sha256']]
    self.assertFalse(C.validate_result(PROFILE,r))
 def test_maturity_order_and_binding(self):
    for attr,val in [('available_step',1),('origin_step',1),('proposal_sha256','a'*64),('prior_after',[.25]*4),('dev_errors',[0]*6),('source_panel_sha256','a'*64)]:
      with self.subTest(field=attr):
        r=copy.deepcopy(RESULT);e=r['feedback'][0];e[attr]=val;rehash(e,'feedback_sha256');self.assertFalse(C.validate_result(PROFILE,r))
    r=copy.deepcopy(RESULT);r['feedback'][2],r['feedback'][4]=r['feedback'][4],r['feedback'][2]
    self.assertFalse(C.validate_result(PROFILE,r))
 def test_same_update_control_and_proposals(self):
    for attr,val in [('prior',[.9,.05,.025,.025]),('ids',[35,34,33,32,31,30]),('source_protocol_sha256','a'*64),('priority_keys',[1.0]*36)]:
      with self.subTest(field=attr):
        r=copy.deepcopy(RESULT);e=r['steps'][0]['proposals'][0];e[attr]=val;rehash(e,'proposal_sha256');self.assertFalse(C.validate_result(PROFILE,r))
    r=copy.deepcopy(RESULT);r['initial_priors']['neutral']=r['initial_priors']['knowledge']
    self.assertFalse(C.validate_result(PROFILE,r))
    for t in (0,1,3):
      self.assertFalse(RESULT['steps'][t]['applied_feedback_sha256'])
    for a in range(2):
      self.assertEqual(RESULT['steps'][0]['proposals'][a]['prior'],RESULT['steps'][1]['proposals'][a]['prior'])
      self.assertEqual(RESULT['steps'][2]['proposals'][a]['prior'],RESULT['steps'][3]['proposals'][a]['prior'])
 def test_finite_profile_rejects_scope_budget_seed(self):
    for attr,val in [('family','arbitrary_code'),('scope','REAL_MARKET'),('seed',99),('budget',{'candidate_scoring_calls':999}),('parameters',{'path':'other'})]:
      q=copy.deepcopy(PROFILE);q[attr]=val
      with self.assertRaises(ValueError):RC.profile(q)
    self.assertEqual(RC.profile(PROFILE),PROFILE)
    RC.verify_family(P.FAMILY)
 def test_readback_without_calculation_and_old_compatibility(self):
    with patch.object(F,'calculate',side_effect=AssertionError('NO_CALCULATE')) as calc,patch.object(engine,'run_adapter',side_effect=AssertionError('NO_CALCULATE')) as e:
      a=task_store.inspect(DB,KEY);self.assertEqual(a['receipt']['result_sha256'],SUMMARY['result_sha256'])
      v=projection.project(DB);self.assertEqual(len(v['task_history']),4)
      d=next(i for i in v['research_task_details'] if i['task_key']==KEY)
      self.assertEqual(d['classification'],'SYNTHETIC_MATURE_FEEDBACK_ENGINEERING_ONLY')
      self.assertEqual(d['ura_binding']['status'],'ENGINEERING_ONLY_NO_URA_EVIDENCE_LINK')
      self.assertFalse(d['decision_eligible']);self.assertFalse(d['esa_granted'])
      for kind,expected in [('evidence',2),('experiment',1)]:
        old=HERE.parent/'stage-b-owner-research-projection-20261227'/f'{kind}-projection-copy.sqlite';h=sha(old)
        x=projection.project(old);self.assertEqual(len(x['research_task_details']),expected)
        self.assertEqual(sha(old),h)
      self.assertFalse(calc.called);self.assertFalse(e.called)
 def test_registry_rejects_and_no_new_effect(self):
    with tempfile.TemporaryDirectory() as t:
      p=pathlib.Path(t)/'copy.sqlite';shutil.copyfile(DB,p);h=sha(p)
      with self.assertRaisesRegex(ValueError,'RESEARCH.*NOT_ASSET_ADMISSION'):registry.register(p,'ProbeFeedback',1,KEY,1,1,2)
      self.assertEqual(sha(p),h)
if __name__=='__main__':unittest.main(verbosity=2)

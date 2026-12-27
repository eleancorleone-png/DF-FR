import copy,json,pathlib,unittest
from verify_panel_consistency import verify_panel_consistency,digest,EXPECTED_RESULT_SHA256
P=pathlib.Path(__file__).resolve().parent/'feedback-result.json'
class SupplementalPanel(unittest.TestCase):
 def setUp(self):
    self.before=P.read_bytes();self.r=json.loads(self.before)
 def tearDown(self):self.assertEqual(P.read_bytes(),self.before)
 def test_actual_result(self):
    self.assertEqual(digest(self.r),EXPECTED_RESULT_SHA256)
    x=verify_panel_consistency(self.r)
    self.assertEqual(x['distinct_panel_digests'],3)
    self.assertEqual(x['shared_candidate_comparisons'],13)
 def test_conflicting_shared_errors_rejected(self):
    for origin in (0,3,2):
      with self.subTest(origin=origin):
        r=copy.deepcopy(self.r)
        proposals={p['arm']:p for step in r['steps'] for p in step['proposals'] if p['origin_step']==origin}
        common=next(iter(set(proposals['knowledge']['ids'])&set(proposals['neutral']['ids'])))
        f=next(f for f in r['feedback'] if f['origin_step']==origin and f['arm']=='neutral')
        i=proposals['neutral']['ids'].index(common);old=f['dev_errors'][i]
        f['dev_errors'][i]=(old+1)%73
        f['feedback_sha256']=digest({k:v for k,v in f.items() if k!='feedback_sha256'})
        with self.assertRaisesRegex(ValueError,'SHARED_CANDIDATE_ERROR_MISMATCH'):verify_panel_consistency(r)
 def test_repeated_panel_between_origins_rejected(self):
    for origin in (3,2):
      with self.subTest(origin=origin):
        r=copy.deepcopy(self.r)
        first=next(f for f in r['feedback'] if f['origin_step']==0)['source_panel_sha256']
        for f in r['feedback']:
          if f['origin_step']==origin:
            f['source_panel_sha256']=first
            f['feedback_sha256']=digest({k:v for k,v in f.items() if k!='feedback_sha256'})
        with self.assertRaisesRegex(ValueError,'DISTINCT_ORIGIN_PANEL_MISMATCH'):verify_panel_consistency(r)
if __name__=='__main__':unittest.main(verbosity=2)

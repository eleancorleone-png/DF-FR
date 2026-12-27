import copy, json, sqlite3, tempfile, unittest
from pathlib import Path
import sync_contract as c
HERE=Path(__file__).resolve().parent
RAW=HERE.parent/'stage-b-feedback-child-owner-projection-20261227/child-owner-projection-actual.json'
OLD=HERE.parent/'stage-b-owner-research-projection-20261227/evidence-owner-research-projection.json'
class Cases(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory(dir=HERE);self.path=Path(self.tmp.name)/'sync.sqlite';self.db=sqlite3.connect(self.path)
 def tearDown(self):self.db.close();self.tmp.cleanup()
 def entry(self,rev=1):return c.from_projection(RAW.read_bytes(),'c'*64,1,rev)
 def init(self,origin='ARCHIVE_ONLY'):c.initialize(self.db,'c'*64,1,origin)
 def count(self):return self.db.execute('SELECT COUNT(*) FROM display_snapshots').fetchone()[0]
 def test_actual_archive_ingest_parent_unknown_reopen(self):
  self.init();e=self.entry();t=c.stamp(e['source_read_at'])
  self.assertEqual((e['contract'],e['runtime_version'],e['projection_sha256'],e['content_sha256']),(c.VERSION_059,'0.5.9',c.PROJECTION_SHA_059,c.CONTENT_SHA_059))
  self.assertEqual(c.put(self.db,e,t+100),'RECORDED_READ_ONLY')
  self.db.close();self.db=sqlite3.connect(self.path);self.init()
  v=c.view(self.db,t+200);self.assertEqual(v['status'],'ARCHIVED_OBSERVATION_NOT_CURRENT');self.assertEqual(v['snapshot'],e)
  self.assertEqual((v['source_read_ms'],v['received_ms'],v['displayed_ms']),(t,t+100,t+200))
  x=e['content']['child_evidence'];self.assertEqual(x['parent']['worker_state'],'COMMITTED')
  self.assertEqual(x['resource_counters']['remaining_unobserved_events'],4);self.assertEqual(x['unobserved_status'],'UNKNOWN_NOT_OBSERVED')
  self.assertFalse(x['scientific_result']);self.assertFalse(x['financial_inference'])
  self.assertEqual(len(e['content']['receipts']),5);self.assertIsNone(e['content']['domains']['market']['bars']['value'])
  self.assertEqual(e['content']['domains']['research']['ura-additive-assets']['value'],15)
  self.assertFalse(v['real_execution_authorized']);self.assertEqual(v['controls'],'READ_ONLY')
  self.assertEqual(c.view(self.db,t+900000)['status'],'ARCHIVED_OBSERVATION_NOT_CURRENT')
 def test_replay_and_disconnection(self):
  self.init();e=self.entry();t=c.stamp(e['source_read_at'])
  self.assertEqual(c.put(self.db,e,t+100),'RECORDED_READ_ONLY')
  self.assertEqual(c.put(self.db,e,t+999),'ALREADY_RECORDED')
  self.assertEqual(c.put(self.db,self.entry(2),t+1000),'REPLAY_CONTENT_NO_CHANGE')
  self.assertEqual(c.view(self.db,t+1100)['received_ms'],t+100)
  v=c.view(self.db,t+200,False);self.assertEqual((v['status'],v['reason'],v['snapshot']),('UNKNOWN','DISCONNECTED',None))
  self.assertEqual(c.view(self.db,t+10)['reason'],'CLOCK_UNKNOWN');self.assertEqual(self.count(),1)
 def test_wrong_exact_source_or_content_fail_closed(self):
  self.init();e=self.entry();t=c.stamp(e['source_read_at'])
  with self.assertRaises(ValueError):c.from_projection(RAW.read_bytes()+b' ','c'*64,1,1)
  for k,v in [('projection_sha256','0'*64),('source_pin','0'*64),('source_read_at','2026-12-27T07:36:24.060521Z'),('contract',c.VERSION),('runtime_version',c.RUNTIME_VERSION),('lineage','d'*64),('epoch',2)]:
   with self.subTest(k=k):
    b=copy.deepcopy(e);b[k]=v
    with self.assertRaises(ValueError):c.put(self.db,b,t+200)
  for mutate in (
   lambda z:z['content']['child_evidence']['resource_counters'].update(remaining_unobserved_events=0),
   lambda z:z['content']['child_evidence']['parent'].update(receipt_sha256='f'*64),
   lambda z:z['content']['child_evidence'].update(unobserved_status='OBSERVED'),
   lambda z:z['content']['domains']['overview']['completed'].update(value=6),
   lambda z:z['content']['domains']['market']['real-orders'].update(value=1),
   lambda z:z['content']['domains']['controls']['control-interface'].update(value='WRITE')):
   b=copy.deepcopy(e);mutate(b);b['content_sha256']=c.digest(b['content'])
   with self.assertRaises(ValueError):c.put(self.db,b,t+200)
  self.assertEqual(self.count(),0)
 def test_separate_runtime_and_origin(self):
  self.init('LOCAL_FIXTURE_ONLY');e=self.entry();t=c.stamp(e['source_read_at'])
  with self.assertRaises(ValueError):c.put(self.db,e,t+100)
  self.assertEqual(self.count(),0)
  with sqlite3.connect(':memory:') as db:
   c.initialize(db,'c'*64,1,'ARCHIVE_ONLY')
   old=c.from_projection(OLD.read_bytes(),'c'*64,1,1);ot=c.stamp(old['source_read_at'])
   self.assertEqual(c.put(db,old,ot+100),'RECORDED_READ_ONLY')
   with self.assertRaises(ValueError):c.put(db,self.entry(2),t+100)
   self.assertEqual(c.view(db,t+300)['snapshot']['runtime_version'],'0.5.6')
  with sqlite3.connect(':memory:') as db:
   c.initialize(db,'c'*64,1,'ARCHIVE_ONLY')
   self.assertEqual(c.put(db,e,t+100),'RECORDED_READ_ONLY')
   old=c.from_projection(OLD.read_bytes(),'c'*64,1,2)
   with self.assertRaises(ValueError):c.put(db,old,t+200)
 def test_stored_tamper_and_unknown_origin(self):
  self.init();e=self.entry();t=c.stamp(e['source_read_at']);self.assertEqual(c.put(self.db,e,t+100),'RECORDED_READ_ONLY')
  b=copy.deepcopy(e);b['content']['child_evidence']['resource_counters']['remaining_unobserved_events']=0;b['content_sha256']=c.digest(b['content'])
  body=json.dumps(b,sort_keys=True,separators=(',',':'),ensure_ascii=True)
  self.db.execute('UPDATE display_snapshots SET envelope=?,envelope_sha=?,content_sha=? WHERE revision=1',(body,c.digest(b),b['content_sha256']));self.db.commit()
  v=c.view(self.db,t+200);self.assertEqual(v['status'],'UNKNOWN');self.assertIsNone(v['snapshot'])
  self.db.execute("UPDATE display_binding SET origin='OTHER'");self.db.commit()
  self.assertEqual(c.view(self.db,t+200)['reason'],'ORIGIN_UNKNOWN')
  with self.assertRaises(ValueError):c.put(self.db,e,t+300)
  self.assertEqual(self.count(),1)
if __name__=='__main__':unittest.main(verbosity=2)

import copy, hashlib, json, pathlib, sqlite3, tempfile, unittest, os, subprocess, shutil, time
import sync_contract as c

FIXTURES=os.getenv('DF_FR_DISPLAY_FIXTURES')
def raw(i):
    if not FIXTURES: raise unittest.SkipTest('requires explicitly supplied existing projection fixture directory')
    f=pathlib.Path(FIXTURES)/f'{i}-owner-research-projection.json'
    return f.read_bytes()

class Contract(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.path=pathlib.Path(self.temp.name)/'local-test.sqlite'
        self.db=sqlite3.connect(self.path)
    def tearDown(self):
        self.db.close(); self.temp.cleanup()
    def initialize(self,origin='ARCHIVE_ONLY'):
        c.initialize(self.db,'a'*64,1,origin)
    def entry(self,i='evidence',revision=1):
        return c.from_projection(raw(i),'a'*64,1,revision)
    def count(self):return self.db.execute('SELECT COUNT(*) FROM display_snapshots').fetchone()[0]
    def put(self,e,delay=100):return c.put(self.db,e,c.stamp(e['source_read_at'])+delay)
    def test_archived_real_existing_projections(self):
        # Three distinct source DBs, never pretend they share lineage.
        for i,n in [('evidence',2),('experiment',1),('family',3)]:
            with sqlite3.connect(':memory:') as db:
                e=c.from_projection(raw(i),hashlib.sha256(i.encode()).hexdigest(),1,1)
                c.initialize(db,e['lineage'],1)
                t=c.stamp(e['source_read_at'])
                self.assertEqual(c.put(db,e,t+100),'RECORDED_READ_ONLY')
                v=c.view(db,t+200)
                self.assertEqual(v['status'],'ARCHIVED_OBSERVATION_NOT_CURRENT')
                self.assertEqual(len(v['snapshot']['content']['receipts']),n)
                self.assertEqual(v['source_read_ms'],t)
                self.assertEqual(v['received_ms'],t+100)
                self.assertEqual(v['displayed_ms'],t+200)
                self.assertEqual(c.view(db,t+999999)['status'],'ARCHIVED_OBSERVATION_NOT_CURRENT')
    def test_replay_does_not_refresh(self):
        self.initialize('LOCAL_FIXTURE_ONLY'); e=self.entry(); t=c.stamp(e['source_read_at'])
        self.assertEqual(self.put(e),'RECORDED_READ_ONLY')
        self.assertEqual(self.put(e,500),'ALREADY_RECORDED')
        self.assertEqual(c.view(self.db,t+800)['received_ms'],t+100)
        self.assertEqual(c.view(self.db,t+800)['status'],'RECENT_LOCAL_FIXTURE_NOT_LIVE')
        self.assertEqual(c.view(self.db,t+c.TTL_MS+1)['status'],'UNKNOWN')
        # Repacket same content with new revision, new claimed read time and new raw SHA.
        replay=copy.deepcopy(e); replay.update(revision=2,source_read_at='2026-12-27T06:11:05.188417Z',projection_sha256='b'*64)
        self.assertEqual(self.put(replay),'REPLAY_CONTENT_NO_CHANGE')
        self.assertEqual(self.count(),1)
    def test_lineage_epoch_and_version_rejected(self):
        self.initialize(); e=self.entry()
        for field,value in [('lineage','b'*64),('epoch',2),('source_pin','b'*64),('runtime_version','0.5.7')]:
            other=copy.deepcopy(e);other[field]=value
            with self.assertRaises(ValueError): self.put(other)
        self.assertEqual(self.count(),0)
    def test_gap_conflict_and_older_read(self):
        self.initialize(); a=self.entry(); self.assertEqual(self.put(a),'RECORDED_READ_ONLY')
        b=copy.deepcopy(a);b['projection_sha256']='b'*64
        self.assertEqual(self.put(b),'VERSION_CONFLICT_NO_CHANGE')
        b=copy.deepcopy(a);b['revision']=3;b['content']['domains']['overview']['pending']['value']=1;b['content_sha256']=c.digest(b['content'])
        self.assertEqual(self.put(b),'STALE_OR_GAP_NO_CHANGE')
        b['revision']=2
        self.assertEqual(self.put(b),'STALE_OR_GAP_NO_CHANGE')
        self.assertEqual(self.count(),1)
    def test_one_finite_changed_fixture_and_reopen(self):
        self.initialize('LOCAL_FIXTURE_ONLY');a=self.entry(); self.put(a)
        # Synthetic transition exclusively for transport test, not a claimed task state.
        b=copy.deepcopy(a);b.update(revision=2,source_read_at='2026-12-27T06:10:06.188417Z',projection_sha256='c'*64)
        b['content']['domains']['overview']['pending']['value']=1
        b['content_sha256']=c.digest(b['content'])
        self.assertEqual(self.put(b),'RECORDED_READ_ONLY');t=c.stamp(b['source_read_at'])
        self.db.close();self.db=sqlite3.connect(self.path)
        c.initialize(self.db,'a'*64,1,'LOCAL_FIXTURE_ONLY')
        self.assertEqual(c.view(self.db,t+500)['snapshot']['revision'],2)
        self.assertEqual(self.put(a,2000),'ALREADY_RECORDED')
        self.assertEqual(c.view(self.db,t+500)['received_ms'],t+100)
        self.assertEqual(self.count(),2)
        self.assertEqual(c.view(self.db,t+500,connected=False)['snapshot'],None)
        self.assertEqual(c.view(self.db,t+10)['reason'],'CLOCK_UNKNOWN')
        self.db.execute('UPDATE display_snapshots SET envelope_sha=? WHERE revision=2',('f'*64,));self.db.commit()
        self.assertEqual(c.view(self.db,t+500)['status'],'UNKNOWN')
    def test_errors_and_safe_schema(self):
        self.initialize(); e=self.entry()
        for mutate in (
            lambda z: z['content']['domains']['arena']['qualified'].update(value=1),
            lambda z: z['content']['domains']['market']['real-orders'].update(value=1),
            lambda z: z['content']['domains']['controls']['control-interface'].update(value='WRITE'),
            lambda z: z['content']['domains']['resources'].update(raw={'status':'OBSERVED_SCOPED','value':1}),
            lambda z: z['content']['receipts'][0].update(result_sha256='wrong'),
            lambda z: z['content']['receipts'][0].update(ura_asset_id=None),
        ):
            b=copy.deepcopy(e);mutate(b);b['content_sha256']=c.digest(b['content'])
            with self.assertRaises(ValueError): self.put(b)
        with self.assertRaises(ValueError): c.put(self.db,e,c.stamp(e['source_read_at'])-1)
        self.assertEqual(self.count(),0)
        self.db.close()
        self.assertEqual(c.view(self.db,1)['status'],'UNKNOWN')
        self.db=sqlite3.connect(self.path)
    def test_actual_local_runtime_no_research_execution(self):
        inputs=[os.getenv(k) for k in ('DF_FR_DISPLAY_CLI','DF_FR_DISPLAY_URA','DF_FR_DISPLAY_URA_PIN','DF_FR_DISPLAY_X01')]
        if not FIXTURES or not all(inputs): self.skipTest('requires explicitly supplied existing runtime, copied DB and source roots')
        cli,ura,pin,x01=inputs
        original=pathlib.Path(FIXTURES)/'evidence-projection-copy.sqlite'
        before=hashlib.sha256(original.read_bytes()).hexdigest()
        p=pathlib.Path(self.temp.name)/'producer-copy.sqlite';shutil.copyfile(original,p)
        self.initialize('LOCAL_FIXTURE_ONLY')
        def cmd(*a):
            r=subprocess.run([cli,*map(str,a)],capture_output=True,check=True)
            return r.stdout
        def view(rev):
            raw_bytes=cmd('runtime-status',p,'--ura-root',ura,'--ura-manifest-sha256',pin)
            return c.from_projection(raw_bytes,'a'*64,1,rev)
        a=view(1)
        self.assertEqual(c.put(self.db,a,int(time.time()*1000)),'RECORDED_READ_ONLY')
        a2=view(2)
        self.assertEqual(a2['content_sha256'],a['content_sha256'])
        self.assertEqual(c.put(self.db,a2,int(time.time()*1000)),'REPLAY_CONTENT_NO_CHANGE')
        key=json.loads(cmd('research-check-submit',p,x01,'X01a','display-sync-local-fixture'))['task_key']
        for rev,step in [(2,'UNCLAIMED'),(3,'CLAIMED'),(4,'FENCED')]:
            if step=='CLAIMED':cmd('worker-claim',p,key,'display-sync-local-fixture')
            if step=='FENCED':cmd('worker-fence-fixture',p,key,'display-sync-local-fixture',1)
            e=view(rev)
            r=next(x for x in e['content']['receipts'] if x['task_key']==key)
            self.assertEqual(r['state'],'PENDING')
            self.assertEqual(r['worker_state'],step)
            self.assertEqual(r['receipt_status'],'PENDING_NO_RECEIPT')
            self.assertIsNone(r['result_sha256'])
            self.assertEqual(c.put(self.db,e,int(time.time()*1000)),'RECORDED_READ_ONLY')
        self.assertEqual(self.count(),4)
        with sqlite3.connect(p.as_uri()+'?mode=ro',uri=True) as producer:
            self.assertEqual(producer.execute('SELECT COUNT(*) FROM receipts').fetchone(),(2,))
        self.assertEqual(hashlib.sha256(original.read_bytes()).hexdigest(),before)
    def test_cold_review_state_receipt_worker_matrix(self):
        self.initialize()
        base=self.entry('family')  # engineering-only rows have no URA links
        def envelope(overrides):
            b=copy.deepcopy(base)
            b['content']['receipts'][0].update(overrides)
            b['content_sha256']=c.digest(b['content'])
            return b
        pending={'state':'PENDING','receipt_status':'PENDING_NO_RECEIPT','result_sha256':None}
        invalid=[
          {'state':'RUNNING'},
          {'receipt_status':'PENDING_NO_RECEIPT','result_sha256':None},
          {'worker_state':'CLAIMED'}, {'worker_state':'FENCED'},
          {'generation':None}, {'worker_state':'UNCLAIMED','generation':None},
          {'worker_state':'COMPLETED_NO_WORKER_CLAIM','generation':1},
          {'worker_state':'UNKNOWN','generation':1},
          {'source_sha256':None},
          {'state':'PENDING'}, # verified receipt in pending
          pending, # COMMITTED claim in pending
          pending|{'worker_state':'CLAIMED','generation':None},
          pending|{'worker_state':'FENCED','generation':None},
          pending|{'worker_state':'UNCLAIMED','generation':1},
          pending|{'worker_state':'COMPLETED_NO_WORKER_CLAIM','generation':None},
        ]
        for overrides in invalid:
            with self.subTest(overrides=overrides):
                with self.assertRaises(ValueError):self.put(envelope(overrides))
        self.assertEqual(self.count(),0)
        # Confirm explicit absence/unknown combinations remain valid, not promoted.
        for overrides in (
          {'worker_state':'COMPLETED_NO_WORKER_CLAIM','generation':None},
          {'worker_state':'UNKNOWN','generation':None},
          pending|{'worker_state':'NOT_INITIALIZED','generation':None},
          pending|{'worker_state':'UNCLAIMED','generation':None},
          pending|{'worker_state':'CLAIMED','generation':1},
          pending|{'worker_state':'FENCED','generation':1},
        ):
            with self.subTest(valid=overrides):
                c.validate_content(envelope(overrides)['content'])
    def test_cold_review_projection_history_exact_correspondence(self):
        base=json.loads(raw('evidence'))
        for field,value in (
          ('task_key','f'*64),('spec_sha256','f'*64),('result_sha256','f'*64),
          ('state','PENDING'),('scope','OTHER'),('branch','A'),
          ('experiment_id','OTHER'),('run_id','OTHER'),
        ):
            with self.subTest(field=field):
                b=copy.deepcopy(base);b['task_history'][0][field]=value
                with self.assertRaises(ValueError):c.from_projection(json.dumps(b).encode(),'a'*64,1,1)
        b=copy.deepcopy(base);b['task_history'][0]=copy.deepcopy(b['task_history'][1])
        with self.assertRaises(ValueError):c.from_projection(json.dumps(b).encode(),'a'*64,1,1)
        b=copy.deepcopy(base);b['research_task_details'][0]=copy.deepcopy(b['research_task_details'][1])
        with self.assertRaises(ValueError):c.from_projection(json.dumps(b).encode(),'a'*64,1,1)
        # Ordering is irrelevant; identity match is by task_key.
        b=copy.deepcopy(base);b['task_history'].reverse()
        self.assertEqual(c.from_projection(json.dumps(b).encode(),'a'*64,1,1)['content_sha256'],self.entry()['content_sha256'])
    def test_cold_review_unknown_origin_fail_closed(self):
        self.initialize('LOCAL_FIXTURE_ONLY');e=self.entry();t=c.stamp(e['source_read_at'])
        self.assertEqual(self.put(e),'RECORDED_READ_ONLY')
        self.db.execute("UPDATE display_binding SET origin='OTHER'");self.db.commit()
        v=c.view(self.db,t+200)
        self.assertEqual((v['status'],v['reason'],v['snapshot']),('UNKNOWN','ORIGIN_UNKNOWN',None))
        with self.assertRaises(ValueError):self.put(e,300)
        self.assertEqual(self.count(),1)
        self.assertEqual(self.db.execute('SELECT received_ms FROM display_snapshots').fetchone(),(t+100,))
    def test_empty_and_untrusted_binding(self):
        self.initialize(); self.assertEqual(c.view(self.db,1)['reason'],'NOT_RECORDED')
        with self.assertRaises(ValueError):c.initialize(self.db,'a'*64,1,'LOCAL_FIXTURE_ONLY')
        self.assertEqual(self.count(),0)
if __name__=='__main__':unittest.main(verbosity=2)

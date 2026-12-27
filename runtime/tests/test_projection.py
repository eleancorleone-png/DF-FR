"""Fresh local synthetic runtime read-model integration. No deployed site."""
import hashlib,json,os,sqlite3,subprocess,tempfile,unittest
from pathlib import Path
from test_catalog import source,enc
ROOT=Path(__file__).resolve().parent.parent
CLI=os.environ['DF_FR_TEST_CLI']

def invoke(*args):return subprocess.run([CLI,*map(str,args)],capture_output=True,timeout=10)

def rows(v):return {r['key']:r for d in v['domains'].values() for r in d}

class Projection(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.db=Path(self.tmp.name)/'r.sqlite';self.ok('task-init',self.db)
    def ok(self,*a):
        r=invoke(*a);self.assertEqual(r.returncode,0,r.stderr);return json.loads(r.stdout)
    def denied(self,reason,*a):
        r=invoke(*a);self.assertEqual(r.returncode,2,r.stderr);self.assertEqual(r.stdout,b'');self.assertEqual(json.loads(r.stderr)['reason'],reason)
    def view(self,*a):return self.ok('runtime-status',self.db,*a)
    def setup_two(self):
        a=self.ok('task-submit',self.db,ROOT/'fixtures/alpha.json')['task_key'];b=self.ok('task-submit',self.db,ROOT/'fixtures/beta.json')['task_key'];return a,b
    def test_seven_domain_contract(self):
        v=self.view();self.assertEqual(set(v['domains']),{'overview','arena','market','research','resources','attention','controls'});self.assertEqual(v['runtime_version'],'0.5.2')
        for r in rows(v).values():self.assertIn(r['source'],v['sources']);self.assertEqual(v['sources'][r['source']]['read_at'],v['read_at'])
        self.assertEqual(rows(v)['claimed']['label'],'已领取合成任务');self.assertEqual(rows(v)['qualified']['status'],'NOT_ENABLED');self.assertEqual(rows(v)['control-interface']['status'],'READ_ONLY')
    def test_distinguish_not_initialized_zero(self):
        v=rows(self.view());self.assertEqual(v['bars']['status'],'NOT_INITIALIZED');self.assertIsNone(v['bars']['value']);self.ok('catalog-init',self.db);w=rows(self.view());self.assertEqual(w['bars']['value'],0);self.assertEqual(w['bars']['status'],'OBSERVED_SCOPED')
    def test_dynamic_task_counts_and_history(self):
        a,b=self.setup_two();v=rows(self.view());self.assertEqual((v['completed']['value'],v['pending']['value']),(0,2));self.ok('task-run',self.db,a);w=self.view();q=rows(w);self.assertEqual((q['completed']['value'],q['pending']['value']),(1,1));h={x['task_key']:x for x in w['task_history']};self.assertEqual(h[a]['state'],'COMPLETED');self.assertEqual(h[b]['state'],'PENDING');self.assertIsNone(h[b]['result_sha256']);self.assertNotIn('payload',h[a]);self.assertEqual(set(h[a]),{'task_key','experiment_id','run_id','branch','state','spec_sha256','result_sha256','scope'})
    def test_pagination(self):
        a,b=self.setup_two();x=self.view('--limit',1);self.assertEqual(len(x['task_history']),1);y=self.view('--limit',1,'--after',x['next_cursor']);self.assertEqual(len(y['task_history']),1);self.assertIsNone(y['next_cursor']);self.assertEqual({x['task_history'][0]['task_key'],y['task_history'][0]['task_key']},{a,b})
    def test_join_existing_surfaces(self):
        a,b=self.setup_two();self.ok('worker-init',self.db);self.ok('worker-claim',self.db,a,'fixture');self.ok('worker-run',self.db,a,'fixture',1);self.ok('worker-claim',self.db,b,'fixture-two');self.ok('registry-init',self.db);self.ok('registry-register',self.db,'rka',1,a,2,1,9);self.ok('registry-revoke',self.db,'rka',1,4,3);self.ok('catalog-init',self.db);p=Path(self.tmp.name)/'fixture.json';p.write_bytes(enc(source('one')));self.ok('catalog-ingest',self.db,p)
        v=rows(self.view());expected={'completed':1,'pending':1,'rka':1,'revocations':1,'bars':2,'observation-count':2,'source-count':1,'claimed':1,'committed':1,'fenced':0,'real-orders':0}
        for k,n in expected.items():self.assertEqual(v[k]['value'],n,k)
    def test_read_only_db_unchanged(self):
        a,b=self.setup_two();before=hashlib.sha256(self.db.read_bytes()).hexdigest();self.view();self.view();self.assertEqual(before,hashlib.sha256(self.db.read_bytes()).hexdigest())
    def test_bad_cursor_limit(self):
        self.denied('INVALID_CURSOR','runtime-status',self.db,'--after','x');self.denied('INVALID_PAGE_LIMIT','runtime-status',self.db,'--limit',101)
    def test_inconsistent_state_refused(self):
        a,b=self.setup_two()
        with sqlite3.connect(self.db) as d:d.execute("UPDATE tasks SET state='COMPLETED' WHERE task_key=?",(a,))
        self.denied('TASK_RECEIPT_CONFLICT','runtime-status',self.db)
    def test_partial_optional_table_flag(self):
        with sqlite3.connect(self.db) as d:d.execute('CREATE TABLE research_registry_meta(version INTEGER)')
        v=rows(self.view());self.assertEqual(v['registry-state']['value'],'INCONSISTENT');self.assertIsNone(v['rka']['value'])

if __name__=='__main__':unittest.main()

"""Program-driven bounded drain across separate actual adapter environments."""
import hashlib,json,os,sqlite3,subprocess,tempfile,unittest
from pathlib import Path
from test_catalog import source,enc
ROOT=Path(__file__).resolve().parent.parent;CORE=os.environ['DF_FR_CORE_CLI'];NATIVE=os.environ['DF_FR_TEST_CLI'];FAST=os.environ['DF_FR_FAST_CLI'];EPOCH=946684800000

def invoke(cli,*a):return subprocess.run([cli,*map(str,a)],capture_output=True,timeout=25)

class Batch(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.dir=Path(self.tmp.name);self.db=self.dir/'tasks.sqlite';self.ok('task-init',self.db);self.ok('worker-init',self.db)
    def ok(self,*a,cli=CORE):
        r=invoke(cli,*a);self.assertEqual(r.returncode,0,(r.stdout,r.stderr));return json.loads(r.stdout)
    def denied(self,reason,*a):
        r=invoke(CORE,*a);self.assertEqual(r.returncode,2,r.stderr);self.assertEqual(r.stdout,b'');self.assertEqual(json.loads(r.stderr)['reason'],reason)
    def counts(self):
        with sqlite3.connect(self.db) as d:return [d.execute('SELECT COUNT(*) FROM '+t).fetchone()[0] for t in ('tasks','receipts')]
    def test_mixed_worker_environments_program_driven(self):
        self.ok('catalog-init',self.db);p=self.dir/'src.json';p.write_bytes(enc(source('a',offset=EPOCH)));s=self.ok('catalog-ingest',self.db,p)['series'];keys={self.ok('task-submit',self.db,ROOT/'fixtures/alpha.json')['task_key'],self.ok('native-submit',self.db,'batch','native','A',s,(EPOCH+123000)*1000)['task_key'],self.ok('virtual-submit',self.db,'batch','virtual','A')['task_key'],self.ok('fast-submit',self.db,'batch','fast','B')['task_key']}
        r=self.ok('worker-batch',self.db,'core');self.assertEqual(r['attempted'],1);self.assertEqual(sum(x['status']=='BLOCKED_DEPENDENCY' for x in r['outcomes']),3);self.assertEqual(self.counts(),[4,1]);r=self.ok('worker-batch',self.db,'native',cli=NATIVE);self.assertEqual(r['attempted'],2);self.assertEqual(self.counts(),[4,3]);r=self.ok('worker-batch',self.db,'fast',cli=FAST);self.assertEqual(r['attempted'],1);self.assertEqual(self.counts(),[4,4]);r=self.ok('worker-batch',self.db,'core');self.assertEqual(r['attempted'],0);self.assertEqual(r['outcomes'],[])
        for k in keys:self.assertEqual(self.ok('task-status',self.db,k)['state'],'COMPLETED')
        h=self.ok('runtime-status',self.db)['task_history'];self.assertEqual({x['scope'] for x in h},{'SYNTHETIC_FIXTURE','SYNTHETIC_NATIVE_OBSERVATION','SYNTHETIC_VIRTUAL_CONTROL','SYNTHETIC_FAST_PROXY_CONTROL'})
    def test_batch_budget_and_no_reclaim(self):
        a=self.ok('task-submit',self.db,ROOT/'fixtures/alpha.json')['task_key'];b=self.ok('task-submit',self.db,ROOT/'fixtures/beta.json')['task_key'];self.ok('worker-claim',self.db,a,'prior');r=self.ok('worker-batch',self.db,'batch','--max-tasks',1);self.assertEqual(r['attempted'],1);self.assertEqual(self.ok('task-status',self.db,b)['state'],'COMPLETED');self.assertEqual(self.ok('worker-status',self.db,a)['claim']['worker_id'],'prior');self.assertEqual(self.counts(),[2,1]);self.assertEqual(self.ok('worker-batch',self.db,'batch')['attempted'],0)
    def test_blocked_prefix_cursor_reaches_eligible_suffix(self):
        keys=[self.ok('fast-submit',self.db,'blocked',f'row-{n}','A')['task_key'] for n in range(65)]
        # IDs are diagnostic task labels, not model or strategy candidates.
        spec=json.loads((ROOT/'fixtures/alpha.json').read_text());spec['experiment_id']='cursor-control';spec['branch']='A'
        for n in range(10000):
            spec['run_id']=f'row-{n}'
            k=hashlib.sha256(json.dumps([spec['experiment_id'],'A',spec['run_id']],sort_keys=True,separators=(',',':')).encode()).hexdigest()
            if k>max(keys):break
        else:self.fail('unable to construct deterministic label after blocked prefix')
        p=self.dir/'cursor.json';p.write_text(json.dumps(spec));target=self.ok('task-submit',self.db,p)['task_key'];self.assertEqual(target,k)
        first=self.ok('worker-batch',self.db,'cursor');self.assertEqual(first['attempted'],0);self.assertEqual(first['scanned'],64);self.assertIsNotNone(first['next_cursor'])
        second=self.ok('worker-batch',self.db,'cursor','--after',first['next_cursor']);self.assertEqual(second['attempted'],1);self.assertIsNone(second['next_cursor']);self.assertEqual(self.ok('task-status',self.db,target)['state'],'COMPLETED');self.assertEqual(self.counts(),[66,1])
    def test_budget(self):self.denied('INVALID_BATCH_BUDGET','worker-batch',self.db,'one','--max-tasks',0)
    def test_fenced_explicit_work_can_continue(self):
        k=self.ok('task-submit',self.db,ROOT/'fixtures/alpha.json')['task_key'];self.ok('worker-claim',self.db,k,'a');self.ok('worker-fence-fixture',self.db,k,'a',1);r=self.ok('worker-batch',self.db,'b');self.assertEqual(r['attempted'],1);self.assertEqual(self.ok('worker-status',self.db,k)['claim']['generation'],2);self.assertEqual(self.counts(),[1,1])

if __name__=='__main__':unittest.main()

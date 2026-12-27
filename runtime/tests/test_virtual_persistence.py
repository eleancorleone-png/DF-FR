"""New fixed synthetic FR032 control through shared worker and stdlib oracle."""
import json,os,sqlite3,subprocess,tempfile,unittest
from pathlib import Path
CLI=os.environ['DF_FR_TEST_CLI'];CORE=os.environ['DF_FR_CORE_CLI'];PYTHON=str(Path(CLI).with_name('python'))

def invoke(cli,*a):return subprocess.run([cli,*map(str,a)],capture_output=True,timeout=25)

class VirtualPersistence(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.dir=Path(self.tmp.name);self.db=self.dir/'tasks.sqlite';self.ok('task-init',self.db,cli=CORE);self.ok('worker-init',self.db,cli=CORE)
    def ok(self,*a,cli=CLI):
        r=invoke(cli,*a);self.assertEqual(r.returncode,0,(r.stdout,r.stderr));return json.loads(r.stdout)
    def denied(self,reason,*a,cli=CORE):
        r=invoke(cli,*a);self.assertEqual(r.returncode,2,(r.stdout,r.stderr));self.assertEqual(r.stdout,b'');self.assertEqual(json.loads(r.stderr)['reason'],reason)
    def submit(self):return self.ok('virtual-submit',self.db,'W2-5','native-control','A',cli=CORE)['task_key']
    def claim(self,k,w='fixture'):return self.ok('worker-claim',self.db,k,w,cli=CORE)['generation']
    def counts(self):
        with sqlite3.connect(self.db) as d:return [d.execute('SELECT COUNT(*) FROM '+t).fetchone()[0] for t in ('tasks','receipts')]
    def test_actual_virtual_control_commit_core_replay(self):
        k=self.submit();self.denied('NATIVE_WORKER_REQUIRED','task-run',self.db,k);g=self.claim(k);a=self.ok('worker-run',self.db,k,'fixture',g);b=self.ok('worker-run',self.db,k,'fixture',g,cli=CORE);self.assertEqual(a['status'],'COMMITTED');self.assertEqual(b['status'],'REPLAY');self.assertEqual(a['receipt'],b['receipt']);r=a['receipt']['result'];self.assertEqual(len(r['oracle']),120);self.assertEqual(r['metrics']['submitted_orders'],10);self.assertEqual(r['metrics']['fill_count'],8);self.assertEqual(a['receipt']['real_orders'],0);self.assertEqual(self.counts(),[1,1]);self.assertEqual(self.ok('task-status',self.db,k,cli=CORE)['receipt'],a['receipt']);self.assertEqual(self.ok('virtual-submit',self.db,'W2-5','native-control','A',cli=CORE)['status'],'ALREADY_ADMITTED')
    def test_generic_paths_refused(self):
        k=self.submit();
        with sqlite3.connect(self.db) as d:raw=d.execute('SELECT payload FROM tasks WHERE task_key=?',(k,)).fetchone()[0]
        p=self.dir/'payload.json';p.write_bytes(raw)
        self.denied('VIRTUAL_FIXED_CAPTURE_REQUIRED','task-submit',self.db,p)
        for action in ('validate','plan','run'):self.denied('VIRTUAL_FIXED_CAPTURE_REQUIRED',action,p)
    def test_no_native_no_commit(self):
        k=self.submit();g=self.claim(k);self.denied('NATIVE_DEPENDENCY_NOT_INSTALLED','worker-run',self.db,k,'fixture',g);self.assertEqual(self.counts(),[1,0]);self.ok('worker-fence-fixture',self.db,k,'fixture',g,cli=CORE);g2=self.claim(k,'native2');self.ok('worker-run',self.db,k,'native2',g2);self.assertEqual(self.counts(),[1,1])
    def test_rehashed_wrong_ledger(self):
        k=self.submit();g=self.claim(k);code='''from df_fr_runtime.worker import compute,commit,WorkerError
from df_fr_runtime.contract import digest
import sys
p,k,w,g=sys.argv[1:];g=int(g);r=compute(p,k,w,g);r['result']['rows']['cash']='12345';r['result_sha256']=digest(r['result'])
try:commit(p,k,w,g,r);print('UNEXPECTED')
except WorkerError as e:print(str(e))
''';p=subprocess.run([PYTHON,'-c',code,str(self.db),k,'fixture',str(g)],capture_output=True,timeout=20);self.assertEqual(p.stdout.strip(),b'RESULT_ORACLE_MISMATCH',p.stderr);self.assertEqual(self.counts(),[1,0])
    def test_registry_projection_snapshot(self):
        k=self.submit();g=self.claim(k);self.ok('worker-run',self.db,k,'fixture',g);self.ok('registry-init',self.db,cli=CORE);r=self.ok('registry-register',self.db,'virtual-control-rka',1,k,2,1,5,cli=CORE);self.assertEqual(r['asset']['qualification'],'RESEARCH_ONLY');self.assertEqual(self.ok('registry-match',self.db,'virtual-control-rka',1,3,'esa',cli=CORE)['status'],'REFUSED_NO_EXECUTABLE_ESA');v=self.ok('runtime-status',self.db,cli=CORE);self.assertEqual(v['task_history'][0]['scope'],'SYNTHETIC_VIRTUAL_CONTROL');bundle=self.dir/'bundle';copy=self.dir/'copy.sqlite';self.ok('snapshot-create',self.db,bundle,cli=CORE);self.ok('snapshot-restore',bundle,copy,cli=CORE);self.assertEqual(self.ok('task-status',copy,k,cli=CORE)['state'],'COMPLETED');self.denied('SNAPSHOT_READ_ONLY','worker-claim',copy,k,'new')
    def test_stale_generation(self):
        k=self.submit();g=self.claim(k);code='''from df_fr_runtime.worker import compute,commit,WorkerError
import sys
p,k,w,g=sys.argv[1:];g=int(g);r=compute(p,k,w,g);print('READY',flush=True);sys.stdin.readline()
try:commit(p,k,w,g,r);print('UNEXPECTED',flush=True)
except WorkerError as e:print(str(e),flush=True)
''';p=subprocess.Popen([PYTHON,'-u','-c',code,str(self.db),k,'fixture',str(g)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
        try:
            self.assertEqual(p.stdout.readline().strip(),'READY');self.ok('worker-fence-fixture',self.db,k,'fixture',g,cli=CORE);g2=self.claim(k,'other');self.ok('worker-run',self.db,k,'other',g2);rest,err=p.communicate('\n',timeout=10);self.assertEqual(rest.strip(),'CLAIM_NOT_CURRENT',err);self.assertEqual(self.counts(),[1,1])
        finally:
            if p.poll() is None:p.kill();p.communicate()

if __name__=='__main__':unittest.main()

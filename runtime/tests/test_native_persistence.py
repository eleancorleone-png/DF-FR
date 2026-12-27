"""Actual native observation persistent worker integration, fresh synthetic catalog."""
import json,os,sqlite3,subprocess,tempfile,unittest
from pathlib import Path
from test_catalog import source,enc,dig
ROOT=Path(__file__).resolve().parent.parent
CLI=os.environ['DF_FR_TEST_CLI'];PYTHON=str(Path(CLI).with_name('python'));CORE=os.environ['DF_FR_CORE_CLI'];EPOCH=946684800000

def invoke(cli,*a):return subprocess.run([cli,*map(str,a)],capture_output=True,timeout=20)

class NativePersistence(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.dir=Path(self.tmp.name);self.db=self.dir/'catalog.sqlite';self.ok('task-init',self.db);self.ok('catalog-init',self.db);self.ok('worker-init',self.db);self.s=self.ingest(source('a',offset=EPOCH));self.decision=(EPOCH+123000)*1000
    def ok(self,*a,cli=CLI):
        r=invoke(cli,*a);self.assertEqual(r.returncode,0,(r.stdout,r.stderr));return json.loads(r.stdout)
    def denied(self,reason,*a,cli=CLI):
        r=invoke(cli,*a);self.assertEqual(r.returncode,2,(r.stdout,r.stderr));self.assertEqual(r.stdout,b'');self.assertEqual(json.loads(r.stderr)['reason'],reason)
    def ingest(self,o):
        p=self.dir/'source.json';p.write_bytes(enc(o));return self.ok('catalog-ingest',self.db,p)['series']
    def submit(self,run='r1'):return self.ok('native-submit',self.db,'w2-3',run,'A',self.s,self.decision)['task_key']
    def claim(self,k,w='native'):return self.ok('worker-claim',self.db,k,w)['generation']
    def counts(self):
        with sqlite3.connect(self.db) as d:return [d.execute('SELECT COUNT(*) FROM '+t).fetchone()[0] for t in ('tasks','receipts')]
    def test_native_persistent_commit_and_replay(self):
        k=self.submit();self.denied('NATIVE_WORKER_REQUIRED','task-run',self.db,k);g=self.claim(k);a=self.ok('worker-run',self.db,k,'native',g);b=self.ok('worker-run',self.db,k,'native',g,cli=CORE)
        self.assertEqual(a['status'],'COMMITTED');self.assertEqual(b['status'],'REPLAY');self.assertEqual(a['receipt'],b['receipt']);self.assertEqual(a['receipt']['result']['callback_count'],2);self.assertEqual(a['receipt']['result']['orders'],0);self.assertEqual(self.counts(),[1,1]);self.assertEqual(self.ok('task-status',self.db,k,cli=CORE)['receipt'],a['receipt'])
    def test_frozen_source_append_no_hindsight(self):
        k=self.submit();self.ingest(source('new','us',offset=EPOCH));self.denied('TASK_SPEC_CONFLICT','native-submit',self.db,'w2-3','r1','A',self.s,self.decision)
        g=self.claim(k);r=self.ok('worker-run',self.db,k,'native',g);self.assertEqual(len(r['receipt']['result']['available_source_refs'][0]),1);self.assertEqual(r['receipt']['result']['available_source_refs'][0][0]['source_id'],'a');self.assertIn('source_sha256',r['receipt']['result']['available_source_refs'][0][0])
        direct=self.ok('native-observe',self.db,self.s,self.decision);self.assertEqual(len(direct['available_source_refs'][0]),2)
    def test_missing_native_no_commit(self):
        k=self.submit();g=self.claim(k);self.denied('NATIVE_DEPENDENCY_NOT_INSTALLED','worker-run',self.db,k,'native',g,cli=CORE);self.assertEqual(self.counts(),[1,0]);self.assertEqual(self.ok('worker-status',self.db,k)['claim']['state'],'CLAIMED');self.ok('worker-fence-fixture',self.db,k,'native',g);g2=self.claim(k,'native2');self.ok('worker-run',self.db,k,'native2',g2);self.assertEqual(self.counts(),[1,1])
    def test_old_fixture_and_native_registry_projection_snapshot(self):
        i=self.ok('task-submit',self.db,ROOT/'fixtures/alpha.json',cli=CORE)['task_key'];x=self.ok('task-run',self.db,i,cli=CORE);self.assertEqual(x['receipt']['result']['fixture_sum'],13)
        k=self.submit();g=self.claim(k);self.ok('worker-run',self.db,k,'native',g);self.ok('registry-init',self.db,cli=CORE);r=self.ok('registry-register',self.db,'native-rka',1,k,2,1,5,cli=CORE);self.assertEqual(r['asset']['qualification'],'RESEARCH_ONLY');self.assertEqual(self.ok('registry-match',self.db,'native-rka',1,3,'esa',cli=CORE)['status'],'REFUSED_NO_EXECUTABLE_ESA');v=self.ok('runtime-status',self.db,cli=CORE);h={x['task_key']:x['scope'] for x in v['task_history']};self.assertEqual(h[i],'SYNTHETIC_FIXTURE');self.assertEqual(h[k],'SYNTHETIC_NATIVE_OBSERVATION')
        bundle=self.dir/'copy';dest=self.dir/'verify.sqlite';self.ok('snapshot-create',self.db,bundle,cli=CORE);self.ok('snapshot-restore',bundle,dest,cli=CORE);self.assertEqual(self.ok('task-status',dest,k,cli=CORE)['state'],'COMPLETED');self.denied('SNAPSHOT_READ_ONLY','worker-claim',dest,k,'new',cli=CORE)
    def test_fabricated_config_refused_generic_entry(self):
        k=self.submit()
        with sqlite3.connect(self.db) as d:payload=d.execute('SELECT payload FROM tasks WHERE task_key=?',(k,)).fetchone()[0]
        p=self.dir/'copy.json';p.write_bytes(payload);self.denied('NATIVE_CATALOG_CAPTURE_REQUIRED','task-submit',self.db,p,cli=CORE)
        for action in ('validate','plan','run'):
            self.denied('NATIVE_CATALOG_CAPTURE_REQUIRED',action,p,cli=CORE)
    def test_rehashed_nonzero_execution_rejected(self):
        k=self.submit();g=self.claim(k);code='''from df_fr_runtime.worker import compute,commit,WorkerError
from df_fr_runtime.contract import digest
import sys
p,k,w,g=sys.argv[1:];g=int(g);r=compute(p,k,w,g);r['result']['orders']=1;r['result_sha256']=digest(r['result'])
try:commit(p,k,w,g,r);print('UNEXPECTED')
except WorkerError as e:print(str(e))
'''
        p=subprocess.run([PYTHON,'-c',code,str(self.db),k,'native',str(g)],capture_output=True,timeout=20);self.assertEqual(p.stdout.strip(),b'RESULT_ORACLE_MISMATCH',p.stderr);self.assertEqual(self.counts(),[1,0])
    def test_stale_native_result_fenced(self):
        k=self.submit();g=self.claim(k);code='''from df_fr_runtime.worker import compute,commit,WorkerError
import sys
p,k,w,g=sys.argv[1:];g=int(g);r=compute(p,k,w,g);print('READY',flush=True);sys.stdin.readline()
try:commit(p,k,w,g,r);print('UNEXPECTED',flush=True)
except WorkerError as e:print(str(e),flush=True)
'''
        p=subprocess.Popen([PYTHON,'-u','-c',code,str(self.db),k,'native',str(g)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
        try:
            self.assertEqual(p.stdout.readline().strip(),'READY');self.ok('worker-fence-fixture',self.db,k,'native',g,cli=CORE);g2=self.claim(k,'other');self.ok('worker-run',self.db,k,'other',g2);rest,err=p.communicate('\n',timeout=8);self.assertEqual(rest.strip(),'CLAIM_NOT_CURRENT',err);self.assertEqual(self.counts(),[1,1])
        finally:
            if p.poll() is None:p.kill();p.communicate()
    def test_future_only_admission_refused(self):
        self.denied('NATIVE_ROW_LIMIT','native-submit',self.db,'w2-3','future','A',self.s,(EPOCH+61000)*1000);self.assertEqual(self.counts(),[0,0])

if __name__=='__main__':unittest.main()

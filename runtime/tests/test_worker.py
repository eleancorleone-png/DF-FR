"""New same-host pure-fixture claim/fence controls, never external effects."""
from concurrent.futures import ThreadPoolExecutor
import json,os,sqlite3,subprocess,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
CLI=os.environ['DF_FR_TEST_CLI'];PYTHON=str(Path(CLI).with_name('python'))

def invoke(*args):return subprocess.run([CLI,*map(str,args)],capture_output=True,timeout=10)

class Worker(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.db=Path(self.tmp.name)/'tasks.sqlite';self.ok('task-init',self.db);self.ok('worker-init',self.db)
        self.a=self.ok('task-submit',self.db,ROOT/'fixtures/alpha.json')['task_key'];self.b=self.ok('task-submit',self.db,ROOT/'fixtures/beta.json')['task_key']
    def ok(self,*args):
        r=invoke(*args);self.assertEqual(r.returncode,0,r.stderr);return json.loads(r.stdout)
    def denied(self,reason,*args):
        r=invoke(*args);self.assertEqual(r.returncode,2,r.stderr);self.assertEqual(r.stdout,b'');self.assertEqual(json.loads(r.stderr)['reason'],reason)
    def claim(self,key,worker):return self.ok('worker-claim',self.db,key,worker)['generation']
    def state(self,key):return self.ok('worker-status',self.db,key)
    def count(self):
        with sqlite3.connect(self.db) as conn:return conn.execute('SELECT COUNT(*) FROM receipts').fetchone()[0]
    def test_reopen_and_ack_replay(self):
        g=self.claim(self.a,'workerA');self.assertEqual(g,1);self.assertEqual(self.state(self.a)['claim']['state'],'CLAIMED')
        x=self.ok('worker-run',self.db,self.a,'workerA',g);y=self.ok('worker-run',self.db,self.a,'workerA',g)
        self.assertEqual(x['status'],'COMMITTED');self.assertEqual(y['status'],'REPLAY');self.assertEqual(x['receipt'],y['receipt']);self.assertEqual(x['receipt'],self.ok('run',ROOT/'fixtures/alpha.json'));self.assertEqual(self.count(),1)
    def test_concurrent_claim(self):
        with ThreadPoolExecutor(max_workers=2) as pool: rs=list(pool.map(lambda w:invoke('worker-claim',self.db,self.a,w),['one','two']))
        self.assertEqual(sorted(r.returncode for r in rs),[0,2]);self.assertEqual(json.loads([r for r in rs if r.returncode==2][0].stderr)['reason'],'TASK_ALREADY_CLAIMED');self.assertEqual(self.count(),0)
    def test_no_direct_bypass(self):
        g=self.claim(self.a,'one');self.denied('TASK_MANAGED_BY_WORKER','task-run',self.db,self.a)
        self.ok('worker-fence-fixture',self.db,self.a,'one',g);self.denied('TASK_MANAGED_BY_WORKER','task-run',self.db,self.a)
        self.assertEqual(self.count(),0)
    def test_no_automatic_reclaim(self):
        self.claim(self.a,'one');self.denied('TASK_ALREADY_CLAIMED','worker-claim',self.db,self.a,'two')
        self.assertEqual(self.state(self.a)['task_state'],'PENDING')
    def test_wrong_worker_and_generation(self):
        g=self.claim(self.a,'one');self.denied('CLAIM_NOT_CURRENT','worker-run',self.db,self.a,'two',g);self.denied('CLAIM_NOT_CURRENT','worker-run',self.db,self.a,'one',g+1);self.assertEqual(self.count(),0)
    def test_process_exits_after_claim_then_explicit_pure_recovery(self):
        code='import os,sys;from df_fr_runtime.worker import claim;claim(sys.argv[1],sys.argv[2],"child");os._exit(88)'
        p=subprocess.run([PYTHON,'-c',code,str(self.db),self.a],timeout=5);self.assertEqual(p.returncode,88)
        self.assertEqual(self.state(self.a)['claim']['state'],'CLAIMED');self.denied('TASK_ALREADY_CLAIMED','worker-claim',self.db,self.a,'new')
        self.ok('worker-fence-fixture',self.db,self.a,'child',1);g=self.claim(self.a,'new');self.assertEqual(g,2)
        self.ok('worker-run',self.db,self.a,'new',g);self.assertEqual(self.count(),1)
    def test_inflight_sibling_and_stale_result(self):
        ga=self.claim(self.a,'one');gb=self.claim(self.b,'two')
        code='''from df_fr_runtime.worker import compute,commit,WorkerError
import sys,json
p,k,w,g=sys.argv[1:];g=int(g)
r=compute(p,k,w,g);print('READY',flush=True);sys.stdin.readline()
try:commit(p,k,w,g,r);print('UNEXPECTED',flush=True)
except WorkerError as e:print(str(e),flush=True)
'''
        p=subprocess.Popen([PYTHON,'-u','-c',code,str(self.db),self.a,'one',str(ga)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
        try:
            self.assertEqual(p.stdout.readline().strip(),'READY')
            self.assertEqual(self.ok('worker-run',self.db,self.b,'two',gb)['status'],'COMMITTED')
            self.ok('worker-fence-fixture',self.db,self.a,'one',ga);g2=self.claim(self.a,'three');self.assertEqual(g2,2)
            self.ok('worker-run',self.db,self.a,'three',g2)
            rest,err=p.communicate('\n',timeout=5);self.assertEqual(rest.strip(),'CLAIM_NOT_CURRENT',err)
            self.assertEqual(self.count(),2)
        finally:
            if p.poll() is None:p.kill();p.communicate()
    def test_coherent_wrong_result(self):
        g=self.claim(self.a,'one');code='''from df_fr_runtime.worker import compute,commit,WorkerError
from df_fr_runtime.contract import digest
import sys
p,k,w,g=sys.argv[1:];g=int(g);r=compute(p,k,w,g);r['result']['fixture_sum']+=1;r['result_sha256']=digest(r['result'])
try:commit(p,k,w,g,r);print('UNEXPECTED')
except WorkerError as e:print(str(e))
'''
        p=subprocess.run([PYTHON,'-c',code,str(self.db),self.a,'one',str(g)],capture_output=True,timeout=5);self.assertEqual(p.stdout.strip(),b'RESULT_ORACLE_MISMATCH');self.assertEqual(self.count(),0)
    def test_registered_evidence_from_worker_receipt(self):
        g=self.claim(self.a,'one');self.ok('worker-run',self.db,self.a,'one',g);self.ok('registry-init',self.db)
        r=self.ok('registry-register',self.db,'worker-fixture',1,self.a,1,0,5);self.assertEqual(r['status'],'REGISTERED_RESEARCH_ONLY');self.assertEqual(self.ok('registry-match',self.db,'worker-fixture',1,1,'esa')['status'],'REFUSED_NO_EXECUTABLE_ESA')
    def test_direct_completed_no_new_claim(self):
        self.ok('task-run',self.db,self.a);r=self.ok('worker-claim',self.db,self.a,'one');self.assertEqual(r['status'],'ALREADY_COMPLETED');self.assertEqual(self.count(),1)

if __name__=='__main__':unittest.main()

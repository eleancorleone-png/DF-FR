"""New fixed fast price proxy control; no strategy search or real data."""
import json,os,sqlite3,subprocess,tempfile,unittest
from pathlib import Path
CLI=os.environ['DF_FR_FAST_CLI'];CORE=os.environ['DF_FR_CORE_CLI'];PYTHON=str(Path(CLI).with_name('python'))

def invoke(cli,*a):return subprocess.run([cli,*map(str,a)],capture_output=True,timeout=15)

class Fast(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.db=Path(self.tmp.name)/'tasks.sqlite';self.ok('task-init',self.db,cli=CORE);self.ok('worker-init',self.db,cli=CORE)
    def ok(self,*a,cli=CLI):
        r=invoke(cli,*a);self.assertEqual(r.returncode,0,(r.stdout,r.stderr));return json.loads(r.stdout)
    def denied(self,reason,*a,cli=CORE):
        r=invoke(cli,*a);self.assertEqual(r.returncode,2,(r.stdout,r.stderr));self.assertEqual(r.stdout,b'');self.assertEqual(json.loads(r.stderr)['reason'],reason)
    def submit(self):return self.ok('fast-submit',self.db,'W2-6','proxy','A',cli=CORE)['task_key']
    def claim(self,k):return self.ok('worker-claim',self.db,k,'fast-worker',cli=CORE)['generation']
    def count(self):
        with sqlite3.connect(self.db) as d:return d.execute('SELECT COUNT(*) FROM receipts').fetchone()[0]
    def test_actual_proxy_and_repeat(self):
        a=self.ok('fast-proxy-control');b=self.ok('fast-proxy-control');self.assertEqual(a,b);self.assertEqual(a['rows'],360);self.assertEqual(a['funding_events'],3);self.assertEqual(a['actual']['virtual_proxy_order_counts'],[5,5]);self.assertLess(a['max_absolute_numeric_error'],1e-9);self.assertEqual(a['real_orders'],0);self.assertEqual(a['actual_fills'],'NOT_APPLICABLE');self.assertFalse(a['new_strategy_search'])
    def test_persist_and_core_replay(self):
        k=self.submit();self.denied('FAST_WORKER_REQUIRED','task-run',self.db,k);g=self.claim(k);a=self.ok('worker-run',self.db,k,'fast-worker',g);b=self.ok('worker-run',self.db,k,'fast-worker',g,cli=CORE);self.assertEqual(a['status'],'COMMITTED');self.assertEqual(b['status'],'REPLAY');self.assertEqual(a['receipt'],b['receipt']);self.assertEqual(a['receipt']['result'],self.ok('fast-proxy-control'));self.assertEqual(self.count(),1);v=self.ok('runtime-status',self.db,cli=CORE);self.assertEqual(v['task_history'][0]['scope'],'SYNTHETIC_FAST_PROXY_CONTROL')
    def test_generic_refusal(self):
        k=self.submit();
        with sqlite3.connect(self.db) as d:s=d.execute('SELECT payload FROM tasks WHERE task_key=?',(k,)).fetchone()[0]
        p=Path(self.tmp.name)/'payload.json';p.write_bytes(s);self.denied('FAST_FIXED_CAPTURE_REQUIRED','task-submit',self.db,p)
        for action in ('validate','plan','run'):self.denied('FAST_FIXED_CAPTURE_REQUIRED',action,p)
    def test_missing_dependency_no_commit(self):
        k=self.submit();g=self.claim(k);self.denied('FAST_DEPENDENCY_NOT_INSTALLED','worker-run',self.db,k,'fast-worker',g);self.assertEqual(self.count(),0);self.denied('FAST_DEPENDENCY_NOT_INSTALLED','fast-proxy-control')
    def test_rehashed_wrong_result(self):
        k=self.submit();g=self.claim(k);code='''from df_fr_runtime.worker import compute,commit,WorkerError
from df_fr_runtime.contract import digest
import sys
p,k,g=sys.argv[1:];g=int(g);r=compute(p,k,'fast-worker',g);r['result']['actual']['cash_final'][0]+=1;r['result_sha256']=digest(r['result'])
try:commit(p,k,'fast-worker',g,r);print('UNEXPECTED')
except WorkerError as e:print(str(e))
''';r=subprocess.run([PYTHON,'-c',code,str(self.db),k,str(g)],capture_output=True,timeout=15);self.assertEqual(r.stdout.strip(),b'RESULT_ORACLE_MISMATCH',r.stderr);self.assertEqual(self.count(),0)

if __name__=='__main__':unittest.main()

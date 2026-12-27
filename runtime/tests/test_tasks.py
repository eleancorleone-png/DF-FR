"""Fresh W1 fixture controls only, never historical datasets or orders."""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import tempfile
import unittest

ROOT=Path(__file__).resolve().parent.parent
CLI=os.environ['DF_FR_TEST_CLI']
PYTHON=str(Path(CLI).with_name('python'))

def invoke(*args):
    return subprocess.run([CLI,*map(str,args)],capture_output=True,timeout=10)

class Store(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.db=Path(self.tmp.name)/'store.sqlite'
        r=invoke('task-init',self.db);self.assertEqual(r.returncode,0,r.stderr)
        self.alpha=ROOT/'fixtures/alpha.json';self.beta=ROOT/'fixtures/beta.json'
    def ok(self,*a):
        r=invoke(*a);self.assertEqual(r.returncode,0,r.stderr);return json.loads(r.stdout)
    def refused(self,reason,*a):
        r=invoke(*a);self.assertEqual(r.returncode,2,r.stderr);self.assertEqual(r.stdout,b'');self.assertEqual(json.loads(r.stderr)['reason'],reason)
    def admit(self,p): return self.ok('task-submit',self.db,p)['task_key']
    def counts(self):
        with sqlite3.connect(self.db) as d:
            self.assertEqual(d.execute('PRAGMA quick_check').fetchall(),[('ok',)])
            return tuple(d.execute('SELECT COUNT(*) FROM '+t).fetchone()[0] for t in ('tasks','receipts'))
    def test_persist_and_replay(self):
        key=self.admit(self.alpha)
        self.assertEqual(self.ok('task-status',self.db,key)['state'],'PENDING')
        r=self.ok('task-run',self.db,key);self.assertEqual(r['status'],'COMMITTED')
        direct=self.ok('run',self.alpha);self.assertEqual(direct,r['receipt'])
        self.assertEqual(self.ok('task-run',self.db,key),{'status':'REPLAY','task_key':key,'receipt':direct,'real_orders':0})
        self.assertEqual(self.ok('task-status',self.db,key)['receipt'],direct)
        self.assertEqual(self.counts(),(1,1))
    def test_admission_idempotent_conflict(self):
        self.admit(self.alpha)
        self.assertEqual(self.ok('task-submit',self.db,self.alpha)['status'],'ALREADY_ADMITTED')
        spec=json.loads(self.alpha.read_text());spec['seed']+=1
        p=Path(self.tmp.name)/'conflict.json';p.write_text(json.dumps(spec))
        self.refused('TASK_SPEC_CONFLICT','task-submit',self.db,p)
        self.assertEqual(self.counts(),(1,0))
    def test_init_no_overwrite(self):
        key=self.admit(self.alpha);self.ok('task-run',self.db,key)
        before=hashlib.sha256(self.db.read_bytes()).hexdigest()
        self.refused('DATABASE_EXISTS','task-init',self.db)
        self.assertEqual(before,hashlib.sha256(self.db.read_bytes()).hexdigest())
    def test_unknown_store(self):
        p=Path(self.tmp.name)/'absent.sqlite'
        self.refused('DATABASE_UNAVAILABLE','task-status',p,'x');self.assertFalse(p.exists())
        p.write_bytes(b'');self.refused('DATABASE_IDENTITY_MISMATCH','task-status',p,'x')
    def test_refused_config_never_admitted(self):
        spec=json.loads(self.alpha.read_text());spec['scope']='real_market'
        p=Path(self.tmp.name)/'bad.json';p.write_text(json.dumps(spec))
        self.refused('SCOPE_NOT_ENABLED','task-submit',self.db,p)
        self.assertEqual(self.counts(),(0,0))
    def test_missing_task(self): self.refused('TASK_NOT_FOUND','task-run',self.db,'missing')
    def test_concurrent_same_task(self):
        key=self.admit(self.alpha)
        with ThreadPoolExecutor(max_workers=2) as pool:
            rows=list(pool.map(lambda _:self.ok('task-run',self.db,key),range(2)))
        self.assertEqual(sorted(x['status'] for x in rows),['COMMITTED','REPLAY'])
        self.assertEqual(rows[0]['receipt'],rows[1]['receipt']);self.assertEqual(self.counts(),(1,1))
    def test_two_branches_distinct(self):
        a=self.admit(self.alpha);b=self.admit(self.beta);self.assertNotEqual(a,b)
        self.ok('task-run',self.db,b);self.assertEqual(self.ok('task-status',self.db,a)['state'],'PENDING')
        self.ok('task-run',self.db,a);self.assertEqual(self.counts(),(2,2))
    def _crash(self,key,phase):
        code='''import os,sys
from df_fr_runtime.task_store import execute
execute(sys.argv[1],sys.argv[2],_test_hook=lambda p:os._exit(76 if p=='before_commit' else 77) if p==sys.argv[3] else None)
'''
        return subprocess.run([PYTHON,'-c',code,str(self.db),key,phase],capture_output=True,timeout=5)
    def test_child_crash_before_commit(self):
        a=self.admit(self.alpha);b=self.admit(self.beta)
        p=self._crash(a,'before_commit');self.assertEqual(p.returncode,76,p.stderr)
        self.assertEqual(self.ok('task-status',self.db,a)['state'],'PENDING');self.assertEqual(self.counts(),(2,0))
        self.ok('task-run',self.db,b);self.assertEqual(self.ok('task-run',self.db,a)['status'],'COMMITTED')
        self.assertEqual(self.counts(),(2,2))
    def test_child_crash_after_commit(self):
        a=self.admit(self.alpha);p=self._crash(a,'after_commit');self.assertEqual(p.returncode,77,p.stderr)
        self.assertEqual(self.ok('task-status',self.db,a)['state'],'COMPLETED')
        self.assertEqual(self.ok('task-run',self.db,a)['status'],'REPLAY');self.assertEqual(self.counts(),(1,1))
    def test_corrupt_spec_refused(self):
        key=self.admit(self.alpha)
        with sqlite3.connect(self.db) as d:d.execute('UPDATE tasks SET spec_sha=? WHERE task_key=?',('0'*64,key))
        self.refused('STORED_SPEC_MISMATCH','task-run',self.db,key)
        self.assertEqual(self.counts(),(1,0))
    def test_corrupt_receipt_refused(self):
        key=self.admit(self.alpha);self.ok('task-run',self.db,key)
        with sqlite3.connect(self.db) as d:d.execute('UPDATE receipts SET result_sha=? WHERE task_key=?',('0'*64,key))
        self.refused('RECEIPT_MISMATCH','task-run',self.db,key)
        self.assertEqual(self.counts(),(1,1))
    def test_coherent_wrong_fixture_receipt_refused(self):
        key=self.admit(self.alpha);self.ok('task-run',self.db,key)
        def enc(x): return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode('ascii')
        with sqlite3.connect(self.db) as d:
            r=json.loads(d.execute('SELECT result FROM receipts WHERE task_key=?',(key,)).fetchone()[0])
            r['result']['fixture_sum']+=1
            r['result_sha256']=hashlib.sha256(enc(r['result'])).hexdigest()
            d.execute('UPDATE receipts SET result=?,result_sha=? WHERE task_key=?',(enc(r),hashlib.sha256(enc(r)).hexdigest(),key))
        self.refused('RECEIPT_ORACLE_MISMATCH','task-run',self.db,key)
        self.assertEqual(self.counts(),(1,1))
    def test_duplicate_initializers(self):
        p=Path(self.tmp.name)/'other.sqlite'
        with ThreadPoolExecutor(max_workers=2) as pool: rows=list(pool.map(lambda _:invoke('task-init',p),range(2)))
        self.assertEqual(sorted(x.returncode for x in rows),[0,2]);self.assertEqual(json.loads([x for x in rows if x.returncode==2][0].stderr)['reason'],'DATABASE_EXISTS')

if __name__=='__main__': unittest.main()

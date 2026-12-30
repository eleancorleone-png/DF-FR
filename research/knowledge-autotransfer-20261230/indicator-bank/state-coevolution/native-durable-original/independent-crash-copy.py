import os,sys,json,sqlite3,subprocess
from pathlib import Path
from contextlib import contextmanager
A=Path('/home/northstarlab/df-fr-online-durable-20261230-private');R=Path(__file__).resolve().parent
sys.path.insert(0,str(A/'candidate/src'))
from df_fr_runtime import worker,task_store
from df_fr_runtime.online_checkpoint import obj,parse_obj
from df_fr_runtime.contract import canonical,digest
orig=A/'online-task.sqlite';test=R/'copy-crash.sqlite';k=task_store.task_key(parse_obj(obj(18)))
if len(sys.argv)>1:
 g=worker.claim(test,k,'independent-crash')['generation'];assert g==1
 r=worker.compute(test,k,'independent-crash',g)
 @contextmanager
 def inject(path,mode='rw'):
  with task_store._open(path,mode) as db:
   if mode=='rw':db.set_trace_callback(lambda sql:os._exit(89) if sql=='COMMIT' else None)
   yield db
 worker._open=inject
 worker.commit(test,k,'independent-crash',g,r)
 raise RuntimeError('EXPECTED_EXIT')
fd=os.open(test,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600);os.close(fd)
with sqlite3.connect(orig.as_uri()+'?mode=ro',uri=True) as src,sqlite3.connect(test) as dest:src.backup(dest)
with sqlite3.connect(test) as db:
 db.execute('PRAGMA foreign_keys=ON')
 db.execute('DELETE FROM fixture_worker_claims WHERE task_key=?',(k,))
 db.execute('DELETE FROM receipts WHERE task_key=?',(k,))
 db.execute('DELETE FROM tasks WHERE task_key=?',(k,))
 db.commit()
assert task_store.submit(test,canonical(obj(18)),_captured_experiment=True)['status']=='ADMITTED'
p=subprocess.run([sys.executable,'-B',__file__,'crash'],capture_output=True)
assert p.returncode==89
with sqlite3.connect(test.as_uri()+'?mode=ro',uri=True) as db:
 assert db.execute('SELECT state FROM tasks WHERE task_key=?',(k,)).fetchone()==('PENDING',)
 assert db.execute('SELECT count(*) FROM receipts WHERE task_key=?',(k,)).fetchone()==(0,)
 assert db.execute('SELECT generation,worker_id,claim_state FROM fixture_worker_claims WHERE task_key=?',(k,)).fetchone()==(1,'independent-crash','CLAIMED')
worker.fence_fixture(test,k,'independent-crash',1)
g=worker.claim(test,k,'independent-recovery')['generation'];assert g==2
r=worker.compute(test,k,'independent-recovery',g)
try:worker.commit(test,k,'independent-crash',1,r)
except ValueError as e:assert 'CLAIM_NOT_CURRENT' in str(e)
else:raise AssertionError('stale commit')
assert worker.commit(test,k,'independent-recovery',g,r)['status']=='COMMITTED'
assert worker.commit(test,k,'independent-recovery',g,r)['status']=='REPLAY'
with sqlite3.connect(orig.as_uri()+'?mode=ro',uri=True) as src,sqlite3.connect(test.as_uri()+'?mode=ro',uri=True) as db:
 assert src.execute('SELECT result,result_sha FROM receipts WHERE task_key=?',(k,)).fetchone()==db.execute('SELECT result,result_sha FROM receipts WHERE task_key=?',(k,)).fetchone()
 assert db.execute('PRAGMA integrity_check').fetchone()==('ok',)
out={'status':'PASS_INDEPENDENT_ONE_STEP_ABORT_RECOVERY_COPY_ONLY','step':18,'actual_exit':89,'pending_no_receipt_after_abort':True,'generation2_stale_refused':True,'exact_recovered_receipt_matches_original':True,'replay':True,'power_loss':'NOT_TESTED','network_requests':0,'real_orders':0}
with (R/'crash-copy-receipt.json').open('x') as f:json.dump(out,f,sort_keys=True);f.flush();os.fsync(f.fileno())
print(json.dumps(out,sort_keys=True))

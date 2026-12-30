import os,sys,json,subprocess,sqlite3,hashlib
from pathlib import Path
from contextlib import contextmanager
from df_fr_runtime import task_store,worker,batch_worker
from df_fr_runtime.online_checkpoint import obj,parse_obj,oracles
from df_fr_runtime.contract import canonical,digest
R=Path(__file__).resolve().parent;DB=R/'online-task.sqlite'
def emit(x):print(json.dumps(x,sort_keys=True),flush=True)
def key(i):return task_store.task_key(parse_obj(obj(i)))
def ad(i):return task_store.submit(DB,canonical(obj(i)),_captured_experiment=True)
if len(sys.argv)>1:
 mode=sys.argv[1];i=int(sys.argv[2]);k=key(i)
 if mode=='crash':
  a=ad(i);g=worker.claim(DB,k,'crash-before-commit')['generation'];r=worker.compute(DB,k,'crash-before-commit',g)
  @contextmanager
  def crashopen(path,mode='rw'):
   with task_store._open(path,mode) as db:
    if mode=='rw':db.set_trace_callback(lambda sql:os._exit(88) if sql=='COMMIT' else None)
    yield db
  worker._open=crashopen
  worker.commit(DB,k,'crash-before-commit',g,r);raise AssertionError('CRASH_NOT_OBSERVED')
 if mode=='step':
  a=ad(i);assert a['status']=='ADMITTED'
  b=batch_worker.run(DB,'online-step',1);assert b['attempted']==1 and b['outcomes'][0]['status']=='COMMITTED',b
  z=task_store.inspect(DB,k);assert z['state']=='COMPLETED' and z['receipt']['result_sha256']==oracles()[i]
  emit({'step':i,'status':'COMMITTED','result_sha256':z['receipt']['result_sha256']});sys.exit(0)
 if mode=='restore':
  p=task_store.inspect(DB,k);r=p['receipt']['result'];assert r['step']==i
  emit({'step':i,'status':p['state'],'locks':r['route']['last_locked']-62,'settles':r['route']['last_settled']-62 if r['route']['last_settled'] is not None else 0,'history':len(r['route']['history']),'population':len(r['population']),'pending':len(r['pending']),'result_sha256':p['receipt']['result_sha256']});sys.exit(0)
 raise AssertionError(mode)
def run(*args,expect=0):
 p=subprocess.run([sys.executable,__file__,*map(str,args)],capture_output=True,text=True,timeout=30)
 assert p.returncode==expect,(args,p.returncode,p.stderr[-1000:],p.stdout[-1000:]);return json.loads(p.stdout) if expect==0 else None
def refusal(fn,why):
 try:fn()
 except ValueError as e:assert why in str(e),(why,str(e));return
 raise AssertionError(why)
task_store.init(DB);worker.init(DB)
refusal(lambda:ad(1),'PARENT_NOT_COMMITTED')
refusal(lambda:task_store.submit(DB,canonical(obj(0))),'FIXED_EXPERIMENT_ADMISSION_REQUIRED')
items=[]
for i in range(19):
 if i==10:
  run('crash',i,expect=88)
  st=worker.status(DB,key(i));assert st['claim']['state']=='CLAIMED' and st['task_state']=='PENDING'
  with sqlite3.connect(DB.as_uri()+'?mode=ro',uri=True) as q:assert q.execute('SELECT count(*) FROM receipts WHERE task_key=?',(key(i),)).fetchone()[0]==0
  worker.fence_fixture(DB,key(i),'crash-before-commit',1)
  g=worker.claim(DB,key(i),'recovery-generation2')['generation'];assert g==2
  r=worker.compute(DB,key(i),'recovery-generation2',g)
  refusal(lambda:worker.commit(DB,key(i),'crash-before-commit',1,r),'CLAIM_NOT_CURRENT')
  import copy
  bad=copy.deepcopy(r);bad['result']['first']=0;bad['result_sha256']=digest(bad['result'])
  refusal(lambda:worker.commit(DB,key(i),'recovery-generation2',g,bad),'RESULT_ORACLE_MISMATCH')
  assert worker.commit(DB,key(i),'recovery-generation2',g,r)['status']=='COMMITTED'
  assert worker.commit(DB,key(i),'recovery-generation2',g,r)['status']=='REPLAY'
  items.append({'step':i,'status':'CRASH_ROLLBACK_FENCED_RESTORED_COMMITTED','result_sha256':r['result_sha256']})
 else:items.append(run('step',i))
 p=run('restore',i);assert p['result_sha256']==items[-1]['result_sha256']
assert ad(18)['status']=='ALREADY_ADMITTED'
assert batch_worker.run(DB,'repeat',1)['attempted']==0
with sqlite3.connect(DB.as_uri()+'?mode=ro',uri=True) as q:
 counts=[q.execute('SELECT count(*) FROM '+x).fetchone()[0] for x in ('tasks','receipts','fixture_worker_claims')]
 assert counts==[19,19,19] and q.execute('PRAGMA integrity_check').fetchone()[0]=='ok'
x=run('restore',18);assert (x['locks'],x['settles'],x['history'],x['population'],x['pending'])==(17,17,76,8,0)
out={'status':'PASS_FIXED_SYNTHETIC_ONLINE_NATIVE_DISK_CHECKPOINT','counts':counts,'steps':items,'final':x,'unexpected_crash_exit':88,'abort_before_commit_rollback':True,'stale_worker_refused':True,'rehashed_checkpoint_refused':True,'repeat_drain':0,'actual_market_requests':0,'real_orders':0,'economic_effect':'NOT_EVALUATED','live_source':'HOLD','runtime':'ISOLATED_SOURCE_PATH_ONLY'}
with (R/'technical.json').open('x') as f:json.dump(out,f,sort_keys=True);f.flush();os.fsync(f.fileno())
emit(out)

"""Finite one-shot qualification harness. Existing DF-FR CLI only; no scheduler/service."""
import hashlib,json,os,pathlib,subprocess,sys,time
from importlib.metadata import version
import df_fr_runtime
ROOT=pathlib.Path.cwd().resolve()
if len(sys.argv)!=1 or pathlib.Path(__file__).resolve().parent!=ROOT:raise SystemExit("must run from the new isolated bundle directory")
if version('df-fr-runtime')!='0.5.11.post1' or df_fr_runtime.__version__!='0.5.11.post1':raise SystemExit("wrong runtime")
if not pathlib.Path(df_fr_runtime.__file__).resolve().is_relative_to(ROOT):raise SystemExit("runtime must be isolated under this directory")
hashes={'alpha.json':'a6d1484924fef57bb59486c0b4017fbf771026b14b5e028c78001082b6ee0af9','beta.json':'83c46f8d0cab04ff7a4e0712c4fb762684bf91053102d0051578a2264f51cecf'}
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
for name,h in hashes.items():
 p=ROOT/name
 assert p.is_file() and not p.is_symlink() and sha(p)==h
 j=json.loads(p.read_text());assert j['scope']=='synthetic_fixture' and j['adapter']=='synthetic_receipt_v1'
db=ROOT/'new-unattended-fixture.sqlite';out=ROOT/'actual-run'
if db.exists() or out.exists():raise SystemExit("no overwrite")
out.mkdir(mode=0o700)
calls=[]
def persist(name,x):
 p=out/name
 with p.open('x',encoding='utf-8') as f:
  json.dump(x,f,sort_keys=True,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
def run(name,*args):
 start=time.monotonic_ns()
 p=subprocess.Popen([sys.executable,'-m','df_fr_runtime.cli',*map(str,args)],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,cwd=ROOT)
 try:stdout,stderr=p.communicate(timeout=20)
 except subprocess.TimeoutExpired:
  p.kill();p.communicate();raise SystemExit('only timed-out fixture child stopped')
 calls.append({'step':name,'pid':p.pid,'duration_ns':time.monotonic_ns()-start,'exit':p.returncode})
 if p.returncode:raise SystemExit('fixture CLI refused; no retry')
 result=json.loads(stdout);persist(name+'.json',result);return result
def status(name,pending,completed):
 d=run(name,'runtime-status',db)
 rows={x['key']:x['value'] for vals in d['domains'].values() for x in vals}
 assert rows['task-count']==2 and rows['pending']==pending and rows['completed']==completed and rows['receipt-count']==completed
 assert rows['qualified']==0 and rows['real-orders']==0 and rows['control-interface']=='READ_ONLY' and rows['claimed']==0
 assert len(d['task_history'])==2 and d['runtime_version']=='0.5.11.post1'
 return d
run('01-init','task-init',db)
run('02-worker-init','worker-init',db)
a=run('03-submit-alpha','task-submit',db,ROOT/'alpha.json')
b=run('04-submit-beta','task-submit',db,ROOT/'beta.json')
assert a['task_key']!=b['task_key']
status('05-before',2,0)
first=run('06-first-batch','worker-batch',db,'bounded-fixture-one','--max-tasks',1)
assert first['attempted']==1 and first['real_orders']==0 and first['real_market_requests']==0
mid=status('07-after-first',1,1)
persist('08-first-worker-exited.json',{'status':'BUDGET_STOPPED_WITH_ONE_PENDING','first_worker_exited':True,'receipt_count':1})
# Same finite launcher, distinct later CLI child, no model invocation between stages.
time.sleep(2)
second=run('09-reopen-second-batch','worker-batch',db,'bounded-fixture-two','--max-tasks',1)
assert second['attempted']==1 and second['real_orders']==0 and second['real_market_requests']==0
fin=status('10-after-second',0,2)
assert len({x['task_key'] for x in first['outcomes']+second['outcomes']})==2
assert all(x['status'] in ('COMMITTED','COMPLETED') for x in first['outcomes']+second['outcomes'])
assert len(set(x['pid'] for x in calls))==len(calls)
persist('11-stop.json',{'status':'PASS_SCOPED_BOUNDED_UNATTENDED_SYNTHETIC_PROGRAM','runtime':'0.5.11.post1','worker_processes':2,'distinct_cli_processes':len(calls),'first_stopped_with_pending':1,'second_reopened_completed':2,'final_pending':0,'final_receipts':2,'explicit_budget_stop':True,'no_model_calls_between_steps':True,'real_orders':0,'formal_B':'HOLD','fixture_sha256':hashes,'database_sha256_after_final_read':sha(db),'steps':[{k:v for k,v in x.items() if k!='pid'} for x in calls]})
print('PASS_SCOPED_BOUNDED_UNATTENDED_SYNTHETIC_PROGRAM')

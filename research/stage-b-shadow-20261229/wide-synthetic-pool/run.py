from pathlib import Path
import base64,csv,hashlib,json,os,sqlite3,subprocess,sys,shutil,zipfile,time
os.umask(0o077)
R=Path(__file__).resolve().parent;B=R.parent/'df-fr-ura234-increment-20261229-private';prior=R.parent/'df-fr-ket-dp-r5-compat-20261229-private/actual-run/venv/bin/python'
def sha(x):return hashlib.sha256(x).hexdigest()
def h(p):return sha(p.read_bytes())
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':')).encode()
def save(n,v):
 p=R/n
 with p.open('xb') as f:f.write(canon(v));f.flush();os.fsync(f.fileno())
 return h(p)
lock=json.loads((R/'prelock.json').read_bytes());assert h(Path(__file__))==lock['run_sha256'] and h(R/'source-map.json')==lock['source_map_sha256'] and h(R/'protocol.json')==lock['protocol_file_sha256'] and h(R/'runspec.json')==lock['runspec_file_sha256']
m=json.loads((R/'source-map.json').read_bytes());assert h(B/'source-map.json')=='cd423fec0c78b1c35448486bfe26a1fd2789c751fe6434fed05b715381c34cbb'
base=B/'candidate';src=R/'candidate';assert all(h(base/n)==v for n,v in m['base'].items()) and all(h(src/n)==v for n,v in m['new'].items())
assert all(m['base'][k]==m['new'][k] for k in m['base'] if k not in m['changed'])
depdir=R.parent/'df-fr-sd-rca-e1-20261229-private/wheels'
deps={'numpy-2.3.5-cp312-cp312-manylinux_2_27_x86_64.manylinux_2_28_x86_64.whl':'0d8163f43acde9a73c2a33605353a4f1bc4798745a8b1d73183b28e5b435ae28','deap-1.4.3-cp312-cp312-manylinux_2_5_x86_64.manylinux1_x86_64.manylinux_2_17_x86_64.manylinux2014_x86_64.whl':'c34f5d132ac23f7554c3a71b6e9c0c402505c0e0b3bcacabd211ddc6283043b8'}
assert all(h(depdir/n)==v for n,v in deps.items())
env=dict(os.environ,PIP_NO_INDEX='1',PIP_DISABLE_PIP_VERSION_CHECK='1',PYTHONDONTWRITEBYTECODE='1',OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1');env.pop('PYTHONPATH',None)
times=[]
def run(*args,reason=None):
 t=time.monotonic();p=subprocess.run(list(map(str,args)),capture_output=True,timeout=240,env=env);times.append({'action':str(args[1]),'seconds':time.monotonic()-t,'exit':p.returncode})
 if reason:
  assert p.returncode==2 and not p.stdout and json.loads(p.stderr)['reason']==reason,(reason,p.returncode,p.stderr[-300:]);return json.loads(p.stderr)
 if p.returncode:raise RuntimeError('COMMAND_FAILED '+str(p.returncode)+' '+p.stderr[-1000:].decode(errors='replace'))
 return p.stdout
shutil.copytree(src,R/'src-copy');run(prior,'-m','pip','wheel','--no-index','--no-deps','--no-build-isolation','-w',R/'dist',R/'src-copy')
wheel,=list((R/'dist').glob('df_fr_runtime*.whl'));pack={n[4:]:v for n,v in m['new'].items() if n.startswith('src/df_fr_runtime/')}
with zipfile.ZipFile(wheel) as z:
 assert all(sha(z.read(n))==v for n,v in pack.items());rec,=[n for n in z.namelist() if n.endswith('.dist-info/RECORD')]
 wr=0
 for n,d,size in csv.reader(z.read(rec).decode().splitlines()):
  if not d:assert n==rec;continue
  b=z.read(n);assert d=='sha256='+base64.urlsafe_b64encode(hashlib.sha256(b).digest()).decode().rstrip('=') and len(b)==int(size);wr+=1
run(prior,'-m','venv','--without-pip',R/'venv');py=R/'venv/bin/python';cli=R/'venv/bin/df-fr'
run(prior,'-m','pip','--python',py,'install','--no-index','--no-deps',wheel,*(depdir/n for n in deps))
site=R/'venv/lib/python3.12/site-packages';assert all(h(site/n)==v for n,v in pack.items())
rec,=list(site.glob('df_fr_runtime-*.dist-info/RECORD'));ir=0
for n,d,size in csv.reader(rec.read_text().splitlines()):
 if not d:continue
 p=(site/n).resolve();assert p.is_relative_to(R/'venv');b=p.read_bytes();assert d=='sha256='+base64.urlsafe_b64encode(hashlib.sha256(b).digest()).decode().rstrip('=') and len(b)==int(size);ir+=1
save('wheel-receipt.json',{'wheel_sha256':h(wheel),'source_files':len(pack),'wheel_RECORD':wr,'installed_RECORD':ir,'dependencies':deps,'source_map_sha256':h(R/'source-map.json')})
actual=json.loads(run(py,'-B','-c','import json;from df_fr_runtime.wide_shadow import obj,dependency;print(json.dumps({"spec":obj(),"dependency":dependency()}))'))
spec=json.loads((R/'runspec.json').read_bytes());assert actual=={'spec':spec,'dependency':None}
db=R/'task.sqlite'
def call(*a,reason=None):
 z=run(cli,*a,reason=reason);return z if reason else json.loads(z)
call('task-init',db);call('worker-init',db);call('registry-init',db)
args=['research-experiment-submit',db,spec['experiment_id'],spec['protocol_sha256'],spec['implementation_sha256'],spec['seed'],spec['seed_version'],spec['budget_version'],spec['budget_sha256']]
bad=args.copy();bad[-1]='0'*64;ref=call(*bad,reason='WIDE_FIXED_CAPTURE_PIN');save('bad-pin-refusal.json',ref)
ad=call(*args);save('admission.json',ad);assert ad['status']=='ADMITTED';key=ad['task_key']
# First claim process returns/exits before any computation, then explicit pure fixture fence.
a=call('worker-claim',db,key,'wide-first');assert a['generation']==1;save('first-claim.json',a)
st=call('worker-status',db,key);assert st['claim']['state']=='CLAIMED' and st['task_state']=='PENDING'
skip=call('worker-batch',db,'wide-skipped','--max-tasks','1');assert skip['attempted']==0;save('claimed-skip.json',skip)
f=call('worker-fence-fixture',db,key,'wide-first',1);assert f['status']=='PURE_FIXTURE_FENCED';save('fence.json',f)
dr=call('worker-batch',db,'wide-recovered','--max-tasks','1');save('worker-receipt.json',dr)
assert dr['attempted']==1 and dr['outcomes'][0]['generation']==2 and dr['outcomes'][0]['status']=='COMMITTED'
d=call('task-status',db,key);save('task-status.json',d);assert d['state']=='COMPLETED'
s=call('worker-status',db,key);assert s['claim']['state']=='COMMITTED' and s['claim']['generation']==2;save('worker-status.json',s)
z=d['receipt']['result'];assert z['formal_qualification']=='NOT_EVALUATED' and z['real_orders']==0 and z['real_market_data'] is False
dup=call(*args);assert dup['status']=='ALREADY_ADMITTED';save('duplicate-admission.json',dup)
again=call('worker-batch',db,'wide-repeat','--max-tasks','1');assert again['attempted']==0;save('repeat-drain.json',again)
ref=call('registry-register',db,'WIDE-SYNTHETIC-NOT-ESA',1,key,1,2,3,reason='RESEARCH_EXPERIMENT_NOT_ASSET_ADMISSION');save('registry-refusal.json',ref)
before=h(db);proj=call('runtime-status',db);assert h(db)==before and len(proj['domains'])==7 and len(proj['research_task_details'])==1
det=proj['research_task_details'][0];assert det['classification']=='SYNTHETIC_WIDE_RESEARCH_SHADOW_ENGINEERING_ONLY' and det['result_summary']['counters']==z['counters'] and det['esa_granted'] is False
save('projection.json',proj)
snap=R/'snapshot';copy=R/'verification-copy.sqlite';call('snapshot-create',db,snap);call('snapshot-verify',snap);call('snapshot-restore',snap,copy)
assert call('task-status',copy,key)==d
call('worker-claim',copy,key,'wide-readonly',reason='SNAPSHOT_READ_ONLY')
with sqlite3.connect(db.as_uri()+'?mode=ro',uri=True) as c:counts=[c.execute('SELECT count(*) FROM '+t).fetchone()[0] for t in ('tasks','receipts','fixture_worker_claims','research_assets')]
assert counts==[1,1,1,0] and all(h(base/n)==v for n,v in m['base'].items())
from fractions import Fraction
negative_cases=sum(Fraction(x['metrics']['return_exact'])<0 for x in z['cases'])
from collections import Counter
disp=dict(Counter(x['status'] for x in z['outcomes']))
r={'status':'PASS_SCOPED_WIDE_SHADOW_SYNTHETIC_ENGINEERING_ONLY','protocol_sha256':spec['protocol_sha256'],'implementation_sha256':spec['implementation_sha256'],'source_map_sha256':h(R/'source-map.json'),'wheel_sha256':h(wheel),'task_key':key,'spec_sha256':d['spec_sha256'],'result_sha256':d['receipt']['result_sha256'],'receipt_sha256':sha(canon(d['receipt'])),'db_sha256':h(db),'restored_sha256':h(copy),'pool_lock_sha256':z['pool_lock_sha256'],'counters':z['counters'],'resources':z['resources'],'generation_counts':z['generation']['counts'],'dispositions':disp,'negative_case_count':negative_cases,'risk_rejections':z['risk_rejections'],'primary_worker_runs':1,'claimed_process_exited_before_compute':True,'explicit_fixture_fence':True,'committed_generation':2,'repeat_attempted':0,'duplicate_admission_no_new_task':True,'registry_refused':True,'snapshot_reopen_equal':True,'db_counts':counts,'projection_domains':7,'full_candidate_paths_persisted':True,'new_market_gets':0,'frozen_reads':0,'real_orders':0,'formal_deployment':False,'independent_financial_evidence':'NOT_ESTABLISHED','formal_qualification':'NOT_EVALUATED','process_timings':times}
save('receipt.json',r);print(json.dumps({k:v for k,v in r.items() if k!='process_timings'},sort_keys=True))

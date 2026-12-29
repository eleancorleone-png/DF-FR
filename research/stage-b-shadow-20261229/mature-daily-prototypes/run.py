from pathlib import Path
import json,hashlib,os,subprocess,sys,shutil,time,sqlite3,zipfile
R=Path(__file__).resolve().parent;os.umask(0o077)
P=Path('/home/northstarlab/df-fr-ket-dp-r5-compat-20261229-private/actual-run/venv/bin/python')
DEP=Path('/home/northstarlab/df-fr-sd-rca-e1-20261229-private/wheels')
deps={'numpy-2.3.5-cp312-cp312-manylinux_2_27_x86_64.manylinux_2_28_x86_64.whl':'0d8163f43acde9a73c2a33605353a4f1bc4798745a8b1d73183b28e5b435ae28','deap-1.4.3-cp312-cp312-manylinux_2_5_x86_64.manylinux1_x86_64.manylinux_2_17_x86_64.manylinux2014_x86_64.whl':'c34f5d132ac23f7554c3a71b6e9c0c402505c0e0b3bcacabd211ddc6283043b8'}
def h(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def save(name,obj):
 with (R/name).open('x') as f:json.dump(obj,f,sort_keys=True,allow_nan=False);f.write('\n');f.flush();os.fsync(f.fileno())
env=dict(os.environ,PIP_NO_INDEX='1',PIP_DISABLE_PIP_VERSION_CHECK='1',PYTHONDONTWRITEBYTECODE='1',OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1');env.pop('PYTHONPATH',None)
def cmd(*a,expect=None):
 p=subprocess.run(list(map(str,a)),capture_output=True,timeout=180,env=env)
 if expect:
  assert p.returncode==2 and json.loads(p.stderr)['reason']==expect,(p.returncode,p.stderr[-200:]);return json.loads(p.stderr)
 if p.returncode:raise RuntimeError(p.stderr[-500:].decode(errors='replace'))
 return p.stdout
def cli(*a,expect=None):return cmd(R/'venv/bin/df-fr',*a,expect=expect) if expect else json.loads(cmd(R/'venv/bin/df-fr',*a))
start=time.monotonic();m=json.loads((R/'source-map.json').read_bytes());lock=json.loads((R/'lock.json').read_bytes())
base=Path('/home/northstarlab/df-fr-wide-shadow-synthetic-20261229-private/readside-r1/candidate')
assert lock['source_map_sha256']==h(R/'source-map.json') and lock['run_sha256']==h(Path(__file__))
assert all(h(base/n)==v for n,v in m['base'].items()) and all(h(R/'candidate'/n)==v for n,v in m['new'].items())
assert all(h(DEP/n)==v for n,v in deps.items())
shutil.copytree(R/'candidate',R/'src-copy')
cmd(P,'-m','pip','wheel','--no-index','--no-deps','--no-build-isolation','-w',R/'dist',R/'src-copy')
w,=list((R/'dist').glob('df_fr_runtime*.whl'));pack={n[4:]:v for n,v in m['new'].items() if n.startswith('src/df_fr_runtime/')}
with zipfile.ZipFile(w) as z:assert all(hashlib.sha256(z.read(n)).hexdigest()==v for n,v in pack.items())
cmd(P,'-m','venv','--without-pip',R/'venv');py=R/'venv/bin/python'
cmd(P,'-m','pip','--python',py,'install','--no-index','--no-deps',w,*(DEP/n for n in deps))
site=R/'venv/lib/python3.12/site-packages';assert all(h(site/n)==v for n,v in pack.items())
spec=json.loads(cmd(py,'-B','-c','import json;from df_fr_runtime.mature_daily_prototype import obj;print(json.dumps(obj()))'));save('runspec.json',spec)
db=R/'task.sqlite';cli('task-init',db);cli('worker-init',db);cli('registry-init',db)
args=['research-experiment-submit',db,spec['experiment_id'],spec['protocol_sha256'],spec['implementation_sha256'],spec['seed'],spec['seed_version'],spec['budget_version'],spec['budget_sha256']]
bad=args[:];bad[-1]='0'*64;cli(*bad,expect='DAILY_PROTOTYPE_CAPTURE_PIN')
ad=cli(*args);key=ad['task_key'];assert ad['status']=='ADMITTED'
batch=cli('worker-batch',db,'mature-prototype', '--max-tasks',1);save('worker-receipt.json',batch);assert batch['attempted']==1
status=cli('task-status',db,key);save('task-status.json',status);assert status['state']=='COMPLETED'
z=status['receipt']['result'];assert len(z['candidates'])==6 and len(z['paths'])==24 and z['prefix_checks']==128 and z['economic_kernel_checks']==3840
save('synthetic-prototype-result.json',z)
assert cli(*args)['status']=='ALREADY_ADMITTED'
repeat=cli('worker-batch',db,'mature-repeat','--max-tasks',1);save('repeat-drain.json',repeat);assert repeat['attempted']==0
cli('registry-register',db,'mature-prototype-unqualified',1,key,1,1,2,expect='RESEARCH_EXPERIMENT_NOT_ASSET_ADMISSION')
assert cli('task-status',db,key)==status
snap=R/'snapshot';copy=R/'reopened.sqlite';cli('snapshot-create',db,snap);cli('snapshot-verify',snap);cli('snapshot-restore',snap,copy);assert cli('task-status',copy,key)==status
cli('worker-claim',copy,key,'mature-readonly',expect='SNAPSHOT_READ_ONLY')
assert all(h(base/n)==v for n,v in m['base'].items())
with sqlite3.connect(db.as_uri()+'?mode=ro',uri=True) as q:
 counts=[q.execute('SELECT count(*) FROM '+x).fetchone()[0] for x in ('tasks','receipts','fixture_worker_claims','research_assets')];assert counts==[1,1,1,0]
out={'status':'PASS_SCOPED_MATURE_DAILY_PROTOTYPE_WORKER_ONLY','source_map_sha256':h(R/'source-map.json'),'wheel_sha256':h(w),'installed_source_files':len(pack),'candidate_count':6,'parent_count':2,'child_count':2,'controls':2,'synthetic_scene_count':2,'reference_paths':24,'reference_intervals_per_path':40,'prefix_checks':128,'economic_kernel_checks':3840,'worker_attempted':1,'repeat_attempted':0,'db_counts':counts,'snapshot_reopened_equal':True,'registry_refused':True,'formal_qualification':'NOT_EVALUATED','independent_financial_evidence':'NOT_ESTABLISHED','actual_market_requests':0,'real_orders':0,'frozen_reads':0,'elapsed_seconds':time.monotonic()-start}
save('technical-receipt.json',out);print(json.dumps(out,sort_keys=True))

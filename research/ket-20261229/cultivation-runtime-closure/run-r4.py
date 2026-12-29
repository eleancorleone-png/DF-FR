"""Fixed readside1 cultivation1 isolated offline engineering replay; one primary Worker."""
import base64,csv,hashlib,json,os,shutil,subprocess,sys,zipfile,sqlite3
from pathlib import Path
root=Path(sys.argv[1]);buildw=Path(sys.argv[2]);scientificw=Path(sys.argv[3]);os.umask(0o077)
source=root/'candidate';out=root/'actual-run'
def sha(b):return hashlib.sha256(b).hexdigest()
def h(p):return sha(p.read_bytes())
def canon(v):return json.dumps(v,sort_keys=True,separators=(',',':')).encode()
def save(name,v):
 b=canon(v);p=out/name
 with p.open('xb') as f:f.write(b);f.flush();os.fsync(f.fileno())
 assert p.read_bytes()==b;return sha(b)
assert h(root/'source-map.json')=='3dab432fe9d66183b9af0156d7a0000e7a6b7dac75b42cbcd4fc57adb25a75a5'
m=json.loads((root/'source-map.json').read_bytes());expected=m['new'];assert all(h(source/n)==v for n,v in expected.items())
assert sys.version_info[:2]==(3,12) and not out.exists();out.mkdir(mode=0o700,exist_ok=False)
deps={'pip-26.3.1-py3-none-any.whl':'5a08f47025d7d2502ca1434017098ba9ad26ab253cbfde8065aa4accc0d22afb',
'setuptools-84.2.1-py3-none-any.whl':'ca140b45d5325a9478f880e351484f62fef15f336462e449ca0c03c873d589c2',
'wheel-0.48.0-py3-none-any.whl':'3217dcc807155e45db462d7ef2431f5ddda0d7273b700d05a67b271ceb1287ab',
'packaging-26.3-py3-none-any.whl':'d7193f7c8e4e93f444fde0262bf90af30e16fa0ad0ad44cb553c87339b23cd1c',
'numpy-2.3.5-cp312-cp312-manylinux_2_27_x86_64.manylinux_2_28_x86_64.whl':'0d8163f43acde9a73c2a33605353a4f1bc4798745a8b1d73183b28e5b435ae28',
'deap-1.4.3-cp312-cp312-manylinux_2_5_x86_64.manylinux1_x86_64.manylinux_2_17_x86_64.manylinux2014_x86_64.whl':'c34f5d132ac23f7554c3a71b6e9c0c402505c0e0b3bcacabd211ddc6283043b8'}
paths={n:(scientificw if n.startswith(('numpy-','deap-')) else buildw)/n for n in deps}
assert all(h(paths[n])==v for n,v in deps.items())
env=dict(os.environ,PIP_NO_INDEX='1',PIP_DISABLE_PIP_VERSION_CHECK='1',PIP_CONFIG_FILE='/dev/null',PYTHONDONTWRITEBYTECODE='1',OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1')
env.pop('PYTHONPATH',None)
def run(*a,env=env,allow_refused=False):
 r=subprocess.run(list(map(str,a)),capture_output=True,env=env,timeout=120)
 with (out/'commands.log').open('ab') as f:f.write(r.stdout+r.stderr)
 if allow_refused:
  assert r.returncode==2 and not r.stdout;return json.loads(r.stderr)
 assert r.returncode==0,(r.returncode,r.stderr[-1000:]);return r.stdout
shutil.copytree(source,out/'src-copy')
run(sys.executable,'-m','venv','--without-pip',out/'venv')
py=out/'venv/bin/python'
run(py,'-m','pip','install','--no-index','--no-deps',*paths.values(),env=dict(env,PYTHONPATH=str(paths['pip-26.3.1-py3-none-any.whl'])))
run(py,'-m','pip','wheel','--no-index','--no-deps','--no-build-isolation','-w',out/'dist',out/'src-copy')
wheel,=list((out/'dist').glob('*.whl'))
packaged={n[4:]:v for n,v in expected.items() if n.startswith('src/df_fr_runtime/')}
def verify_record(rows,read,record):
 n=0
 for name,digest,size in rows:
  if not digest:
   assert size=='';continue
  b=read(name);assert digest=='sha256='+base64.urlsafe_b64encode(hashlib.sha256(b).digest()).decode().rstrip('=') and int(size)==len(b);n+=1
 return n
with zipfile.ZipFile(wheel) as z:
 rec,=[n for n in z.namelist() if n.endswith('.dist-info/RECORD')]
 records=list(csv.reader(z.read(rec).decode().splitlines()))
 assert len({r[0] for r in records})==len(records) and {r[0] for r in records}==set(z.namelist())
 wcount=verify_record(records,z.read,rec)
 assert all(sha(z.read(n))==v for n,v in packaged.items())
run(py,'-m','pip','install','--no-index','--no-deps',wheel)
site=out/'venv/lib/python3.12/site-packages'
assert all(h(site/n)==v for n,v in packaged.items())
recfile,=list(site.glob('df_fr_runtime-*.dist-info/RECORD'))
def installed_read(name):
 p=(site/name).resolve();assert p.is_relative_to(out.resolve()/'venv');return p.read_bytes()
icount=verify_record(csv.reader(recfile.read_text().splitlines()),installed_read,str(recfile))
# Check dependency and sealed old contract identity without any old generation/control runs.
checks=json.loads(run(py,'-B','-c','from importlib.metadata import version; import json; from df_fr_runtime import typed_rank_contract as T, typed_rank_batch_contract as B, research_experiment as E,contract as C; T.pin();B.pin(); print(json.dumps({"numpy":version("numpy"),"deap":version("deap"),"typed_prepare_dependency":T.dependency(T.parse_obj(T.obj("prepare","0"*64))),"batch_prepare_dependency":B.dependency(B.parse_obj(B.obj(0,"prepare","0"*64))),"old_approved_sha256":C.digest(E.APPROVED)}))'))
assert checks['numpy']=='2.3.5' and checks['deap']=='1.4.3' and checks['typed_prepare_dependency'] is None and checks['batch_prepare_dependency'] is None
cli=out/'venv/bin/df-fr';db=out/'task.sqlite'
def call(*a):return json.loads(run(cli,*a))
def refuse(*a):return run(cli,*a,allow_refused=True)
args=['KET_CULTIVATION_FIXTURE_REPLAY','34554367f9b2d2ad1deabd2ffb82803e3238d43efec4b25128d3783ebaa0045b','a489683ba3ace5be222c83e41ec74a2cd263fcf29a391067f7158d0e9ba674e8','0','NO_RANDOMNESS_V1','CULTIVATION_FIXTURE_REPLAY_BUDGET_V1','c85e6632abf8adfd12884d941329d41441aa9a07518149b16653383eba8c0fee']
call('task-init',db);call('worker-init',db);call('registry-init',db)
bad=args.copy();bad[-1]='0'*64
assert refuse('research-experiment-submit',db,*bad)['reason']=='CULTIVATION_PIN_MISMATCH'
ad=call('research-experiment-submit',db,*args);assert ad['status']=='ADMITTED' and ad['state']=='PENDING' and ad['spec_sha256']=='b22419a9d1e3a8413a1075bce0ad15b65564e1954a58774f48c815de24e1b862';key=ad['task_key']
assert call('research-experiment-submit',db,*args)['status']=='ALREADY_ADMITTED'
pending=call('runtime-status',db);assert next(x for x in pending['domains']['research'] if x['key']=='fixed-cultivation-replay-receipts')['value']==0
save('admission.json',ad)
assert len(pending['research_task_details'])==1 and pending['research_task_details'][0]['state']=='PENDING'
# Separate mixed-family pending-only CLI control, NEVER drain this DB.
mixed=out/'mixed-pending-only.sqlite'
call('task-init',mixed);call('worker-init',mixed)
call('research-experiment-submit',mixed,*args)
call('typed-prepare-submit',mixed,'--control-sha256','4a1208044e42e5080a0522c79295fbad22c07e2c3578fecbbfd8d0ccd44c6963')
mixedbefore=h(mixed);mm=call('runtime-status',mixed)
assert h(mixed)==mixedbefore and mm['domains']['overview'][0]['value']=='MIXED_LOCAL_RESEARCH_AND_ENGINEERING_SCOPES'
assert {x['classification'] for x in mm['research_task_details']}=={'SYNTHETIC_CULTIVATION_ENGINEERING_REPLAY_ONLY','SYNTHETIC_TYPED_RANK_PREPARE_RESEARCH_ONLY'} and all(x['state']=='PENDING' for x in mm['research_task_details'])
assert {x['key']:x['value'] for x in mm['domains']['research'] if x['key'] in ('fixed-cultivation-replay-receipts','typed-pressure-rank-receipts')}=={'fixed-cultivation-replay-receipts':0,'typed-pressure-rank-receipts':0}
save('mixed-pending-projection.json',mm)
# The only primary Worker run, no retries on failure.
drain=call('worker-batch',db,'ket-cultivation-replay-1','--max-tasks','1')
save('worker.json',drain)
assert drain['attempted']==1 and len(drain['outcomes'])==1 and drain['outcomes'][0]['status']=='COMMITTED' and drain['outcomes'][0]['generation']==1
result=call('task-status',db,key);assert result['state']=='COMPLETED'
r=result['receipt'];f=r['result']['fixture_result'];assert sha(canon(f))=='0ff0b28520b7fabb94e02ab303559e721bc77ceb31f2aa415f72f905158460f8' and sha(canon(r['result']['pre_evaluation_lock']))=='2a8848ee57324cece102e29e62bf4602a4d6e7bb683a00f39a53cab0dae7ee4c'
assert f['economic_kernel_oracle_field_checks']==1620 and f['development_unique_evaluations']==6 and f['development_effective_budget_per_arm']==4 and f['evaluation_unique_evaluations']==3 and f['formal_qualification']=='NOT_EVALUATED' and f['independent_financial_evidence']=='HOLD_NO_NEW_DATA'
result_sha=save('task-status.json',result)
before=h(db);model=call('runtime-status',db);assert h(db)==before and len(model['domains'])==7
assert next(x for x in model['domains']['research'] if x['key']=='fixed-cultivation-replay-receipts')['value']==1
d,=model['research_task_details'];assert d['state']=='COMPLETED' and d['classification']=='SYNTHETIC_CULTIVATION_ENGINEERING_REPLAY_ONLY' and d['esa_granted'] is False and d['decision_eligible'] is False and d['result_summary']['parent_research_retained'] is True and d['result_summary']['old_fixture_exact_match'] is True
model_sha=save('projection.json',model)
again=call('worker-batch',db,'ket-cultivation-replay-1','--max-tasks','1');assert again['attempted']==0
assert call('task-status',db,key)==result
assert refuse('registry-register',db,'SYNTHETIC-CULTIVATION-REPLAY',1,key,1,2,3)['reason']=='RESEARCH_EXPERIMENT_NOT_ASSET_ADMISSION'
snap=out/'snapshot';restored=out/'verification-copy.sqlite'
call('snapshot-create',db,snap);call('snapshot-verify',snap);call('snapshot-restore',snap,restored)
assert call('task-status',restored,key)==result and call('runtime-status',restored)['research_task_details']==model['research_task_details']
assert refuse('worker-claim',restored,key,'ket-cultivation-replay-1')['reason']=='SNAPSHOT_READ_ONLY'
with sqlite3.connect(db.as_uri()+'?mode=ro',uri=True) as c:counts=[c.execute('SELECT COUNT(*) FROM '+t).fetchone()[0] for t in ('tasks','receipts','fixture_worker_claims','research_assets')]
assert counts==[1,1,1,0] and all(h(source/n)==v for n,v in expected.items())
assert call('worker-status',db,key)['claim']['state']=='COMMITTED'
receipt={'status':'PASS_SCOPED_INSTALLED_WORKER_CULTIVATION_ENGINEERING_REPLAY','source_map_sha256':h(root/'source-map.json'),'wheel':wheel.name,'wheel_sha256':h(wheel),'wheel_record_checks':wcount,'installed_record_checks':icount,'source_package_files_exact':len(packaged),'offline_dependencies':deps,'dependency_checks':checks,'spec_sha256':ad['spec_sha256'],'task_key':key,'task_status_sha256':result_sha,'outer_receipt_sha256':sha(canon(r)),'inner_result_sha256':r['result_sha256'],'projection_sha256':model_sha,'old_fixture_exact_identity':True,'old_pre_eval_lock_exact_identity':True,'candidate_budget_per_arm':4,'unique_development_candidates':6,'unique_evaluation_candidates':3,'field_checks':1620,'actual_primary_worker_runs':1,'repeat_drain_attempted':0,'snapshot_verified_restored_readonly':True,'mixed_pending_two_families':True,'mixed_old_primary_runs':0,'registry_assets':0,'db_counts':counts,'domain_count':7,'formal_qualification':'NOT_EVALUATED','independent_financial_evidence':'HOLD_NO_NEW_DATA','market_reads':0,'frozen_reads':0,'real_orders':0,'formal_deployment':False}
print(json.dumps({'receipt':receipt,'receipt_sha256':save('receipt.json',receipt)}))

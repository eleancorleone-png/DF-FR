import base64,csv,hashlib,json,os,shutil,subprocess,sys,zipfile
from pathlib import Path
ROOT=Path(sys.argv[1]); source=ROOT/'prepared/candidate'; out=ROOT/'offline-wheel-test'
wheels=Path(sys.argv[2]); os.umask(0o077)
def sha(b):return hashlib.sha256(b).hexdigest()
def h(p):return sha(p.read_bytes())
def canon(v):return json.dumps(v,sort_keys=True,separators=(',',':')).encode()
m=ROOT/'prepared/source-map.json'; assert h(m)=='a8f1a0e3635fb510cf63f24d77cc63510fd03b42049d7ee55f24b845933afb01'
expected=json.loads(m.read_bytes())['new']; assert all(h(source/k)==v for k,v in expected.items())
out.mkdir(mode=0o700,exist_ok=False)
def run(*a,env=None):
 p=subprocess.run(list(map(str,a)),env=env,capture_output=True,timeout=120)
 with (out/'build.log').open('ab') as f: f.write(p.stdout+p.stderr)
 assert p.returncode==0,(p.returncode,p.stderr[-1500:]); return p.stdout
env=dict(os.environ,PIP_NO_INDEX='1',PIP_DISABLE_PIP_VERSION_CHECK='1',PIP_CONFIG_FILE='/dev/null',PYTHONDONTWRITEBYTECODE='1')
env.pop('PYTHONPATH',None)
shutil.copytree(source,out/'src-copy')
assert all(h(out/'src-copy'/k)==v for k,v in expected.items())
names=('pip-26.3.1-py3-none-any.whl','setuptools-84.2.1-py3-none-any.whl','wheel-0.48.0-py3-none-any.whl','packaging-26.3-py3-none-any.whl')
deps={x:h(wheels/x) for x in names}
run(sys.executable,'-m','venv','--without-pip',out/'venv',env=env)
py=out/'venv/bin/python'
run(py,'-m','pip','install','--no-index','--no-deps',*(wheels/x for x in names),env=dict(env,PYTHONPATH=str(wheels/names[0])))
run(py,'-m','pip','wheel','--no-index','--no-deps','--no-build-isolation','-w',out/'dist',out/'src-copy',env=env)
wheel,=list((out/'dist').glob('*.whl'))
with zipfile.ZipFile(wheel) as z:
 rec,=[x for x in z.namelist() if x.endswith('.dist-info/RECORD')]
 records=list(csv.reader(z.read(rec).decode().splitlines()))
 assert len({r[0] for r in records})==len(records)
 assert set(r[0] for r in records)==set(z.namelist())
 check=0
 for name,digest,size in records:
  if name==rec: assert digest==size==''
  else:
   b=z.read(name);assert digest=='sha256='+base64.urlsafe_b64encode(hashlib.sha256(b).digest()).decode().rstrip('=') and int(size)==len(b);check+=1
 packaged={n[len('src/'):]:v for n,v in expected.items() if n.startswith('src/df_fr_runtime/')}
 assert all(sha(z.read(n))==v for n,v in packaged.items())
run(py,'-m','pip','install','--no-index','--no-deps',wheel,env=env)
site=out/'venv/lib/python3.12/site-packages'
assert all(h(site/n)==v for n,v in packaged.items())
# Installed RECORD independently read each hashed entry; files outside the venv rejected.
recfile,=list(site.glob('df_fr_runtime-*.dist-info/RECORD'))
installed=0
for name,digest,size in csv.reader(recfile.read_text().splitlines()):
 if not digest:continue
 p=(site/name).resolve(); assert p.is_relative_to(out.resolve()/'venv')
 b=p.read_bytes();assert digest=='sha256='+base64.urlsafe_b64encode(hashlib.sha256(b).digest()).decode().rstrip('=') and int(size)==len(b);installed+=1
cli=out/'venv/bin/df-fr';db=out/'pending.sqlite'
def call(*a):return json.loads(run(cli,*a,env=env))
call('task-init',db);call('worker-init',db)
admission=call('typed-prepare-submit',db,'--control-sha256','4a1208044e42e5080a0522c79295fbad22c07e2c3578fecbbfd8d0ccd44c6963')
assert admission['state']=='PENDING' and admission['status']=='ADMITTED' and admission['spec_sha256']=='9aaedbbc1170c44a23d970c68cf2ef5b3fc9efde3b5881447e7072fcebf99cd4'
before=h(db);model=call('runtime-status',db);assert h(db)==before and len(model['domains'])==7
d,=model['research_task_details'];assert d['state']=='PENDING' and d['result_summary']=={'status':'NO_COMPLETED_RECEIPT'}
assert next(x for x in model['domains']['research'] if x['key']=='typed-pressure-rank-receipts')['value']==0
import sqlite3
with sqlite3.connect(db.as_uri()+'?mode=ro',uri=True) as c:counts=[c.execute('SELECT COUNT(*) FROM '+t).fetchone()[0] for t in ('tasks','receipts','fixture_worker_claims')]
assert counts==[1,0,0]
assert all(h(source/k)==v for k,v in expected.items())
r={'status':'PASS_OFFLINE_WHEEL_INSTALL_PENDING_CLI_ONLY','wheel':wheel.name,'wheel_sha256':h(wheel),'dependency_wheel_sha256':deps,'wheel_record_hash_size_matches':check,'installed_record_hash_size_matches':installed,'source_package_files_exact':len(packaged),'cli_pending':True,'domains':7,'db_counts':counts,'db_sha_unchanged':h(db)==before,'verified_completed_receipt_runs':0,'worker_runs':0,'market_reads':0,'frozen_reads':0,'new_scores':0,'formal_deployment':False}
b=canon(r);(out/'receipt.json').write_bytes(b)
print(json.dumps({'result':r,'receipt_sha256':sha(b)}))

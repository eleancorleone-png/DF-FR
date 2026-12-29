import json,hashlib,sqlite3,subprocess,os,zipfile,csv,base64
from pathlib import Path
R=Path(__file__).resolve().parent;A=R/'readside-r1'
N=0
def ck(v,msg):
 global N;N+=1
 if not v:raise AssertionError(msg)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_bytes())
pre=read(A/'prelock.json');orig=R/'task.sqlite';copy=A/'verification-copy.sqlite'
for k,p in [('prior_db_sha256',orig),('prior_task_status_sha256',R/'task-status.json'),('prior_prelock_sha256',R/'prelock.json'),('run_sha256',A/'run-readside.py'),('source_map_sha256',A/'source-map.json')]:ck(sha(p)==pre[k],k)
m=read(A/'source-map.json')
for n,h in m['base'].items():ck(sha(R/'candidate'/n)==h,'old '+n)
for n,h in m['new'].items():ck(sha(A/'candidate'/n)==h,'new '+n)
ck({n for n,h in m['new'].items() if m['base'].get(n)!=h}==set(m['changed'])=={'pyproject.toml','src/df_fr_runtime/__init__.py','src/df_fr_runtime/projection.py'},'readside only')
wheel=next((A/'dist').glob('df_fr_runtime*.whl'));wr=read(A/'wheel-receipt.json')
ck(sha(wheel)==wr['wheel_sha256'],'wheel')
with zipfile.ZipFile(wheel) as z:
 for n,h in m['new'].items():
  if n.startswith('src/df_fr_runtime/'):ck(hashlib.sha256(z.read(n[4:])).hexdigest()==h,'pack '+n)
 rec=next(n for n in z.namelist() if n.endswith('.dist-info/RECORD'));nw=0
 for n,d,size in csv.reader(z.read(rec).decode().splitlines()):
  if d:
   b=z.read(n);ck(d=='sha256='+base64.urlsafe_b64encode(hashlib.sha256(b).digest()).decode().rstrip('=') and len(b)==int(size),'wheel RECORD');nw+=1
 ck(nw==wr['wheel_RECORD'],'record count')
site=A/'venv/lib/python3.12/site-packages'
for n,h in m['new'].items():
 if n.startswith('src/df_fr_runtime/'):ck(sha(site/n[4:])==h,'install '+n)
rec=next(site.glob('df_fr_runtime*.dist-info/RECORD'));ni=0
for n,d,size in csv.reader(rec.read_text().splitlines()):
 if d:
  b=(site/n).read_bytes();ck(d=='sha256='+base64.urlsafe_b64encode(hashlib.sha256(b).digest()).decode().rstrip('=') and len(b)==int(size),'install RECORD');ni+=1
ck(ni==wr['installed_RECORD'],'install count')
status=read(R/'task-status.json');result=status['receipt']['result']
env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1',OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1');env.pop('PYTHONPATH',None)
def get(*args):
 p=subprocess.run([str(A/'venv/bin/df-fr'),*map(str,args)],capture_output=True,timeout=30,env=env);ck(p.returncode==0 and not p.stderr,'CLI read');return json.loads(p.stdout)
before=[sha(orig),sha(copy)]
q=get('runtime-status',orig);archive=read(A/'projection.json')
# Read-at is intentionally current, exact business source and scope retained.
for k in ('scope','runtime_version','version','research_task_details','task_history','domains','next_cursor'):
 if k=='domains':
  for domain,rows in q[k].items():
   for u,v in zip(rows,archive[k][domain]):
    ck({a:b for a,b in u.items() if a!='read_at'}=={a:b for a,b in v.items() if a!='read_at'},'domain '+domain)
 else:ck(q[k]==archive[k],k)
ck(set(q['domains'])=={'arena','attention','controls','market','overview','research','resources'},'7 domains')
ck(len(q['research_task_details'])==1,'detail count');d=q['research_task_details'][0]
ck(d['classification']=='SYNTHETIC_WIDE_RESEARCH_SHADOW_ENGINEERING_ONLY' and d['result_summary']['counters']==result['counters'] and d['result_sha256']==status['receipt']['result_sha256'] and d['worker']=={'generation':2,'state':'COMMITTED'} and d['decision_eligible'] is False and d['esa_granted'] is False and d['real_execution_authorized'] is False and d['ura_binding']['status']=='URA_REFERENCE_NOT_PROVIDED','detail values')
ck(next(x for x in q['domains']['arena'] if x['key']=='qualified')['value']==0,'no qualifications')
ck(get('task-status',orig,status['task_key'])==status==get('task-status',copy,status['task_key']),'independent read reopen')
tables=['tasks','receipts','fixture_worker_claims','research_registry_meta','research_assets','research_revocations']
with sqlite3.connect(orig.as_uri()+'?mode=ro',uri=True) as x,sqlite3.connect(copy.as_uri()+'?mode=ro',uri=True) as y:
 ck(y.execute('pragma integrity_check').fetchone()[0]=='ok','copy integrity')
 for table in tables:ck(x.execute('select * from '+table).fetchall()==y.execute('select * from '+table).fetchall(),'table '+table)
 ck(y.execute('select * from fixture_snapshot_role').fetchall()!=[],'snapshot role')
ck([sha(orig),sha(copy)]==before,'db bytes preserved')
r=read(A/'receipt.json');ck(r['db_sha256']==before[0] and r['restored_sha256']==before[1] and r['readside_wheel_sha256']==sha(wheel) and r['readside_new_worker_runs']==0 and r['primary_worker_runs']==1,'readside receipt')
out={'status':'PASS_SCOPED_READSIDE_REOPEN','checks':N,'db_sha256':before[0],'restored_sha256':before[1],'source_map_sha256':sha(A/'source-map.json'),'readside_wheel_sha256':sha(wheel),'actual_readonly_cli_calls':3,'qualified':0,'new_worker_runs':0,'ura_binding':'NOT_PROVIDED','independent_financial_evidence':'NOT_ESTABLISHED'}
print(json.dumps(out,sort_keys=True))
with (R/'independent-readside.json').open('x') as f:json.dump(out,f,sort_keys=True)


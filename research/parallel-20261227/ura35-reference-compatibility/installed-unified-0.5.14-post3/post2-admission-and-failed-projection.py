import pathlib,hashlib,json,sys,os,subprocess,zipfile,csv,io,base64,time
root=pathlib.Path(os.environ['DF_FR_MERGE_ROOT']); exe=root/'venv/bin/df-fr';py=root/'venv/bin/python';env=os.environ.copy();env.pop('PYTHONPATH',None);env['PYTHONDONTWRITEBYTECODE']='1'
def cli(*args,reason=None):
 r=subprocess.run([str(exe),*map(str,args)],capture_output=True,env=env,timeout=30)
 if reason:
  assert r.returncode==2 and not r.stdout and json.loads(r.stderr)['reason']==reason,(args,r.stderr);return reason
 assert r.returncode==0,r.stderr
 return json.loads(r.stdout)
t=time.monotonic();checks={}
with zipfile.ZipFile(next((root/'dist').glob('*.whl'))) as z:
 names=z.namelist(); rec=next(n for n in names if n.endswith('/RECORD'));entries=list(csv.reader(io.StringIO(z.read(rec).decode())))
 for n,d,s in entries:
  if n==rec:continue
  b=z.read(n);assert int(s)==len(b) and d=='sha256='+base64.urlsafe_b64encode(hashlib.sha256(b).digest()).decode().rstrip('=')
 pkg=[n for n in names if n.startswith('df_fr_runtime/') and not n.endswith('/')]
 assert len(pkg)==58 and all(z.read(n)==(root/'candidate/src'/n).read_bytes() for n in pkg)
 checks['package_source_exact']=len(pkg);checks['record_verified']=len(entries)-1
db=root/'controls.sqlite'
cli('task-init',db);cli('worker-init',db);cli('registry-init',db)
# Import only the installed package. Capture new artificial panel; no old science or raw reads.
from df_fr_runtime import active_probe as p,reference_donor as d,contract as c,task_store as ts,batch_worker as bw,research_experiment as re
from importlib.metadata import version
assert version('df-fr-runtime')=='0.5.14.post2';checks['version']=version('df-fr-runtime')
toy=[{'year':y,'asset':a,'distances':[[0.25+i*.125,0.875-i*.125,0.5+i*.125,0.125+i*.125] for i in range(4)]} for y,a in d.KEYS]
p1=p.capture();d1=d.capture(toy); results=[]
for payload,typ in ((p1,p.ProbeSpec),(d1,d.DonorSpec)):
 s=c.parse(payload);assert type(s) is typ and bw.dependency(s) is None
 path=root/(typ.__name__+'.json');path.write_bytes(payload)
 assert cli('validate',path,reason='FIXED_EXPERIMENT_ADMISSION_REQUIRED')
 try:ts.submit(db,payload)
 except ts.TaskError as e: generic=str(e)
 else:raise AssertionError('generic admitted')
 a=ts.submit(db,payload,_captured_experiment=True);b=ts.submit(db,payload,_captured_experiment=True)
 assert a['state']=='PENDING' and b['status']=='ALREADY_ADMITTED'
 results.append({'type':typ.__name__,'dependency':'STDLIB','task_key':a['task_key'],'generic_refusal':generic,'duplicate':'ALREADY_ADMITTED'})
assert results[0]['task_key']!=results[1]['task_key']
checks['captured_pending']=results
# Existing two new family entry surfaces and all typed+match command names survive.
r=subprocess.run([str(exe),'--help'],capture_output=True,env=env,check=True);oldexe=pathlib.Path(os.environ['DF_FR_BASE_CLI']);old=subprocess.run([str(oldexe),'--help'],capture_output=True,env=env,check=True)
assert r.stdout==old.stdout;checks['existing_cli_help_exact']=True
ref=pathlib.Path(os.environ['DF_FR_FIXED_URA_ROOT']);pin='4f61a4a151603e185777da1d8e6fa6c23e2e60a528304df278734ae9b163cf0e'
status=cli('runtime-status',db,'--ura-root',ref,'--ura-manifest-sha256',pin); details=status['sources']['research-runtime'] if 'research-runtime' in status['sources'] else None
print('STATUS_KEYS',sorted(status),sorted(status['sources']),flush=True)
# Traverse the actual aggregate only to locate typed research details (never print panel).
def nodes(x):
 if isinstance(x,dict):
  yield x
  for v in x.values():yield from nodes(v)
 elif isinstance(x,list):
  for v in x:yield from nodes(v)
items=[x for x in nodes(status) if x.get('task_key') in {a['task_key'] for a in results} and 'classification' in x]
assert {x['classification'] for x in items}=={'FIXED_EXPOSED_REFERENCE_DONOR_PANEL_RESEARCH_ONLY','SYNTHETIC_ACTIVE_MECHANISM_PROBE_RESEARCH_ONLY'} and all(x['state']=='PENDING' and not x['esa_granted'] and x['result_summary']['status']=='NO_COMPLETED_RECEIPT' for x in items)
checks['owner_classifications']=sorted({x['classification'] for x in items});checks['no_panel_export']=not any('distances' in x for x in nodes(status));assert checks['no_panel_export']
rows={r['key']:r['value'] for d0 in status['domains'].values() for r in d0};assert [rows[k] for k in ['ura-base-assets','ura-additive-assets','ura-experiments','qualified','real-orders']]==[118,35,10,0,0];checks['ura_counts_and_qualification']=[118,35,10,0,0]
with ts._open(db,'ro') as conn:
 n=conn.execute("SELECT COUNT(*) FROM tasks WHERE state='PENDING'").fetchone()[0];nr=conn.execute('SELECT COUNT(*) FROM receipts').fetchone()[0];nc=conn.execute('SELECT COUNT(*) FROM fixture_worker_claims').fetchone()[0]
assert (n,nr,nc)==(2,0,0);checks['pending_receipts_claims']=[n,nr,nc]
out={'status':'PASS_SCOPED_UNIFIED_INSTALLED_ADMISSION_ONLY','checks':checks,'wall_seconds':time.monotonic()-t,'primary_research_runs':0,'real_orders':0}
(root/'actual.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out))

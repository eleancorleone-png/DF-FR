import pathlib,hashlib,json,subprocess,os,sqlite3,zipfile,csv,io,base64,time
p=pathlib.Path(os.environ['DF_FR_MERGE_ROOT']); root=p/'post3'; base=pathlib.Path(os.environ['DF_FR_BASE_ROOT']);exe=root/'venv/bin/df-fr';env=os.environ.copy();env.pop('PYTHONPATH',None);env['PYTHONDONTWRITEBYTECODE']='1'; h=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
t=time.monotonic();db=p/'controls.sqlite';before=h(db);checks={}
def cli(exe,*args):
 r=subprocess.run([str(exe),*map(str,args)],capture_output=True,env=env,timeout=30);assert r.returncode==0,r.stderr;return json.loads(r.stdout)
ref=pathlib.Path(os.environ['DF_FR_FIXED_URA_ROOT']);pin='4f61a4a151603e185777da1d8e6fa6c23e2e60a528304df278734ae9b163cf0e'
v=cli(exe,'runtime-status',db,'--ura-root',ref,'--ura-manifest-sha256',pin)
items=v['research_task_details'];assert len(items)==2 and {x['classification'] for x in items}=={'FIXED_EXPOSED_REFERENCE_DONOR_PANEL_RESEARCH_ONLY','SYNTHETIC_ACTIVE_MECHANISM_PROBE_RESEARCH_ONLY'} and all(x['state']=='PENDING' and not x['esa_granted'] and x['result_summary']['status']=='NO_COMPLETED_RECEIPT' for x in items)
assert {x['scope'] for x in v['task_history']}=={'FIXED_SYNTHETIC_ACTIVE_MECHANISM_PROBE_RESEARCH_ONLY','FIXED_EXPOSED_REFERENCE_DONOR_SELECTION_RESEARCH_ONLY'}
assert 'distances' not in json.dumps(v); checks['details']=[{k:x[k] for k in ('classification','scope','state','receipt_status','qualification','esa_granted','real_orders','result_summary')} for x in items]
rows={r['key']:r['value'] for d in v['domains'].values() for r in d};assert [rows[k] for k in ['ura-base-assets','ura-additive-assets','ura-experiments','qualified','real-orders','fixed-active-probe-receipts','fixed-reference-donor-receipts']]==[118,35,10,0,0,0,0]
checks['ura_tasks_qualification']=[118,35,10,0,0,0,0]
with sqlite3.connect(db.as_uri()+'?mode=ro',uri=True) as conn:
 counts=[conn.execute(q).fetchone()[0] for q in ("SELECT COUNT(*) FROM tasks WHERE state='PENDING'","SELECT COUNT(*) FROM receipts","SELECT COUNT(*) FROM fixture_worker_claims")]
assert counts==[2,0,0] and h(db)==before;checks['pending_receipts_claims']=counts;checks['db_unchanged']=True
old=base/'venv/bin/df-fr';empty=base/'empty.sqlite';before0=h(empty)
def normalize(x):
 if isinstance(x,dict):return {k:normalize(v) for k,v in x.items() if k not in ('read_at','runtime_version')}
 if isinstance(x,list):return [normalize(v) for v in x]
 if x in ('0.5.14.post1','0.5.14.post3'):return 'VERSION'
 return x
assert normalize(cli(old,'runtime-status',empty))==normalize(cli(exe,'runtime-status',empty)) and h(empty)==before0;checks['old_empty_shape_exact_except_version_time']=True
assert subprocess.check_output([str(old),'--help'],env=env)==subprocess.check_output([str(exe),'--help'],env=env);checks['cli_help_exact']=True
with zipfile.ZipFile(next((root/'dist').glob('*.whl'))) as z:
 rec=next(n for n in z.namelist() if n.endswith('/RECORD'));entries=list(csv.reader(io.StringIO(z.read(rec).decode())))
 for n,d,s in entries:
  if n==rec:continue
  b=z.read(n);assert int(s)==len(b) and d=='sha256='+base64.urlsafe_b64encode(hashlib.sha256(b).digest()).decode().rstrip('=')
 names=[n for n in z.namelist() if n.startswith('df_fr_runtime/') and not n.endswith('/')]
 assert len(names)==58 and all(z.read(n)==(root/'candidate/src'/n).read_bytes() for n in names)
 checks['package_source_exact']=58;checks['record_verified']=len(entries)-1
out={'status':'PASS_SCOPED_UNIFIED_INSTALLED_ADMISSION_AND_READ_ONLY_PROJECTION','checks':checks,'wall_seconds':time.monotonic()-t,'primary_research_runs':0,'real_orders':0};(root/'actual.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out))

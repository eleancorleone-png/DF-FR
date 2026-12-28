import pathlib,hashlib,zipfile,json,subprocess,sys,os,shutil,base64,csv,io,time
root=pathlib.Path(os.environ['DF_FR_CANDIDATE_ROOT']); ref=pathlib.Path(os.environ['DF_FR_FIXED_URA_ROOT']); pin='4f61a4a151603e185777da1d8e6fa6c23e2e60a528304df278734ae9b163cf0e'; h=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
t=time.monotonic(); checks={}; env=os.environ.copy();env.pop('PYTHONPATH',None);env['PYTHONDONTWRITEBYTECODE']='1';py=root/'venv/bin/python'; exe=root/'venv/bin/df-fr'
def cli(*args,old=False,reason=None):
 e=env.copy()
 if old:e['PYTHONPATH']=str(root/'source/src')
 cmd=[str(py),'-m','df_fr_runtime.cli'] if old else [str(exe)]
 r=subprocess.run(cmd+list(map(str,args)),capture_output=True,env=e,timeout=30)
 if reason: assert r.returncode==2 and not r.stdout and json.loads(r.stderr)['reason']==reason;return reason
 assert r.returncode==0,r.stderr
 return json.loads(r.stdout)
def q(k,pin=pin,r=ref,**kw):return cli('ura-reference',r,k,'--manifest-sha256',pin,**kw)
with zipfile.ZipFile(next((root/'dist').glob('*.whl'))) as z:
 names=z.namelist();record=next(n for n in names if n.endswith('/RECORD')); entries=list(csv.reader(io.StringIO(z.read(record).decode())))
 for n,d,s in entries:
  if n==record:continue
  b=z.read(n);assert int(s)==len(b) and d=='sha256='+base64.urlsafe_b64encode(hashlib.sha256(b).digest()).decode().rstrip('=')
 package=[n for n in names if n.startswith('df_fr_runtime/') and not n.endswith('/')]
 assert len(package)==56 and all(z.read(n)==(root/'candidate/src'/n).read_bytes() for n in package)
 checks['wheel_record_entries']=len(entries)-1;checks['package_source_exact']=len(package)
r=subprocess.run([str(py),'-B','-c','import df_fr_runtime,importlib.metadata;print(df_fr_runtime.__version__,importlib.metadata.version("df-fr-runtime"))'],capture_output=True,env=env,check=True);assert r.stdout.strip()==b'0.5.14.post1 0.5.14.post1';checks['version']=r.stdout.decode().strip()
m=json.loads((ref/'URA-LIVE-REFERENCE.json').read_text());refs={**m['base_files'],'URA-LIVE-REFERENCE.json':pin}
for x in m['additive_deltas']:refs.update({x['asset_file']:x['asset_sha256'],x['evidence_file']:x['evidence_sha256']})
assert len(refs)==76 and all(h(ref/n)==v for n,v in refs.items())
checks['reference_files_before']=76
for group,k in [('X06','URA-X06G-RELATIVE-REFERENCE-ALLOCATION-20261227-1'),('X01','URA-X01C-R1-PHYSICAL-INVENTORY-LAG-20261227-1')]:
 a=q(group);b=q(k); assert not a['esa_granted'] and not a['task_admission'] and not a['registry_admission'] and b['asset']==next(x for x in a['additive_assets'] if x['asset_id']==k)
checks['negative_research_asset_group_and_direct_lookup']=2
db=root/'empty.sqlite';cli('task-init',db);cli('registry-init',db);before=h(db)
v=cli('runtime-status',db,'--ura-root',ref,'--ura-manifest-sha256',pin);rows={r['key']:r['value'] for d in v['domains'].values() for r in d}
assert len(v['domains'])==7 and [rows[k] for k in ['ura-base-assets','ura-additive-assets','ura-experiments','qualified','real-orders']]==[118,35,10,0,0] and rows['ura-execution']=='RESEARCH_ONLY_NO_ESA' and h(db)==before
checks['seven_domains_counts']=[118,35,10,0,0];checks['db_unchanged']=True
checks['wrong_pin']=q('X06','0'*64,reason='MANIFEST_HASH_OR_PATH_MISMATCH')
checks['unknown_selector']=q('URA-NOT-IN-FIXED-DELIVERY',reason='REFERENCE_NOT_FOUND')
checks['prepatch_latest_refusal']=q('X06',old=True,reason='DELTA_LIMIT')
subset=root/'subset';shutil.copytree(ref,subset);m['additive_deltas']=m['additive_deltas'][:2];(subset/'URA-LIVE-REFERENCE.json').write_text(json.dumps(m,sort_keys=True,separators=(',',':'),ensure_ascii=False));small=h(subset/'URA-LIVE-REFERENCE.json')
assert q('X05',small,subset)==q('X05',small,subset,old=True);checks['old_two_delta_exact']=True
a=cli('runtime-status',db,old=True);b=cli('runtime-status',db);print('NO_OPTION_KEYS',sorted(a),sorted(b))
def strip(x):
 if isinstance(x,dict):return {k:strip(v) for k,v in x.items() if k not in ('read_at','runtime_version')}
 if isinstance(x,list):return [strip(v) for v in x]
 if x in ('0.5.14','0.5.14.post1'):return 'VERSION'
 return x
assert strip(a)==strip(b);checks['old_no_option_shape_except_version_time']=True
assert h(db)==before and all(h(ref/n)==v for n,v in refs.items());checks['reference_files_after']=76
out={'status':'PASS_SCOPED_INSTALLED_URA35_CANDIDATE','checks':checks,'wall_seconds':time.monotonic()-t,'scientific_runs':0,'real_orders':0,'production_deploy':False}
(root/'actual.json').write_text(json.dumps(out,sort_keys=True,indent=2)+'\n');print(json.dumps(out))

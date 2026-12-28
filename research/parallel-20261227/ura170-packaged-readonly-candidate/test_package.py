from pathlib import Path
import subprocess,sys,hashlib,json,os,time,resource,zipfile,sqlite3
h=Path.home(); old=h/'df-fr-runtime-unified-candidate-20261228-private/post3'; clone=h/'df-fr-ura170-topic-data-candidate-20261229-private'; out=h/'df-fr-ura170-packaged-candidate-20261229-private'; dest=out/'source'
def sha(x):return hashlib.sha256(x if isinstance(x,bytes) else x.read_bytes()).hexdigest()
def tree(p):return {str(x.relative_to(p)):sha(x) for x in p.rglob('*') if x.is_file() and '__pycache__' not in x.parts}
def check(v,r):
 if not v:raise ValueError(r)
start=time.monotonic(); controls=[]; log=[]; base=old/'venv/bin'; py=base/'python'; ver='0.5.14.post3+ura170.1'
ref153=h/'df-fr-ura35-resolver-20261228-private/reference'; ref170=clone/'reference170'
m153='4f61a4a151603e185777da1d8e6fa6c23e2e60a528304df278734ae9b163cf0e'; m170='4f11d1e9a088ce813344ba4be829a91e5f6a551774bd6d6b3229a135b22a7e28'; cat='332feea90d5d87e1bcbf13d03895e7baa37b90cd9f26709798aaee5c889c9d6b'
id170='URA-HMA-LONG-REFERENCE-TREND-20261228-1'; orig=old/'candidate/src/df_fr_runtime'; prior=clone/'candidate/df_fr_runtime'
pins=json.loads((out/'source-pins.json').read_text()); before={'original':tree(orig),'prior':tree(prior),'old_install':tree(old/'venv/lib/python3.12/site-packages/df_fr_runtime'),'old153':tree(ref153),'new170':tree(ref170)}
check(before['original']==pins['original_package'] and before['prior']==pins['source_clone'] and tree(dest)==pins['new_source'],'PRECOMMIT_PIN');check(sha(ref153/'URA-LIVE-REFERENCE.json')==m153 and sha(ref170/'URA-LIVE-REFERENCE.json')==m170,'REFERENCE_PIN')
env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1',PIP_NO_INDEX='1',PIP_DISABLE_PIP_VERSION_CHECK='1',PIP_NO_CACHE_DIR='1')
wheels=h/'df-fr-runtime-ura35-candidate-20261228-private/wheels'
wheel_pins={'packaging-26.3-py3-none-any.whl':'d7193f7c8e4e93f444fde0262bf90af30e16fa0ad0ad44cb553c87339b23cd1c','pip-26.3.1-py3-none-any.whl':'5a08f47025d7d2502ca1434017098ba9ad26ab253cbfde8065aa4accc0d22afb','setuptools-84.2.1-py3-none-any.whl':'ca140b45d5325a9478f880e351484f62fef15f336462e449ca0c03c873d589c2','wheel-0.48.0-py3-none-any.whl':'3217dcc807155e45db462d7ef2431f5ddda0d7273b700d05a67b271ceb1287ab'}
check(all(sha(wheels/k)==v for k,v in wheel_pins.items()),'BUILD_WHEEL_PINS')
def run(name,args,want=0,parse=False):
 a=subprocess.run(list(map(str,args)),cwd=out,env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
 q={'name':name,'exit':a.returncode,'stdout_sha256':sha(a.stdout),'stderr_sha256':sha(a.stderr),'stdout_bytes':len(a.stdout),'stderr_bytes':len(a.stderr)}
 log.append(q);(out/'step-receipts.json').write_text(json.dumps(log,sort_keys=True,indent=2)+'\n')
 check(a.returncode==want,'FAILED_'+name+':'+a.stderr.decode(errors='replace')[-600:])
 if parse:return json.loads(a.stdout if want==0 else a.stderr)
 return a.stdout
def ok(n,x):check(x,n);controls.append(n)
def norm(d):
 if isinstance(d,dict):return {k:norm(v) for k,v in d.items() if k not in ('read_at','runtime_version')}
 if isinstance(d,list):return [norm(x) for x in d]
 return d
try:
 vers=run('build_tool_versions',[py,'-B','-c','import importlib.metadata as m;print(",".join(m.version(n) for n in ("pip","setuptools","wheel","packaging")))']).decode().strip();ok('locked_build_tools',vers=='26.3.1,84.2.1,0.48.0,26.3')
 run('offline_build',[py,'-B','-m','pip','wheel','--no-deps','--no-build-isolation','--no-index','--no-cache-dir','--wheel-dir',out/'dist',dest])
 ws=list((out/'dist').glob('*.whl'));ok('one_wheel',len(ws)==1);wheel=ws[0]
 with zipfile.ZipFile(wheel) as z:
  pkg={n[len('df_fr_runtime/'):]:sha(z.read(n)) for n in z.namelist() if n.startswith('df_fr_runtime/') and not n.endswith('/')}
  ok('wheel_all_package_sources',pkg==tree(dest/'src/df_fr_runtime'));ok('wheel_catalog_pin',pkg['reviewed-topic-catalog.json']==cat)
  meta=z.read([n for n in z.namelist() if n.endswith('.dist-info/METADATA')][0]).decode();ok('metadata_version_and_base_dependencies','Version: '+ver+'\n' in meta and 'Requires-Python: <3.14,>=3.12' in meta and all('extra ==' in x for x in meta.splitlines() if x.startswith('Requires-Dist:')))
  (out/'wheel-metadata.txt').write_text(meta)
 run('isolated_venv',[sys.executable,'-B','-m','venv','--without-pip',out/'venv'])
 vpy=out/'venv/bin/python';cli=out/'venv/bin/df-fr'
 run('offline_install',[py,'-B','-m','pip','--python',vpy,'install','--no-deps','--no-index','--no-cache-dir',wheel])
 ok('installed_all_package_sources',tree(out/'venv/lib/python3.12/site-packages/df_fr_runtime')==pkg)
 def lookup(n,c,r,m,s,p=None,w=0):
  args=[c,'ura-reference',r,s,'--manifest-sha256',m]
  if p:args+=['--topic-catalog-sha256',p]
  return run(n,args,w,parse=w==2)
 a=lookup('old153_baseline',base/'df-fr',ref153,m153,'URA-R02-1');b=lookup('installed153',cli,ref153,m153,'URA-R02-1')
 ok('old153_exact',a==b and sha(b)=='25cf72bec13d00a1f1ffc46232a9186f395e7342405cfcb4d6902d7f97707779')
 c=json.loads(lookup('installed170',cli,ref170,m170,id170,cat));ok('new170_lookup',c['additive_asset_count']==52 and c['base_asset_count']==118 and c['experiment_count']==10 and c['asset']['asset_id']==id170 and c['esa_granted'] is False and c['task_admission'] is False)
 q=lookup('installed170_wrong_catalog',cli,ref170,m170,id170,'0'*64,2);ok('wrong_catalog_refuses',q=={'status':'REFUSED','reason':'TOPIC_CATALOG_HASH_OR_PATH_MISMATCH','real_orders':0})
 db=out/'isolated-empty.sqlite';run('new_empty_task_store',[cli,'task-init',db]);dbpin=sha(db)
 def status(n,cmd,r=None,m=None,p=None,w=0):
  args=[cmd,'runtime-status',db]
  if r:args+=['--ura-root',r,'--ura-manifest-sha256',m]
  if p:args+=['--ura-topic-catalog-sha256',p]
  return run(n,args,w,True)
 prior0=status('old_status_no_reference',base/'df-fr'); new0=status('new_status_no_reference',cli);ok('old_default_shape_exact_excluding_clock_version',norm(prior0)==norm(new0))
 prior153=status('old_status153',base/'df-fr',ref153,m153);new153=status('new_status153',cli,ref153,m153);ok('old_153_status_unchanged_excluding_clock_version',norm(prior153)==norm(new153))
 n170=status('new_status170',cli,ref170,m170,cat);rows={r['key']:r for v in n170['domains'].values() for r in v}
 ok('seven_domains',set(n170['domains'])=={'overview','arena','market','research','resources','attention','controls'} and n170['runtime_version']==ver)
 ok('read_only_reference_counts',all((rows[k]['value'],rows[k]['status'],rows[k]['source'])==(v,'READ_ONLY','ura-reference') for k,v in [('ura-base-assets',118),('ura-additive-assets',52),('ura-experiments',10)]))
 sr=n170['sources']['ura-reference'];ok('explicit_source_provenance_and_no_esa',sr['topic_catalog_sha256']==cat and sr['manifest_sha256']==m170 and sr['scope']=='RESEARCH_ONLY_NO_ESA' and sr['esa_granted'] is False and sr['registry_admission'] is False and rows['ura-execution']['value']=='RESEARCH_ONLY_NO_ESA' and rows['ura-execution']['status']=='NOT_ENABLED')
 for name,r,m,p,reason in [('missing_topic_pin',ref170,m170,None,'TOPIC_CATALOG_PIN_REQUIRED'),('wrong_topic_pin',ref170,m170,'0'*64,'TOPIC_CATALOG_HASH_OR_PATH_MISMATCH'),('pin_without_reference',None,None,cat,'URA_CATALOG_REQUIRES_REFERENCE')]:
  x=status(name,cli,r,m,p,2);ok(name+'_fail_closed',x=={'status':'REFUSED','reason':reason,'real_orders':0} and log[-1]['stdout_bytes']==0)
 ok('db_unchanged_no_tasks',sha(db)==dbpin and n170['task_history']==[]);ok('all_prior_unchanged',before=={'original':tree(orig),'prior':tree(prior),'old_install':tree(old/'venv/lib/python3.12/site-packages/df_fr_runtime'),'old153':tree(ref153),'new170':tree(ref170)})
 (out/'runtime-status170.json').write_text(json.dumps(n170,sort_keys=True,indent=2)+'\n')
 result={'status':'PASS_SCOPED_PACKAGED_URA170_READONLY','version':ver,'controls':controls,'build_dependencies':wheel_pins,'wheel_name':wheel.name,'wheel_sha256':sha(wheel),'wheel_bytes':wheel.stat().st_size,'wheel_package_file_count':len(pkg),'catalog_sha256':cat,'manifest_170':m170,'old153_stdout_sha256':sha(b),'all_prior_unchanged':True,'db_unchanged':True,'scope':'ISOLATED_POST3_DERIVATIVE_NOT_POST4_OR_PRODUCTION','real_orders':0,'worker_runs':0,'market_rows':0,'fees':0,'wall_s':time.monotonic()-start,'maxrss_child_kib':resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss,'steps':log}
except Exception as e:
 result={'status':'HOLD','controls':controls,'reason':str(e).replace(str(h),'<home>'),'steps':log}
(out/'actual.json').write_text(json.dumps(result,sort_keys=True,indent=2)+'\n');print(json.dumps(result,sort_keys=True))
if result['status']=='HOLD':sys.exit(1)

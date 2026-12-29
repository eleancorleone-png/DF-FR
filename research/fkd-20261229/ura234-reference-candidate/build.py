from pathlib import Path
import base64,csv,hashlib,json,os,shutil,subprocess,sys,time,zipfile
os.umask(0o077)
R=Path(__file__).resolve().parent; F=R/'fetched'; t=time.monotonic()
old=R.parent/'df-fr-ura220-cold-20261229-private'/'reference220'
K=R.parent/'df-fr-ket-monthly-declared-profile-20261229-private'/'prepared-r5'
base=K/'candidate'; prior=K/'actual-run/venv/bin/python'
def sha(b):return hashlib.sha256(b).hexdigest()
def h(p):return sha(p.read_bytes())
def git(b):return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
def canon(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def save(n,v):
 p=R/n
 with p.open('xb') as f:f.write(canon(v));f.flush();os.fsync(f.fileno())
 return h(p)
def run(*args,okay=True,env=None):
 q=subprocess.run(list(map(str,args)),capture_output=True,timeout=120,env=env or dict(os.environ,PIP_NO_INDEX='1',PIP_DISABLE_PIP_VERSION_CHECK='1',PYTHONDONTWRITEBYTECODE='1'))
 if okay and q.returncode:raise RuntimeError('COMMAND_FAILED_'+str(q.returncode)+'_'+q.stderr[-500:].decode(errors='replace'))
 return q
OP='e00b85f2f532c4b46f681d42339d33734055190606aa61ac529d07ff41322862';OC='0dbf234dfe2917464dd10b9062d185f048ab181f3eb2ec7c47b2155a24bfeca0'
NP='bbb22a9eb61c454213ca37c817b1174b34f7064e5a5d3a80cb9780dea8489fab'
lock=json.loads((R/'prelock.json').read_bytes())
assert lock['script_sha256']==h(Path(__file__)) and lock['new_manifest_sha256']==h(F/'manifest.raw')==NP
assert git((F/'manifest.raw').read_bytes())=='fc0575ccba4d8e4a0d0f7d676130f59c9ce20de8'
assert h(old/'URA-LIVE-REFERENCE.json')==OP and h(base/'src/df_fr_runtime/reviewed-topic-catalog.json')==OC
assert h(K/'source-map.json')=='e0cb7ed4823acc261b8923eb23298780e9d3e8b510f6fee1219fe0b9f22e6631'
m0=json.loads((old/'URA-LIVE-REFERENCE.json').read_bytes());m=json.loads((F/'manifest.raw').read_bytes())
assert len(m0['additive_deltas'])==102 and len(m['additive_deltas'])==116 and m['additive_deltas'][:102]==m0['additive_deltas']
assert {k:v for k,v in m.items() if k!='additive_deltas'}=={k:v for k,v in m0.items() if k!='additive_deltas'}
cat0=json.loads((base/'src/df_fr_runtime/reviewed-topic-catalog.json').read_bytes());cat=json.loads(canon(cat0));assert len(cat['topics'])==65 and len(cat['reviewed_manifests'])==5
files=dict(m0['base_files'])
for d in m0['additive_deltas']:
 files[d['asset_file']]=d['asset_sha256'];files[d['evidence_file']]=d['evidence_sha256']
dest=R/'reference234';dest.mkdir(mode=0o700)
for n,d in files.items():
 f=(old/n).resolve();assert old in f.parents and h(f)==d
 target=dest/n;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(f.read_bytes());assert h(target)==d
paths=json.loads((F/'paths.json').read_bytes());assert len(paths)==14
ids=[];verified=[]
for i,d in enumerate(m['additive_deltas'][102:]):
 a=(F/f'{i}.asset.raw').read_bytes();e=(F/f'{i}.evidence.raw').read_bytes();rr=(F/f'{i}.result.raw').read_bytes();av=json.loads(a);ev=json.loads(e);path=paths[i]
 assert sha(a)==d['asset_sha256'] and sha(e)==d['evidence_sha256'] and sha(rr)==ev['raw_result_sha256'] and git(rr)==path['sha'] and len(rr)==path['size'] and ev['new_source_result_ref']=='git:blob:'+path['sha'] and path['commit']==d['result_commit']==ev['result_commit']
 assert path['path'].startswith('research/fkd-20261229/') and 'binance' not in path['path'].lower() and '/public-noncommercial-aggregates/' not in path['path']
 assert av['asset_id']==ev['new_asset_id'] and av['content_hash']==ev['new_asset_content_hash']==sha(canon({k:v for k,v in av.items() if k!='content_hash'}))
 assert av['reuse_scope']==['research'] and av['real_execution_authorized'] is False and ev['esa_granted'] is False and ev['real_execution_authorized'] is False
 assert all(ev[k] is True for k in ('prior_assets_preserved','prior_experiment_pool_preserved','no_OOS_read','no_new_fees')) and ev['parent_ura_commit']=='e9d8e498b9ec8b475939133625c984c5f768c303'
 refs=[x for x in av['evidence_refs'] if x['ref']==ev['new_source_result_ref'] and x['sha256']==ev['raw_result_sha256']];assert len(refs)==1
 assert d['asset_file'] not in cat['topics'] and av['asset_id'] not in ids
 cat['topics'][d['asset_file']]={'manifest_entry':d,'experiment_id':ev['experiment_id'],'parent_assets':ev['base_assets'],'asset_id':av['asset_id'],'asset_content_hash':av['content_hash'],'result_ref':ev['new_source_result_ref'],'result_sha256':ev['raw_result_sha256'],'result_path':path['path']}
 ids.append(av['asset_id'])
 verified.append({'asset_id':av['asset_id'],'asset_content_hash':av['content_hash'],'asset_sha256':sha(a),'evidence_sha256':sha(e),'result_commit':path['commit'],'result_path':path['path'],'result_ref':ev['new_source_result_ref'],'result_sha256':sha(rr),'result_bytes':len(rr),'scope_note':refs[0]['scope_note']})
 for n,b in [(d['asset_file'],a),(d['evidence_file'],e)]:
  p=dest/n;assert not p.exists();p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
assert len(cat['topics'])==79
cat['reviewed_manifests'][NP]=[d['asset_file'] for d in m['additive_deltas'] if d['asset_file'] in cat['topics']]
assert len(cat['reviewed_manifests'][NP])==79 and all(cat['topics'][k]==v for k,v in cat0['topics'].items()) and all(cat['reviewed_manifests'][k]==v for k,v in cat0['reviewed_manifests'].items())
(dest/'URA-LIVE-REFERENCE.json').write_bytes((F/'manifest.raw').read_bytes());assert h(dest/'URA-LIVE-REFERENCE.json')==NP
save('source-result-verification.json',verified);CP=save('reviewed-topic-catalog.json',cat)
assert len(canon(cat))<1024*1024 and len((F/'manifest.raw').read_bytes())<65536
oldmap=json.loads((K/'source-map.json').read_bytes())['new'];assert all(h(base/n)==x for n,x in oldmap.items())
candidate=R/'candidate';shutil.copytree(base,candidate,ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
pkg=candidate/'src/df_fr_runtime';(pkg/'reviewed-topic-catalog.json').write_bytes((R/'reviewed-topic-catalog.json').read_bytes())
v0='0.5.14.post3+ura170.1.ebr05.faber1.ket01.sourcebound2.pair1.readside1.cultivation1.declared1.ura220';v1=v0+'.ura234'
for p in (candidate/'pyproject.toml',pkg/'__init__.py'):
 s=p.read_text();assert s.count(v0)==1;p.write_text(s.replace(v0,v1))
newmap={str(p.relative_to(candidate)):h(p) for p in candidate.rglob('*') if p.is_file()}
assert set(newmap)==set(oldmap)
changes=sorted(k for k in oldmap if oldmap[k]!=newmap[k]);assert set(changes)=={'pyproject.toml','src/df_fr_runtime/__init__.py','src/df_fr_runtime/reviewed-topic-catalog.json'}
save('source-map.json',{'base':oldmap,'new':newmap,'changed':changes})
# No resolver core changes; new package only. Build from disposable copy.
assert h(pkg/'ura_reference.py')==h(base/'src/df_fr_runtime/ura_reference.py')
shutil.copytree(candidate,R/'src-copy');run(prior,'-m','pip','wheel','--no-index','--no-deps','--no-build-isolation','-w',R/'dist',R/'src-copy')
wheel,=list((R/'dist').glob('df_fr_runtime*.whl'));packaged={k[4:]:v for k,v in newmap.items() if k.startswith('src/df_fr_runtime/')}
with zipfile.ZipFile(wheel) as z:
 assert all(sha(z.read(n))==v for n,v in packaged.items());rec,=[n for n in z.namelist() if n.endswith('.dist-info/RECORD')]
 wr=0
 for n,d,size in csv.reader(z.read(rec).decode().splitlines()):
  if not d:assert n==rec;continue
  b=z.read(n);assert d=='sha256='+base64.urlsafe_b64encode(hashlib.sha256(b).digest()).decode().rstrip('=') and len(b)==int(size);wr+=1
run(prior,'-m','venv','--without-pip',R/'venv');py=R/'venv/bin/python';cli=R/'venv/bin/df-fr'
run(prior,'-m','pip','--python',py,'install','--no-index','--no-deps',wheel)
site=R/'venv/lib/python3.12/site-packages';assert all(h(site/n)==v for n,v in packaged.items());rec,=list(site.glob('df_fr_runtime-*.dist-info/RECORD'))
ir=0
for n,d,size in csv.reader(rec.read_text().splitlines()):
 if not d:continue
 p=(site/n).resolve();assert p.is_relative_to(R/'venv');b=p.read_bytes();assert d=='sha256='+base64.urlsafe_b64encode(hashlib.sha256(b).digest()).decode().rstrip('=') and len(b)==int(size);ir+=1
# Every lookup independent process, suppress full body in output, retain identity only.
def check(selector,mirror,pin,catalog,expected_id=None,reason=None):
 args=[cli,'ura-reference',mirror,selector,'--manifest-sha256',pin]
 if catalog is not None:args+=['--topic-catalog-sha256',catalog]
 z=run(*args,okay=False)
 if reason is not None:
  assert z.returncode==2 and not z.stdout and json.loads(z.stderr)['reason']==reason,(reason,z.returncode,z.stderr[-300:]);return {'reason':reason}
 assert z.returncode==0 and not z.stderr
 v=json.loads(z.stdout)
 count=102 if pin==OP else 116
 assert (v['base_asset_count'],v['additive_asset_count'],v['experiment_count'])==(118,count,10) and all(v[k] is False for k in ('esa_granted','real_execution_authorized','registry_admission','task_admission')) and v['real_orders']==0
 if expected_id:
  assert v['asset']['asset_id']==expected_id['asset_id'] and v['asset']['content_hash']==expected_id['asset_content_hash']
  tr=v['research_topic_reference'];assert tr['result_sha256']==expected_id['result_sha256'] and tr['result_ref']==expected_id['result_ref'] and tr['scope']=='REFERENCE_ONLY_NOT_EXPERIMENT_POOL' and tr['task_admission'] is False
 return {'stdout_sha256':sha(z.stdout),'base_count':v['base_asset_count'],'additive_count':v['additive_asset_count'],'asset_id':v.get('asset',{}).get('asset_id'),'asset_hash':v.get('asset',{}).get('content_hash'),'scope':v['scope'],'no_admission':True}
look=[check(v['asset_id'],dest,NP,CP,v) for v in verified]
old_id='URA-KET-DP-CULTIVATION-HISTORICAL-20261229-1';oldread=check(old_id,old,OP,CP);assert oldread['asset_hash']=='2829559d542deade768551603b213abf31f4511b0327ce215d753a92c3992340'
last=verified[-1];reopen=check(last['asset_id'],dest,NP,CP,last);assert reopen==look[-1]
neg={ 'wrong_catalog':check(last['asset_id'],dest,NP,'0'*64,reason='TOPIC_CATALOG_HASH_OR_PATH_MISMATCH'),'wrong_manifest':check(last['asset_id'],dest,OP,CP,reason='MANIFEST_HASH_OR_PATH_MISMATCH'),'no_catalog':check(last['asset_id'],dest,NP,None,reason='DELTA_LIMIT'),'unknown_asset':check('URA-NONEXISTENT-CONTROL',dest,NP,CP,reason='REFERENCE_NOT_FOUND')}
# Reuse historical base mirrors, not old economic experiments; confirm all bytes unchanged.
assert all(h(old/n)==v for n,v in files.items()) and h(old/'URA-LIVE-REFERENCE.json')==OP and all(h(base/n)==v for n,v in oldmap.items())
for d in m['additive_deltas']:assert h(dest/d['asset_file'])==d['asset_sha256'] and h(dest/d['evidence_file'])==d['evidence_sha256']
summary={'status':'PASS_ISOLATED_URA234_REFERENCE_ONLY','version':v1,'old_manifest_sha256':OP,'new_manifest_sha256':NP,'old_catalog_sha256':OC,'new_catalog_sha256':CP,'manifest_commit':'fd7e70730d37ddb41ebd95e0824cc70584d4daad','manifest_blob':'fc0575ccba4d8e4a0d0f7d676130f59c9ce20de8','old_additive_count':102,'new_additive_count':116,'base_count':118,'new_assets':14,'old_topic_count':65,'new_topic_count':79,'old_prefix_and_membership_exact':True,'source_map_sha256':h(R/'source-map.json'),'wheel_sha256':h(wheel),'source_files':len(packaged),'changed_files':changes,'core_resolver_unchanged':True,'reader_sha256':h(pkg/'ura_reference.py'),'wheel_record_checks':wr,'installed_record_checks':ir,'lookup_receipts':look,'old_lookup':oldread,'new_reopen_equal':reopen==look[-1],'negative_controls':neg,'old_mirror_unchanged':True,'old_source_unchanged':True,'new_market_gets':0,'frozen_reads':0,'real_orders':0,'worker_runs':0,'formal_deployment':False,'knowledge_consumption':'REFERENCE_LOOKUP_ONLY_NOT_AUTOMATIC_CANDIDATE_GENERATION','wall_seconds':time.monotonic()-t}
save('receipt.json',summary);print(json.dumps({k:v for k,v in summary.items() if k!='lookup_receipts'},ensure_ascii=False))

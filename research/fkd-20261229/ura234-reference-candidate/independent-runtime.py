from pathlib import Path
import json,hashlib,os,csv,base64,zipfile,subprocess
R=Path('/home/northstarlab/df-fr-ura234-increment-20261229-private')
O=R.parent/'df-fr-ura220-cold-20261229-private'/'reference220'
K=R.parent/'df-fr-ket-monthly-declared-profile-20261229-private'/'prepared-r5'
B=K/'candidate';N=R/'candidate';M=R/'reference234';F=R/'fetched'
def sha(b):return hashlib.sha256(b).hexdigest()
def h(p):return sha(p.read_bytes())
def j(p):return json.loads(p.read_bytes())
checks=0
def eq(a,b):
 global checks
 checks+=1
 assert a==b,(a,b)
r=j(R/'receipt.json');pre=j(R/'prelock.json')
eq(pre['script_sha256'],h(R/'build.py'));eq(pre['new_manifest_sha256'],h(M/'URA-LIVE-REFERENCE.json'))
old=j(O/'URA-LIVE-REFERENCE.json');new=j(M/'URA-LIVE-REFERENCE.json')
OP='e00b85f2f532c4b46f681d42339d33734055190606aa61ac529d07ff41322862';NP='bbb22a9eb61c454213ca37c817b1174b34f7064e5a5d3a80cb9780dea8489fab';OC='0dbf234dfe2917464dd10b9062d185f048ab181f3eb2ec7c47b2155a24bfeca0';NC='2bf9a97c64f4279475ea2600dfcdd4dd9308ea2d897ca8deec83fd2f715e56b7'
eq(h(O/'URA-LIVE-REFERENCE.json'),OP);eq(h(M/'URA-LIVE-REFERENCE.json'),NP)
eq(new['additive_deltas'][:102],old['additive_deltas']);eq(new['base_files'],old['base_files'])
files=dict(new['base_files'])
for d in new['additive_deltas']:
 files[d['asset_file']]=d['asset_sha256'];files[d['evidence_file']]=d['evidence_sha256']
eq(len(files),237)
for name,digest in files.items():eq(h(M/name),digest)
oldfiles=dict(old['base_files'])
for d in old['additive_deltas']:
 oldfiles[d['asset_file']]=d['asset_sha256'];oldfiles[d['evidence_file']]=d['evidence_sha256']
for name,digest in oldfiles.items():eq(h(O/name),digest);eq((O/name).read_bytes(),(M/name).read_bytes())
path='src/df_fr_runtime/reviewed-topic-catalog.json'
eq(h(B/path),OC);eq(h(N/path),NC);eq(h(R/'reviewed-topic-catalog.json'),NC)
co,cn=j(B/path),j(N/path);eq(len(co['topics']),65);eq(len(cn['topics']),79)
eq({k:cn['topics'][k] for k in co['topics']},co['topics']);eq({k:cn['reviewed_manifests'][k] for k in co['reviewed_manifests']},co['reviewed_manifests'])
eq(cn['reviewed_manifests'][NP],[d['asset_file'] for d in new['additive_deltas'] if d['asset_file'] in cn['topics']])
for i,d in enumerate(new['additive_deltas'][102:]):
 a,e=j(F/f'{i}.asset.raw'),j(F/f'{i}.evidence.raw');q=cn['topics'][d['asset_file']]
 eq(q['manifest_entry'],d);eq(q['asset_id'],a['asset_id']);eq(q['asset_content_hash'],a['content_hash']);eq(q['parent_assets'],e['base_assets'])
 eq(q['result_ref'],e['new_source_result_ref']);eq(q['result_sha256'],e['raw_result_sha256']);eq(q['result_sha256'],h(F/f'{i}.result.raw'))
 eq('reviewed_parent' in q,False);eq(q['result_path'].startswith('research/fkd-20261229/'),True);eq('public-noncommercial-aggregates' not in q['result_path'],True)
oldmap=j(K/'source-map.json')['new'];newmap=j(R/'source-map.json')
eq(h(K/'source-map.json'),'e0cb7ed4823acc261b8923eb23298780e9d3e8b510f6fee1219fe0b9f22e6631');eq(newmap['base'],oldmap)
eq(h(R/'source-map.json'),r['source_map_sha256']);eq(set(newmap['new']),set(oldmap))
for name,v in oldmap.items():eq(h(B/name),v);eq(h(N/name),newmap['new'][name])
changed={k for k,v in oldmap.items() if newmap['new'][k]!=v}
eq(changed,{'pyproject.toml','src/df_fr_runtime/__init__.py',path});oldv='0.5.14.post3+ura170.1.ebr05.faber1.ket01.sourcebound2.pair1.readside1.cultivation1.declared1.ura220'
for p in ['pyproject.toml','src/df_fr_runtime/__init__.py']:eq((N/p).read_text(),(B/p).read_text().replace(oldv,oldv+'.ura234'))
eq(h(N/'src/df_fr_runtime/ura_reference.py'),h(B/'src/df_fr_runtime/ura_reference.py'))
wheel,=list((R/'dist').glob('df_fr_runtime*.whl'));eq(h(wheel),r['wheel_sha256'])
pack={k[4:]:v for k,v in newmap['new'].items() if k.startswith('src/df_fr_runtime/')};eq(len(pack),75)
wr=0
with zipfile.ZipFile(wheel) as z:
 for p,d in pack.items():eq(sha(z.read(p)),d)
 rec,=[p for p in z.namelist() if p.endswith('.dist-info/RECORD')]
 for p,d,size in csv.reader(z.read(rec).decode().splitlines()):
  if not d:continue
  b=z.read(p);eq(d,'sha256='+base64.urlsafe_b64encode(hashlib.sha256(b).digest()).decode().rstrip('='));eq(len(b),int(size));wr+=1
eq(wr,79)
site=R/'venv/lib/python3.12/site-packages';ir=0
for p,d in pack.items():eq(h(site/p),d)
rec,=list(site.glob('df_fr_runtime-*.dist-info/RECORD'))
for p,d,size in csv.reader(rec.read_text().splitlines()):
 if not d:continue
 f=(site/p).resolve();eq(f.is_relative_to(R/'venv'),True);b=f.read_bytes();eq(d,'sha256='+base64.urlsafe_b64encode(hashlib.sha256(b).digest()).decode().rstrip('='));eq(len(b),int(size));ir+=1
eq(ir,83)
# Only the installed, documented read-only CLI; no install/build/Worker.
def call(root,selector,pin,cat=None):
 cmd=[str(R/'venv/bin/df-fr'),'ura-reference',str(root),selector,'--manifest-sha256',pin]
 if cat is not None:cmd+=['--topic-catalog-sha256',cat]
 return subprocess.run(cmd,capture_output=True,timeout=60,env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1'))
for i,item in enumerate(r['lookup_receipts']):
 z=call(M,item['asset_id'],NP,NC);eq(z.returncode,0);eq(z.stderr,b'');eq(sha(z.stdout),item['stdout_sha256']);v=json.loads(z.stdout)
 e=j(F/f'{i}.evidence.raw');eq(v['asset']['content_hash'],item['asset_hash']);eq(v['asset']['asset_id'],e['new_asset_id'])
 eq((v['base_asset_count'],v['additive_asset_count'],v['experiment_count']),(118,116,10));eq(v['scope'],'RESEARCH_ONLY_NO_ESA');eq(v['real_orders'],0)
 eq(all(v[k] is False for k in ('esa_granted','real_execution_authorized','registry_admission','task_admission')),True)
 tr=v['research_topic_reference'];eq(tr['result_ref'],e['new_source_result_ref']);eq(tr['result_sha256'],e['raw_result_sha256']);eq(tr['scope'],'REFERENCE_ONLY_NOT_EXPERIMENT_POOL');eq(tr['task_admission'],False)
old_item=r['old_lookup'];z=call(O,old_item['asset_id'],OP,NC);eq(z.returncode,0);eq(sha(z.stdout),old_item['stdout_sha256'])
last=r['lookup_receipts'][-1];z=call(M,last['asset_id'],NP,NC);eq(z.returncode,0);eq(sha(z.stdout),last['stdout_sha256'])
for selector,pin,cat,reason in [(last['asset_id'],NP,'0'*64,'TOPIC_CATALOG_HASH_OR_PATH_MISMATCH'),(last['asset_id'],OP,NC,'MANIFEST_HASH_OR_PATH_MISMATCH'),(last['asset_id'],NP,None,'DELTA_LIMIT'),('URA-NONEXISTENT-CONTROL',NP,NC,'REFERENCE_NOT_FOUND')]:
 z=call(M,selector,pin,cat);eq(z.returncode,2);eq(z.stdout,b'');eq(json.loads(z.stderr)['reason'],reason)
for n,d in files.items():eq(h(M/n),d)
for n,d in oldfiles.items():eq(h(O/n),d)
for n,d in oldmap.items():eq(h(B/n),d)
out={'status':'PASS_INDEPENDENT_URA234_READ_ONLY_RUNTIME','checks':checks,'catalog_sha256':NC,'manifest_sha256':NP,'runtime_wheel_sha256':h(wheel),'source_files':len(pack),'changed_files':sorted(changed),'wheel_record_checks':wr,'installed_record_checks':ir,'base_count':118,'additive_count':116,'new_asset_lookups':14,'old_manifest_lookup':1,'reopen_lookup':1,'reject_controls':4,'old_mirror_unchanged':True,'new_mirror_unchanged':True,'old_source_unchanged':True,'scope':'READ_ONLY_REFERENCE_NOT_AUTOMATIC_KNOWLEDGE_CONSUMPTION','worker_runs':0,'market_gets':0,'real_orders':0,'formal_qualification':'NOT_EVALUATED','formal_deployment':False}
os.umask(0o077)
with (R/'independent-runtime.json').open('x') as f:json.dump(out,f,indent=2);f.write('\n')
print(json.dumps(out))


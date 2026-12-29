from pathlib import Path
import json,hashlib,os
R=Path('/home/northstarlab/df-fr-ura234-increment-20261229-private')
F=R/'fetched';O=R.parent/'df-fr-ura220-cold-20261229-private'/'reference220'
def h(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def canonical(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def j(p):return json.loads(p.read_bytes())
checks=0
def eq(a,b):
 global checks
 checks+=1
 assert a==b,(a,b)
old=j(O/'URA-LIVE-REFERENCE.json');new=j(F/'manifest.raw')
eq(h(O/'URA-LIVE-REFERENCE.json'),'e00b85f2f532c4b46f681d42339d33734055190606aa61ac529d07ff41322862')
eq(h(F/'manifest.raw'),'bbb22a9eb61c454213ca37c817b1174b34f7064e5a5d3a80cb9780dea8489fab')
eq(old['delivery_commit'],new['delivery_commit']);eq(old['base_files'],new['base_files'])
eq(len(old['additive_deltas']),102);eq(len(new['additive_deltas']),116);eq(old['additive_deltas'],new['additive_deltas'][:102])
eq(len(set(z['asset_file'] for z in new['additive_deltas'])),116)
for p,d in old['base_files'].items():eq(h(O/p),d)
base=[json.loads(l) for l in (O/'URA-ASSETS.jsonl').read_bytes().splitlines() if l.strip()]
seen=set()
def add(a,e=None):
 aid=a['asset_id'];eq(aid not in seen,True);eq(a['content_hash'],hashlib.sha256(canonical({k:v for k,v in a.items() if k!='content_hash'})).hexdigest())
 eq(a['real_execution_authorized'],False);eq(a['reuse_scope'],['research']);eq(a['asset_type']!='executable_strategy',True)
 if e:
  eq(aid,e['new_asset_id']);eq(a['content_hash'],e['new_asset_content_hash']);eq(e['real_execution_authorized'],False);eq(e['esa_granted'],False)
  eq(set(e['base_assets'])<=seen,True);eq(len(set(e['base_assets'])),len(e['base_assets']))
 seen.add(aid)
for a in base:add(a)
eq(len(seen),118);eq(len(j(O/'URA-EXPERIMENT-POOL.json')),10)
for d in old['additive_deltas']:
 ap=O/d['asset_file'];ep=O/d['evidence_file'];eq(h(ap),d['asset_sha256']);eq(h(ep),d['evidence_sha256']);add(j(ap),j(ep))
eq(len(seen),220)
ids=[]
for i,d in enumerate(new['additive_deltas'][102:]):
 ap=F/f'{i}.asset.raw';ep=F/f'{i}.evidence.raw';rp=F/f'{i}.result.raw';eq(h(ap),d['asset_sha256']);eq(h(ep),d['evidence_sha256'])
 a,e=j(ap),j(ep);add(a,e);ids.append(a['asset_id'])
 eq(e['result_commit'],d['result_commit']);eq(e['parent_ura_commit'],old['delivery_commit'])
 eq(h(rp),e['raw_result_sha256']);eq(hashlib.sha1(f'blob {rp.stat().st_size}'.encode()+b'\0'+rp.read_bytes()).hexdigest(),e['new_source_result_ref'].split(':')[-1])
 eq(len([q for q in a['evidence_refs'] if q['ref']==e['new_source_result_ref'] and q['sha256']==e['raw_result_sha256']]),1)
 eq(all(e[k] is True for k in ('prior_assets_preserved','prior_experiment_pool_preserved','no_OOS_read','no_new_fees')),True)
eq(len(seen),234)
out={'status':'PASS_INDEPENDENT_220_TO_234_SOURCE_PINS','checks':checks,'old_manifest_sha256':h(O/'URA-LIVE-REFERENCE.json'),'new_manifest_sha256':h(F/'manifest.raw'),'base_assets':118,'old_additive':102,'new_additive':116,'unique_assets':234,'new_asset_ids':ids,'new_result_bytes_verified':14,'no_market_data_reads':True,'no_runtime_or_worker_execution':True,'scope':'RESEARCH_ONLY_NO_ESA'}
os.umask(0o077)
with (R/'independent-source.json').open('x') as f:json.dump(out,f,indent=2);f.write('\n')
print(json.dumps(out))


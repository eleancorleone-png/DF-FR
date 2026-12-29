from pathlib import Path
import importlib.util,sys,hashlib,json,os
sys.dont_write_bytecode=True
os.umask(0o077)
p=Path('/home/northstarlab/df-fr-ura220-cold-20261229-private')
old=Path('/home/northstarlab/df-fr-ket01-20261229-private/reference')
oldcode=Path('/home/northstarlab/df-fr-ket-cultivation-unified-20261229-private/prepared-r4/candidate/src/df_fr_runtime/ura_reference.py')
H=lambda b:hashlib.sha256(b).hexdigest()
E=lambda x:json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode('utf-8')
op='4e98b82ac9cae284c38d711fdfe2303a04ef57a8c2f542ae9de554cafe3ab9ab'
np='e00b85f2f532c4b46f681d42339d33734055190606aa61ac529d07ff41322862'
oc='caaf460cf8e1f04520b834db5483f401f10b01e9e31a7e6c3ffe2064d1499842'
nc='0dbf234dfe2917464dd10b9062d185f048ab181f3eb2ec7c47b2155a24bfeca0'
o_raw=(old/'URA-LIVE-REFERENCE.json').read_bytes();n_raw=(p/'manifest.raw').read_bytes()
assert H(o_raw)==op and H(n_raw)==np
o=json.loads(o_raw);n=json.loads(n_raw)
assert len(o['additive_deltas'])==101 and len(n['additive_deltas'])==102
assert o['additive_deltas']==n['additive_deltas'][:-1] and all(o[k]==v for k,v in n.items() if k!='additive_deltas')
def module(name,path):
 s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
O=module('ura219_prior',oldcode);N=module('ura220_new',p/'ura_reference.py')
prior=O.load(old,op,oc)
assert (len(prior[1]),len(prior[6]),len(prior[3]))==(118,101,10)
dest=p/'reference220';dest.mkdir(mode=0o700,exist_ok=False)
files=dict(o['base_files'])
for d in o['additive_deltas']:
 for name,key in [('asset_file','asset_sha256'),('evidence_file','evidence_sha256')]:files[d[name]]=d[key]
assert len(files)==207
def write(path,b):
 path.parent.mkdir(parents=True,exist_ok=True)
 with path.open('xb') as f:
  f.write(b);f.flush();os.fsync(f.fileno())
for name,sha in files.items():
 f=(old/name).resolve();assert old.resolve() in f.parents and f.is_file()
 b=f.read_bytes();assert H(b)==sha;write(dest/name,b);assert (dest/name).read_bytes()==b
last=n['additive_deltas'][-1]
write(dest/last['asset_file'],(p/'asset.raw').read_bytes());write(dest/last['evidence_file'],(p/'evidence.raw').read_bytes())
write(dest/'URA-LIVE-REFERENCE.json',n_raw)
cur=N.load(dest,np,nc)
assert (len(cur[1]),len(cur[6]),len(cur[3]))==(118,102,10)
assert set(cur[1]).isdisjoint(cur[6])
assert prior[1:6]==cur[1:6] and prior[7]==cur[7]
assert all(cur[6][k]==v for k,v in prior[6].items())
aid='URA-KET-DP-CULTIVATION-HISTORICAL-20261229-1'
assert set(cur[6])-set(prior[6])=={aid}
assert cur[6][aid]==json.loads((p/'asset.raw').read_bytes())
assert cur[0]['limits']==prior[0]['limits']
q=N.lookup(dest,aid,np,nc);rr=q['research_topic_reference']
assert q['asset']==cur[6][aid] and rr['scope']=='REFERENCE_ONLY_NOT_EXPERIMENT_POOL'
assert all(q[k] is False for k in ('esa_granted','real_execution_authorized','registry_admission','task_admission'))
assert all(rr[k] is False for k in ('esa_granted','real_execution_authorized','task_admission'))
assert q['real_orders']==0 and q['asset']['real_execution_authorized'] is False
assert rr['result_sha256']==H((p/'result.raw').read_bytes())
assert set(rr['parent_asset_ids'])<=set(prior[6])
# Negative controls are reading only and never mutate either mirror.
neg={}
def refuse(name,fn,want):
 try:fn()
 except (O.UraReferenceError,N.UraReferenceError) as ex:
  assert str(ex)==want,(name,str(ex),want);neg[name]=str(ex)
 else:raise AssertionError(name)
refuse('old_reader_refuses_220_catalog',lambda:O.load(dest,np,nc),'TOPIC_CATALOG_HASH_OR_PATH_MISMATCH')
refuse('no_reviewed_catalog_pin',lambda:N.load(dest,np,None),'DELTA_LIMIT')
refuse('old_catalog_pin_against_new_catalog',lambda:N.load(dest,np,oc),'TOPIC_CATALOG_HASH_OR_PATH_MISMATCH')
refuse('wrong_manifest_pin',lambda:N.load(dest,op,nc),'MANIFEST_HASH_OR_PATH_MISMATCH')
refuse('nonexistent_asset',lambda:N.lookup(dest,'URA-NONEXISTENT-CONTROL',np,nc),'REFERENCE_NOT_FOUND')
# New reader/new catalog can still resolve complete original 219 manifest by retained membership.
old_new=N.load(old,op,nc)
assert old_new==prior
assert H((old/'URA-LIVE-REFERENCE.json').read_bytes())==op
assert all(H((old/name).read_bytes())==sha for name,sha in files.items())
summary=N.summary(dest,np,nc)
r={'status':'PASS_SCOPED_URA220_COMPLETE_REFERENCE_READ_ONLY','old_manifest_sha256':op,'new_manifest_sha256':np,'old_catalog_sha256':oc,'new_catalog_sha256':nc,'reader_sha256':H((p/'ura_reference.py').read_bytes()),'patch_sha256':H((p/'ura220.patch').read_bytes()),'base_assets':len(cur[1]),'additive_assets':len(cur[6]),'unique_assets':len(set(cur[1])|set(cur[6])),'experiment_pool':len(cur[3]),'old_assets_exact':len(prior[1])+len(prior[6]),'old_manifest_prefix':len(o['additive_deltas']),'old_mirror_files_reverified':len(files)+1,'new_mirror_files':len(files)+3,'old_mirror_unchanged':True,'old_limits_exact':True,'old_reader_219_actual':True,'new_reader_219_legacy_membership_exact':True,'new_asset_id':aid,'new_asset_content_hash':q['asset']['content_hash'],'new_asset_result_sha256':rr['result_sha256'],'new_asset_parent_ids':rr['parent_asset_ids'],'new_asset_scope':rr['scope'],'new_asset_esa_granted':rr['esa_granted'],'new_asset_real_execution_authorized':rr['real_execution_authorized'],'new_asset_task_admission':rr['task_admission'],'negative_controls':neg,'new_runtime_summary':summary,'market_reads':0,'frozen_reads':0,'new_research_runs':0,'formal_deployment':False}
b=E(r);write(p/'full-read-receipt.json',b);print(json.dumps({'receipt_sha256':H(b),'receipt':r},ensure_ascii=False))

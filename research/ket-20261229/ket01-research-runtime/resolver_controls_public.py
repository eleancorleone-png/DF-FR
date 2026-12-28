import copy,hashlib,importlib.util,json,os,shutil
from pathlib import Path
import argparse
from df_fr_runtime import ura_reference as U
a=argparse.ArgumentParser();a.add_argument('--root',type=Path,required=True);a.add_argument('--old153',type=Path,required=True);a.add_argument('--old170',type=Path,required=True);a.add_argument('--old184',type=Path,required=True);args=a.parse_args();root=args.root
ref=root/'reference';out=root/'resolver-controls';os.umask(0o077);out.mkdir(exist_ok=False)
cat=json.loads((Path(U.__file__).parent/U.TOPIC_CATALOG_NAME).read_bytes())
pin='caaf460cf8e1f04520b834db5483f401f10b01e9e31a7e6c3ffe2064d1499842';mp='4e98b82ac9cae284c38d711fdfe2303a04ef57a8c2f542ae9de554cafe3ab9ab'
def enc(x):return U.enc(x)
def sha(x):return U.sha(x)
checks=[]
def ck(name,fn,expect=None):
 try:r=fn();actual='PASS'
 except U.UraReferenceError as e:actual=str(e)
 assert actual==(expect or 'PASS'),(name,actual,expect)
 checks.append({'name':name,'actual':actual})
def variant(name,change,manifest=None,expect='TOPIC_REVIEWED_PARENT_MISMATCH'):
 p=out/name;p.mkdir();c=copy.deepcopy(cat);change(c)
 if manifest is None:r=ref;m=mp
 else:
  r=p/'reference';shutil.copytree(ref,r);raw=enc(manifest);(r/U.MANIFEST_NAME).write_bytes(raw);m=sha(raw);c['reviewed_manifests'][m]=[x['asset_file'] for x in manifest['additive_deltas'] if x['asset_file'] in c['topics']]
 b=enc(c);(p/U.TOPIC_CATALOG_NAME).write_bytes(b)
 shutil.copyfile(U.__file__,p/'resolver.py');spec=importlib.util.spec_from_file_location('control_'+name,p/'resolver.py');mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
 try:mod.load(r,m,sha(b))
 except mod.UraReferenceError as e:actual=str(e)
 else:actual='PASS'
 assert actual==expect,(name,actual,expect)
 checks.append({'name':name,'actual':actual})
parents=[x for x,t in cat['topics'].items() if 'reviewed_parent' in t]
assert len(parents)==2
for key,val in [('commit','0'*40),('prefix_count',90),('prefix_sha256','0'*64),('base_files_sha256','0'*64)]:
 variant(key,lambda c,k=key,v=val:c['topics'][parents[0]]['reviewed_parent'].__setitem__(k,v))
variant('missing_parent',lambda c:c['topics'][parents[0]].pop('reviewed_parent'),expect='DELTA_BINDING')
manifest=json.loads((ref/U.MANIFEST_NAME).read_bytes())
# Swap early primary entries (both anchor to immutable base): preserve reviewed-topic sequence.
m=copy.deepcopy(manifest);m['additive_deltas'][0],m['additive_deltas'][1]=m['additive_deltas'][1],m['additive_deltas'][0]
variant('prefix_reorder',lambda c:None,m)
ck('wrong_pin',lambda:U.load(ref,mp,'0'*64),'TOPIC_CATALOG_HASH_OR_PATH_MISMATCH')
ck('legacy219',lambda:U.load(ref,mp),'DELTA_LIMIT')
for n,d,h,num,p in [('old153',args.old153,'4f61a4a151603e185777da1d8e6fa6c23e2e60a528304df278734ae9b163cf0e',35,None),('old170',args.old170,'4f11d1e9a088ce813344ba4be829a91e5f6a551774bd6d6b3229a135b22a7e28',52,pin),('old184',args.old184,'0620ce91229f7b953ea4e240e2a4c6086b8b4b0828e697268e62a3ea388b8b74',66,pin)]:
 z=U.summary(d,h,p);assert z['additive_asset_count']==num and z['experiment_count']==10 and z['esa_granted'] is False
 checks.append({'name':n,'actual':'PASS','additive':num})
root_topics=[k for k,v in cat['topics'].items() if v['parent_assets']==[]];assert len(root_topics)==4
# Removing a reviewed root and its manifest membership must not permit a new arbitrary topic.
variant('unreviewed_empty_root',lambda c:(c['topics'].pop(root_topics[0]),[v.remove(root_topics[0]) for v in c['reviewed_manifests'].values() if root_topics[0] in v]),expect='DELTA_MISSING_PARENT')
r={'status':'PASS','checks':checks,'count':len(checks),'scope':'Read-only actual reference; tamper tests isolated copies; no worker'}
(out/'receipt.json').write_bytes(enc(r));print(json.dumps(r))

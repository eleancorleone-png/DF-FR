"""Bounded installed-source CLI controls on one fixed public manifest.
No scientific computation, admission beyond empty test DB, or external data."""
import hashlib,json,os,sys,subprocess,tempfile,shutil,time,resource
from pathlib import Path
ROOT=Path(__file__).resolve().parent
REF=ROOT/'reference'; OLD=ROOT/'old'; NEW=ROOT/'new'; CAP=ROOT/'capacity-only'
PIN='4f61a4a151603e185777da1d8e6fa6c23e2e60a528304df278734ae9b163cf0e'
OLD_SHA='7291770174bcc28b8ee64fed325773fb05738d9475d237eb8fe158ce46cc010b'
NEG={
 'X06':'URA-X06G-RELATIVE-REFERENCE-ALLOCATION-20261227-1',
 'X01':'URA-X01C-R1-PHYSICAL-INVENTORY-LAG-20261227-1'
}
CROSS=[
 'URA-X06F-BOUNDED-EVENT-MEMORY-20261227-1','URA-X06-SR04-TRANSFER-20261227-1',
 'URA-X06-SR04-X06F-TARGET-MOVEMENT-20261227-1','URA-X06-SR05-CREDIT-TEAM-TRANSFER-20261227-1',
 'URA-X06-SR06-BOUNDED-POPULATION-TRANSFER-20261227-1',NEG['X06']]
def h(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def need(v,msg):
 if not v:raise ValueError(msg)
def cli(src,*args,reason=None):
 env=dict(os.environ,PYTHONPATH=str(src),PYTHONDONTWRITEBYTECODE='1')
 r=subprocess.run([sys.executable,'-B','-m','df_fr_runtime.cli',*map(str,args)],capture_output=True,env=env,timeout=30,cwd=ROOT)
 if reason is None:
  need(r.returncode==0,'CLI_FAILED:'+r.stderr.decode(errors='replace')[:300]);return json.loads(r.stdout)
 need(r.returncode==2 and not r.stdout,'CLI_REFUSAL_STATUS')
 q=json.loads(r.stderr);need(q['reason']==reason,'CLI_REFUSAL_REASON:'+str(q));return q['reason']
def query(src,root,selector,pin=PIN,reason=None):
 return cli(src,'ura-reference',root,selector,'--manifest-sha256',pin,reason=reason)
def manifest(root):return json.loads((root/'URA-LIVE-REFERENCE.json').read_text())
def write(p,x):p.write_text(json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False),encoding='utf-8')
def normalize(x):
 if isinstance(x,dict):return {k:normalize(v) for k,v in x.items() if k not in ('read_at',)}
 if isinstance(x,list):return [normalize(v) for v in x]
 return x
def main():
 started=time.perf_counter();checks=[]
 need(h(OLD/'df_fr_runtime/ura_reference.py')==OLD_SHA,'OLD_SOURCE_SHA')
 need(h(REF/'URA-LIVE-REFERENCE.json')==PIN,'MANIFEST_PIN')
 m=manifest(REF);refs={**m['base_files'],'URA-LIVE-REFERENCE.json':PIN}
 for x in m['additive_deltas']:refs.update({x['asset_file']:x['asset_sha256'],x['evidence_file']:x['evidence_sha256']})
 need(len(refs)==76 and all(h(REF/n)==v for n,v in refs.items()),'PUBLIC_FIXED_FILE_PINS')
 checks.append({'actual_files':76,'sha256_matches':76,'stage':'before'})
 checks.append({'old_latest':query(OLD,REF,'X06',reason='DELTA_LIMIT')})
 checks.append({'capacity_only_latest':query(CAP,REF,'X06',reason='DELTA_MISSING_PARENT')})
 # Actual original API load: the same functions called by CLI and projection.
 # One process loads every exact file twice, validates all 153 asset hashes.
 sys.path.insert(0,str(NEW))
 from df_fr_runtime import ura_reference as u
 need(Path(u.__file__).resolve().parent==NEW/'df_fr_runtime','NEW_IMPORT_ORIGIN')
 mm,base,rows,pool,index,matrix,deltas,updates=u.load(REF,PIN)
 need((len(base),len(deltas),len(pool))==(118,35,10),'COUNTS')
 need(set(base)==set(rows) and len(set(base)|set(deltas))==153,'IDENTITIES')
 esper={e['new_asset_id']:e for vv in updates.values() for e in vv}
 cross=[k for k,e in esper.items() if set(e['base_assets'])-set(pool[e['experiment_id']]['assets'])]
 need(set(cross)==set(CROSS),'CROSS_SCOPE_BINDING')
 for k in CROSS:
  q=query(NEW,REF,k);need(q['asset']==deltas[k] and q['additive_parent_experiments']==['X06'] and not q['esa_granted'] and not q['task_admission'] and not q['registry_admission'],'CROSS_LOOKUP')
 checks.append({'actual_load_counts':[len(base),len(deltas),len(pool)],'cross_group_ids':cross,'asset_hash_validation_count':153})
 evidence=[]
 for group,k in NEG.items():
  q=query(NEW,REF,group);e=next(x for x in q['additive_updates'] if x['new_asset_id']==k)
  a=next(x for x in q['additive_assets'] if x['asset_id']==k);z=query(NEW,REF,k)
  need(e==esper[k] and a==deltas[k] and z['asset']==a and not q['esa_granted'] and not q['real_execution_authorized'] and not q['registry_admission'] and not q['task_admission'],'NEGATIVE_LOOKUP')
  evidence.append({'id':k,'group':group,'status':e['status'],'role':e['new_evidence_role'],'summary':a['summary'],'limitations':a['limitations'],'source_ref':e['new_source_result_ref'],'raw_result_sha256':e['raw_result_sha256'],'esa_granted':False,'formal_qualification':False})
 checks.append({'actual_negative_group_and_asset_lookup':evidence})
 with tempfile.TemporaryDirectory(dir=ROOT) as td:
  t=Path(td);db=t/'runtime.db'
  cli(NEW,'task-init',db);cli(NEW,'registry-init',db);before=h(db)
  old_shape=cli(OLD,'runtime-status',db);new_shape=cli(NEW,'runtime-status',db)
  need(normalize(old_shape)==normalize(new_shape),'OLD_NO_OPTION_SHAPE')
  view=cli(NEW,'runtime-status',db,'--ura-root',REF,'--ura-manifest-sha256',PIN)
  rows2={r['key']:r for d in view['domains'].values() for r in d}
  need(set(view['domains'])==set(old_shape['domains']) and [rows2[k]['value'] for k in ('ura-base-assets','ura-additive-assets','ura-experiments')]==[118,35,10] and rows2['qualified']['value']==0 and rows2['real-orders']['value']==0 and rows2['ura-execution']['value']=='RESEARCH_ONLY_NO_ESA' and not view['sources']['ura-reference']['registry_admission'] and not view['sources']['ura-reference']['esa_granted'] and h(db)==before,'OWNER_PROJECTION')
  checks.append({'actual_existing_cli_projection':{'counts':[118,35,10],'seven_domains':sorted(view['domains']),'qualified':0,'real_orders':0,'db_unchanged':True,'old_no_option_shape':True,'task_history':view['task_history']}})
  query(NEW,REF,'X06','0'*64,reason='MANIFEST_HASH_OR_PATH_MISMATCH')
  query(NEW,REF,'URA-NOT-IN-FIXED-DELIVERY',reason='REFERENCE_NOT_FOUND')
  checks.append({'wrong_pin':'MANIFEST_HASH_OR_PATH_MISMATCH','unknown_selector':'REFERENCE_NOT_FOUND'})
  # A two-delta compatibility manifest from actual unchanged entries, not a
  # claim that generated subset bytes equal the historical delivery.
  subset=t/'subset';shutil.copytree(REF,subset);sm=manifest(subset);sm['additive_deltas']=sm['additive_deltas'][:2];write(subset/'URA-LIVE-REFERENCE.json',sm);pin=h(subset/'URA-LIVE-REFERENCE.json')
  a=query(OLD,subset,'X05',pin);b=query(NEW,subset,'X05',pin);need(a==b,'SMALL_MANIFEST_COMPATIBILITY')
  checks.append({'actual_first_two_entries_old_new_exact':True})
  # Each negative uses a separate disposable copy, never original bytes.
  neg=[]
  def control(label,reason,mutator):
   rr=t/label;shutil.copytree(REF,rr);n=manifest(rr);mutator(rr,n);write(rr/'URA-LIVE-REFERENCE.json',n)
   neg.append([label,query(NEW,rr,'X06',h(rr/'URA-LIVE-REFERENCE.json'),reason=reason)])
  def edit_e(rr,n,change):
   d=n['additive_deltas'][-1];p=rr/d['evidence_file'];e=json.loads(p.read_text());change(e);write(p,e);d['evidence_sha256']=h(p)
  control('over64','DELTA_LIMIT',lambda r,n:n['additive_deltas'].extend([n['additive_deltas'][0]]*30))
  control('no-primary','DELTA_MISSING_PARENT',lambda r,n:edit_e(r,n,lambda e:e.update(base_assets=['URA-R42-1'])))
  control('unknown-base','DELTA_MISSING_PARENT',lambda r,n:edit_e(r,n,lambda e:e.update(base_assets=e['base_assets']+['URA-NOT-IN-BASE'])))
  control('duplicate-base','DELTA_MISSING_PARENT',lambda r,n:edit_e(r,n,lambda e:e.update(base_assets=e['base_assets']+[e['base_assets'][0]])))
  control('empty-base','DELTA_MISSING_PARENT',lambda r,n:edit_e(r,n,lambda e:e.update(base_assets=[])))
  control('esa','DELTA_SCOPE',lambda r,n:edit_e(r,n,lambda e:e.update(esa_granted=True)))
  control('base-pin','BASE_ANCHOR_MISMATCH',lambda r,n:n['base_files'].update({'URA-TRANSFER.md':'0'*64}))
  control('duplicate-delta','DELTA_PATH_OR_ID',lambda r,n:n['additive_deltas'].append(n['additive_deltas'][0]))
  control('traversal','DELTA_PATH',lambda r,n:n['additive_deltas'][0].update(asset_file='../asset-delta.jsonl'))
  checks.append({'copy_only_negative_controls':neg})
 need(all(h(REF/n)==v for n,v in refs.items()),'READBACK_PIN_CHANGE')
 checks.append({'actual_files':76,'sha256_matches':76,'stage':'after'})
 out={'status':'PASS_SCOPED_URA35_EXISTING_CLI_AND_PROJECTION','reference_commit':'d4e8689f313d37184c8072520a3bb8e4d43f1789','manifest_sha256':PIN,'checks':checks,'scope':'SOURCE_COPY_CLI_ONLY_NOT_WHEEL_OR_HOSTED_UI','real_orders':0,'esa_granted':False,'scientific_runs':0,'wall_seconds':time.perf_counter()-started,'peak_self_rss_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'peak_child_rss_kib':resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss}
 print(json.dumps(out,ensure_ascii=False,sort_keys=True))
if __name__=='__main__':main()

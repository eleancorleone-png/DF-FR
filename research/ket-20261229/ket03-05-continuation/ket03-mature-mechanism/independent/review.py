import json,hashlib,sys,sqlite3
from pathlib import Path
from collections import Counter
n=0;bad=Counter()
def ck(v,k):
 global n
 n+=1
 if not v:bad[k]+=1
def need(v,k):
 ck(v,k)
 if not v:raise ValueError(k)
def sha(b):return hashlib.sha256(b).hexdigest()
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
def digest(x):return sha(canon(x))
def read(p):
 need(p.is_file() and not p.is_symlink(),'regular_file')
 return p.read_bytes()
def db_data(p):
 db=sqlite3.connect(p.as_uri()+'?mode=ro&immutable=1',uri=True)
 counts=[db.execute('select count(*) from '+x).fetchone()[0] for x in ('tasks','receipts','fixture_worker_claims','research_assets')]
 need(counts==[1,1,1,0],'counts')
 task=db.execute('select task_key,spec_sha,payload,state from tasks').fetchone();rec=db.execute('select task_key,result,result_sha from receipts').fetchone();claim=db.execute('select task_key,generation,worker_id,claim_state from fixture_worker_claims').fetchone()
 db.close();need(task[0]==rec[0]==claim[0] and task[3]=='COMPLETED' and claim[1]==1 and claim[3]=='COMMITTED','claim_scope')
 return task,rec,claim,counts
def main(root,old,src):
 new=root/'ket03-run';r0=read(new/'receipt.json');r=json.loads(r0)
 need(sha(r0)=='d82b6602c4e13ebc1391c17151b214d4a0568d79959eaa7ab049d97181c9c7e3','new_receipt')
 oldb=read(old/'aggregate-public.json');o=json.loads(oldb);need(sha(oldb)=='c8ca78b19f921b53a5cd78602baab2426ca901e74044d8a3b5207aa2ac68ffff','old_aggregate')
 source=read(src/'source.zip');source_receipt=read(src/'source-receipt.json')
 need(len(source)==116861 and sha(source)=='1eb28f260f86ea45f67271a1587e5dd2bf7739809992f34fa566683f953a028f' and sha(source_receipt)=='8b96765fe3e66a034a389937dd8c7445ae76906d23bf05421cd2908f60775982','source_identity')
 ck(r['source_sha256']==sha(source) and r['prior_aggregate_sha256']==sha(oldb),'source_receipt_binding')
 nb=new/'tasks.sqlite';ob=old/'work/tasks.private.sqlite';nh=sha(read(nb));oh=sha(read(ob))
 need(nh=='0691619d0c9962fd97d0825c5ef30cf17b3533f59c51e01ee3139d6cdc0be76d' and oh=='59b4a3eaa67d7f3e7e1f7fd9725436bb441f70afafe941be5a0720e658f3938c','db_pins')
 oldtask,oldrec,oldclaim,oc=db_data(ob);task,rec,claim,nc=db_data(nb);p=json.loads(task[2]);op=json.loads(oldtask[2]);z=json.loads(rec[1]);oz=json.loads(oldrec[1])
 panel=read(new/'panel-private.json');spec=read(new/'spec-private.json')
 need(len(panel)==4074 and sha(panel)=='7fa562c804a89a16663177f9e65c65b236012535e5d9f127fedb94a3b9d60ab2' and sha(panel)==r['panel_sha256'] and digest(p['panel'])==sha(panel),'panel_identity')
 need(sha(spec)==r['spec_sha256']==task[1]==oldtask[1] and json.loads(spec)==p==op and digest(p)==task[1],'spec_equivalence')
 need(task[0]==oldtask[0]==r['task_key']==o['verified']['task_key'] and p['run_id']==r['run_id'] and z['run_id']==oz['run_id']==p['run_id'],'task_run_identity')
 need(z==oz and digest(z)==r['actual_aggregate_receipt_sha256']==o['verified']['receipt_sha256'] and rec[2]==oldrec[2],'receipt_exact')
 need(z['result']==o['science_result'] and digest(z['result'])==r['result_sha256']==o['verified']['result_sha256'],'result_exact')
 need(z['esa_granted'] is False and z['real_execution_authorized'] is False and z['independent_oos'] is False and z['real_orders']==0 and z['new_market_requests']==0 and z['worker_raw_historical_data_access'] is False,'receipt_scope')
 sci=z['result'];ck(sci['panel_months']==72 and sci['evaluation_months']==60 and sci['checks']==1620 and sci['real_orders']==0 and sci['independent_oos'] is False,'historical_scope')
 fields=0
 def equal_tree(x,y):
  nonlocal fields
  if isinstance(x,dict):
   need(type(y) is dict and set(x)==set(y),'metric_keys')
   for k,v in x.items():equal_tree(v,y[k])
  elif isinstance(x,list):
   need(type(y) is list and len(x)==len(y),'metric_vector')
   for a,b in zip(x,y):equal_tree(a,b)
  else:ck(x==y and type(x)==type(y),'metric_leaf');fields+=1
 equal_tree(sci['arms'],o['science_result']['arms']);equal_tree(sci['paired_differences'],o['science_result']['paired_differences'])
 kb=read(new/'knowledge-lock.json');k=json.loads(kb);link_b=read(new/'admission-link.json');link=json.loads(link_b);ad=json.loads(read(new/'admission-public.json'));capture=json.loads(read(new/'capture-receipt.json'))
 need(sha(kb)==r['knowledge_lock_sha256']==link['pre_admission_knowledge_lock_sha256'] and sha(link_b)==r['admission_link_sha256']==ad['admission_link_sha256'],'external_lock_link')
 need(k['expected_panel_sha256']==r['panel_sha256']==capture['panel_sha256']==link['panel_sha256'] and k['expected_result_sha256']==r['result_sha256'] and k['expected_spec_sha256']==r['spec_sha256']==link['spec_sha256'] and k['source_receipt_sha256']==sha(source_receipt) and k['prior_aggregate_sha256']==sha(oldb),'knowledge_source_binding')
 need(k['mechanism']['prior_negative_not_veto'] is True and k['mechanism']['arms']==['strict','hold5','equal'] and k['mechanism']['costs_bps']==[0,10,25,50] and k['mechanism']['source_pin']==sha(source),'mechanism_scope')
 for x in ('adapter','capture_sha256','compute_sha256','kernel_sha256','protocol_sha256'):ck(k['mechanism'][x]==p[x]==z[x],'mechanism_pins')
 refs={'URA-EBR-R-FABER-INDUSTRY10-ROTATION-20261228-1':('4ea7c81720a14b4f4f2ec0085b1f2e32abd1c3da6acb2f59390ff022a8db7a70','aec63fa3ff264431e66f42f9e51179bb24f700b1','MECHANISM_FORMULA_AND_SCOPE'),'URA-EBR-R-FABER-INDUSTRY10-HOLD5-20261228-1':('fa41338b081001d073ced9f26c3f21aac8699087838dc32fe831376d68f896eb','4bad1c499fb442f4c73116ce0caae63cef5ca93d','MANDATORY_NEGATIVE_HISTORICAL_COMPARATOR_NOT_VETO'),'URA-EBR-R-FABER-SEALED-WORKER-TRANSFER-20261228-1':('eadd1b2329070eb63aad95ab7f9cd50e32ec906de1fe7f2b543057488f37cb1f','b456018efd9c962202169856e8b7c4e114e29f59','FIXED_ENGINEERING_BASELINE')}
 catalog_b=read(root/'candidate/src/df_fr_runtime/reviewed-topic-catalog.json');manifest_b=read(root/'reference/URA-LIVE-REFERENCE.json');catalog=json.loads(catalog_b);manifest=json.loads(manifest_b)
 need(sha(catalog_b)==r['catalog_sha256']==k['catalog_sha256'] and sha(manifest_b)==r['manifest_sha256']==k['manifest_sha256'],'reference_pins')
 need(set(k['knowledge'])==set(refs),'reference_ids')
 for id,(h,c,role) in refs.items():
  v=k['knowledge'][id];ck(v['content_hash']==h and v['result_commit']==c and v['role']==role,'knowledge_ref')
  t=[x for x in catalog['topics'].values() if x['asset_id']==id];need(len(t)==1,'topic_catalog_id')
  ck(t[0]['asset_content_hash']==h and t[0]['manifest_entry']['result_commit']==c and t[0]['result_ref']==v['result_ref'] and t[0]['result_sha256']==v['result_sha256'],'topic_catalog_result')
 ck(ad['admission']['status']=='ADMITTED' and ad['repeat']['status']=='ALREADY_ADMITTED' and ad['admission']['task_key']==task[0]==ad['repeat']['task_key'],'admission_once')
 worker=json.loads(read(new/'worker.stdout'));status=json.loads(read(new/'status.stdout'))
 ck(worker['attempted']==1 and len(worker['outcomes'])==1 and worker['outcomes'][0]['status']=='COMMITTED' and worker['outcomes'][0]['generation']==1 and worker['real_orders']==0 and worker['real_market_requests']==0,'worker_once')
 ck(len(status['domains'])==7 and len(status['research_task_details'])==1 and status['research_task_details'][0]['decision_eligible'] is False and status['research_task_details'][0]['esa_granted'] is False,'projection_scope')
 ck(r['actual_worker_runs']==1 and r['new_scientific_results']==0 and r['new_data_gets']==0 and r['real_orders']==0 and r['task_counts']==[1,1,1,0],'engineering_only')
 ck(sha(read(nb))==nh and sha(read(ob))==oh,'both_db_unchanged')
 print(json.dumps({'status':'PASS_SCOPED_KET03_EQUALITY' if not bad else 'HOLD_INDEPENDENT','checks':n,'mismatches':sum(bad.values()),'categories':dict(bad),'exact_economic_leaf_count':fields,'old_db_sha256':oh,'new_db_sha256':nh,'source_sha256':sha(source),'panel_sha256':sha(panel),'spec_sha256':sha(spec),'receipt_sha256':digest(z),'result_sha256':digest(sci),'old_aggregate_sha256':sha(oldb),'new_engineering_receipt_sha256':sha(r0),'knowledge_lock_sha256':sha(kb),'admission_link_sha256':sha(link_b),'knowledge_refs':3,'generation':1,'counts':nc,'both_databases_readonly_unchanged':True,'worker_reexecutions':0,'source_gets':0,'new_scientific_results':0,'scope':'Engineering exact equality; local external pre-admission knowledge lock is not natively revalidated by Worker; no runtime-wide installation claim, actual trading, independent OOS or new economic evidence.'},sort_keys=True))
try:main(Path(sys.argv[1]),Path(sys.argv[2]),Path(sys.argv[3]))
except BaseException as e:print(json.dumps({'status':'HOLD_INDEPENDENT','exception_type':type(e).__name__,'checks':n,'mismatches':sum(bad.values()),'categories':dict(bad)}));sys.exit(2)

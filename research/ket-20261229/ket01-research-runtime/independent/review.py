import json,hashlib,sys,sqlite3,math
from pathlib import Path
from fractions import Fraction as F
from collections import Counter
n=0;bad=Counter();worst=0.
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
def cmp(a,b,k):
 global worst
 error=abs(float(a)-float(b));worst=max(worst,error)
 ck(error<1e-12,k)
def main(root):
 pins={'candidate/src/df_fr_runtime/ura_reference.py':'979bcceb418a9dd16e23ec1dff3df59214b5b15715d9f67e8ee3a4602395adb3','candidate/src/df_fr_runtime/reviewed-topic-catalog.json':'caaf460cf8e1f04520b834db5483f401f10b01e9e31a7e6c3ffe2064d1499842','ket01_consumer.py':'a5094ca92776ad79a5ef5db7922cd37b443cc09e5dbbd406b537c955ff2a564e','resolver-controls/receipt.json':'dfc4734a2bcfe950f188e224b36f6d42dc94946f163feac7f6d02b05cdb7a391','actual-run/receipt.json':'b1e1ceb0423fdf7d17e7752749f3ab4715c1fc5d299367640915d243b38796da','actual-run/decision-lock.json':'9c052ec0607c9ca75f95eb41798bd7cc99bb36820e33a7a069831f231e12fb84','actual-run/tasks.sqlite':'99863916feb0bdbb88758da2a3e4f6914eed70c1c9c23215230bf88f4376b937','reference/URA-LIVE-REFERENCE.json':'4e98b82ac9cae284c38d711fdfe2303a04ef57a8c2f542ae9de554cafe3ab9ab'}
 raw={}
 for p,h in pins.items():
  b=read(root/p);need(sha(b)==h,'fixed_pin');raw[p]=b
 catalog=json.loads(raw['candidate/src/df_fr_runtime/reviewed-topic-catalog.json']);manifest=json.loads(raw['reference/URA-LIVE-REFERENCE.json'])
 r=json.loads(raw['actual-run/receipt.json']);lock=json.loads(raw['actual-run/decision-lock.json']);co=json.loads(raw['resolver-controls/receipt.json'])
 need(manifest['scope']=='RESEARCH_ONLY_NO_ESA' and len(manifest['base_files'])==5 and len(manifest['additive_deltas'])==101 and catalog['scope']=='RESEARCH_ONLY_NOT_EXPERIMENT_POOL','reference_scope')
 reviewed=catalog['reviewed_manifests'][pins['reference/URA-LIVE-REFERENCE.json']]
 need(reviewed==[d['asset_file'] for d in manifest['additive_deltas'] if d['asset_file'] in catalog['topics']],'manifest_review_sequence')
 ck(r['actual_reference_count']==219 and r['check_count']==len(r['checks'])==32 and co['count']==len(co['checks'])==12 and r['task_counts']==[2,2,2,0] and r['real_orders']==0 and r['new_scientific_results']==0,'observed_controls')
 ck(r['manifest_sha256']==lock['manifest_sha256']==pins['reference/URA-LIVE-REFERENCE.json'] and r['catalog_sha256']==lock['catalog_sha256']==pins['candidate/src/df_fr_runtime/reviewed-topic-catalog.json'] and r['lock_sha256']==pins['actual-run/decision-lock.json'] and r['db_sha256']==pins['actual-run/tasks.sqlite'],'receipt_binding')
 ck(r['asset_map_sha256']==lock['all_assets_map_sha256']=='72303f133855c15081d2fa1b3d8bc199ed5b4dea8e961d062bd8d6b6f09f903c','asset_map_claim')
 ref={'URA-X06-SR02-TRANSFER-20261227-1':('ea309d6d18b4e609c8dc82f0e3e8489037ab7ab3cb8d1f5b5a3ab2a9c5bdc492','SCOPE_AND_MATURITY_PRINCIPLE'),'URA-FUSION-F02-CONDITIONAL-OPPORTUNITY-SLATES-20261228-1':('b282ee29f124cb1dd6ce51a65fa8f17e4e358023a7e2602899e44456f0bcc3ff','HISTORICAL_LIMIT_NOT_POSITIVE_PRIOR'),'URA-FUSION-F03-EXUS-CONTEXTUAL-TRANSFER-20261228-1':('c1017f89a9d65b9193d15b3ed43999667eda26a86777631841da38864d6f25f7','HISTORICAL_LIMIT_NOT_POSITIVE_PRIOR')}
 for key,(h,role) in ref.items():
  entries=[v for v in catalog['topics'].values() if v['asset_id']==key]
  if entries:ck(len(entries)==1 and entries[0]['asset_content_hash']==h,'catalog_ref')
 fixture={'clock':'SYNTHETIC_TARGET_FIXED_BEFORE_FOLLOWING_MONTH_RETURN','months':[202001,202002,202003],'known':[201912,202001,202002],'sleeves':['SYNTHETIC.RISK_A','SYNTHETIC.RISK_B','SYNTHETIC.CASH_ZERO'],'ticks':[[1000,-1000,0],[-500,300,0],[200,400,0]],'unit':'SIMPLE_RETURN_1E4'}
 ctx={'kind':'SYNTHETIC_KET01_NOT_MARKET','source':digest(fixture),'domain':'SYNTHETIC_TWO_RISK_SLEEVES','signal':'ARTIFICIAL_DEVELOPMENT_RANK','cadence':'MONTHLY','clock':'LOGICAL_SYNTHETIC','fee_bp_per_l1':10,'criterion':'ARTIFICIAL_RANK_STRICTLY_ABOVE_ZERO'}
 weights=[['1/2','0/1'],['3/8','1/8'],['1/4','1/4'],['1/8','3/8']]
 pool=[]
 for i,w in enumerate(weights):
  b={'context':ctx,'risk_weights':w,'ordinal':i};pool.append({'candidate_id':digest(b),**b})
 controls=lock['controls'];need(set(controls)=={'neutral','matched','mismatch','unknown','immature'},'control_set')
 reasons={'neutral':'NEUTRAL_CONTROL','matched':'MATCHED_ARTIFICIAL_MATURE_PRIOR','mismatch':'SCOPE_MISMATCH_NEUTRAL','unknown':'UNKNOWN_NEUTRAL','immature':'NOT_MATURED_NEUTRAL'}
 for key,d in controls.items():
  prior=[1,2,4,8] if key=='matched' else [1]*4;ck(d['context']==ctx and d['candidate_pool']==pool and d['prior_used']==prior and d['reason']==reasons[key] and d['budget']==2 and d['draws']==['1/5','3/5'] and d['artificial_dev_scores']==[0,1,2,3],'control_identity')
  ck(d['knowledge_refs']=={k:{'asset_id':k,'content_hash':h,'role':role} for k,(h,role) in ref.items()},'knowledge_roles')
  ev=d['feedback'];ck(ev['scope']=='FIXED_ARTIFICIAL_ENGINEERING_FEEDBACK_NOT_FINANCIAL' and ev['source_asset_id']==next(iter(ref)) and ev['artificial_prior']==[1,2,4,8] and d['apply_prior']==(key!='neutral'),'evidence_role')
  if key=='matched':ck(ev['context']==ctx and ev['status']=='MATURED' and 0<=ev['known']<=ev['available']<=5,'matched_guard')
  if key=='mismatch':ck(ev['context']!=ctx,'mismatch_guard')
  if key=='unknown':ck(ev['status']=='UNKNOWN','unknown_guard')
  if key=='immature':ck(ev['available']>5,'immature_guard')
  remain=list(range(4));offered=[]
  for draw in (F(1,5),F(3,5)):
   total=sum(prior[i] for i in remain);left=draw*total
   chosen=None
   for i in remain:
    if left<prior[i]:chosen=i;break
    left-=prior[i]
   need(chosen is not None,'draw_domain');offered.append(chosen);remain.remove(chosen)
  selected=max(offered)
  expr={'policy':'DECLARED_RISK_WEIGHTS_RESIDUAL_CASH_V1','cadence':'MONTHLY','targets':[{'month':m,'known':k,'risk_weights':weights[selected] if i<2 else ['0/1','0/1']} for i,(m,k) in enumerate(zip(fixture['months'],fixture['known']))]}
  ck(d['offered_ordinals']==offered and len(set(offered))==2 and d['selected_ordinal']==selected and d['selected_candidate_id']==pool[selected]['candidate_id'] and d['expression']==expr,'decision_reconstruction')
 ck(controls['neutral']['selected_ordinal']==2 and controls['matched']['selected_ordinal']==3,'matched_effect')
 # Direct immutable mode avoids SQLite journal writes, no runtime/Worker import.
 db=root/'actual-run/tasks.sqlite';con=sqlite3.connect(db.as_uri()+'?mode=ro&immutable=1',uri=True)
 counts=[con.execute('select count(*) from '+t).fetchone()[0] for t in ('tasks','receipts','fixture_worker_claims','research_assets')]
 need(counts==[2,2,2,0],'db_counts')
 tasks={x[0]:x[1:] for x in con.execute('select task_key,spec_sha,payload,state from tasks')}
 rr={x[0]:x[1:] for x in con.execute('select task_key,result,result_sha from receipts')}
 claims={x[0]:x[1:] for x in con.execute('select task_key,generation,worker_id,claim_state from fixture_worker_claims')}
 for key in ('neutral','matched'):
  d=controls[key];s=r['specs'][key];rec=r['receipts'][key];task=s['task_key'];spec_sha,payload,state=tasks[task];raw_rec,dbsha=rr[task];gen,worker,claim=claims[task]
  need(spec_sha==s['spec_sha256'] and state=='COMPLETED' and gen==1 and worker=='ket01-worker' and claim=='COMMITTED','task_claim')
  p=json.loads(payload);stored=json.loads(raw_rec)
  ck(digest(p)==spec_sha and p['run_id']=='ket01-'+digest(d)==s['run_id'] and s['decision_sha256']==digest(d),'spec_run_binding')
  ck(p['expression']==d['expression'] and p['expression_sha256']==digest(d['expression']) and p['fixture_sha256']==digest(fixture),'expression_fixture_binding')
  ck(stored==rec and dbsha in (digest(rec),digest(rec['result'])) and rec['result_sha256']==digest(rec['result']) and rec['spec_sha256']==spec_sha and rec['run_id']==s['run_id'],'receipt_db_binding')
  ck(rec['scope']=='SYNTHETIC_PORTFOLIO_TARGET_EXPRESSION_RESEARCH_ONLY' and rec['esa_granted'] is False and rec['decision_eligible'] is False and rec['real_execution_authorized'] is False and rec['real_orders']==0 and rec['result']['scientific_result'] is False and rec['result']['real_orders']==0,'receipt_scope')
  prev=[F(0),F(0),F(1)];wealth=F(1)
  for row,tar,ticks in zip(rec['result']['rows'],d['expression']['targets'],fixture['ticks']):
   w=[F(x) for x in tar['risk_weights']];w.append(1-sum(w));ret=[F(x,10000) for x in ticks]
   g=sum(x*y for x,y in zip(w,ret));t=sum(abs(x-y) for x,y in zip(w,prev));fee=t/1000;v=(1+g)*(1-fee)-1;drift=[x*(1+y)/(1+g) for x,y in zip(w,ret)];wealth*=1+v
   ck(row['month']==tar['month'] and row['known']==tar['known'] and sum(drift)==1,'clock_and_drift')
   for k,x in [('gross',g),('l1_including_cash',t),('fee_rate',fee),('net',v),('wealth',wealth)]:cmp(x,row[k],'economic_scalar')
   for k,x in [('target',w),('drift',drift)]:
    ck(len(row[k])==3,'vector_shape')
    for a,b in zip(x,row[k]):cmp(a,b,'economic_vector')
   prev=drift
  ck(len(rec['result']['rows'])==3,'three_periods')
 con.close();ck(sha(read(db))==pins['actual-run/tasks.sqlite'],'db_readonly_unchanged')
 worker=json.loads(read(root/'actual-run/worker.stdout'));status=json.loads(read(root/'actual-run/status.stdout'))
 ck(worker['attempted']==2 and len(worker['outcomes'])==2 and all(x['status']=='COMMITTED' and x['generation']==1 for x in worker['outcomes']) and worker['real_orders']==0 and worker['real_market_requests']==0,'worker_receipt')
 ck(len(status['domains'])==7 and len(status['research_task_details'])==2 and all(not d['decision_eligible'] and not d['esa_granted'] and not d['real_execution_authorized'] and d['real_orders']==0 for d in status['research_task_details']),'projection_boundary')
 print(json.dumps({'status':'PASS_SCOPED_KET01_INDEPENDENT' if not bad else 'HOLD_INDEPENDENT','checks':n,'mismatches':sum(bad.values()),'categories':dict(bad),'max_absolute_economic_error':worst,'observed_reference_count':r['actual_reference_count'],'reference_manifest_and_catalog_exact':True,'prior_reference_full_read_repeated':False,'control_cases':5,'neutral_selected':controls['neutral']['selected_ordinal'],'matched_selected':controls['matched']['selected_ordinal'],'task_counts':counts,'generation':1,'synthetic_paths':2,'synthetic_periods':6,'worker_reexecutions':0,'real_orders':0,'source_gets':0,'pins':pins},sort_keys=True))
try:main(Path(sys.argv[1]))
except BaseException as e:print(json.dumps({'status':'HOLD_INDEPENDENT','exception_type':type(e).__name__,'checks':n,'mismatches':sum(bad.values()),'categories':dict(bad)}));sys.exit(2)

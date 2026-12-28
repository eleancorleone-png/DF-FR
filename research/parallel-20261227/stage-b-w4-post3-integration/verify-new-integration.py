import pathlib,hashlib,json,subprocess,os,time,sqlite3,datetime
base=pathlib.Path(os.environ['DF_FR_MERGE_ROOT']); exe=base/'post3/venv/bin/df-fr'; root=pathlib.Path(os.environ['DF_FR_NEW_W4_ROOT']);root.mkdir(mode=0o700,exist_ok=False);db=root/'new.sqlite';ref=pathlib.Path(os.environ['DF_FR_FIXED_URA_ROOT']);pin='4f61a4a151603e185777da1d8e6fa6c23e2e60a528304df278734ae9b163cf0e'
prior=[base/'controls.sqlite',pathlib.Path(os.environ['DF_FR_BASE_EMPTY_DB'])];hashfile=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();old=[hashfile(p) for p in prior];canonical=lambda v:json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode();digest=lambda v:hashlib.sha256(canonical(v)).hexdigest()
env=os.environ.copy();env.pop('PYTHONPATH',None);env['PYTHONDONTWRITEBYTECODE']='1'; trace=[]
def cli(*args,reason=None):
 r=subprocess.run([str(exe),*map(str,args)],capture_output=True,env=env,timeout=30);a=str(args[0]);trace.append({'action':a,'exit_code':r.returncode})
 if reason:
  assert r.returncode==2 and not r.stdout and json.loads(r.stderr)['reason']==reason,(a,r.stderr);return reason
 assert r.returncode==0,(a,r.stderr)
 return json.loads(r.stdout)
t=time.monotonic()
rows=[{'event_time':f'2020-02-01T00:{i*2:02d}:00Z','available_time':f'2020-02-01T00:{i*2:02d}:30Z','value':v}for i,v in enumerate([7,-3,0,11,-8,4])]
spec={'schema':'df-fr/runspec/v0.1','experiment_id':'B-W4-POST3-DURABLE-20261228','run_id':'new-scoped-integration-001','branch':'B','scope':'synthetic_fixture','adapter':'synthetic_receipt_v1','source':{'id':'ARTIFICIAL-B-W4-SIX-SIGNED-ROWS','sha256':digest(rows),'classification':'SYNTHETIC_FIXTURE','effective_at':'2020-02-01T00:00:00Z'},'market':{'id':'SYNTHETIC.B-W4-POST3','timeframe_seconds':120,'rule_version':'fixture-v1'},'window':{'start':'2020-02-01T00:00:00Z','end':'2020-02-01T00:12:00Z'},'decision_at':'2020-02-01T00:12:00Z','strategy':{k:'NOT_APPLICABLE' for k in ('id','version','feature_version','model_version','state_version')},'accounting':{'capital_minor_units':0,'currency':'NONE','policy_version':'NOT_APPLICABLE'},'budget':{'max_rows':6,'max_workers':1},'seed':20261228,'rows':rows}
literal={'fixture_count':6,'fixture_sum':11,'fixture_min':-8,'fixture_max':11}
path=root/'runspec.json';path.write_bytes(canonical(spec));(root/'literal-oracle.json').write_bytes(canonical(literal))
assert cli('validate',path)['spec_sha256']==digest(spec)
assert cli('task-init',db)['status']=='STORE_CREATED';cli('worker-init',db);cli('registry-init',db)
admit=cli('task-submit',db,path); key=admit['task_key'];assert admit['state']=='PENDING' and key==digest([spec['experiment_id'],'B',spec['run_id']])
before=cli('runtime-status',db,'--ura-root',ref,'--ura-manifest-sha256',pin)
assert len(before['domains'])==7 and before['task_history'][0]['state']=='PENDING'
# Exactly one bounded drain as a standalone program process.
drain=cli('worker-batch',db,'w4-post3-fixture','--max-tasks',1);assert drain['attempted']==1 and drain['outcomes'][0]['status']=='COMMITTED' and drain['outcomes'][0]['generation']==1
r=cli('task-status',db,key);receipt=r['receipt'];assert r['state']=='COMPLETED' and receipt['result']==literal and receipt['result_sha256']==digest(literal) and receipt['source_sha256']==digest(rows) and receipt['spec_sha256']==digest(spec)
w=cli('worker-status',db,key);assert w['claim']=={'generation':1,'worker_id':'w4-post3-fixture','state':'COMMITTED'}
after=cli('runtime-status',db,'--ura-root',ref,'--ura-manifest-sha256',pin)
rr={x['key']:x['value'] for rows0 in after['domains'].values() for x in rows0};assert [rr[k] for k in ('task-count','pending','completed','committed','ura-base-assets','ura-additive-assets','ura-experiments','qualified','real-orders')]==[1,0,1,1,118,35,10,0,0]
assert after['runtime_version']=='0.5.14.post3' and after['task_history'][0]['result_sha256']==receipt['result_sha256'] and after['task_history'][0]['spec_sha256']==digest(spec)
authority_hash=hashfile(db)
# New independent CLI process reopens completed task: no dispatch work; same-generation replay returns receipt.
second=cli('worker-batch',db,'w4-post3-reopen','--max-tasks',1);assert second['attempted']==0 and not second['outcomes']
replay=cli('worker-run',db,key,'w4-post3-fixture',1);assert replay['status']=='REPLAY' and replay['receipt']==receipt and hashfile(db)==authority_hash
snap=cli('snapshot-create',db,root/'bundle');ver=cli('snapshot-verify',root/'bundle');assert snap['manifest']==ver['manifest'] and ver['manifest']['role']=='VERIFICATION_ONLY'
restored=root/'verification.sqlite';restore=cli('snapshot-restore',root/'bundle',restored);assert restore['status']=='RESTORED_VERIFICATION_ONLY'
assert cli('task-status',restored,key)['receipt']==receipt
reject=cli('worker-claim',restored,key,'verification-must-not-write',reason='SNAPSHOT_READ_ONLY')
assert hashfile(restored)==ver['manifest']['sha256'] and hashfile(db)==authority_hash
with sqlite3.connect(db.as_uri()+'?mode=ro',uri=True) as c:
 assert c.execute('PRAGMA integrity_check').fetchone()==('ok',);counts=[c.execute(q).fetchone()[0] for q in ('SELECT COUNT(*) FROM tasks','SELECT COUNT(*) FROM receipts',"SELECT COUNT(*) FROM fixture_worker_claims WHERE generation=1 AND claim_state='COMMITTED'")]
assert counts==[1,1,1] and old==[hashfile(p) for p in prior]
out={'status':'PASS_SCOPED_B_W4_LOCAL_POST3_NEW_INTEGRATION','runtime_version':after['runtime_version'],'fixture':spec,'literal_oracle':literal,'task_id':key,'spec_sha256':digest(spec),'result_sha256':receipt['result_sha256'],'receipt_sha256':digest(receipt),'primary_drain':drain,'worker_status':w,'independent_reopen_drain':second,'replay_receipt_equal':True,'projection_counts':[rr[k] for k in ('task-count','pending','completed','committed','ura-base-assets','ura-additive-assets','ura-experiments','qualified','real-orders')],'domain_names':sorted(after['domains']),'ura_manifest_sha256':pin,'db_integrity':'ok','tasks_receipts_committed_generation1':counts,'authority_db_unchanged_after_completion':True,'prior_two_isolated_test_databases_unchanged':True,'snapshot':ver['manifest'],'restored_receipt_equal':True,'restored_write_rejection':reject,'trace':trace,'wall_seconds':time.monotonic()-t,'real_orders':0,'real_market_requests':0,'previous_science_runs':0,'formal_B_started':False}
(root/'actual.json').write_text(json.dumps(out,indent=2)+'\n'); print(json.dumps(out))

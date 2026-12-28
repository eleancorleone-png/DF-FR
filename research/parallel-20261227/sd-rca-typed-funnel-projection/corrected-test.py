import pathlib,json,hashlib,subprocess,os,copy,sqlite3,zipfile,csv,io,base64
from df_fr_runtime import typed_rank_contract as C,typed_rank_batch_contract as B,task_store,contract,research_projection as proj
p=pathlib.Path(os.environ['DF_FR_FUNNEL_ROOT']);base=pathlib.Path(os.environ['DF_FR_POST3_ROOT']);exe=p/'venv/bin/df-fr';env=os.environ.copy();env.pop('PYTHONPATH',None);env['PYTHONDONTWRITEBYTECODE']='1';sha=lambda b:hashlib.sha256(b).hexdigest()
def cli(cmd,*args):
 r=subprocess.run([str(cmd),*map(str,args)],capture_output=True,env=env,timeout=30);assert r.returncode==0,r.stderr;return json.loads(r.stdout)
raw=(p/'old-public-worker-receipt.json').read_bytes();assert sha(raw)=='50377a4fe725e51aeb60c4ada48d29d848dbeaa0e4b74ec8ff7531e00387f8a0';outer=json.loads(raw);r=outer['receipt'];assert contract.digest(r)=='276b6693c51dcb0af6f6b713ffd267b48ec75709bdc53b1dfc4681a4e1c321a0' and contract.digest(r['result'])==r['result_sha256']
spec=contract.parse(C.freeze_prepare(r['control_sha256']));assert spec.spec_sha256==r['spec_sha256']
# Old installed code read-only summary, no revalidation of the whole scientific receipt.
old_script='import json,sys;from df_fr_runtime import typed_rank_contract as C,contract,research_projection as P;r=json.load(sys.stdin)["receipt"];s=contract.parse(C.freeze_prepare(r["control_sha256"]));print(json.dumps(P.summary(s,r),sort_keys=True))'
old=subprocess.run([str(base/'venv/bin/python'),'-B','-c',old_script],input=raw,capture_output=True,env=env,check=True);previous=json.loads(old.stdout)
before=contract.digest(r);summary=proj.summary(spec,r);funnel=summary.pop('funnel');assert previous==summary and before==contract.digest(r) and sha((p/'old-public-worker-receipt.json').read_bytes())==sha(raw)
assert funnel['status']=='OBSERVED_VERIFIED_PREPARE_RECEIPT_ONLY' and funnel['disposition_counts']=={'BEHAVIOR_DUPLICATE':21,'GENERATION_DUPLICATE':20,'NON_DYNAMIC':2,'SCORED':5} and funnel['structurally_accepted']==28 and funnel['behavior_groups']==7 and funnel['eligible_research_only']==1 and funnel['nominations']==r['result']['nominations']
for x,o in zip(funnel['rows'],r['result']['outcomes']):
 if x['metric_status']=='STORED_RECEIPT_ONLY':
  assert all(m['return_exact']==o['metrics'][k]['return_exact'] and m['drawdown_exact']==o['metrics'][k]['drawdown_exact'] and m['ledger_sha256']==o['metrics'][k]['ledger_sha256'] for k,m in x['marked_net_risk'].items())
  assert x['ranking']==o['ranking']
bad=copy.deepcopy(r);dup=next(x for x in bad['result']['outcomes'] if x['status']=='BEHAVIOR_DUPLICATE');dup['representative']='0'*64;assert proj.summary(spec,bad)['funnel']['status']=='HOLD_FUNNEL_SHAPE'
# New DB only with two valid independent captured pending profiles; no worker runs.
db=p/'pending-controls.sqlite'
with sqlite3.connect(db.as_uri()+'?mode=ro',uri=True) as conn:assert conn.execute('SELECT COUNT(*) FROM tasks').fetchone()[0]==0 and conn.execute('SELECT COUNT(*) FROM receipts').fetchone()[0]==0
ad=cli(exe,'typed-prepare-submit',db,'--control-sha256',r['control_sha256'])
# Same capture API existing batch entry uses; fixed source profile slot 0, hash is just a bounded pending contract not verified computation.
bat=task_store.submit(db,B.freeze_prepare(0,'1'*64),_captured_experiment=True)
assert ad['state']==bat['state']=='PENDING'
beforedb=sha(db.read_bytes());view=cli(exe,'runtime-status',db)
details=view['research_task_details'];assert len(details)==2 and {d['classification'] for d in details}=={'SYNTHETIC_TYPED_RANK_PREPARE_RESEARCH_ONLY','SYNTHETIC_TYPED_RANK_BATCH_PREPARE_RESEARCH_ONLY'}
assert all(d['state']=='PENDING' and d['result_summary']['status']=='NO_COMPLETED_RECEIPT' and not d['esa_granted'] for d in details)
rows={r['key']:r['value'] for v in view['domains'].values() for r in v};assert rows['typed-pressure-rank-receipts']==rows['typed-pressure-rank-batch-receipts']==rows['qualified']==rows['real-orders']==0
assert {x['scope'] for x in view['task_history']}=={'FIXED_SYNTHETIC_PRESSURE_RANK_EXPLORATORY_ONLY','SEALED_SYNTHETIC_PRESSURE_RANK_16_SLOT_RESEARCH_ONLY'}
again=cli(exe,'runtime-status',db);assert len(again['research_task_details'])==2 and sha(db.read_bytes())==beforedb
with sqlite3.connect(db.as_uri()+'?mode=ro',uri=True) as conn:counts=[conn.execute(q).fetchone()[0] for q in ("SELECT COUNT(*) FROM tasks WHERE state='PENDING'","SELECT COUNT(*) FROM receipts","SELECT COUNT(*) FROM fixture_worker_claims")]
assert counts==[2,0,0]
# New empty DB for unchanged old shape, no earlier live/working DB accesses.
empty=p/'empty-controls.sqlite';cli(exe,'task-init',empty);cli(exe,'worker-init',empty);cli(exe,'registry-init',empty);eh=sha(empty.read_bytes())
def normalize(x):
 if isinstance(x,dict):return {k:normalize(v) for k,v in x.items() if k not in ('read_at','runtime_version')}
 if isinstance(x,list):return [normalize(v) for v in x]
 if x in ('0.5.14.post3','0.5.14.post4'):return 'VERSION'
 return x
assert normalize(cli(exe,'runtime-status',empty))==normalize(cli(base/'venv/bin/df-fr','runtime-status',empty)) and sha(empty.read_bytes())==eh
with zipfile.ZipFile(next((p/'dist').glob('*.whl'))) as z:
 rec=next(n for n in z.namelist() if n.endswith('/RECORD'));entries=list(csv.reader(io.StringIO(z.read(rec).decode())))
 for n,d,s in entries:
  if n==rec:continue
  b=z.read(n);assert int(s)==len(b) and d=='sha256='+base64.urlsafe_b64encode(hashlib.sha256(b).digest()).decode().rstrip('=')
 names=[n for n in z.namelist() if n.startswith('df_fr_runtime/') and not n.endswith('/')]
 assert len(names)==58 and all(z.read(n)==(p/'candidate/src'/n).read_bytes() for n in names)
report={'status':'PASS_SCOPED_TYPED_FUNNEL_READ_ONLY','version':view['runtime_version'],'old_archive_ref':'c5d3856270af5e5c7a7d0256d708884fcc68ab40','old_archive_raw_sha256':sha(raw),'receipt_sha256':before,'old_result_sha256':r['result_sha256'],'stored_readonly_funnel':funnel,'old_summary_identical_without_funnel':True,'old_metrics_ranking_nomination_identical':True,'bad_representative_refused':True,'pending_db_counts':counts,'pending_projection_classifications':sorted(d['classification'] for d in details),'pending_db_unchanged':True,'empty_shape_unchanged_except_version_time':True,'package_files_exact':len(names),'wheel_record_files':len(entries)-1,'old_main_replay_count':0,'new_research_scores':0,'real_orders':0,'esa_granted':False}
(p/'actual.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n');print(json.dumps({k:v for k,v in report.items() if k!='stored_readonly_funnel'}));print('FUNNEL_COUNTS',funnel['disposition_counts'],funnel['eligible_research_only'])

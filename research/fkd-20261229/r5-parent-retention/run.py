import base64,csv,hashlib as H,json,os,sqlite3,subprocess,sys,zipfile
from pathlib import Path
from datetime import datetime,timezone
from decimal import Decimal, ROUND_HALF_EVEN
os.umask(0o077)
R=Path(__file__).resolve().parent
K=R.parent/'df-fr-ket-monthly-declared-profile-20261229-private'/'prepared-r5'
prior=K/'actual-run/venv/bin/python'
def sha(x):return H.sha256(x).hexdigest()
def h(p):return sha(p.read_bytes())
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':')).encode()
def save(name,v):
 p=R/name
 with p.open('xb') as f:f.write(canon(v));f.flush();os.fsync(f.fileno())
 assert p.read_bytes()==canon(v)
 return h(p)
def pcall(args,inp=None):
 q=subprocess.run(list(map(str,args)),input=inp,capture_output=True,timeout=120,env=dict(os.environ,PIP_NO_INDEX='1',PIP_DISABLE_PIP_VERSION_CHECK='1',PYTHONDONTWRITEBYTECODE='1'))
 with (R/'private-commands.log').open('ab') as f:f.write(q.stdout+q.stderr)
 if q.returncode:raise RuntimeError('COMMAND FAILED '+str(q.returncode)+' PRIVATE LOG RETAINED')
 return q.stdout
lock=json.loads((R/'prelock.json').read_text());assert lock['protocol_sha256']==h(R/'protocol.json') and lock['script_sha256']==h(Path(__file__))
proto=json.loads((R/'protocol.json').read_text())
assert proto['data_mode']=='SYNTHETIC_ONLY'
wheel,=list((K/'actual-run/dist').glob('df_fr_runtime*.whl')); assert h(wheel)==proto['runtime_wheel_sha256']
assert h(K/'source-map.json')==proto['runtime_source_map_sha256']
mp=json.loads((K/'source-map.json').read_text())['new'];expected={k[4:]:v for k,v in mp.items() if k.startswith('src/df_fr_runtime/')}
assert len(expected)==75
assert not (R/'venv').exists()
pcall([prior,'-m','venv','--without-pip',R/'venv'])
py=R/'venv/bin/python';cli=R/'venv/bin/df-fr'
pcall([prior,'-m','pip','--python',py,'install','--no-index','--no-deps',wheel])
site=R/'venv/lib/python3.12/site-packages';assert all(h(site/n)==v for n,v in expected.items())
rec,=list(site.glob('df_fr_runtime-*.dist-info/RECORD')); checks=0
for n,d,size in csv.reader(rec.read_text().splitlines()):
 if not d:continue
 p=(site/n).resolve();assert p.is_relative_to(R/'venv');b=p.read_bytes();assert d=='sha256='+base64.urlsafe_b64encode(H.sha256(b).digest()).decode().rstrip('=') and len(b)==int(size);checks+=1
save('wheel-receipt.json',{'installed_source_files':len(expected),'record_checks':checks,'wheel_sha256':h(wheel),'source_map_sha256':h(K/'source-map.json'),'installed_ura':'220'})
db=R/'task.sqlite'
def call(*a,inp=None):return json.loads(pcall([cli,*a],inp))
call('task-init',db);call('worker-init',db);call('registry-init',db)
source_hash=h(R/'protocol.json')
def panel(phase):
 ms=proto[phase+'_months']; raw=proto[phase+'_synthetic_ticks']; assert len(raw)==len(ms)==3
 cap=save('synthetic-'+phase+'-raw.json',raw)
 diag={'rows':len(raw),'raw_capture_sha256':cap,'scope':'SYNTHETIC_ONLY'}
 save(phase+'-capture.json',diag)
 return {'source_contract_sha256':source_hash,'raw_capture_sha256':cap,'availability':'SYNTHETIC_LOGICAL_CLOCK_ONLY','months':ms,'ticks':raw},diag
# Generate checked profile inside installed runtime; no scoring.
meta_code='''import sys,json
from df_fr_runtime import monthly_declared as M,research_catalog as C
from df_fr_runtime.contract import canonical,digest
inp=json.loads(sys.stdin.buffer.read())
if inp['phase']=='development':
 p=inp['protocol'];source=inp['source_sha'];ctx={'source':{'dataset_id':'SYNTHETIC-PARENT-RETENTION','source_contract_sha256':source,'license_evidence_sha256':source,'review_evidence_sha256':source,'data_mode':'SYNTHETIC_ONLY','sleeves':p['sleeves'],'cash_sleeve':'ZERO','return_unit':M.RETURN_UNIT},'development_months':p['development_months'],'observation_months':p['observation_months'],'fee_bp':p['cost_bp'],'primary_fee_bp':25,'cost_unit':M.COST_UNIT,'initial_state':'RESET_TO_EXPLICIT_CASH_PER_SEGMENT','kernel_sha256':M.KERNEL_SHA,'information_clock':'PRECEDING_MONTH_LABEL_NOT_AVAILABILITY'}
 ws=[('PARENT',['1/1','0/1','0/1']),('CHILD',['1/2','1/2','0/1']),('ZERO',['0/1','0/1','1/1'])]
 cs=[]
 for label,w in ws:
  b={'mechanism_sha256':digest({'label':label,'source_sha256':source,'weights':w}),'role':{'PARENT':'BASELINE','CHILD':'CHILD','ZERO':'CASH_REFERENCE'}[label],'parent_id':cs[0]['id'] if label=='CHILD' else None,'development_targets':{'dictionary':[w],'indices':[0]*3},'observation_targets':{'dictionary':[w],'indices':[0]*3}}
  cs.append({'id':M.candidate_id(b,ctx),'body':b})
 ids=[x['id'] for x in cs];data={'family':M.FAMILY,'role':'development','research_id':'FKD_R5_PARENT_RETENTION','context':ctx,'panel':inp['panel'],'candidates':cs,'arms':[{'name':'ALL_FIXED','candidate_ids':ids}],'observation_policy':{'mode':'PREDECLARED_IDS_NOT_OUTCOME_SELECTION','ids':ids,'reference_ids':[]}}
else:
 d=inp['parent_status'];r=d['receipt'];z=r['result'];data={'family':M.FAMILY,'role':'observation','parent':{'task_key':inp['task_key'],'spec_sha256':d['spec_sha256'],'receipt_sha256':digest(r),'result_sha256':r['result_sha256'],'generation':1},'lock':z['lock'],'lock_sha256':z['lock_sha256'],'panel':inp['panel']}
v,b=M.metadata(data);pf={'experiment_id':v['research_id']+('_DEV' if v['role']=='development' else '_OBS'),'family':M.FAMILY,'scope':M.SCOPE,'seed':0,'seed_version':M.SEED_VERSION,'budget_version':M.BUDGET_VERSION,'budget':b,'parameters':v}
m={'schema':C.CAT_SCHEMA_V2,'scope':C.CAT_SCOPE_V2,'release':inp['release'],'profiles':[pf]};C.manifest(m)
sys.stdout.buffer.write(canonical({'data':data,'manifest':m}))'''
builder=r'''from wheel.wheelfile import WheelFile
import sys
p=sys.argv[1];v=sys.argv[2];d='df_fr_fixed_research_catalog-'+v+'.dist-info/'
with WheelFile(p,'w') as w:
 w.writestr('df_fr_fixed_research_catalog/catalog.json',sys.stdin.buffer.read(16385))
 w.writestr(d+'METADATA','Metadata-Version: 2.1\nName: df-fr-fixed-research-catalog\nVersion: '+v+'\n')
 w.writestr(d+'WHEEL','Wheel-Version: 1.0\nGenerator: wheel\nRoot-Is-Purelib: true\nTag: py3-none-any\n')'''
states={};diags={}
for phase,version in [('development','1.0.1'),('observation','1.0.2')]:
 if phase=='observation':
  p=states['development'];d=call('task-status',db,p['key']);w=call('worker-status',db,p['key']);assert d==p['status'] and w['claim']['generation']==1 and w['claim']['state']=='COMMITTED'
  assert d['receipt']['result']['lock_sha256']==sha(canon(d['receipt']['result']['lock']))
  save('pre-observation-lock.json',{'task_key':p['key'],'status_sha256':sha(canon(d)),'lock_sha256':d['receipt']['result']['lock_sha256'],'generation':1})
 q,diag=panel(phase);diags[phase]=diag
 inp={'phase':phase,'protocol':proto,'source_sha':source_hash,'panel':q,'release':version}
 if phase=='observation':inp.update(parent_status=d,task_key=p['key'])
 result=json.loads(pcall([py,'-B','-c',meta_code],canon(inp)));data=result['data'];man=result['manifest'];profile=man['profiles'][0];mr=canon(man);raw=canon(data)
 save('private-'+phase+'-profile.json',data);save(phase+'-catalog.json',man)
 assert len(mr)<=16384 and b'"ticks"' not in mr and b'"dictionary"' not in mr
 cw=R/f'df_fr_fixed_research_catalog-{version}-py3-none-any.whl'
 pcall([prior,'-B','-c',builder,cw,version],mr)
 with zipfile.ZipFile(cw) as z:assert len(z.namelist())==4 and all(not n.endswith('.py') for n in z.namelist()) and z.read('df_fr_fixed_research_catalog/catalog.json')==mr
 pcall([prior,'-m','pip','--python',py,'install','--no-index','--no-deps',cw])
 args=['research-catalog-submit',db,profile['experiment_id'],'--catalog-sha256',sha(mr),'--profile-sha256',sha(canon(profile)),'--data-stdin']
 ad=call(*args,inp=raw);save(phase+'-admission.json',ad);assert ad['status']=='ADMITTED' and ad['state']=='PENDING'
 key=ad['task_key'];dr=call('worker-batch',db,'parent-retention-'+phase,'--max-tasks','1');save(phase+'-worker.json',dr)
 assert dr['attempted']==1 and dr['outcomes'][0]['task_key']==key and dr['outcomes'][0]['status']=='COMMITTED' and dr['outcomes'][0]['generation']==1
 d=call('task-status',db,key);w=call('worker-status',db,key);save('private-'+phase+'-status.json',d);save(phase+'-claim.json',w)
 assert d['state']=='COMPLETED' and w['claim']['generation']==1 and w['claim']['state']=='COMMITTED'
 rr=d['receipt'];z=rr['result'];assert z['formal_qualification']=='NOT_EVALUATED' and z['independent_financial_evidence']=='NOT_ESTABLISHED' and rr['source_sha256']==source_hash and rr['first_availability']=='SYNTHETIC_LOGICAL_CLOCK_ONLY'
 assert z['structural_candidate_count']==z['unique_economic_paths']==3 and z['economics_evaluations']==9 and z['economic_period_steps']==27
 if phase=='development':assert z['lock']['selection_mode']=='PREDECLARED_IDS_NOT_OUTCOME_SELECTION' and len(z['lock']['observation_ids'])==3 and not z['lock']['selection_evidence']
 states[phase]={'key':key,'status':d,'receipt_sha256':sha(canon(rr)),'result_sha256':rr['result_sha256'],'catalog_sha256':sha(mr),'catalog_wheel_sha256':h(cw)}
before=h(db);project=call('runtime-status',db);assert h(db)==before and len(project['domains'])==7 and len(project['research_task_details'])==2
save('private-projection.json',project)
dr=call('worker-batch',db,'parent-retention-final','--max-tasks','1');assert dr['attempted']==0;save('repeat-drain.json',dr)
for phase,x in states.items():assert call('task-status',db,x['key'])==x['status']
snap=R/'snapshot';copy=R/'verification-copy.sqlite';call('snapshot-create',db,snap);call('snapshot-verify',snap);call('snapshot-restore',snap,copy)
for phase,x in states.items():assert call('task-status',copy,x['key'])==x['status']
with sqlite3.connect(db.as_uri()+'?mode=ro',uri=True) as c:counts=[c.execute('SELECT count(*) FROM '+t).fetchone()[0] for t in ('tasks','receipts','fixture_worker_claims','research_assets')]
assert counts==[2,2,2,0]
summary={'status':'PASS_SCOPED_SYNTHETIC_R5_PARENT_RETENTION_TWO_TASKS','source_contract_sha256':source_hash,'protocol_sha256':h(R/'protocol.json'),'phases':{k:{n:v for n,v in x.items() if n!='status'} for k,x in states.items()},'quantization':diags,'primary_worker_runs':2,'paths_per_segment':3,'steps_per_segment':27,'db_counts':counts,'db_sha256':h(db),'verification_copy_sha256':h(copy),'projection_domains':7,'snapshot_restore_reopen_equal':True,'repeat_attempted':0,'installed_ura':220,'scope':'SYNTHETIC_ONLY','new_gets':0,'frozen_reads':0,'real_orders':0,'formal_deployment':False,'independent_financial_evidence':'NOT_ESTABLISHED','formal_qualification':'NOT_EVALUATED'}
dev=states['development']['status']['receipt']['result'];obs=states['observation']['status']['receipt']['result'];ids=dev['lock']['observation_ids']
assert len(ids)==3 and [x['candidate_id'] for x in obs['results']]==ids
cs=dev['lock']['observation_candidates']; assert cs[1]['body']['parent_id']==cs[0]['id']
dscore={x['candidate_id']:x['metrics']['25']['net_log'] for x in dev['results']}; oscore={x['candidate_id']:x['metrics']['25']['net_log'] for x in obs['results']}
assert dscore[ids[1]]>max(dscore[ids[0]],dscore[ids[2]]) and oscore[ids[0]]>oscore[ids[1]]
summary.update({'synthetic_development_net_log_25bp':dscore,'synthetic_observation_net_log_25bp':oscore,'parent_id':ids[0],'child_id':ids[1],'cash_id':ids[2],'parent_not_development_winner':True,'observation_retains_all':True,'observation_child_underperforms_parent':True})
save('receipt.json',summary);print(json.dumps(summary))

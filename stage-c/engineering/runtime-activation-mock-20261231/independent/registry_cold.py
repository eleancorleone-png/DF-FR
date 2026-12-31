# Actual prior research registry and TaskStore on a new synthetic task database, no existing research data.
import json,subprocess,sys
from hashlib import sha256
from pathlib import Path
from lifecycle import Q,ACTIVATION,GRANTS,sha
P=Path(__file__).resolve().parent
ROOT=Path.home()/'df-fr-runtime-unified-candidate-20261228-private'/'candidate'/'src'
PINS={'registry.py':'8049239f8536d6ba901a798a2ee51c9ff24154e2fb094c2f2e41960b6d9089bd','contract.py':'87d03721878666741d3af3405ed49eb057a9f0d9048bd7453163f4c7f4aca8ba','task_store.py':'223ecf9a8ba763a5ab6acc37a12bf1e6e4db6402dfbfb3589dd0d23d99de4106'}
for n,h in PINS.items():assert sha256((ROOT/'df_fr_runtime'/n).read_bytes()).hexdigest()==h
sys.path.insert(0,str(ROOT))
from df_fr_runtime import task_store as T,registry as R
from df_fr_runtime.contract import digest,canonical
rows=[{'event_time':'2025-01-01T00:00:00Z','available_time':'2025-01-01T00:00:01Z','value':1}]
spec={'schema':'df-fr/runspec/v0.1','experiment_id':'synthetic-C-cold-boundary','run_id':'cold-fixture','branch':'B','scope':'synthetic_fixture','adapter':'synthetic_receipt_v1','source':{'id':'synthetic-source','sha256':digest(rows),'classification':'SYNTHETIC_FIXTURE','effective_at':'2025-01-01T00:00:00Z'},'market':{'id':'SYNTHETIC.TEST','timeframe_seconds':60,'rule_version':'fixture-v1'},'window':{'start':'2025-01-01T00:00:00Z','end':'2025-01-01T00:01:00Z'},'decision_at':'2025-01-01T00:02:00Z','strategy':{k:'NOT_APPLICABLE' for k in ('id','version','feature_version','model_version','state_version')},'accounting':{'capital_minor_units':0,'currency':'NONE','policy_version':'NOT_APPLICABLE'},'budget':{'max_rows':1,'max_workers':1},'seed':1,'rows':rows}
rdir=P/'registry-case';rdir.mkdir(mode=0o700);db=rdir/'research.sqlite'
T.init(db);task=T.submit(db,canonical(spec));T.execute(db,task['task_key']);R.init(db)
record=R.register(db,'cold-synthetic-research-asset',1,task['task_key'],1,1,4)
assert record['status']=='REGISTERED_RESEARCH_ONLY' and record['asset']['qualification']=='RESEARCH_ONLY' and record['asset']['real_execution_authorized'] is False
match=R.match(db,'cold-synthetic-research-asset',1,2,'esa');assert match['status']=='REFUSED_NO_EXECUTABLE_ESA' and match['eligible_strategy_count']==0 and match['evidence_state']=='AVAILABLE_RESEARCH_ONLY'
case=P/'case-registry-boundary'
def call(a,obj=None,code=0):
 cmd=[sys.executable,'-B',str(P/'lifecycle.py'),str(case),a]
 if obj is not None:cmd+=['--json',json.dumps(obj)]
 p=subprocess.run(cmd,capture_output=True,text=True,cwd=P);assert p.returncode==code,(p.returncode,p.stdout,p.stderr)
 return json.loads(p.stdout)
call('init');call('activate',record['asset'],2);call('activate',match,2)
call('activate',ACTIVATION);before=call('inspect')
target={'scope':'SYNTHETIC_TARGET_ONLY','strategy':Q['strategy'],'version':Q['version'],'account':Q['account'],'source':Q['source'],'qualification_sha':sha(Q),'tick':1,'target_ticks':1}
env={'schema':'synthetic-strategy-target-boundary/v1','mode':'OFFLINE_MOCK_ONLY','target':target,'grant':GRANTS[Q['strategy']],'control_revision':1,'activation_sha':sha(ACTIVATION)}
for bad in (record['asset'],match,record['content_hash']):call('target',{**env,'grant':bad},2)
assert call('inspect')==before
s=call('target',env);assert s['pending'] and s['remaining']==1
receipt={'status':'PASS_ACTUAL_RESEARCH_REGISTRY_REFUSAL_SYNTHETIC_ONLY','registry_source_pins':PINS,'task_completed':True,'actual_registry_qualification':'RESEARCH_ONLY','actual_esa_match_status':match['status'],'eligible_strategy_count':match['eligible_strategy_count'],'research_assets_cannot_activate':True,'research_assets_cannot_grant_target':True,'fixed_synthetic_grant_only':True,'real_orders':0,'credentials_read':0,'actual_requests':0}
with (P/'registry-technical.json').open('x') as f:json.dump(receipt,f,sort_keys=True)
print(json.dumps(receipt,sort_keys=True))

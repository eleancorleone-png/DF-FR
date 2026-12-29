"""Discover actually installed research prototypes, not production admission."""
from pathlib import Path
import json,hashlib,sqlite3,stat
from df_fr_runtime import mature_daily_prototype as family,task_store
R=Path(__file__).resolve().parent
P=Path('/home/northstarlab/df-fr-mature-daily-prototypes-20261229-private')
def h(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def exclusive(name,obj):
 with (R/name).open('x') as f:json.dump(obj,f,sort_keys=True);f.write('\n')
family.pin()
technical=json.loads((P/'technical-receipt.json').read_bytes())
assert technical['status']=='PASS_SCOPED_MATURE_DAILY_PROTOTYPE_WORKER_ONLY' and technical['worker_attempted']==1 and technical['registry_refused'] is True
spec=family.parse_obj(family.obj());key=task_store.task_key(spec);db=P/'task.sqlite';before=h(db)
status=task_store.inspect(db,key);assert status['state']=='COMPLETED'
rows=family.candidates();assert rows==status['receipt']['result']['candidates'] and h(db)==before
meta=json.loads((R/'local-source-technical.json').read_bytes());assert meta['status']=='PASS_LOCAL_EXPOSED_DAILY_METADATA_ONLY'
entries=[]
for r in rows:
 entries.append({'candidate_id':r['candidate_id'],'mechanism':r['mechanism'],'parent_id':r['parent_id'],'role':r['role'],'target_risk_fraction':r['target_risk_fraction'],'timeframe_seconds':86400,'minimum_closed_warmup':23,'input':['same-symbol contiguous closed OHLC','source clock validity','prior close available before subsequent mark'],'signal_executor':'df_fr_runtime.daily_signal.signal','reference_executor':'df_fr_runtime.mature_daily_prototype (fixed synthetic only)','future_research_adapter':'ABSENT_REAL_DAILY_CONSUMER','market_domain':'SPOT_STYLE_LONG_CASH_REFERENCE_ONLY','scope':'RESEARCH_CANDIDATE_MATERIAL_NOT_ADMITTED','qualification':'NOT_EVALUATED','historical_preheat_scope':'REVIEWED_LOCAL_EXPOSED_ONLY_NOT_INDEPENDENT','active_sol_daily':'HOLD_NO_MATCHING_SOURCE','perpetual':'HOLD_FUNDING_MARGIN_EXECUTION_DOMAIN'})
material={'schema':'df-fr/research-prototype-material/v1','manifest_sha256':family.MANIFEST_SHA,'source_code_sha256':family.module_sha(),'entries':entries,'binding':'INSTALLED_ISOLATED_CANDIDATE_AND_EXISTING_DURABLE_WORKER_RECEIPT','discovery_status':'PASS_SCOPED','actual_live_service_consumption':'NOT_CONNECTED','service_material_interface':'FILE_DISCOVERY_ONLY_NO_GENERIC_WORKER_ADMISSION','actual_market_execution':'NOT_ENABLED','qualification':'NOT_EVALUATED','real_orders':0}
exclusive('prototype-material.json',material)
assert json.loads((R/'prototype-material.json').read_bytes())==material
out={'status':'PASS_INSTALLED_PROTOTYPE_DISCOVERY_ONLY','discovered_candidates':len(entries),'candidate_identity_matches':len(rows),'existing_worker_receipt_verified':True,'existing_db_unmodified':True,'live_service_consumption':'NOT_CONNECTED','active_sol_daily':'HOLD_NO_MATCHING_SOURCE','market_requests':0,'market_values_output':0,'economic_values_output':0,'data_hashes_output':0,'new_worker_runs':0,'real_orders':0}
exclusive('discovery-technical.json',out);print(json.dumps(out))

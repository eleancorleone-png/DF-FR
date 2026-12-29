"""Minimal research-time material routing, not formal qualification or execution gate."""
from pathlib import Path
import json,hashlib
R=Path(__file__).resolve().parent
def select(material,context):
 assert material['schema']=='df-fr/research-prototype-material/v1'
 assert set(context)=={'timeframe_seconds','same_symbol_source','contiguous_warmup_proved','purpose','market_domain'}
 assert context['purpose'] in ('SYNTHETIC_ENGINEERING','LOCAL_EXPOSED_PREHEAT','LIVE_REFERENCE')
 if context['market_domain']!='SPOT_STYLE_LONG_CASH_REFERENCE_ONLY':return {'status':'HOLD_UNSUPPORTED_ECONOMIC_DOMAIN','candidates':[]}
 if context['timeframe_seconds']!=86400:return {'status':'HOLD_TIMEFRAME_MISMATCH','candidates':[]}
 if not context['same_symbol_source'] or not context['contiguous_warmup_proved']:return {'status':'HOLD_SAME_SYMBOL_WARMUP','candidates':[]}
 if context['purpose']=='LIVE_REFERENCE':return {'status':'HOLD_REAL_DAILY_CONSUMER_ABSENT','candidates':[]}
 return {'status':'RESEARCH_MATERIAL_ONLY','candidates':[x['candidate_id'] for x in material['entries']],'economic_scoring':False,'qualification':'NOT_EVALUATED'}
m=json.loads((R/'prototype-material.json').read_bytes());t=json.loads((R/'local-source-technical.json').read_bytes())
base={'timeframe_seconds':86400,'same_symbol_source':True,'contiguous_warmup_proved':True,'purpose':'SYNTHETIC_ENGINEERING','market_domain':'SPOT_STYLE_LONG_CASH_REFERENCE_ONLY'}
actual_sol={'timeframe_seconds':60,'same_symbol_source':t['matching_current_sol_symbol'],'contiguous_warmup_proved':False,'purpose':'LIVE_REFERENCE','market_domain':'SPOT_STYLE_LONG_CASH_REFERENCE_ONLY'}
actual_history={**base,'purpose':'LOCAL_EXPOSED_PREHEAT','same_symbol_source':bool(t['daily_asset_count']),'contiguous_warmup_proved':t['trailing_same_symbol_23bar_warmup_capable_count']==t['daily_asset_count']}
cases={'synthetic':base,'current_sol_1m':actual_sol,'legacy_local_daily':actual_history,'future_daily_without_consumer':{**base,'purpose':'LIVE_REFERENCE'},'perpetual':{**base,'market_domain':'USDM_PERPETUAL'},'wrong_symbol':{**base,'same_symbol_source':False},'insufficient_warmup':{**base,'contiguous_warmup_proved':False}}
r={k:select(m,v) for k,v in cases.items()}
assert len(r['synthetic']['candidates'])==len(r['legacy_local_daily']['candidates'])==6
assert all(r[k]['candidates']==[] for k in ('current_sol_1m','future_daily_without_consumer','perpetual','wrong_symbol','insufficient_warmup'))
out={'status':'PASS_ACTUAL_CONTEXT_MATERIAL_ROUTING_ONLY','cases':{k:{'status':v['status'],'candidate_count':len(v['candidates'])} for k,v in r.items()},'actual_local_daily_metadata_consumed':True,'current_live_service_connected':False,'formal_qualification':'NOT_EVALUATED','economic_scoring':False,'new_market_requests':0,'real_orders':0}
with (R/'routing-technical.json').open('x') as f:json.dump(out,f,sort_keys=True);f.write('\n')
print(json.dumps(out,sort_keys=True))

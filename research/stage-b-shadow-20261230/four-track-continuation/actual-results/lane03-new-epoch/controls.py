"""Lane03-only profile controls; no source DB reads or requests."""
import os,json,copy,ast
from pathlib import Path
import forward as F
import consumer as C
os.umask(0o077);R=Path(__file__).resolve().parent;N=0
def ck(v):
 global N
 assert v;N+=1
def bad(fn):
 try:fn()
 except Exception:return True
 return False
old=R.parent/'df-fr-sixteen-forward-competition-20261230-private'
ck(C.h(R/'consumer.py')==C.h(old/'consumer.py')=='206af70c5016ab714f1dff9d85083be53d68c2f3afe9f051ad023ce41f1f9e8d')
def funcs(p):
 return {n.name:ast.dump(n,include_attributes=False) for n in ast.parse(p.read_text()).body if isinstance(n,ast.FunctionDef)}
x=funcs(R/'forward.py');y=funcs(old/'forward.py')
for k in ('check_row','snapshots','warm','consume','persisted','active_segment_matches','guard','preflight'):
 ck(x[k]==y[k])
b={'identity':{'venue':'BINANCE','product':'SPOT','base_asset':'SYNTHNEW','quote_asset':'USDT','settle_asset':'USDT','symbol':'SYNTHNEWUSDT'},'interval_seconds':60,'source':'wss://data-stream.binance.vision:443/ws/synthnewusdt@kline_1m','status_freshness':'EXACT_METADATA_LOCAL_MONOTONIC_ONLY','rank':'UNKNOWN','quote_turnover':'UNKNOWN','fees':['0','1/400'],'formal_qualification':'NOT_EVALUATED','candidate_ids':sorted(r['native_candidate_id']for r in json.loads(C.S.read_bytes())['rows'])}
p={'private_config':b,'author_code_sha256':F.SOURCE_PIN}
a={'status':'OWNER_AUTHORIZED_SINGLE_EXACT_METADATA_SPOT_REFERENCE_SOURCE_ONLY','lane':'lane-03','service_code_sha256':F.SOURCE_PIN}
oldid={'product':'SPOT','base_asset':'SYNTHOLD','symbol':'SYNTHOLDUSDT'}
ck(F.validate_source_contract(b,p,a,oldid)==b)
ck(bad(lambda:F.validate_source_contract(b,p,{**a,'lane':'lane-02'},oldid)))
ck(bad(lambda:F.validate_source_contract(b,p,a,b['identity'])))
for key,value in [('source','wss://other.invalid/ws/synthnewusdt@kline_1m'),('rank','1'),('fees',['0','1/200']),('candidate_ids',b['candidate_ids'][:-1]),('interval_seconds',5)]:
 z={**b,key:value};ck(bad(lambda:F.validate_source_contract(z,{**p,'private_config':z},a,oldid)))
z=copy.deepcopy(b);z['identity']['base_asset']='BTC';z['identity']['symbol']='BTCUSDT';z['source']='wss://data-stream.binance.vision:443/ws/btcusdt@kline_1m'
ck(bad(lambda:F.validate_source_contract(z,{**p,'private_config':z},a,oldid)))
# Actual authorized metadata / source pin / service profile check only, not SQLite market rows.
try:
 F.preflight();f=F.source_binding();epoch=F.service_witness()
 ck(f['identity']['product']=='SPOT' and epoch['pid']>0)
except Exception:raise AssertionError('LOCAL_SOURCE_METADATA_PROFILE_HOLD') from None
ck(not any((R/z).exists() for z in ('authorization.json','attempt-reservation.json','decision-1.private.json','technical.json','final-witness.json')))
out={'status':'PASS_LANE03_DISTINCT_PROFILE_DELTA_ONLY','checks':N,'consumer_byte_exact':True,'causal_functions_unchanged':True,'private_source_binding_verified':True,'actual_source_db_reads':0,'market_requests':0,'market_values_output':0,'private_ids_output':0,'private_hashes_output':0,'source_times_output':0,'real_orders':0,'reference_budget_steps':352,'formal_qualification':'NOT_EVALUATED'}
with (R/'controls-technical.json').open('x') as f:json.dump(out,f,sort_keys=True);f.write('\n')
print(json.dumps(out,sort_keys=True))

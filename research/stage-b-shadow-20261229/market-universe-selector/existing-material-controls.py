"""Bind actual prior candidate identities in synthetic routing only; no live source authorization."""
from pathlib import Path
import hashlib,json
import universe as u
ROOT=Path('/home/northstarlab')
s=ROOT/'df-fr-wide-shadow-seeds-20261229-private/candidate-seeds.json'
d=ROOT/'df-fr-daily-prototype-material-20261229-private/prototype-material.json'
h=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert h(s)=='029cc1099e93a69741486885f02f0e3258c87ff64c81d7ec5548dd793634c902'
assert h(d)=='e66128917b85f329b3cfd05154ea09cc7a4c52aac31269af7a7bc5fb03e4e44e'
seeds=json.loads(s.read_bytes())['rows'];daily=json.loads(d.read_bytes())['entries']
assert len(seeds)==12 and len(daily)==6 and all(x['timeframe_seconds']==86400 and x['qualification']=='NOT_EVALUATED' for x in daily)
material=[{'candidate_id':x['native_candidate_id'],'product':'SPOT','timeframe_seconds':60,'source_ids':['SYNTHETIC.SPOT']} for x in seeds]
material += [{'candidate_id':x['candidate_id'],'product':'SPOT','timeframe_seconds':86400,'source_ids':['SYNTHETIC.SPOT']} for x in daily]
def row(product):
 x={'venue':'SYNTHETIC.VENUE','product':product,'symbol':'TESTUSDT','base_asset':'TEST','quote_asset':'USDT','settle_asset':'USDT','contract_family':'NONE' if product=='SPOT' else 'LINEAR','source_id':'SYNTHETIC.SPOT' if product=='SPOT' else 'SYNTHETIC.U','asset_key':None}
 id=u.identity(x)
 m={'value':'100','unit':'QUOTE_24H_ROLLING','currency':'USDT','source_id':'SYNTHETIC.METRIC','clock_id':'SYNTHETIC.CLOCK','received_mono_ns':99,'semantics_verified':True,'subject_kind':'MARKET','subject_id':id}
 return {'identity':x,'status':'TRADING','status_clock_id':'SYNTHETIC.CLOCK','status_received_mono_ns':99,'metrics':{f:m if f=='quote_turnover' else None for f in u.FIELDS},'cost_units':1}
cfg={'clock_id':'SYNTHETIC.CLOCK','as_of_mono_ns':100,'max_age_ns':10,'market_sources':['SYNTHETIC.SPOT','SYNTHETIC.U'],'metric_sources':{f:['SYNTHETIC.METRIC'] for f in u.FIELDS},'allowed_products':['SPOT','USDM_PERPETUAL'],'allowed_quotes':['USDT'],'frozen_base_assets':[],'frozen_market_keys':[],'max_streams':2,'max_cost_units':2,'max_products_per_asset':2,'timeframe_seconds':60}
rows=[row('SPOT'),row('USDM_PERPETUAL')]
result={}
for tf,expected in ((60,{x['native_candidate_id'] for x in seeds}),(86400,{x['candidate_id'] for x in daily})):
 r=u.select(rows,{**cfg,'timeframe_seconds':tf},material)
 spot=next(x for x in r['rows'] if x['identity']['product']=='SPOT');fut=next(x for x in r['rows'] if x['identity']['product']=='USDM_PERPETUAL')
 assert set(spot['compatible_material_ids'])==expected and not fut['compatible_material_ids']
 result[str(tf)]={'existing_spot_material_count':len(expected),'usdm_material_count':0}
out={'status':'PASS_EXISTING_MATERIAL_IDENTITY_BINDING_SYNTHETIC_ONLY','cases':result,'live_service_consumption':'NOT_CONNECTED','formal_qualification':'NOT_EVALUATED','new_worker_runs':0,'market_requests':0,'real_orders':0}
with Path('existing-material-technical.json').open('x') as f:json.dump(out,f,sort_keys=True);f.write('\n')
print(json.dumps(out))

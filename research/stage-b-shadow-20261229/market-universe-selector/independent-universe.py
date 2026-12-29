import universe as u,copy,json,hashlib
from pathlib import Path
R=Path(__file__).parent
n=0
def ck(v):
 global n
 assert v
 n+=1
def config():
 return dict(clock_id='C',as_of_mono_ns=100,max_age_ns=10,market_sources=['S','U'],metric_sources={f:['M'] for f in u.FIELDS},allowed_products=['SPOT','USDM_PERPETUAL'],allowed_quotes=['USD'],frozen_base_assets=['F'],frozen_market_keys=[],max_streams=8,max_cost_units=8,max_products_per_asset=2,timeframe_seconds=60)
def row(base,prod,v):
 x=dict(venue='V',product=prod,symbol=base+'USD',base_asset=base,quote_asset='USD',settle_asset='USD',contract_family='NONE' if prod=='SPOT' else 'LINEAR',source_id='S' if prod=='SPOT' else 'U',asset_key='A.'+base)
 y=dict(value=str(v),unit='QUOTE_24H_ROLLING',currency='USD',source_id='M',clock_id='C',received_mono_ns=99,semantics_verified=True,subject_kind='MARKET',subject_id=u.identity(x))
 return dict(identity=x,status='TRADING',status_clock_id='C',status_received_mono_ns=99,metrics=dict(quote_turnover=y,market_cap=None,oi_notional=None,spread_bp=None),cost_units=1)
def lookup(z,rows,i):
 return next(r for r in z['rows'] if r['market_id']==u.identity(rows[i]['identity']))
c=config();rows=[row('A','SPOT',3),row('B','SPOT',2),row('C','SPOT',1),row('A','USDM_PERPETUAL',1000),row('F','SPOT',999)]
mat=[dict(candidate_id='S60',product='SPOT',timeframe_seconds=60,source_ids=['S']),dict(candidate_id='S86400',product='SPOT',timeframe_seconds=86400,source_ids=['S']),dict(candidate_id='U60',product='USDM_PERPETUAL',timeframe_seconds=60,source_ids=['U'])]
a=u.select(rows,c,mat)
ck(a==u.select(list(reversed(rows)),c,list(reversed(mat))))
ck([lookup(a,rows,i)['tiers']['quote_turnover'] for i in range(4)]==['HIGH','MID','LOW','HIGH'])
ck(lookup(a,rows,4)['disposition']=='EXCLUDED_FROZEN_RESEARCH_SCOPE')
ck(lookup(a,rows,0)['compatible_material_ids']==['S60'] and lookup(a,rows,3)['compatible_material_ids']==['U60'])
ck(lookup(a,rows,0)['metric_status']['oi_notional']=='N_A' and lookup(a,rows,3)['metric_status']['oi_notional']=='UNKNOWN')
ck(u.select(rows,{**c,'max_cost_units':2},mat)['budget']['used_cost_units']==2)
ck(u.select(rows,{**c,'max_streams':0},mat)['budget']['used_streams']==0)
ck(all(x['execution_authorized'] is False for x in a['rows']))
x=copy.deepcopy(rows[3]);m=x['metrics'];basis=m['quote_turnover']
m['oi_notional']={**basis,'unit':'CONTRACT_COUNT'}
m['market_cap']={**basis,'subject_kind':'ASSET','subject_id':'A.WRONG','unit':'ASSET_MARKET_CAP'}
m['spread_bp']={**basis,'unit':'BBO_SPREAD_BP','currency':'BP','received_mono_ns':101}
y=u.select([x],c,mat)['rows'][0]
ck(y['metric_status']['oi_notional']=='INVALID_UNIT')
ck(y['metric_status']['market_cap']=='INVALID_SUBJECT')
ck(y['metric_status']['spread_bp']=='STALE_OR_NOT_AVAILABLE')
ck(y['metric_status']['quote_turnover']=='KNOWN')
for f in ('source_id','asset_key'):
 dup=copy.deepcopy(rows[0]);dup['identity'][f]='DIFFERENT'
 try:u.select(rows+[dup],c,mat)
 except ValueError:ck(True)
 else:ck(False)
# Document residual trust boundary: material declarations and verified asset mapping are caller-provided.
forged=[dict(candidate_id='UNREGISTERED',product='SPOT',timeframe_seconds=60,source_ids=['S'])]
z=u.select([rows[0]],c,forged)
ck(z['rows'][0]['compatible_material_ids']==['UNREGISTERED'] and z['actual_service_consumption']=='NOT_CONNECTED')
result=dict(status='PASS_PURE_SELECTOR_SCOPE_ONLY',checks=n,market_requests=0,real_orders=0,caller_material_binding='NOT_VERIFIED_BY_SELECTOR',actual_service='NOT_CONNECTED',source_sha256=hashlib.sha256((R/'universe.py').read_bytes()).hexdigest())
(R/'independent-universe-receipt.json').write_text(json.dumps(result,sort_keys=True)+'\n')
print(json.dumps(result,sort_keys=True))

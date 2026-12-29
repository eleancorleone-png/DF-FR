import universe as u,json,random,copy
from pathlib import Path
base={'clock_id':'SYNTHETIC.COLLECTOR1','as_of_mono_ns':100000,'max_age_ns':1000,'market_sources':['SYNTHETIC.SPOT','SYNTHETIC.U'],'metric_sources':{x:['SYNTHETIC.METRIC.'+x] for x in u.FIELDS},'allowed_products':['SPOT','USDM_PERPETUAL'],'allowed_quotes':['USDT'],'frozen_base_assets':['BTC','ETH'],'frozen_market_keys':[],'max_streams':6,'max_cost_units':9,'max_products_per_asset':2,'timeframe_seconds':60}
def m(f,v,unit,currency,**kw):
 return {'value':str(v),'unit':unit,'currency':currency,'source_id':'SYNTHETIC.METRIC.'+f,'clock_id':base['clock_id'],'received_mono_ns':99500,'semantics_verified':True,**kw}
def row(asset,product,vol,cap,oi,spread,cost=1,**kw):
 x={'venue':'SYNTHETIC.BINANCE','product':product,'symbol':asset+'USDT','base_asset':asset,'quote_asset':'USDT','settle_asset':'USDT','contract_family':'NONE' if product=='SPOT' else 'LINEAR','source_id':'SYNTHETIC.SPOT' if product=='SPOT' else 'SYNTHETIC.U','asset_key':'SYNTHETIC.ASSET.'+asset}
 return {'identity':x,'status':'TRADING','status_clock_id':base['clock_id'],'status_received_mono_ns':99500,'metrics':{'quote_turnover':None if vol is None else m('quote_turnover',vol,'QUOTE_24H_ROLLING','USDT'),'market_cap':None if cap is None else m('market_cap',cap,'ASSET_MARKET_CAP','USD'),'oi_notional':None if oi is None else m('oi_notional',oi,'QUOTE_OI_NOTIONAL','USDT'),'spread_bp':None if spread is None else m('spread_bp',spread,'BBO_SPREAD_BP','BP')},'cost_units':cost,**kw}
rows=[row('AAA','SPOT',1000,5000,None,1),row('BBB','SPOT',500,2000,None,4),row('CCC','SPOT',30,None,None,20),row('DDD','SPOT',None,1000,None,None),row('EEE','SPOT',None,None,None,None),row('AAA','USDM_PERPETUAL',2000,5000,1500,1,2),row('BBB','USDM_PERPETUAL',700,None,200,4,2),row('CCC','USDM_PERPETUAL',50,200,None,30,2),row('BTC','SPOT',100000,100000,None,0),row('ETH','USDM_PERPETUAL',100000,100000,10000,0),row('FFF','SPOT',200,1000,None,3,status='HALT'),row('GGG','USDM_PERPETUAL',70,None,900,4,2)]
rows[-1]['metrics']['oi_notional']['unit']='CONTRACT_COUNT'
rows[2]['metrics']['market_cap']=m('market_cap',123,'QUOTE_24H_ROLLING','USD')
rows[1]['metrics']['spread_bp']['received_mono_ns']=100001
rows[0]['metrics']['oi_notional']=m('oi_notional',9,'QUOTE_OI_NOTIONAL','USDT')
for z in rows:
 for f,mx in z['metrics'].items():
  if mx is not None:
   mx['subject_kind']='ASSET' if f=='market_cap' else 'MARKET'
   mx['subject_id']=z['identity']['asset_key'] if f=='market_cap' else u.identity(z['identity'])
# Explicit wrong-asset supply/market cap and mismatched OI market identity.
rows[3]['metrics']['market_cap']['subject_id']='SYNTHETIC.ASSET.OTHER'
rows[3]['metrics']['quote_turnover']=m('quote_turnover',20,'QUOTE_24H_ROLLING','USDT',subject_kind='MARKET',subject_id=u.identity(rows[3]['identity']))
rows[-2]['metrics']['market_cap']['subject_id']='SYNTHETIC.ASSET.OTHER'
material=[{'candidate_id':'M1','product':'SPOT','timeframe_seconds':60,'source_ids':['SYNTHETIC.SPOT']},{'candidate_id':'D1','product':'SPOT','timeframe_seconds':86400,'source_ids':['SYNTHETIC.SPOT']},{'candidate_id':'U1','product':'USDM_PERPETUAL','timeframe_seconds':60,'source_ids':['SYNTHETIC.U']}]
a=u.select(rows,base,material);q=rows[:];random.Random(19).shuffle(q);b=u.select(q,base,material);assert a==b;n=1
ix={(r['identity']['base_asset'],r['identity']['product']):r for r in a['rows']}
assert ix['BTC','SPOT']['disposition']==ix['ETH','USDM_PERPETUAL']['disposition']=='EXCLUDED_FROZEN_RESEARCH_SCOPE';n+=2
assert ix['AAA','SPOT']['metric_status']['oi_notional']=='INVALID_SPOT_OI' and ix['BBB','SPOT']['metric_status']['oi_notional']=='N_A';n+=2
assert ix['GGG','USDM_PERPETUAL']['metric_status']['oi_notional']=='INVALID_UNIT' and ix['GGG','USDM_PERPETUAL']['metric_status']['quote_turnover']=='KNOWN';n+=2
assert ix['CCC','SPOT']['metric_status']['market_cap']=='INVALID_UNIT' and ix['BBB','SPOT']['metric_status']['spread_bp']=='STALE_OR_NOT_AVAILABLE';n+=2
assert ix['DDD','SPOT']['metric_status']['market_cap']=='INVALID_SUBJECT';n+=1
assert ix['EEE','SPOT']['disposition']=='HOLD_NO_USABLE_METRIC' and ix['FFF','SPOT']['disposition']=='HOLD_MARKET_STATUS';n+=2
assert ix['AAA','SPOT']['market_id']!=ix['AAA','USDM_PERPETUAL']['market_id'];n+=1
assert a['budget']['used_streams']<=6 and a['budget']['used_cost_units']<=9;n+=2
assert all('D1' not in x['compatible_material_ids'] for x in a['rows']);n+=1
large=u.select(rows,{**base,'max_streams':100,'max_cost_units':100},material)
assert large['budget']['used_streams']>a['budget']['used_streams'] and all(x['disposition']=='RESEARCH_OBSERVATION_PROPOSAL_ONLY' for x in large['rows'] if x['identity']['base_asset']=='AAA');n+=2
assert [x for x in large['rows'] if x['identity']['base_asset']=='DDD'][0]['disposition']=='RESEARCH_OBSERVATION_PROPOSAL_ONLY';n+=1
assert u.select(rows,{**base,'max_streams':0},material)['budget']['used_streams']==0;n+=1
one=u.select(rows,{**base,'max_streams':100,'max_cost_units':100,'max_products_per_asset':1},material)
assert sum(x['disposition']=='RESEARCH_OBSERVATION_PROPOSAL_ONLY' for x in one['rows'] if x['identity']['base_asset']=='AAA')==1;n+=1
for bad in (rows+[copy.deepcopy(rows[0])],[{**rows[0],'identity':{**rows[0]['identity'],'contract_family':'LINEAR'} }]):
 try:u.select(bad,base,material)
 except ValueError:n+=1
 else:raise AssertionError
out={'status':'PASS_SYNTHETIC_UNIVERSE_SELECTION_ONLY','checks':n,'rows':len(rows),'selected_under_budget':len(a['selected_market_ids']),'selected_expanded_budget':len(large['selected_market_ids']),'zero_budget':True,'market_requests':0,'real_orders':0,'formal_qualification':'NOT_EVALUATED'}
with Path('synthetic-result-r1.json').open('x') as f:json.dump(a,f,sort_keys=True);f.write('\n')
with Path('technical-receipt-r1.json').open('x') as f:json.dump(out,f,sort_keys=True);f.write('\n')
print(json.dumps(out))

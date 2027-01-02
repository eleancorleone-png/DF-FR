from pathlib import Path
import runpy,copy
D=Path(__file__).resolve().parent
P=runpy.run_path(str(D/'partial.py'));G=P['G'];A=G.A;Q=P['QTY']
cfg={'identity':{'symbol':'FIXTUREUSDT','base_asset':'FIXTURE','quote_asset':'USDT','settle_asset':'USDT'},'market_id':'fixture','source':'fixture'}
md={'symbol':'FIXTUREUSDT','pair':'FIXTUREUSDT','contractType':'PERPETUAL','baseAsset':'FIXTURE','quoteAsset':'USDT','marginAsset':'USDT','underlyingType':'COIN','status':'TRADING','filters':[{'filterType':'PRICE_FILTER','minPrice':'0.001','maxPrice':'100','tickSize':'0.001'},{'filterType':'LOT_SIZE','minQty':'1','maxQty':'99999','stepSize':'1'},{'filterType':'MARKET_LOT_SIZE','minQty':'2','maxQty':'200000','stepSize':'2'},{'filterType':'MIN_NOTIONAL','notional':'5'}]}
cur={**cfg,'metadata':md};c,step,cap=Q.bind(A,cfg,cur,'1000','1')
assert step=='2' and cap=='1000000'
cases=[('0','0','1',True),('4','4','1',True),('0','10000','0.01',True),('10000','0','0.01',True),('10000','-10000','0.01',True),('0','200002','0.01',False),('0','101','0.1',False),('0','2','1',False),('0','10','0.0001',False),('0','10','100.0001',False)]
for a,b,p,ok in cases:
 try:Q.check(A,c,a,b,p)
 except ValueError:assert not ok
 else:assert ok
for bad in ('zero','missing','duplicate','different','notional_unknown'):
 z=copy.deepcopy(cur)
 if bad=='zero':z['metadata']['filters'][0]['minPrice']='0'
 if bad=='missing':z['metadata']['filters'].pop(2)
 if bad=='duplicate':z['metadata']['filters'].append(copy.deepcopy(z['metadata']['filters'][2]))
 if bad=='different':z['market_id']='other'
 if bad=='notional_unknown':z['metadata']['filters'][-1]['filterType']='NOTIONAL'
 try:Q.bind(A,cfg,z,'1000','1')
 except ValueError:pass
 else:raise AssertionError(bad)
# Exercise same existing kernel target after derived cap, no false 1000
profile={'tiers':[{'floor':'0','cap':'1000000','mmr':'1/100','cum':'0','max_initial_leverage':'10','initial_margin_ratio':None}],'fixed_fee_reference':'1/2000'}
units={'basis':'TYPED_MARKET_DELTA_VIRTUAL_AGGREGATE_NOT_VENUE_POSITION_CAP','capital_anchor':'1000','quantity_step':step,'max_abs_qty':cap,'fixed_comparator_ratio':'1/2','order_contract':c}
P['units_ok'](units)
prod=P['product_for_plan'](profile,units,{'risk_cap':'1','fixed_target_ratio':'1/2'},0,'1')
t=G.target(P['new_book']('0.01'),'1/2',prod,0,'0.01')
assert G.q(t['quantity'])==50000
Q.check(A,c,'0',t['quantity'],'0.01')
print('PASS typed quantity controls 19; synthetic only, no actual request')

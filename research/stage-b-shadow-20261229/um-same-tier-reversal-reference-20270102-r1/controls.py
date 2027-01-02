import runpy,copy
from pathlib import Path
from fractions import Fraction as Q
D=Path(__file__).resolve().parent
P=runpy.run_path(str(D/'partial.py'));G=P['G'];SR=P['SR'];A=G.A
profile={'scope':SR.SCOPE,'instrument':['BINANCE','UM_PERPETUAL','FIXTUREUSDT','FIXTURE','USDT','USDT'],'source_class':'HYPOTHETICAL_PREDECLARED','basis':'VIRTUAL_POLICY_NOT_VENUE_RULE','margin_mode':'ISOLATED_VIRTUAL_REFERENCE_ONLY','position_mode':'ONE_WAY_VIRTUAL_REFERENCE_ONLY','known_at':1,'valid_until':100,'tier_unit':'USDT','virtual_ratio_cap':'1','fixed_fee_reference':'1/2000','tiers':[{'floor':'0','cap':'500','max_initial_leverage':'10','initial_margin_ratio':None,'mmr':'1/100','cum':'0'},{'floor':'500','cap':'5000','max_initial_leverage':'5','initial_margin_ratio':None,'mmr':'1/50','cum':'5'}],'leverage_fractions':['1/10'],'exposure_fractions':['1/2','1']}
rid=G.E.digest(profile)
def ev(old,new,rule=rid):
 return SR.evaluate(profile,2,equity='1000',old_signed_notional=old,target_ratio=new,chosen_leverage='1',prior_rule_id=rule)
r=ev('100','-1/5');assert not r['reasons'] and Q(r['modeled_fee_reference'])==Q('3/20') and Q(r['modeled_initial_margin'])==200 and Q(r['modeled_maintenance_margin'])==2
r=ev('-100','1/5');assert not r['reasons'] and Q(r['modeled_fee_reference'])==Q('3/20')
assert 'HOLD_OPEN_POSITION_TRANSITION_RECONCILIATION' in ev('100','-3/5')['reasons']
assert 'HOLD_OPEN_POSITION_TRANSITION_RECONCILIATION' in ev('100','-1/5','wrong')['reasons']
assert 'VIRTUAL_INITIAL_CAPACITY' in ev('600','-1')['reasons']
assert not ev('100','0')['reasons']
cfg={'identity':{'symbol':'FIXTUREUSDT','base_asset':'FIXTURE','quote_asset':'USDT','settle_asset':'USDT'},'market_id':'fixture','source':'fixture'}
md={'symbol':'FIXTUREUSDT','pair':'FIXTUREUSDT','contractType':'PERPETUAL','baseAsset':'FIXTURE','quoteAsset':'USDT','marginAsset':'USDT','underlyingType':'COIN','status':'TRADING','filters':[{'filterType':'PRICE_FILTER','minPrice':'0.001','maxPrice':'100','tickSize':'0.001'},{'filterType':'LOT_SIZE','minQty':'1','maxQty':'10000','stepSize':'1'},{'filterType':'MARKET_LOT_SIZE','minQty':'1','maxQty':'300','stepSize':'1'},{'filterType':'MIN_NOTIONAL','notional':'5'}]}
c,step,cap=P['QTY'].bind(A,cfg,{**cfg,'metadata':md},'1000','1')
u={'basis':'TYPED_MARKET_DELTA_VIRTUAL_AGGREGATE_NOT_VENUE_POSITION_CAP','capital_anchor':'1000','quantity_step':step,'max_abs_qty':cap,'fixed_comparator_ratio':'1/2','order_contract':c}
model=P['model_from_rule'](profile,2,u);p=P['product_for_plan'](profile,u,model,0,'1');core=G.E.pure_c5()
book=P['new_book']('1');book=G.rebalance(book,Q(100),Q(1),Q(1),1,1,p,core);old=copy.deepcopy(book)
P['QTY'].check(A,c,'100','-100','11/10')
new=G.rebalance(copy.deepcopy(book),Q(-100),Q('11/10'),Q('11/10'),2,2,p,core)
assert Q(new['quantity'])==-100 and Q(new['reserve'])==110 and Q(new['realized'])==10
assert Q(new['fees'])-Q(old['fees'])==Q('11/100')
assert P['gross'](new,Q('11/10'))-P['gross'](old,Q(1))==10
try:P['QTY'].check(A,c,'200','-200','1')
except ValueError as e:assert str(e)=='ORDER_QTY_FILTER'
else:raise AssertionError('delta cap')
try:P['QTY'].check(A,c,'100','99','1')
except ValueError as e:assert str(e)=='MIN_NOTIONAL'
else:raise AssertionError('min notional')
h=P['held_price_reference'](old,copy.deepcopy(old),Q(1),Q('11/10'));assert Q(h['price_reference_gross_interval'])==10 and h['net'] is None and h['modeled_fee_component_interval'] is None and h['actual_fill'] is None and old==book
for a,b in ((old,new),(P['new_book']('1'),P['new_book']('1'))):
 try:P['held_price_reference'](a,b,Q(1),Q('11/10'))
 except ValueError:pass
 else:raise AssertionError('held unchanged nonzero')
# Mechanical callback test with explicit synthetic intent fixture; no
# custody Time API or actual fee evidence is simulated as real proof.
I=P['I'];F=P['F']
old_bind=I.bind;old_rule=F.rule_ok
def fixture_bind(*args,**kwargs):
 def consume(state,event,**kw):
  i=event['record_index'];ratio={1:'1/10',2:'-1/10',3:'2/5',4:'0',5:'0'}[i]
  return {'state':{'i':i},'receipt':{'session':event['session_id'],'record_index':i,'arms':{'fixture':{'targets':{'candidate':{'intent_id':'1'*64,'ratio':ratio}}}}}}
 return consume
I.bind=fixture_bind;F.rule_ok=lambda *a:None
try:
 cfg2={'identity':{'symbol':'FIXTUREUSDT','base_asset':'FIXTURE','quote_asset':'USDT','settle_asset':'USDT'}}
 rule={'synthetic':True};cb=P['bind'](None,cfg2,'0'*64,profile,u,rule,F.R.digest(rule),'fixture','fixture',mode=I.FIXTURE,window_id='f'*64)
 state=None;reports=[]
 for i,price in enumerate(('1','1','11/10','12/10','13/10'),1):
  out=cb(state,{'session_id':'GEN-1-SEG-1','record_index':i,'received_mono_ns':i+1,'event_ms':i,'close':price});state=out['state'];reports.append(out['receipt'])
 assert Q(reports[2]['partial_components']['candidate']['modeled_signed_qty'])==-100
 assert 'candidate' in reports[2]['virtual_rule_refusals'] and reports[2]['virtual_rule_refusals']['candidate']['reason']=='ORDER_QTY_FILTER'
 assert 'candidate' not in reports[3]['partial_components']
 h=reports[3]['held_price_reference_diagnostics']['candidate'];assert Q(h['price_reference_gross_interval'])==Q(-10) and h['net'] is None
 assert Q(state['component_books']['candidate']['quantity'])==-100 and Q(reports[4]['held_price_reference_diagnostics']['candidate']['price_reference_gross_interval'])==Q(-10)
finally:I.bind=old_bind;F.rule_ok=old_rule
print('PASS 20 source-only reversal/retained-price controls')

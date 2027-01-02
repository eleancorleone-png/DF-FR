import copy,runpy,types
from pathlib import Path
from fractions import Fraction as Q
D=Path(__file__).resolve().parent
P=types.SimpleNamespace(**runpy.run_path(str(D/'partial.py')))
A=types.SimpleNamespace(**runpy.run_path(str(Path.home()/'df-fr-um-same-tier-reversal-reference-20270102-source-only-r1/generic.py')))
W=types.SimpleNamespace(**runpy.run_path(str(Path.home()/'df-fr-um-windowed-cultivation-20270102-source-only-r1/window.py')))
R=runpy.run_path(str(D/'rollover.py'));I=P.I;F=P.F
cfg={'identity':{'symbol':'FIXTUREUSDT','base_asset':'FIXTURE','quote_asset':'USDT','settle_asset':'USDT'},'market_id':'fixture','source':'fixture'}
md={'symbol':'FIXTUREUSDT','pair':'FIXTUREUSDT','contractType':'PERPETUAL','baseAsset':'FIXTURE','quoteAsset':'USDT','marginAsset':'USDT','underlyingType':'COIN','status':'TRADING','filters':[{'filterType':'PRICE_FILTER','minPrice':'0.001','maxPrice':'100','tickSize':'0.001'},{'filterType':'LOT_SIZE','minQty':'1','maxQty':'10000','stepSize':'1'},{'filterType':'MARKET_LOT_SIZE','minQty':'1','maxQty':'10000','stepSize':'1'},{'filterType':'MIN_NOTIONAL','notional':'5'}]}
c,step,cap=P.QTY.bind(P.G.A,cfg,{**cfg,'metadata':md},'1000','1')
units={'basis':'TYPED_MARKET_DELTA_VIRTUAL_AGGREGATE_NOT_VENUE_POSITION_CAP','capital_anchor':'1000','quantity_step':step,'max_abs_qty':cap,'fixed_comparator_ratio':'1/2','order_contract':c}
p0={'scope':P.SR.SCOPE,'instrument':['BINANCE','UM_PERPETUAL','FIXTUREUSDT','FIXTURE','USDT','USDT'],'source_class':'HYPOTHETICAL_PREDECLARED','basis':'VIRTUAL_POLICY_NOT_VENUE_RULE','margin_mode':'ISOLATED_VIRTUAL_REFERENCE_ONLY','position_mode':'ONE_WAY_VIRTUAL_REFERENCE_ONLY','known_at':20,'valid_until':500,'tier_unit':'USDT','virtual_ratio_cap':'1','fixed_fee_reference':'1/2000','tiers':[{'floor':'0','cap':'1000','max_initial_leverage':'10','initial_margin_ratio':None,'mmr':'1/100','cum':'0'}],'leverage_fractions':['1/10'],'exposure_fractions':['1/2','1']}
p1=dict(p0,known_at=75,valid_until=600)
def binding(p,v,previous,seq,origin,reg,feewit):
 rule=F.observation('0'*64,'boot','clock',feewit-1,feewit,1000);sha=F.R.digest(rule)
 proof={'bound_reference_version_id':v,'profile_digest':A.d(p),'actual_native_authority':'HOLD','account_authority':'UNKNOWN','reference_observed_ns':origin,'local_use_until_ns':p['valid_until']}
 for k in ('source_class','reference_status','quantity_model','virtual_transition_model','native_boundary','min_open_semantics','reported_min_native_meaning','documented_max_only_basis','reported_min_initial_leverage_by_tier','mode'):proof[k]='fixture'
 version={'version_id':v,'previous_id':previous,'sequence':seq,'boot':'boot','status':'REFERENCE_VERSION_ONLY','actual_native_authority':'HOLD','account_authority':'UNKNOWN','source_observed_ns':origin,'registered_cut_ns':reg,'local_use_until_ns':p['valid_until']}
 return {'proof':proof,'profile':p,'units':units,'version':version,'manual_rule':rule,'manual_sha':sha,'window_id':'f'*64}
old=binding(p0,'v0',None,1,10,30,21);new=binding(p1,'v1','v0',2,70,80,76)
orig=I.bind
def fixture_bind(*args,**kwargs):
 def consume(state,event,**kw):
  i=event['record_index'];ratio={1:'1/10',2:'-1/10',3:'1/10',4:'0'}[i]
  return {'state':{'i':i,'last_label':event['open_ms']},'receipt':{'session':event['session_id'],'record_index':i,'arms':{'fixture':{'targets':{'candidate':{'intent_id':'1'*64,'ratio':ratio}}}}}}
 return consume
I.bind=fixture_bind
def event(i,rx,price):
 return {'session_id':'GEN-1-SEG-1','record_index':i,'received_mono_ns':rx,'event_ms':i*60000+59999,'open_ms':i*60000,'open':price,'close':price}
try:
 cb=P.bind(None,cfg,'0'*64,p0,units,old['manual_rule'],old['manual_sha'],'boot','clock',mode=I.FIXTURE,window_id=old['window_id'])
 s=cb(None,event(1,40,'1'))['state'];s=cb(s,event(2,50,'1'))['state'];s['generic_reference_binding_id']=R['bind_id'](A,old);s['bound_reference_version_id']='v0'
 prior={'source_scope':'fixture','session_id':'GEN-1-SEG-1','trial_id':old['window_id'],'source_index':2,'decision_cut_ns':55,'economic':s};commit={'state_digest':W.digest(prior),'window_id':old['window_id'],'source_index':2,'durable_witness_ns':60}
 e=event(3,100,'11/10');w={'source_scope':'fixture','session_id':e['session_id'],'record_index':3,'boot':'boot','clock':'clock','witness_ns':110}
 cert=R['certify'](A,P,W,old,new,prior,commit,e,w,120,boot='boot',clock='clock')
 assert cert['state_migrated'] is False and cert['net'] is None
 for bad in ('nonadjacent','changed_fee','changed_quantity','changed_tier','late_version','expired_old','gap','prior_digest','held','different_source'):
  o,n,pr,pc,ee,ww=(copy.deepcopy(x) for x in (old,new,prior,commit,e,w))
  if bad=='nonadjacent':n['version']['previous_id']='v-other'
  if bad=='changed_fee':n['manual_rule']['terms']['tier']='OTHER'
  if bad=='changed_quantity':n['units']['max_abs_qty']='1000'
  if bad=='changed_tier':n['profile']['tiers'][0]['mmr']='1/50';n['proof']['profile_digest']=A.d(n['profile'])
  if bad=='late_version':n['version']['registered_cut_ns']=105
  if bad=='expired_old':o['proof']['local_use_until_ns']=90;o['profile']['valid_until']=90;o['proof']['profile_digest']=A.d(o['profile'])
  if bad=='gap':ee['open_ms']+=60000
  if bad=='prior_digest':pc['state_digest']='fake'
  if bad=='held':pr['economic']['held']={'fixture':{}};pc['state_digest']=W.digest(pr)
  if bad=='different_source':ww['source_scope']='other'
  try:R['certify'](A,P,W,o,n,pr,pc,ee,ww,120,boot='boot',clock='clock')
  except ValueError:pass
  else:raise AssertionError(bad)
 before=copy.deepcopy(s)
 trans={'certificate':cert,'old_profile':p0,'old_units':units,'old_manual_rule':old['manual_rule'],'old_manual_sha':old['manual_sha']}
 cb2=P.bind(None,cfg,'0'*64,p1,units,new['manual_rule'],new['manual_sha'],'boot','clock',mode=I.FIXTURE,window_id=new['window_id'],transition=trans)
 x=cb2(s,e);r=x['receipt'];assert s==before and r['reference_rollover']['old_pending_settled_under_original_rule'] and r['reference_rollover']['state_migrated']
 assert Q(r['partial_components']['candidate']['modeled_signed_qty'])==-100 and Q(r['partial_components']['candidate']['gross_price_component_interval'])==10 and Q(r['partial_components']['candidate']['modeled_fee_component_interval'])==Q('11/100')
 assert x['state']['pending']['rule_locks']['candidate']['rule_id']==A.d(p1) and x['state']['policy_id']!=before['policy_id'] and before['pending']['rule_locks']['candidate']['rule_id']==A.d(p0)
 try:cb2(dict(s,index=1),e)
 except ValueError:pass
 else:raise AssertionError('mutated predecessor')
 try:cb2(s,dict(e,close='12/10'))
 except ValueError:pass
 else:raise AssertionError('changed event')
 bad_event=dict(e,close='0.001');bad_cert=R['certify'](A,P,W,old,new,prior,commit,bad_event,w,120,boot='boot',clock='clock')
 bad_cb=P.bind(None,cfg,'0'*64,p1,units,new['manual_rule'],new['manual_sha'],'boot','clock',mode=I.FIXTURE,window_id=new['window_id'],transition={**trans,'certificate':bad_cert})
 try:bad_cb(s,bad_event)
 except ValueError as ex:assert str(ex)=='ROLLOVER_OLD_SETTLEMENT_HOLD'
 else:raise AssertionError('settlement hold')
 assert s==before
finally:I.bind=orig
print('PASS 18 pure rollover controls, no runtime transition authority')

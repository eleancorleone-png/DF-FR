"""Synthetic shared-reader projection + physical prior-witness contract; no DB/network."""
import copy,hashlib
from pathlib import Path
from fractions import Fraction as Q
from types import SimpleNamespace
import window as W,partial as C
n=0
def ck(v):
 global n
 assert v;n+=1
def hold(fn):
 try:fn()
 except (ValueError,TypeError,KeyError):ck(True)
 else:raise AssertionError('HOLD')
sym='FIXAUSDT';base='FIXA';st='fixausdt@kline_1m';src='wss://fstream.binance.com/market/ws/'+st
route=SimpleNamespace(symbol=sym,market_key=('UM',sym),stream=st,source=src)
id={'venue':'BINANCE','product':'USDM_PERPETUAL','symbol':sym,'base_asset':base,'quote_asset':'USDT','settle_asset':'USDT','contract_family':'LINEAR','source_id':'BINANCE.USDM.PUBLIC','asset_key':None}
cfg={'identity':id,'market_id':C.I.digest({k:id[k] for k in sorted(id) if k not in ('source_id','asset_key')}),'metadata':{'symbol':sym,'pair':sym,'contractType':'PERPETUAL','baseAsset':base,'quoteAsset':'USDT','marginAsset':'USDT','underlyingType':'COIN','status':'TRADING'},'source':src}
boot='fixture-boot';clock='WSL_MONOTONIC_LOCAL_BOOT';namespace='a'*64;T=1700000040000
anchor={'symbol':sym,'boot':boot,'clock':clock,'source_scope':'fixture-mark','segment':'mark1','event_ms':T-1000,'boundary_ms':T+900000,'witness_ns':100,'coverage_start_ms':T-4000,'schedule_constant_contiguous':True,'receipt_id':'fixture-mark-anchor'}
p=W.plan(anchor,namespace,T,T+300000,101,'B_INTRADAY_LEVERAGE')
d={'symbol':sym,'boot':boot,'namespace':namespace}
tiers=[{'floor':'0','cap':'1000','max_initial_leverage':'8','initial_margin_ratio':'1/5','mmr':'1/50','cum':'0'},{'floor':'1000','cap':'1000000','max_initial_leverage':'5','initial_margin_ratio':'1/4','mmr':'3/100','cum':'10'}]
policy=W.policy_1x({'virtual_ratio_cap':None,'leverage_fractions':['1']},tiers);ck(policy=={'virtual_ratio_cap':'1','leverage_fractions':['1/8']})
ck(all(max(Q(1),Q(t['max_initial_leverage'])*Q(policy['leverage_fractions'][0]))==1 for t in tiers))
profile={'scope':C.SR.SCOPE,'instrument':['BINANCE','UM_PERPETUAL',sym,base,'USDT','USDT'],'source_class':'HYPOTHETICAL_PREDECLARED','basis':'VIRTUAL_POLICY_NOT_VENUE_RULE','margin_mode':'ISOLATED_VIRTUAL_REFERENCE_ONLY','position_mode':'ONE_WAY_VIRTUAL_REFERENCE_ONLY','known_at':1,'valid_until':1000000000000,'tier_unit':'USDT','virtual_ratio_cap':policy['virtual_ratio_cap'],'fixed_fee_reference':'1/2000','tiers':tiers,'leverage_fractions':policy['leverage_fractions'],'exposure_fractions':['1/2','1']}
units={'basis':'VIRTUAL_UNITS_NOT_VENUE_LOT','capital_anchor':'1000','quantity_step':'1/1000','max_abs_qty':'1000','fixed_comparator_ratio':'1/2'}
rule=C.F.observation(hashlib.sha256(b'SYNTHETIC_ONLY').hexdigest(),boot,clock,2,3,100000000000)
def bind(pr=profile,wid=p['window_id'],u=units):
 return C.bind(route,cfg,'0'*64,pr,u,rule,C.F.R.digest(rule),boot,clock,mode=C.I.HOST,window_id=wid)
def result(j):
    rx=200+100*j;label=T+j*60000;e={'session_id':'GEN-5-SEG-7','record_index':22+j,'received_mono_ns':rx,'open_ms':label,'event_ms':label+60000,'open':'100','close':str(100+j)}
    r={'event':e,'witness_mono_ns':rx+1,'cursor':{'namespace':namespace,'generation':5,'segment':7,'last_index':22+j,'last_witness_ns':rx+1,'last_open_ms':label,'pending':True}}
    m={**anchor,'event_ms':e['event_ms']-1000,'witness_ns':rx+2,'receipt_id':'fixture-mark-'+str(j)}
    return r,m,rx+3
cb=bind(pr={**profile,'virtual_ratio_cap':None,'leverage_fractions':['1/2','1']},u={**units,'fixed_comparator_ratio':'2'});prior=None;pc=None
# A without Mark: same wrapper can run after existing source index, net remains unknown.
trial='b'*64;acb=bind(wid=trial);priorA=None;pcA=None;nonzeroA=0;feeA=0
for j in range(3):
 r,m,cut=result(j);out=W.advance_reference_only(acb,trial,priorA,d,r,cut,pcA)
 ck(out['receipt']['mark_schedule_status']=='UNKNOWN_NOT_ADMITTED_TO_NONCROSSING_WINDOW' and out['receipt']['net'] is None)
 for q in out['receipt']['virtual_rule_locks'].values():ck(Q(q['chosen_leverage'])==1)
 for c in out['receipt']['partial_components'].values():
  nonzeroA+=Q(c['modeled_signed_qty'])!=0;feeA+=Q(c['modeled_fee_component_interval'])>0
 priorA=out['state'];pcA={'window_id':trial,'source_index':r['event']['record_index'],'state_digest':W.digest(priorA),'durable_witness_ns':cut+1}
ck(nonzeroA>0 and feeA>0)
core=C.E.pure_c5();ck(core['reserve_rule'](Q(100),Q(1),Q(100),Q(0),Q(1))[0]==100)
hold(lambda:core['reserve_rule'](Q(100),Q(1),Q(100),Q(1,2000),Q(1)))
model=C.model_from_rule(profile,2,units);product=C.product_for_plan(profile,units,model,0,'1');ck(Q(product['initial_margin_ratio'])==1)
hold(lambda:C.G.check_product({**product,'initial_margin_ratio':'10001/10000'}))
# B uses the same causal closure rule, with dynamic virtual leverage.
phases=[];lock_count=0;leveraged=False
for j in range(6):
 r,m,cut=result(j)
 if j==1:
  hold(lambda:W.advance_shared(cb,p,prior,d,r,{**m,'boundary_ms':anchor['boundary_ms']+1000},cut,pc))
  hold(lambda:W.advance_shared(cb,p,prior,d,r,m,cut,{**pc,'durable_witness_ns':r['event']['received_mono_ns']}))
  hold(lambda:W.advance_shared(cb,p,prior,d,r,m,cut,{**pc,'state_digest':'bad'}))
 out=W.advance_shared(cb,p,prior,d,r,m,cut,pc);rr=out['receipt'];phases.append(rr['window_phase'])
 ck(rr['funding_status']=='UNKNOWN_NOT_ZERO' and rr['net'] is None and rr['window']['special_funding_status']=='UNKNOWN')
 leveraged|=any(Q(v['chosen_leverage'])>1 for v in rr['virtual_rule_locks'].values())
 if rr['window_phase']=='FLAT_LOCK':
  for a in rr['intent_receipt']['arms'].values():
   ck(all(Q(v['ratio'])==0 for v in a['targets'].values()))
   ck(not a['attempts'])
  lock_count=len(rr['virtual_rule_locks'])
 prior=out['state'];pc={'window_id':p['window_id'],'source_index':r['event']['record_index'],'state_digest':W.digest(prior),'durable_witness_ns':cut+1}
ck(phases==['NORMAL']*4+['FLAT_LOCK','FINAL_SETTLE'] and lock_count>0 and leveraged)
ck(prior['economic']['pending'] is None and prior['economic']['status'] in ('WINDOW_FLAT_REFERENCE_CLOSED','HOLD_WINDOW_UNRESOLVED_EXPOSURE'))
if prior['economic']['status']=='WINDOW_FLAT_REFERENCE_CLOSED':
 ck(all(Q(b['quantity'])==Q(b['reserve'])==0 for b in prior['economic']['component_books'].values()))
r,m,cut=result(6);hold(lambda:W.advance_shared(cb,p,prior,d,r,m,cut,pc))
hold(lambda:W.plan(anchor,namespace,T,T+840000,101,'B_INTRADAY_LEVERAGE'))
print('PASS_SHARED_WINDOW_A_B_REFERENCE_SOURCE_ONLY',n,'ACTUAL_NETWORK=0 ACTUAL_ORDERS=0')

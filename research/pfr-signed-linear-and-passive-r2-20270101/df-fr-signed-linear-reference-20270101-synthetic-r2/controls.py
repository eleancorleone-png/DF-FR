"""Synthetic leverage/sizing/collateral/risk cases only; no real IO."""
import copy,json
from fractions import Fraction as Q
import leverage as L
E=L.E;core=E.pure_c5();p=L.product();n=0
def ck(v):
 global n
 assert v;n+=1
def reject(f):
 try:f()
 except (ValueError,KeyError,TypeError,ZeroDivisionError):ck(True)
 else:raise AssertionError('EXPECTED_HOLD')
def frame(i,start,end,rate=None,mark=None,ref=None):
 t=(i-1)*10;z={'kind':'NO_FUNDING_BOUNDARY_CONFIRMED','schedule_known_at':t,'rule_status':E.ASSUMED}
 if rate is not None:
  z={'kind':'REGULAR_BOUNDARY','schedule_known_at':t,'funding_time':t+4,'mark_event_time':t+4,'mark_available_at':t+5,'rate_available_at':t+5,'mark_price':str(mark if mark is not None else start),'index_price':'900','funding_rate':str(rate),'rate_type':'Regular','rule_status':E.ASSUMED,'source_gap':False}
 return {'scope':E.SCOPE,'source_gap':False,'sequence':i,'decision_time':t,'start_event':t+1,'start_available':t+2,'execution_reference':str(ref if ref is not None else start),'start_mark':str(start),'funding':z,'end_event':t+8,'end_available':t+9,'end_mark':str(end),'processing_time':t+10}
b=E.init_book();reject(lambda:L.target(b,'3/2',p,0,None))
b,_,_=L.apply(b,L.target(b,'0',p,0,None),frame(1,1000,1000),p,core,0,0)
for sign in (-1,1):
 own=copy.deepcopy(b);locked=L.target(own,str(sign*Q(3,2)),p,10,'1000')
 ck(Q(locked['quantity'])==sign*Q(3,2) and Q(locked['causal_equity'])==1000)
 f=frame(2,1000,1000+sign*50,Q(1,1000),1010);out,rv,m=L.apply(own,locked,f,p,core,10,10)
 expected=1000+Q(3,2)*50-Q(3,2)-sign*Q(3,2)*1010/1000
 ck(Q(m['equity'])==expected and Q(out['reserve'])==500 and Q(out['fees'])==Q(3,2))
 ck(Q(m['nominal_ratio'])*sign>1 and Q(m['margin_occupancy'])<1 and Q(m['gross_nominal_ratio'])>Q(m['margin_occupancy']))
 ck(rv==expected/1000-1 and own==b)
 # Signed quantity and fee remain determined by prior mark despite next
 # reference price difference. Actual synthetic fee uses that reference.
 f=frame(2,1000,1000,ref=1002);out,_,m=L.apply(own,locked,f,p,core,10,10)
 ck(Q(out['quantity'])==sign*Q(3,2) and Q(out['fees'])==Q(3,2)*1002/1000)
# Exposure, qty, margin mode, missing bracket / fee contract fail closed.
for ratio in ('-3','3','251/100','-251/100'):reject(lambda ratio=ratio:L.target(b,ratio,p,10,'1000'))
for key,v in [('margin_mode','CROSS'),('instrument_count',2),('kind','INVERSE_COIN'),('kind','SPOT'),('max_leverage',None),('fee_rate',None),('initial_margin_ratio',None),('maintenance_margin_ratio',None)]:
 q=copy.deepcopy(p);q[key]=v;reject(lambda q=q:L.init(q))
reject(lambda:L.target(b,'2',p,10,'100')) # qty cap
# Margin/exposure and bankruptcy risk stop the prefix, not fake exit or liquidation.
for sign,end in ((-1,3000),(1,10)):
 lock=L.target(b,str(sign*Q(3,2)),p,10,'1000');old=copy.deepcopy(b)
 reject(lambda:L.apply(b,lock,frame(2,1000,end),p,core,10,10));ck(b==old)
lock=L.target(b,'5/2',p,10,'1000')
reject(lambda:L.apply(b,lock,frame(2,1000,1000,ref=1300),p,core,10,10))
# Realized funding sign and gate from exact C5 reused; no missing rate imputation.
lock=L.target(b,'-3/2',p,10,'1000');f=frame(2,1000,1000,Q(1,2),2500);reject(lambda:L.apply(b,lock,f,p,core,10,10))
f=frame(2,1000,1000,Q(1,1000),1010);f['funding']['funding_rate']=None;reject(lambda:L.apply(b,lock,f,p,core,10,10))
ck(L.scale('dynamic_causal_target',['1000','1001','1002'])==Q(3,2) and L.scale('dynamic_causal_target',['1000','1030','1020'])==Q(1,2))
# Prospective independent signed-direction × sizing mode controls, same
# expression attempt budget. All use only prior completed artificial mark.
state=L.init(p);marks=[1000,1008,1016,1024,1032,1040,1048,1056,1064,1072,1080,1070,1060,1050,1040,1030,1020,1010,1000,990,980,970,960]
seen_gt_one=False;seen_long=False;seen_short=False
for i,(x,y) in enumerate(zip(marks,marks[1:]),1):
 t=(i-1)*10;lock=L.propose(state,t);old=copy.deepcopy(state);ck(lock==L.propose(state,t))
 bad=copy.deepcopy(lock);bad['plans']['cash']['target']['ratio']='1';reject(lambda:L.advance(state,bad,frame(i,x,y),core));ck(state==old)
 out,r=L.advance(state,lock,frame(i,x,y,Q(1 if i%2 else -1,1000) if i%3==0 else None,mark=x+1),core)
 ck(state==old and r['lock_id']==lock['id'] and r['real_orders']==r['actual_fills']==0)
 for arm,z in r['arms'].items():
  t0=z['target'];ratio=Q(t0['ratio']);qty=Q(t0['quantity']);m=z['marked_metrics']
  ck(t0['causal_mark']==(state['marks'][-1] if state['marks'] else None) and abs(ratio)<=Q(5,2))
  ck((qty>=0 if arm.startswith('long_only') else qty<=0 if arm.startswith('short_only') else True))
  if 'unlevered_target' in arm:ck(abs(ratio)<=1)
  if arm=='cash':ck(ratio==qty==Q(z['route_net'])==0 and Q(m['margin_occupancy'])==0)
  seen_gt_one|=abs(ratio)>1 and qty!=0;seen_long|=qty>0;seen_short|=qty<0
 state=out
ck(seen_gt_one and seen_long and seen_short)
ck(all(x['attempts']==4*(len(marks)-1) for x in state['arms'].values()))
print(json.dumps({'status':'PASS_SIGNED_LINEAR_LEVERAGE_SYNTHETIC_ONLY','checks':n,'arms':len(L.ARMS),'synthetic_intervals':len(marks)-1,'proposal_attempts_per_arm':4*(len(marks)-1),'signed_nominal_gt_one_demonstrated':True,'isolated_single_instrument_only':True,'cross_multi_inverse':'HOLD_UNSUPPORTED','actual_product':'HOLD_NOT_VERIFIED','actual_reads':0,'actual_requests':0,'real_orders':0,'actual_fills':0,'qualification':'NOT_EVALUATED'},sort_keys=True))

"""Independent exact synthetic arithmetic, causality, typed signed reference only."""
import copy,json,math
from fractions import Fraction as Q
import engine as E
core=E.pure_c5();n=0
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
for target in (-1,0,1):
 for rate in (Q(-1,1000),Q(1,1000)):
  f=frame(1,1000,1100,rate,1050);b,v=E.apply_book(E.init_book(),target,f,core,0,0)
  qty=Q(target,10);expected=Q(1000)+qty*100-abs(qty)*1000*E.FEE-qty*1050*rate
  ck(E.equity(b,Q(1100))==expected)
  ck(Q(b['funding'])==-qty*1050*rate and Q(b['fees'])==abs(qty)*1000*E.FEE)
  ck(Q(b['quantity'])==qty and Q(b['reserve'])==abs(qty)*1000)
  ck(v==expected/1000-1)
  ck(b['transactions']==int(target!=0))
# Same position held retains entry and reservation, no re-open fees. Explicit
# reverse and close use actual delta-notional and realized PnL exactly.
b,_=E.apply_book(E.init_book(),1,frame(1,1000,1100),core,0,0)
held,_=E.apply_book(b,1,frame(2,1100,1120),core,10,10)
ck(held['fees']==b['fees'] and held['transactions']==1 and held['entry']=='1000' and held['reserve']=='100')
rev,_=E.apply_book(held,-1,frame(3,1120,1050),core,20,20)
ck(Q(rev['realized'])==12 and Q(rev['fees'])==Q(1,10)+Q(2,10)*1120/1000)
ck(Q(rev['reserve'])==112 and Q(rev['quantity'])==Q(-1,10) and rev['transactions']==2)
closed,_=E.apply_book(rev,0,frame(4,1050,1000),core,30,30)
ck(Q(closed['realized'])==19 and Q(closed['reserve'])==0 and Q(closed['quantity'])==0)
ck(Q(closed['fees'])==Q(1,10)+Q(224,1000)+Q(105,1000))
ck(Q(closed['wallet'])==1000+19-Q(closed['fees']) and closed['transactions']==3)
# Separate execution reference price vs mark: explicitly synthetic slippage-like
# assumption, no venue fill or implicit mark execution.
b,_=E.apply_book(E.init_book(),1,frame(1,1000,1100,ref=1002),core,0,0)
ck(Q(b['entry'])==1002 and Q(b['reserve'])==Q(501,5) and E.equity(b,Q(1100))==1000+Q(98,10)-Q(1002,10000))
# Cash is invariant in every explicit funding/mark scenario.
b,_=E.apply_book(E.init_book(),0,frame(1,1000,100000,Q(1,100),2000),core,0,0);ck(E.equity(b,Q(100000))==1000 and Q(b['fees'])==Q(b['funding'])==0)
for patch in ({'source_gap':True},{'end_mark':None},{'start_mark':'0'},{'start_event':0},{'funding':{}},{'execution_reference':None}):
 f=frame(1,1000,1100);f.update(patch);reject(lambda f=f:E.apply_book(E.init_book(),1,f,core,0,0))
for patch in ({'rate_available_at':11},{'mark_event_time':3},{'rate_type':'Special'},{'funding_rate':None},{'mark_price':None},{'source_gap':True},{'schedule_known_at':1}):
 f=frame(1,1000,1100,Q(1,1000),1050);f['funding'].update(patch);reject(lambda f=f:E.apply_book(E.init_book(),1,f,core,0,0))
# No arbitrary signed Spot or inverse interpretation, no guessed product.
for k,v in [('kind','SPOT'),('kind','INVERSE_COIN_PERPETUAL'),('multiplier','100'),('fee_rate',None),('maintenance_margin',None)]:
 c=E.contract();c[k]=v;reject(lambda c=c:E.init(c))
reject(lambda:E.apply_book(E.init_book(),-1,frame(1,1000,20000),core,0,0))
# Funding credit may not rescue a hypothetical maintenance breach already
# observed at the funding boundary.
reject(lambda:E.apply_book(E.init_book(),-1,frame(1,1000,1000,Q(1,2),20000),core,0,0))
# Actual prospective synthetic reference: different market regimes; lock
# generated before each frame, same initial state and declared attempts.
state=E.init(E.contract());marks=[1000,1008,1016,1024,1032,1040,1048,1056,1064,1072,1080,1070,1060,1050,1040,1030,1020,1010,1000,990,980,970,960]
seq=[]
for i,(x,y) in enumerate(zip(marks,marks[1:]),1):
 t=(i-1)*10;l=E.propose(state,t);old=copy.deepcopy(state)
 # Different future frame cannot affect an already locked decision.
 ck(l==E.propose(state,t) and l['sequence']==i and E.digest({k:v for k,v in l.items() if k!='id'})==l['id'])
 f=frame(i,x,y,Q(1 if i%2 else -1,1000) if i%3==0 else None,mark=x+1)
 bad=copy.deepcopy(l);bad['plans']['cash']['target']=1;reject(lambda:E.advance(state,bad,f,core));ck(state==old)
 out,r=E.advance(state,l,f,core);ck(state==old and r['lock_id']==l['id'] and r['actual_orders']==r['actual_fills']==0)
 for arm,z in r['arms'].items():
  ck(z['target'] in ({-1,0,1} if arm=='both' else {0,1} if arm=='long_only' else {-1,0} if arm=='short_only' else {0}))
  ck(all(len(v)==i for v in out['arms'][arm]['feedback'].values()))
  if arm=='cash':ck(Q(z['route_net'])==0 and E.equity(out['arms'][arm]['route'],Q(y))==1000)
 seq.append(r);state=out
ck(all(x['attempts']==4*(len(marks)-1) for x in state['arms'].values()))
ck(any(r['arms']['long_only']['target']==1 for r in seq) and any(r['arms']['short_only']['target']==-1 for r in seq))
ck(state['arms']['cash']['selected_risk']==0)
# Source HOLD after lock must leave complete prior state unchanged, no forced close.
l=E.propose(state,state['last_processing']);f=frame(state['sequence']+1,marks[-1],marks[-1]);f['source_gap']=True;old=copy.deepcopy(state);reject(lambda:E.advance(state,l,f,core));ck(old==state)
print(json.dumps({'status':'PASS_SIGNED_LINEAR_REFERENCE_SYNTHETIC_ONLY','checks':n,'four_arms':4,'synthetic_intervals':len(seq),'proposal_attempts_per_arm':4*len(seq),'long_short_both_cash_demonstrated':True,'actual_reads':0,'actual_requests':0,'real_funds':False,'real_orders':0,'actual_fills':0,'qualification':'NOT_EVALUATED','inverse':'HOLD_NOT_IMPLEMENTED','actual_product':'HOLD_NOT_VERIFIED'},sort_keys=True))

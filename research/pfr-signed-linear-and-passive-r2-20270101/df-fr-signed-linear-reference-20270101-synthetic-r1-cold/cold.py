"""Independent exact rational signed-reference arithmetic and rule oracle."""
from pathlib import Path
from fractions import Fraction as Q
import random,hashlib,sys,copy,json
R=Path.home()/'df-fr-signed-linear-reference-20270101-synthetic-r1'
PINS={'engine.py':'b68983f0e6cae8eeaf46000924096f10f19e3176fc9799b571a2352ccd9b3d63','controls.py':'76eb88b929cc4cf7912418c180604698e6477053b2f33ef28ec4775947b30381','REVIEW.md':'b78d6e7175bcd7a9941a3a254d0fb305f649de1e275c5e49cf58d8f66f2995b0','technical.json':'7a06a772fbf442ca89fe8448c280147fca28f57ec6cbb681148fea88faec4460'}
n=0
def ck(v):
 global n
 if not v:raise AssertionError('INDEPENDENT_CHECK')
 n+=1
def reject(f):
 try:f()
 except (ValueError,TypeError,KeyError,ZeroDivisionError):ck(True)
 else:raise AssertionError('EXPECTED_HOLD')
for p,h in PINS.items():ck(hashlib.sha256((R/p).read_bytes()).hexdigest()==h)
sys.path.insert(0,str(R));import engine as E
ck(hashlib.sha256(E.C5.read_bytes()).hexdigest()=='1e3c3a9aaf947ae4d0fb586dff054fba49159d27d657b62af0d05624f2d3c49c')
core=E.pure_c5()
def frame(i,s,e,x=None,r=None,fmark=None):
 t=10*(i-1)
 z={'kind':'NO_FUNDING_BOUNDARY_CONFIRMED','schedule_known_at':t,'rule_status':E.ASSUMED}
 if r is not None:z={'kind':'REGULAR_BOUNDARY','schedule_known_at':t,'funding_time':t+4,'mark_event_time':t+4,'mark_available_at':t+5,'rate_available_at':t+6,'mark_price':str(fmark),'index_price':'999','funding_rate':str(r),'rate_type':'Regular','rule_status':E.ASSUMED,'source_gap':False}
 return {'scope':E.SCOPE,'source_gap':False,'sequence':i,'decision_time':t,'start_event':t+1,'start_available':t+2,'execution_reference':str(s if x is None else x),'start_mark':str(s),'funding':z,'end_event':t+8,'end_available':t+9,'end_mark':str(e),'processing_time':t+10}
def oracle_init():
 return {'cash_total':Q(1000),'qty':Q(0),'entry':Q(0),'fee':Q(0),'fund':Q(0),'real':Q(0),'turn':Q(0),'transactions':0,'mark':None,'pos_event':0,'pos_available':0}
def oracle_equity(z,mark):
 return z['cash_total']+z['qty']*(mark-z['entry'])
def oracle_advance(before,target,f):
 z=before.copy();q=z['qty'];new=Q(target,10);x=Q(f['execution_reference']);mark=Q(f['start_mark']);end=Q(f['end_mark']);initial=oracle_equity(z,z['mark'] if z['mark'] is not None else mark)
 if q!=new:
  # Only {-unit,0,+unit} sizes admitted: old exposure fully closed if changed away from nonzero.
  realized=q*(x-z['entry']) if q else Q(0);traded=abs(new-q)*x;fee=traded/Q(1000)
  z['cash_total']+=realized-fee;z['real']+=realized;z['fee']+=fee;z['turn']+=traded;z['transactions']+=1
  z['qty']=new;z['entry']=x if new else Q(0);z['pos_event']=f['start_event'];z['pos_available']=f['start_available']
 if f['funding']['kind']=='REGULAR_BOUNDARY':
  funding=-z['qty']*Q(f['funding']['mark_price'])*Q(f['funding']['funding_rate'])
  z['fund']+=funding;z['cash_total']+=funding
 z['mark']=end
 return z,oracle_equity(z,end)/initial-1
def compare(z,b,v,expected):
 reserve=abs(z['qty'])*z['entry']
 ck(Q(b['reserve'])==reserve and Q(b['wallet'])==z['cash_total']-reserve)
 ck(Q(b['quantity'])==z['qty'] and Q(b['entry'])==z['entry'])
 ck(Q(b['fees'])==z['fee'] and Q(b['funding'])==z['fund'] and Q(b['realized'])==z['real'])
 ck(Q(b['traded_notional'])==z['turn'] and b['transactions']==z['transactions'])
 ck(Q(b['last_mark'])==z['mark'] and b['position_event_time']==z['pos_event'] and b['position_available_at']==z['pos_available'])
 ck(v==expected and E.equity(b,z['mark'])==oracle_equity(z,z['mark']))
 ck(z['cash_total']==1000+z['real']+z['fund']-z['fee'])
# Random independent paths with explicit gap from previous mark, execution
# reference not necessarily start mark, signed reversals, fees and funding.
rng=random.Random(731)
for seed in range(12):
 b=E.init_book();z=oracle_init()
 for i in range(1,31):
  s=rng.randint(800,1200);end=rng.randint(800,1200);x=s+rng.randint(-6,6);t=rng.choice((-1,0,1))
  f=frame(i,s,end,x,Q(rng.choice((-2,0,3)),1000) if i%3 else None,s+rng.randint(-10,10))
  old=copy.deepcopy(b);b,v=E.apply_book(b,t,f,core,10*(i-1),10*(i-1));ck(old is not b)
  z,expected=oracle_advance(z,t,f);compare(z,b,v,expected)
# Explicit mark-versus-reference and boundary rejection, all pure and copied.
f=frame(1,1000,1000,1002,Q(1,1000),1300)
for label,change in [('index_price','2000'),('mark_price','1400')]:
 g=copy.deepcopy(f);g['funding'][label]=change
 b,v=E.apply_book(E.init_book(),-1,g,core,0,0);z,expected=oracle_advance(oracle_init(),-1,g);compare(z,b,v,expected)
for field,value in [('funding_time',2),('mark_event_time',3),('mark_available_at',3),('rate_available_at',3),('rate_available_at',11),('funding_rate','1'),('index_price','0'),('schedule_known_at',1),('source_gap',True),('rate_type','Special')]:
 g=copy.deepcopy(f);g['funding'][field]=value;reject(lambda g=g:E.apply_book(E.init_book(),1,g,core,0,0))
# Same frame missing pricing on cash must HOLD not guess.
g=frame(1,1000,1000);g['execution_reference']=None;reject(lambda:E.apply_book(E.init_book(),0,g,core,0,0))
# Mark-risk failure before beneficial funding and explicit attempted close.
b,_=E.apply_book(E.init_book(),-1,frame(1,1000,1000),core,0,0);old=copy.deepcopy(b)
reject(lambda:E.apply_book(b,0,frame(2,15000,1000),core,10,10));ck(b==old)
reject(lambda:E.apply_book(b,-1,frame(2,1000,1000,r=Q(1,2),fmark=15000),core,10,10));ck(b==old)
# Four independent rule/route oracles: lock target generated from prior marks
# and own matured candidate returns, never reverse existing realized return.
rules=('trend_1','trend_2','reversion_1','reversion_2');arms=('long_only','short_only','both','cash')
states={a:{'route':oracle_init(),'books':{r:oracle_init() for r in rules},'feedback':{r:[] for r in rules},'selected':0} for a in arms}
def signal(rule,marks):
 n=int(rule[-1])
 if len(marks)<=n:return 0
 delta=Q(marks[-1],marks[-1-n])-1
 z=(1 if delta>0 else -1 if delta<0 else 0) if abs(delta)>=Q(1,1000) else 0
 return z if rule.startswith('trend') else -z
def choose(a,markets,feedback):
 targets={r:signal(r,markets) for r in rules}
 targets={r:t if a=='both' or (a=='long_only' and t>0) or (a=='short_only' and t<0) else 0 for r,t in targets.items()}
 scores={r:sum(feedback[r],Q(0))/len(feedback[r]) for r in rules if targets[r] and len(feedback[r])>=3}
 eligible={r:v for r,v in scores.items() if v>0};best=max(eligible,key=lambda r:(eligible[r],r),default=None)
 return targets,best,targets[best] if best is not None else 0
marks=[1000+i*8 for i in range(20)]+[1150-i*9 for i in range(20)]+[990+(i%3)*15 for i in range(10)]
history=[];state=E.init(E.contract())
for i,(s,e) in enumerate(zip(marks,marks[1:]),1):
 t=(i-1)*10;lock=E.propose(state,t);old=copy.deepcopy(state);f=frame(i,s,e,s+1,Q(1 if i%2 else -1,1000) if i%4==0 else None,s+3)
 ck(lock==E.propose(state,t) and lock['id']==E.digest({k:v for k,v in lock.items() if k!='id'}))
 expected={}
 for a in arms:
  targets,chosen,target=choose(a,history,states[a]['feedback']);plan=lock['plans'][a]
  ck(plan['candidates']==targets and plan['selected']==chosen and plan['target']==target)
  ck(all(n==i-1 for n in plan['prior_mature'].values()))
  states[a]['route'],rv=oracle_advance(states[a]['route'],target,f);states[a]['selected']+=target!=0
  cand={}
  for r,tt in targets.items():
   states[a]['books'][r],v=oracle_advance(states[a]['books'][r],tt,f);states[a]['feedback'][r].append(v);cand[r]=v
  expected[a]=(rv,cand)
 out,receipt=E.advance(state,lock,f,core);ck(state==old and receipt['lock_id']==lock['id'])
 for a in arms:
  rv,cand=expected[a];row=receipt['arms'][a];ck(Q(row['route_net'])==rv)
  compare(states[a]['route'],out['arms'][a]['route'],Q(row['route_net']),rv)
  for r,v in cand.items():
   ck(Q(row['candidate_net'][r])==v)
   compare(states[a]['books'][r],out['arms'][a]['candidates'][r],Q(row['candidate_net'][r]),v)
   ck(list(map(Q,out['arms'][a]['feedback'][r]))==states[a]['feedback'][r])
  ck(out['arms'][a]['attempts']==4*i and out['arms'][a]['selected_risk']==states[a]['selected'])
 # Future price alteration cannot change already locked decision or mutate prefix.
 alt=copy.deepcopy(f);alt['end_mark']=str(s+5);alt_out,_=E.advance(state,lock,alt,core);ck(state==old and E.propose(state,t)==lock)
 state=out;history.append(e)
ck(states['cash']['selected']==0 and states['long_only']['selected']>0 and states['short_only']['selected']>0)
print(json.dumps({'status':'PASS_INDEPENDENT_SIGNED_LINEAR_REFERENCE_SYNTHETIC_ONLY','checks':n,'randomized_frames':360,'four_arm_intervals':len(marks)-1,'proposal_attempts_per_arm':4*(len(marks)-1),'actual_reads':0,'actual_requests':0,'real_orders':0,'formal_qualification':'NOT_EVALUATED'}))

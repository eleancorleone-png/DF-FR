"""Independent exact rational oracle; entirely synthetic, no actual access."""
from pathlib import Path
import sys,hashlib,random,copy,json
from fractions import Fraction as F
h=Path.home();r=h/'df-fr-signed-linear-reference-20270101-synthetic-r2'
assert hashlib.sha256((r/'leverage.py').read_bytes()).hexdigest()=='da466e7281e7e0484922b63f2403df24d5fb9018dfabfe7c9e2c7cca28e83824'
sys.path.insert(0,str(r))
import leverage as L
E=L.E;core=E.pure_c5();p=L.product()
n=0
def ck(v):
 global n
 assert v;n+=1
def reject(f):
 try:f()
 except (ValueError,KeyError,TypeError,ZeroDivisionError):ck(True)
 else:raise AssertionError('HOLD_EXPECTED')
def frame(i,mark,end,rate=None,x=None,fmark=None):
 t=(i-1)*10
 z=dict(kind='NO_FUNDING_BOUNDARY_CONFIRMED',schedule_known_at=t,rule_status=E.ASSUMED)
 if rate is not None:z=dict(kind='REGULAR_BOUNDARY',schedule_known_at=t,funding_time=t+4,mark_event_time=t+4,mark_available_at=t+5,rate_available_at=t+6,mark_price=str(fmark or mark),index_price='777',funding_rate=str(rate),rate_type='Regular',rule_status=E.ASSUMED,source_gap=False)
 return dict(scope=E.SCOPE,source_gap=False,sequence=i,decision_time=t,start_event=t+1,start_available=t+2,execution_reference=str(x or mark),start_mark=str(mark),funding=z,end_event=t+8,end_available=t+9,end_mark=str(end),processing_time=t+10)
def eq(book,mark):return F(book['wallet'])+F(book['reserve'])+F(book['quantity'])*(mark-F(book['entry']))
def sign(x):return 0 if not x else 1 if x>0 else -1
def oracle(book,qty,x,mark,end,rate,fmark):
 # Independent lot arithmetic: remove signed closing portion, preserve
 # remaining old lot at its entry, aggregate newly opened signed portion.
 q=F(book['quantity']);e=F(book['entry']);old_wallet=F(book['wallet'])+F(book['reserve'])
 retained=(min(abs(q),abs(qty)) if sign(q)==sign(qty) else 0)
 closed=abs(q)-retained;opened=abs(qty)-retained
 realized=closed*sign(q)*(x-e);entry=(retained*e+opened*x)/abs(qty) if qty else F(0)
 delta=abs(qty-q);fee=delta*x*F(1,1000);reserved=abs(qty)*entry/3
 fund=-qty*fmark*rate if rate is not None else F(0)
 total=old_wallet+realized-fee+fund
 return dict(wallet=total-reserved,reserve=reserved,quantity=qty,entry=entry,fees=F(book['fees'])+fee,funding=F(book['funding'])+fund,realized=F(book['realized'])+realized,traded_notional=F(book['traded_notional'])+delta*x,transactions=book['transactions']+int(delta!=0)),total+qty*(end-entry)
# Directed and random fixed-ratio paths, always moderate artificial prices.
rng=random.Random(70707);types_seen=set()
for trial in range(70):
 b=E.init_book();last=F(1000);last_end=0
 ratios=[F(0),F(3,2),F(2),F(1,2),F(-3,2),F(-2),F(-1,2),F(0)]+[F(rng.choice((-4,-3,-2,-1,0,1,2,3,4)),2) for _ in range(12)]
 for i,ratio in enumerate(ratios,1):
  t=(i-1)*10;mark=last+F(rng.randint(-4,4));x=mark+F(rng.randint(-2,2));end=mark+F(rng.randint(-4,4));fm=mark+F(rng.randint(-3,3));rate=F(rng.choice((-1,1)),1000) if i%3==0 else None
  old=copy.deepcopy(b);lock=L.target(b,str(ratio),p,t,b['last_mark']);qty=F(lock['quantity'])
  equity=F(1000) if b['last_mark'] is None else eq(b,last)
  expected=F(sign(ratio))*((abs(ratio)*equity/last)//F(1,1000))*F(1,1000) if b['last_mark'] is not None else F(0)
  ck(qty==expected and abs(qty*last)<=abs(ratio)*equity and F(lock['causal_equity'])==equity)
  f=frame(i,mark,end,rate,x,fm)
  b1,rv,m=L.apply(b,lock,f,p,core,t,last_end)
  z,e=oracle(b,qty,x,mark,end,rate,fm)
  for k,v in z.items():ck(F(b1[k])==v)
  ck(F(m['equity'])==e and rv==e/equity-1 and b==old)
  ck(F(m['nominal_ratio'])==qty*end/e and F(m['margin_occupancy'])==z['reserve']/e)
  q=F(b['quantity'])
  if q and qty:
   if sign(q)!=sign(qty):types_seen.add('reverse')
   elif abs(q)<abs(qty):types_seen.add('add')
   elif abs(q)>abs(qty):types_seen.add('partial_reduce')
  b=b1;last=end;last_end=f['processing_time']
ck(types_seen=={'reverse','add','partial_reduce'})
# Fixed causal lock and adversarial funding timestamps, mark, product and risk.
b=E.init_book();b,_,_=L.apply(b,L.target(b,'0',p,0,None),frame(1,F(1000),F(1000)),p,core,0,0)
lock=L.target(b,'3/2',p,10,'1000')
for k,v in [('schedule_known_at',11),('funding_time',12),('mark_event_time',13),('rate_available_at',21),('rate_type','Special'),('source_gap',True),('mark_price','0')]:
 f=frame(2,F(1000),F(1001),F(1,1000),fmark=F(1000));f['funding'][k]=v;old=copy.deepcopy(b)
 reject(lambda f=f:L.apply(b,lock,f,p,core,10,10));ck(b==old)
bad=copy.deepcopy(lock);bad['quantity']='2';reject(lambda:L.apply(b,bad,frame(2,F(1000),F(1000)),p,core,10,10))
# Prior mark breach before funding credit cannot rescue even positive short credit.
short=L.target(b,'-3/2',p,10,'1000');reject(lambda:L.apply(b,short,frame(2,F(1000),F(1000),F(1,10),fmark=F(2500)),p,core,10,10))
# Causal ten-arm sequence and independent exact per-route accounting; each
# uses its own book/feedback. Cash invariant, fixed sizing != fixed strategy.
state=L.init(p);marks=[1000,1008,1016,1024,1032,1040,1048,1056,1064,1072,1080,1070,1060,1050,1040,1030,1020,1010,1000,990,980,970,960]
for i,(m,e) in enumerate(zip(marks,marks[1:]),1):
 t=(i-1)*10;rate=F(1,1000) if i%3==0 else None;fm=F(m+1);lock=L.propose(state,t)
 f=frame(i,F(m),F(e),rate,fmark=fm);out,rc=L.advance(state,lock,f,core)
 ck(len(rc['arms'])==10 and len(set(L.ARMS))==10)
 for a in L.ARMS:
  old=state['arms'][a];new=out['arms'][a];plan=lock['plans'][a]
  for name,book in [('route',old['route']),*((r,old['candidates'][r]) for r in L.RULES)]:
   target=plan['target'] if name=='route' else plan['candidates'][name]
   q=F(target['quantity']);expect,equity=oracle(book,q,F(m),F(m),F(e),rate,fm)
   got=new['route'] if name=='route' else new['candidates'][name]
   for k,v in expect.items():ck(F(got[k])==v)
   val=rc['arms'][a]['route_net'] if name=='route' else new['feedback'][name][-1]
   initial=F(1000) if book['last_mark'] is None else eq(book,F(book['last_mark']))
   ck(F(val)==equity/initial-1)
  ck(new['attempts']==4*i and all(len(v)==i for v in new['feedback'].values()))
  if a=='cash':ck(new['route']['quantity']==new['route']['fees']==new['route']['funding']=='0' and F(rc['arms'][a]['route_net'])==0)
 state=out
print(json.dumps({'status':'PASS_SYNTHETIC_SIGNED_LEVERAGE_ARITHMETIC_ONLY','checks':n,'directed_random_frames':70*20,'ten_arm_intervals':22,'actual_reads':0,'actual_requests':0,'real_orders':0,'formal_qualification':'NOT_EVALUATED'},sort_keys=True))

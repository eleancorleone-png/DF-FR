"""Synthetic isolated single-instrument signed nominal leverage; no actual IO."""
from pathlib import Path
from fractions import Fraction as Q
import types,hashlib,copy
H=Path.home();R1=H/'df-fr-signed-linear-reference-20270101-synthetic-r1/engine.py'
PIN='b68983f0e6cae8eeaf46000924096f10f19e3176fc9799b571a2352ccd9b3d63'
def need(v,m):
 if not v:raise ValueError(m)
def baseline():
 raw=R1.read_bytes();need(R1.resolve()==R1 and R1.is_file() and hashlib.sha256(raw).hexdigest()==PIN,'R1_PIN')
 m=types.ModuleType('pinned_signed_r1');m.__file__=str(R1);exec(compile(raw,str(R1),'exec'),m.__dict__);return m
E=baseline()
SCOPE='SYNTHETIC_LINEAR_ISOLATED_LEVERAGE_REFERENCE_ONLY'
DIRECTIONS=('long_only','short_only','both')
MODES=('unlevered_target','fixed_1p5x_target','dynamic_causal_target')
ARMS=tuple(d+'__'+m for d in DIRECTIONS for m in MODES)+('cash',)
RULES=E.RULES
def product():
 return {'scope':SCOPE,'kind':'LINEAR_USDT_PERPETUAL','instrument':'SYNTHETIC_SINGLE_INSTRUMENT','instrument_count':1,'margin_mode':'ISOLATED_PER_INSTRUMENT_SYNTHETIC','qty_unit':'SIGNED_BASE','settlement_unit':'PAPER_SYNTHETIC_QUOTE','multiplier':'1','quantity_step':'1/1000','max_abs_qty':'4','max_nominal_exposure_ratio':'5/2','max_leverage':'3','initial_margin_ratio':'1/3','maintenance_margin_ratio':'1/50','fee_rate':'1/1000','risk_rule_status':'ARTIFICIAL_ASSUMPTION_NOT_VENUE_FACT','reserve_basis':'ENTRY_NOTIONAL_SYNTHETIC','liquidation':'HOLD_NO_ACTUAL_LIQUIDATION','funding_rule':'REGULAR_MARK_NOTIONAL'}
def check_product(p):
 need(p==product(),'HOLD_UNKNOWN_PRODUCT_MARGIN_OR_PORTFOLIO_CONTRACT')
def metrics(b,mark,p,core):
 check_product(p)
 wallet,reserve,q,entry=map(E.rational,(b['wallet'],b['reserve'],b['quantity'],b['entry']))
 im,mm,cap,lev,maxq,step=map(E.rational,(p['initial_margin_ratio'],p['maintenance_margin_ratio'],p['max_nominal_exposure_ratio'],p['max_leverage'],p['max_abs_qty'],p['quantity_step']))
 need(wallet>=0 and reserve>=0 and abs(q)<=maxq and (q/step).denominator==1 and ((not q and entry==reserve==0) or (q and entry>0 and reserve==abs(q)*entry*im)),'HOLD_BOOK_OR_MARGIN_DOMAIN')
 eq=E.equity(b,mark);core['risk_mark'](wallet,reserve,q,entry,mark,mm)
 need(eq>0,'HOLD_BANKRUPTCY')
 nominal=abs(q)*mark
 need(nominal<=cap*eq and nominal<=lev*eq,'HOLD_MARK_EXPOSURE_LIMIT')
 return {'equity':eq,'signed_nominal':q*mark,'nominal_ratio':q*mark/eq,'gross_nominal_ratio':nominal/eq,'margin_occupancy':reserve/eq,'reserved_margin':reserve}
def target(book,ratio,p,decision_time,known_mark):
 check_product(p);r=E.rational(ratio);cap=E.rational(p['max_nominal_exposure_ratio']);step=E.rational(p['quantity_step'])
 need(abs(r)<=cap and abs(r)<=E.rational(p['max_leverage']),'HOLD_TARGET_LEVERAGE_LIMIT')
 if known_mark is None:
  need(r==0,'HOLD_NO_CAUSAL_SIZING_MARK');q=Q(0);equity=Q(1000)
 else:
  mk=E.rational(known_mark);need(mk>0,'HOLD_SIZING_MARK')
  equity=E.equity(book,mk);need(equity>0,'HOLD_SIZING_EQUITY')
  q=E.sign(r)*((abs(r)*equity/mk)//step)*step
 need(abs(q)<=E.rational(p['max_abs_qty']),'HOLD_SIZE_CAP')
 return {'kind':'SIGNED_NOMINAL_TARGET','ratio':str(r),'quantity':str(q),'decision_time':decision_time,'causal_mark':known_mark,'causal_equity':str(equity),'margin_mode':p['margin_mode']}
def rebalance(b,new,x,mark,event,available,p,core):
 metrics(b,mark,p,core);q,e=map(E.rational,(b['quantity'],b['entry']));im=E.rational(p['initial_margin_ratio']);rate=E.rational(p['fee_rate']);step=E.rational(p['quantity_step'])
 need((new/step).denominator==1 and abs(new)<=E.rational(p['max_abs_qty']),'HOLD_TARGET_QUANTITY')
 if q==new:return b
 wallet=E.rational(b['wallet'])+E.rational(b['reserve'])
 close=abs(q) if E.sign(q)!=E.sign(new) else max(Q(0),abs(q)-abs(new))
 realized=E.sign(q)*close*(x-e);traded=abs(new-q)*x;fee=traded*rate;wallet+=realized-fee
 if not new:entry=reserve=Q(0)
 elif not q or E.sign(q)!=E.sign(new):entry=x;reserve,_=core['reserve_rule'](wallet,new,entry,Q(0),im)
 elif abs(new)>abs(q):
  entry=(abs(q)*e+(abs(new)-abs(q))*x)/abs(new);reserve,_=core['reserve_rule'](wallet,new,entry,Q(0),im)
 else:entry=e;reserve,_=core['reserve_rule'](wallet,new,entry,Q(0),im)
 need(wallet>=reserve,'HOLD_INITIAL_MARGIN')
 b.update(wallet=str(wallet-reserve),reserve=str(reserve),quantity=str(new),entry=str(entry),position_event_time=event,position_available_at=available,fees=str(E.rational(b['fees'])+fee),realized=str(E.rational(b['realized'])+realized),traded_notional=str(E.rational(b['traded_notional'])+traded),transactions=b['transactions']+1)
 metrics(b,mark,p,core);return b
def apply(book,locked,f,p,core,decision_time,last_end):
 need(locked==target(book,locked['ratio'],p,decision_time,book['last_mark']),'HOLD_SIZING_LOCK')
 b=copy.deepcopy(book);x,mark,end=E.frame_check(f,decision_time,last_end)
 initial=E.equity(b,E.rational(b['last_mark']) if b['last_mark'] is not None else mark);need(initial>0,'HOLD_PRIOR_EQUITY')
 b=rebalance(b,E.rational(locked['quantity']),x,mark,f['start_event'],f['start_available'],p,core)
 z=f['funding']
 if z['kind']=='REGULAR_BOUNDARY':
  fact={k:v for k,v in z.items() if k!='kind'}
  fact.update(processing_time=f['processing_time'],position_event_time=b['position_event_time'],position_available_at=b['position_available_at'],quantity_base=b['quantity'])
  position={k:b[k] for k in ('position_event_time','position_available_at')};position['quantity_base']=b['quantity']
  fund=core['funding'](fact,position);fm=E.rational(z['mark_price']);metrics(b,fm,p,core)
  w=E.rational(b['wallet'])+fund;need(w>=0,'HOLD_FUNDING_CASH_CAPACITY')
  b['wallet']=str(w);b['funding']=str(E.rational(b['funding'])+fund);metrics(b,fm,p,core)
 m=metrics(b,end,p,core);b['last_mark']=str(end);final=m['equity']
 q=E.rational(b['quantity']);entry=E.rational(b['entry'])
 need(final==Q(1000)+E.rational(b['realized'])+E.rational(b['funding'])-E.rational(b['fees'])+(q*(end-entry) if q else 0),'ECONOMIC_CONSERVATION')
 return b,final/initial-1,{k:str(v) for k,v in m.items()}
def init(p):
 check_product(p)
 return {'scope':SCOPE,'product':copy.deepcopy(p),'last_processing':0,'sequence':0,'marks':[],'arms':{a:{'route':E.init_book(),'candidates':{r:E.init_book() for r in RULES},'feedback':{r:[] for r in RULES},'attempts':0,'selected_risk':0} for a in ARMS}}
def scale(mode,marks):
 if mode=='unlevered_target':return Q(1)
 if mode=='fixed_1p5x_target':return Q(3,2)
 need(mode=='dynamic_causal_target','MODE')
 if len(marks)<3:return Q(0)
 changes=[abs(E.rational(y)/E.rational(x)-1) for x,y in zip(marks[-3:],marks[-2:])]
 return Q(1,2) if max(changes)>Q(1,100) else Q(3,2)
def propose(state,decision_time):
 check_product(state['product']);need(state['scope']==SCOPE and type(decision_time)is int and decision_time>=state['last_processing'],'HOLD_DECISION')
 p=state['product'];marks=state['marks'];known=marks[-1] if marks else None;plans={}
 for arm,b in state['arms'].items():
  if arm=='cash':ratio={r:Q(0) for r in RULES}
  else:
   direction,mode=arm.split('__');size=scale(mode,marks)
   ratio={r:size*E.permitted(direction,E.signal(r,marks)) for r in RULES}
  candidates={r:target(b['candidates'][r],str(v),p,decision_time,known) for r,v in ratio.items()}
  scores={r:sum(map(E.rational,b['feedback'][r]),Q(0))/len(b['feedback'][r]) for r in RULES if ratio[r] and len(b['feedback'][r])>=3}
  valid={r:v for r,v in scores.items() if v>0};chosen=max(valid,key=lambda r:(valid[r],r),default=None)
  plans[arm]={'candidates':candidates,'selected':chosen,'target':target(b['route'],str(ratio[chosen]) if chosen else '0',p,decision_time,known),'prior_mature':{r:len(b['feedback'][r]) for r in RULES}}
 lock={'scope':SCOPE,'sequence':state['sequence']+1,'decision_time':decision_time,'product':copy.deepcopy(p),'plans':plans}
 lock['id']=E.digest(lock);return lock
def advance(state,lock,f,core):
 need(lock==propose(state,lock['decision_time']) and f['sequence']==lock['sequence']==state['sequence']+1,'HOLD_LOCK_OR_SEQUENCE')
 out=copy.deepcopy(state);receipt={'scope':SCOPE,'sequence':lock['sequence'],'lock_id':lock['id'],'arms':{},'real_orders':0,'actual_fills':0}
 for arm,b in out['arms'].items():
  plan=lock['plans'][arm];b['attempts']+=len(plan['candidates'])
  b['route'],rv,m=apply(b['route'],plan['target'],f,state['product'],core,lock['decision_time'],state['last_processing']);b['selected_risk']+=E.rational(plan['target']['quantity'])!=0
  for r,t in plan['candidates'].items():
   b['candidates'][r],v,_=apply(b['candidates'][r],t,f,state['product'],core,lock['decision_time'],state['last_processing']);b['feedback'][r].append(str(v))
  receipt['arms'][arm]={'target':copy.deepcopy(plan['target']),'route_net':str(rv),'marked_metrics':m}
 out['sequence']=f['sequence'];out['last_processing']=f['processing_time'];out['marks'].append(f['end_mark'])
 return out,receipt

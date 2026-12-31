"""Signed linear derivative reference. Pure, synthetic only, no IO on import."""
import ast,hashlib,json,copy
from fractions import Fraction as Q
from pathlib import Path
H=Path.home()
C5=H/'df-fr-usdm-linear-c5-fixture-20261229-private/usdm_linear_fixture.py'
C5_SHA='1e3c3a9aaf947ae4d0fb586dff054fba49159d27d657b62af0d05624f2d3c49c'
SCOPE='SYNTHETIC_LINEAR_SIGNED_REFERENCE_ONLY'
ASSUMED='ARTIFICIAL_ASSUMPTION_NOT_VENUE_FACT'
ARMS=('long_only','short_only','both','cash')
RULES=('trend_1','trend_2','reversion_1','reversion_2')
CAP=Q(1,2)
UNIT=Q(1,10)
FEE=Q(1,1000)
IM=Q(1)
MM=Q(1,200)
INITIAL=Q(1000)
def need(v,why):
 if not v:raise ValueError(why)
ContractError=ValueError
def pure_c5():
 need(C5.resolve()==C5 and C5.is_file() and not C5.is_symlink(),'C5_SOURCE')
 raw=C5.read_bytes();need(hashlib.sha256(raw).hexdigest()==C5_SHA,'C5_PIN')
 names={'q','reserve_rule','risk_mark','funding'}
 nodes=[x for x in ast.parse(raw).body if isinstance(x,ast.FunctionDef) and x.name in names]
 need({x.name for x in nodes}==names,'C5_EXACT_SEAM')
 ctx={'Q':Q,'need':need,'ContractError':ValueError}
 exec(compile(ast.Module(body=nodes,type_ignores=[]),'pinned-c5-pure-functions','exec'),ctx)
 return ctx
def canonical(v):
 return json.dumps(v,sort_keys=True,separators=(',',':'),allow_nan=False)
def digest(v):return hashlib.sha256(canonical(v).encode()).hexdigest()
def contract():
 return {'scope':SCOPE,'kind':'LINEAR_USDT_PERPETUAL','quantity_unit':'SIGNED_BASE_UNITS','settlement_unit':'PAPER_SYNTHETIC_QUOTE','multiplier':'1','fee_rate':str(FEE),'initial_margin':str(IM),'maintenance_margin':str(MM),'exposure_cap':str(CAP),'position_unit':str(UNIT),'rule_status':ASSUMED,'execution_reference':'ARTIFICIAL_PRICE_NOT_VENUE_FILL','funding_rule':'REGULAR_MARK_NOTIONAL','liquidation':'HOLD_NO_LIQUIDATION_MODEL'}
def check_contract(c):
 need(c==contract(),'HOLD_UNSUPPORTED_OR_UNKNOWN_PRODUCT_CONTRACT')
def rational(v):
 need(type(v)is str and 0<len(v)<=4096,'RATIONAL')
 try:return Q(v)
 except (ValueError,ZeroDivisionError):raise ValueError('RATIONAL') from None
def sign(q):return 1 if q>0 else -1 if q<0 else 0
def init_book():
 return {'wallet':str(INITIAL),'reserve':'0','quantity':'0','entry':'0','position_event_time':0,'position_available_at':0,'last_mark':None,'fees':'0','funding':'0','realized':'0','traded_notional':'0','transactions':0}
def equity(b,mark):
 q,e=map(rational,(b['quantity'],b['entry']))
 return rational(b['wallet'])+rational(b['reserve'])+(q*(mark-e) if q else 0)
def check_book(b,mark,core):
 wallet,reserve,q,e=map(rational,(b['wallet'],b['reserve'],b['quantity'],b['entry']))
 need(wallet>=0 and reserve>=0 and abs(q)<=UNIT and ((q==0 and e==reserve==0) or (q!=0 and e>0 and reserve==abs(q)*e*IM)),'BOOK_DOMAIN')
 eq=equity(b,mark)
 # Exact C5 maintenance gate: risk breach is HOLD, not a fabricated closure.
 core['risk_mark'](wallet,reserve,q,e,mark,MM)
 need(eq>0 and abs(q)*mark<=CAP*eq,'HOLD_EXPOSURE_CAP_OR_EQUITY')
 return eq
def frame_check(f,decision_time,last_end):
 fields={'scope','source_gap','sequence','decision_time','start_event','start_available','execution_reference','start_mark','funding','end_event','end_available','end_mark','processing_time'}
 need(type(f)is dict and set(f)==fields and f['scope']==SCOPE and f['source_gap'] is False,'HOLD_FRAME_SCOPE_OR_GAP')
 ts=('sequence','decision_time','start_event','start_available','end_event','end_available','processing_time')
 need(all(type(f[k])is int for k in ts) and f['decision_time']==decision_time and last_end<=decision_time<f['start_event']<=f['start_available']<f['end_event']<=f['end_available']<=f['processing_time'],'HOLD_FRAME_CLOCK')
 x,m,end=map(rational,(f['execution_reference'],f['start_mark'],f['end_mark']))
 need(x>0 and m>0 and end>0,'HOLD_MARK_OR_REFERENCE_PRICE')
 z=f['funding'];need(type(z)is dict and type(z.get('schedule_known_at'))is int and z['schedule_known_at']<=decision_time,'HOLD_FUNDING_SCHEDULE')
 if z.get('kind')=='NO_FUNDING_BOUNDARY_CONFIRMED':
  need(set(z)=={'kind','schedule_known_at','rule_status'} and z['rule_status']==ASSUMED,'HOLD_FUNDING_ABSENCE')
 else:
  fields={'kind','schedule_known_at','funding_time','mark_event_time','mark_available_at','rate_available_at','mark_price','index_price','funding_rate','rate_type','rule_status','source_gap'}
  need(set(z)==fields and z['kind']=='REGULAR_BOUNDARY' and type(z['funding_time'])is int and f['start_available']<z['funding_time']<f['end_event'] and type(z['mark_available_at'])is int and type(z['rate_available_at'])is int and max(z['mark_available_at'],z['rate_available_at'])<=f['processing_time'],'HOLD_FUNDING_BOUNDARY')
 return x,m,end
def rebalance(b,target,x,mark,event,available,core):
 need(type(target)is int and target in (-1,0,1),'HOLD_SIGNED_TARGET')
 check_book(b,mark,core)
 q,e=map(rational,(b['quantity'],b['entry']));new=UNIT*target
 if q==new:return b
 wallet=rational(b['wallet'])+rational(b['reserve'])
 close=abs(q) if sign(q)!=sign(new) else max(Q(0),abs(q)-abs(new))
 realized=sign(q)*close*(x-e)
 # One actual-risk-notional accounting leg per signed quantity change.
 traded=abs(new-q)*x;fee=traded*FEE;wallet+=realized-fee
 if not new:entry=Q(0);reserve=Q(0)
 elif not q or sign(q)!=sign(new):entry=x;reserve,_=core['reserve_rule'](wallet,new,entry,Q(0),IM)
 elif abs(new)>abs(q):
  entry=(abs(q)*e+(abs(new)-abs(q))*x)/abs(new);reserve,_=core['reserve_rule'](wallet,new,entry,Q(0),IM)
 else:entry=e;reserve,_=core['reserve_rule'](wallet,new,entry,Q(0),IM)
 need(wallet>=reserve,'HOLD_MARGIN_CAPACITY')
 b.update(wallet=str(wallet-reserve),reserve=str(reserve),quantity=str(new),entry=str(entry),position_event_time=event,position_available_at=available,fees=str(rational(b['fees'])+fee),realized=str(rational(b['realized'])+realized),traded_notional=str(rational(b['traded_notional'])+traded),transactions=b['transactions']+1)
 check_book(b,mark,core)
 return b
def apply_book(book,target,f,core,decision_time,last_end):
 # All writes are to a copy. Any risk/source failure leaves caller unchanged.
 b=copy.deepcopy(book);x,mark,end=frame_check(f,decision_time,last_end)
 initial=equity(b,rational(b['last_mark']) if b['last_mark'] is not None else mark)
 need(initial>0,'HOLD_PRIOR_EQUITY')
 b=rebalance(b,target,x,mark,f['start_event'],f['start_available'],core)
 z=f['funding']
 if z['kind']=='REGULAR_BOUNDARY':
  fact={k:v for k,v in z.items() if k!='kind'}
  fact.update(processing_time=f['processing_time'],position_event_time=b['position_event_time'],position_available_at=b['position_available_at'],quantity_base=b['quantity'])
  position={k:b[k] for k in ('position_event_time','position_available_at')};position['quantity_base']=b['quantity']
  fund=core['funding'](fact,position)
  # Detect adverse mark before any funding credit can conceal a breach.
  check_book(b,rational(z['mark_price']),core)
  w=rational(b['wallet'])+fund;need(w>=0,'HOLD_FUNDING_CASH_CAPACITY')
  b['wallet']=str(w);b['funding']=str(rational(b['funding'])+fund)
  check_book(b,rational(z['mark_price']),core)
 final=check_book(b,end,core)
 b['last_mark']=str(end)
 # Terminal marked equity not executable exit. Actual charges only for
 # synthetic changed quantity, including future explicit close/reversal.
 need(final==INITIAL+rational(b['realized'])+rational(b['funding'])-rational(b['fees'])+(rational(b['quantity'])*(end-rational(b['entry'])) if rational(b['quantity']) else 0),'ECONOMIC_CONSERVATION')
 return b,final/initial-1
def init(c):
 check_contract(c)
 return {'scope':SCOPE,'contract':copy.deepcopy(c),'last_processing':0,'sequence':0,'marks':[],'arms':{a:{'route':init_book(),'candidates':{r:init_book() for r in RULES},'feedback':{r:[] for r in RULES},'attempts':0,'selected_risk':0} for a in ARMS}}
def signal(rule,marks):
 kind,n=rule.rsplit('_',1);n=int(n)
 if len(marks)<=n:return 0
 change=rational(marks[-1])/rational(marks[-1-n])-1
 z=sign(change) if abs(change)>=Q(1,1000) else 0
 return z if kind=='trend' else -z
def permitted(arm,z):
 return z if arm=='both' or (arm=='long_only' and z>0) or (arm=='short_only' and z<0) else 0
def propose(state,decision_time):
 need(state['scope']==SCOPE and type(decision_time)is int and decision_time>=state['last_processing'],'HOLD_DECISION_CLOCK')
 plans={}
 for arm,b in state['arms'].items():
  targets={r:permitted(arm,signal(r,state['marks'])) for r in RULES}
  # Four predeclared expression attempts per arm, independent own matured
  # history. Cash is an invariant counterfactual, not a claim of active search.
  score={r:sum(map(rational,b['feedback'][r]),Q(0))/len(b['feedback'][r]) for r in RULES if targets[r] and len(b['feedback'][r])>=3}
  eligible={r:v for r,v in score.items() if v>0}
  chosen=max(eligible,key=lambda r:(eligible[r],r),default=None)
  plans[arm]={'candidates':targets,'selected':chosen,'target':targets[chosen] if chosen else 0,'prior_mature':{r:len(b['feedback'][r]) for r in RULES}}
 lock={'scope':SCOPE,'sequence':state['sequence']+1,'decision_time':decision_time,'contract':copy.deepcopy(state['contract']),'plans':plans}
 lock['id']=digest(lock);return lock
def advance(state,lock,f,core):
 check_contract(state['contract'])
 need(lock==propose(state,lock['decision_time']) and f['sequence']==lock['sequence'] and lock['sequence']==state['sequence']+1,'HOLD_DECISION_LOCK')
 frame_check(f,lock['decision_time'],state['last_processing'])
 out=copy.deepcopy(state);receipt={'scope':SCOPE,'sequence':lock['sequence'],'lock_id':lock['id'],'arms':{},'actual_orders':0,'actual_fills':0,'qualification':'NOT_EVALUATED'}
 for arm,b in out['arms'].items():
  plans=lock['plans'][arm];b['attempts']+=len(plans['candidates'])
  b['route'],rv=apply_book(b['route'],plans['target'],f,core,lock['decision_time'],state['last_processing'])
  b['selected_risk']+=plans['target']!=0
  result={}
  for r,t in plans['candidates'].items():
   b['candidates'][r],v=apply_book(b['candidates'][r],t,f,core,lock['decision_time'],state['last_processing']);b['feedback'][r].append(str(v));result[r]=str(v)
  receipt['arms'][arm]={'target':plans['target'],'route_net':str(rv),'candidate_net':result}
 out['sequence']=f['sequence'];out['last_processing']=f['processing_time'];out['marks'].append(f['end_mark'])
 return out,receipt

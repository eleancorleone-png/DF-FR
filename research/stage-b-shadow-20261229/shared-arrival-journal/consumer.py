"""Bounded pure incremental reference computation; no market fetch, orders or store."""
import json,hashlib,importlib.util,math
from pathlib import Path
from fractions import Fraction as F
from decimal import Decimal,localcontext
from df_fr_runtime import typed_rank_contract as C,typed_rank_generator as G
ROOT=Path(__file__).resolve().parent
S=Path('/home/northstarlab/df-fr-wide-shadow-seeds-20261229-private/candidate-seeds.json')
K=Path('/home/northstarlab/df-fr-ket-monthly-declared-profile-20261229-private/prepared-r5/actual-run/venv/lib/python3.12/site-packages/df_fr_runtime/faber_kernel.py')
PINS={S:'029cc1099e93a69741486885f02f0e3258c87ff64c81d7ec5548dd793634c902',K:'8a08aee2f557e99db9123348bc79145bcfab5c2c6002e38c5757c64ebdab1697',Path(C.__file__):'8e3400b1da165da973e1484edb79cac87fa8112c0f1619a77c6f9eafeef06baa',Path(G.__file__):'6f407641fe2fb2108a8ee7e3dc4abb977dd82281f7dd0ac212a798e4fef734ed'}
def need(x,msg='REFERENCE_STATE'):
 if not x:raise ValueError(msg)
def h(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def candidates():
 need(all(p.is_file() and not p.is_symlink() and h(p)==x for p,x in PINS.items()),'SOURCE_PIN')
 o=json.loads(S.read_bytes());rows=o['rows']
 need(len(rows)==12 and len({r['native_candidate_id'] for r in rows})==12,'CANDIDATE_COUNT')
 for r in rows:
  a=r['ast'];need(C.ast_count(a)==G.validate_ast(a) and C.astid(a)==G.contentid(a)==r['native_candidate_id'],'AST')
  def shape(x):
   if x[0]=='term':need(x[1]=='b' or x[2] in ('body','delta1','delta5','0'),'UNAPPROVED_UNIT')
   else:
    need(x[0] in ('gt','lt','and'),'UNAPPROVED_OPERATOR')
    for y in x[1:]:shape(y)
  shape(a)
 return rows
def kernel():
 s=importlib.util.spec_from_file_location('pinned_faber',K);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
FEES=('0','1/400')
def initial(session_id):
 need(type(session_id) is str and 0<len(session_id)<=128,'SESSION')
 book={r['native_candidate_id']:{fee:{'weights':['0','1'],'wealth':'1','updates':0} for fee in FEES} for r in candidates()}
 return {'schema':'df-fr/incremental-arrival-reference-state/v1','session_id':session_id,'window':[],'pending':None,'held':None,'received':0,'reference_intervals':0,'book':book,'last_event':None,'decision_eligible':False}
def normalize(event):
 keys={'session_id','record_index','received_mono_ns','open_ms','event_ms','open','close'}
 need(type(event) is dict and set(event)==keys,'EVENT_SCHEMA')
 need(type(event['session_id']) is str and 0<len(event['session_id'])<=128,'SESSION')
 need(all(type(event[q]) is int for q in ('record_index','received_mono_ns','open_ms','event_ms')),'EVENT_CLOCK')
 need(event['record_index']>=1 and event['received_mono_ns']>0 and event['open_ms']%60000==0 and event['event_ms']>=event['open_ms']+59999,'EVENT_CLOCK')
 for q in ('open','close'):
  need(type(event[q]) is str and 1<=len(event[q])<=64,'PRICE')
  p=Decimal(event[q]);need(p.is_finite() and p>0,'PRICE')
 return {**event}
def target(window,cs):
 need(len(window)==6,'WARMUP')
 with localcontext() as ctx:
  ctx.prec=150
  close=Decimal(window[-1]['close'])
  f={'body':close-Decimal(window[-1]['open']),'delta1':close-Decimal(window[-2]['close']),'delta5':close-Decimal(window[0]['close'])}
  out={}
  for r in cs:
   z=G.evaluate(r['ast'],f);need(type(z) is bool,'SIGNAL')
   out[r['native_candidate_id']]='1/4' if z else '0'
 return out
def advance(state,event):
 # Store must atomically commit returned state, receipt and cursor before next receive.
 # Never call on a previously arrived historical backlog to create a pre-arrival decision.
 e=normalize(event);state=initial(e['session_id']) if state is None else state;need(state['schema']=='df-fr/incremental-arrival-reference-state/v1' and state['decision_eligible'] is False,'STATE')
 need(state['session_id']==e['session_id'],'NEW_SESSION_REQUIRES_NEW_SEGMENT')
 need(e['record_index']==state['received']+1,'NEXT_INDEX')
 need(state['received']<512,'PILOT_SEGMENT_CAPACITY')
 prev=state['last_event']
 if prev is not None:
  need(e['open_ms']==prev['open_ms']+60000 and e['event_ms']>prev['event_ms'] and e['received_mono_ns']>prev['received_mono_ns'],'GAP_OR_ORDER')
 cs=candidates();ids={r['native_candidate_id'] for r in cs};need(set(state['book'])==ids,'BOOK_ID')
 w=(state['window']+[e])[-6:];held=state['held'];pending=state['pending'];book=state['book'];checks=0;updates=[]
 if held is not None:
  need(prev is not None and held['start_record']==e['record_index']-1 and held['decision_after_record']==e['record_index']-2 and set(held['targets'])==ids,'HELD_CLOCK')
  ret=F(Decimal(e['close']))/F(Decimal(prev['close']))-1;rr=[ret,F(0)]
  k=kernel();newbook={}
  for id in sorted(ids):
   newbook[id]={};risk=F(held['targets'][id]);need(0<=risk<=F(1,4),'RISK')
   tw=[risk,1-risk]
   for fee in FEES:
    old=book[id][fee];pw=list(map(F,old['weights']));wealth=F(old['wealth']);need(len(pw)==2 and sum(pw)==1 and min(pw)>=0 and wealth>0,'WEIGHTS')
    v,t,d=k.step(list(map(float,tw)),list(map(float,pw)),list(map(float,rr)),float(F(fee)))
    g=sum(a*b for a,b in zip(tw,rr));turn=sum(abs(a-b) for a,b in zip(tw,pw));net=(1-F(fee)*turn)*(1+g)-1;dr=[a*(1+b)/(1+g) for a,b in zip(tw,rr)];nw=wealth*(1+net)
    for a,b in [(v,net),(t,turn),*zip(d,dr),(float(wealth)*(1+v),nw)]:
     need(math.isfinite(a) and math.isclose(a,float(b),rel_tol=1e-11,abs_tol=1e-12),'PARITY');checks+=1
    need(nw>0 and net>-1 and 0<=turn<=2 and min(dr)>=0 and sum(dr)==1,'RISK');checks+=1
    need(all(max(q.numerator.bit_length(),q.denominator.bit_length())<=4096 for q in (net,turn,nw,*dr)),'PILOT_NUMERIC_CAPACITY')
    newbook[id][fee]={'weights':list(map(str,dr)),'wealth':str(nw),'updates':old['updates']+1}
    updates.append({'candidate_id':id,'fee':fee,'target':str(risk),'net':str(net),'turn':str(turn),'wealth':str(nw),'weights':list(map(str,dr))})
  book=newbook
 newheld=None
 if pending is not None:
  need(pending['decision_after_record']==e['record_index']-1 and set(pending['targets'])==ids,'PENDING_CLOCK')
  newheld={**pending,'start_record':e['record_index']}
 newpending=None
 if len(w)==6:newpending={'decision_after_record':e['record_index'],'targets':target(w,cs)}
 st={**state,'window':w,'pending':newpending,'held':newheld,'book':book,'received':state['received']+1,'reference_intervals':state['reference_intervals']+int(held is not None),'last_event':e}
 return {'state':st,'receipt':{'schema':'df-fr/incremental-arrival-reference-receipt/v1','record_index':e['record_index'],'decision':newpending,'reference_updates':updates,'arithmetic_checks':checks,'real_orders':0,'virtual_fills':False,'decision_eligible':False,'formal_qualification':'NOT_EVALUATED'}}

"""Incremental event material only. No source GET, no scoring, no fills.
A future caller must supply verified contiguous closed-daily receipts and persist
the decision before the next source arrival. No retrospective event lockout.
"""
import sys,hashlib,datetime as D,json,re
from decimal import Decimal
from pathlib import Path
P=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(P));import supply as S
DAY=86400000
def need(x,m):
 if not x:raise ValueError(m)
def price(x):
 # Exact source decimal literal, no float rounding or unit reinterpretation.
 if type(x)is int:x=str(x)
 need(type(x)is str and 0<len(x)<=64 and re.fullmatch(r'(?:0|[1-9][0-9]*)(?:\.[0-9]+)?',x),'CLOSE_DECIMAL')
 need(Decimal(x)>0,'CLOSE_DECIMAL')
 return x
CTX={'purpose':'SYNTHETIC_RESEARCH_ONLY','period':86400,'domain':'SPOT_STYLE_LONG_CASH_REFERENCE_ONLY','input':'CONTIGUOUS_CLOSED_PRICE','warmup_proved':True}
def initial(close_tail,total,source_id,symbol,last_open_ms,session_id):
 need(type(close_tail)is list and len(close_tail)==21 and type(total)is int and total>=21,'PREHEAT')
 need(type(last_open_ms)is int and last_open_ms%DAY==0 and all(type(z)is str and z for z in (source_id,symbol,session_id)),'DOMAIN')
 return {'count':total,'tail':[price(x) for x in close_tail],'source_id':source_id,'symbol':symbol,'last_open_ms':last_open_ms,'session_id':session_id,'last_rx':None,'last_accepted_index':None,'events':0,'economic_scoring':False}
def advance(st,e,prior_commit):
 need(type(e)is dict and set(e)=={'source_id','symbol','session_id','open_ms','end_exclusive_ms','closed','close','received_mono_ns'},'FIELDS')
 need(all(e[k]==st[k] for k in ('source_id','symbol','session_id')),'SOURCE_SESSION')
 need(type(e['open_ms'])is int and e['open_ms']==st['last_open_ms']+DAY and e['end_exclusive_ms']==e['open_ms']+DAY and e['closed'] is True,'GAP_REPEAT_OR_PARTIAL')
 rx=e['received_mono_ns'];need(type(prior_commit)is int and type(rx)is int and 0<prior_commit<rx and (st['last_rx'] is None or (type(st['last_rx'])is int and 0<st['last_rx']<prior_commit)),'DECISION_BEFORE_RECEIPT')
 tail=st['tail']+[price(e['close'])];i=st['count'];need(len(tail)==22,'WINDOW')
 base=D.date(2000,1,1);p={base+j*S.M.DAY:Decimal(x) for j,x in enumerate(tail)}
 category=S.M.classify(p,base+21*S.M.DAY)
 accepted=category is not None and (st['last_accepted_index'] is None or i>=st['last_accepted_index']+5)
 result=None;last=st['last_accepted_index']
 if accepted:
  cs=S.candidates(CTX);m=S.manifest();by={(x['arm'],x['label']):x['candidate_id'] for x in cs}
  j=int(hashlib.sha256((str(m['budget']['seed'])+':'+str(i)).encode()).hexdigest(),16)%len(S.M.LABELS)
  random_category=S.M.LABELS[j]
  result={'decision_index':i,'future_reference_start_index':i+1,'future_reference_end_index':i+6,'source_candidate_id':by['SOURCE_EVENT_CATEGORY',category],'random_candidate_id':by['RANDOM_EVENT_CATEGORY_CONTROL',random_category],'event_category':category,'random_category':random_category,'scope':'SYNTHETIC_FUTURE_TARGET_PLAN_NOT_FILLED'}
  last=i
 return {'state':{**st,'count':i+1,'tail':tail[-21:],'last_open_ms':e['open_ms'],'last_rx':rx,'last_accepted_index':last,'events':st['events']+int(accepted)},'plan':result,'actual_decision_committed':False,'economic_scoring':False,'real_orders':0}

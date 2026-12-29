"""Minimal daily prototype state binding/causal warmup. No data access or networking."""
from fractions import Fraction as F
DAY=86400000
MIN_WARMUP=23
def need(v,msg):
 if not v:raise ValueError(msg)
def fresh(binding):
 need(type(binding) is dict and set(binding)=={'source_id','symbol','timeframe_seconds','warmup_start_open_ms','warmup_end_exclusive_ms','observation_session_start_mono_ns'},'BINDING_FIELDS')
 need(type(binding['source_id']) is str and binding['source_id'] and type(binding['symbol']) is str and binding['symbol'] and binding['timeframe_seconds']==86400,'BINDING_DOMAIN')
 need(type(binding['warmup_start_open_ms']) is int and binding['warmup_start_open_ms']%DAY==0 and type(binding['warmup_end_exclusive_ms']) is int and binding['warmup_end_exclusive_ms']%DAY==0 and binding['warmup_end_exclusive_ms']-binding['warmup_start_open_ms']>=MIN_WARMUP*DAY and type(binding['observation_session_start_mono_ns']) is int and binding['observation_session_start_mono_ns']>0,'BINDING_CLOCK')
 return {'binding':dict(binding),'last_open_ms':None,'last_receive_mono_ns':None,'count':0,'warmup_count':0,'observed_count':0,'prior_close':None,'atr_seed':[],'atr':None,'upper':None,'lower':None,'direction':1,'highs':[],'lows':[],'breakout':0,'formal_qualification':'NOT_EVALUATED'}
def bar_check(state,x):
 keys={'source_id','symbol','timeframe_seconds','open_ms','end_exclusive_ms','closed','ohlc','phase','received_mono_ns'}
 need(type(x)is dict and set(x)==keys,'BAR_FIELDS')
 b=state['binding'];need(all(x[k]==b[k] for k in ('source_id','symbol','timeframe_seconds')),'SOURCE_DOMAIN_MISMATCH')
 a,z=x['open_ms'],x['end_exclusive_ms'];need(type(a)is int and type(z)is int and a%DAY==0 and z==a+DAY and x['closed'] is True,'BAR_CLOCK')
 if state['last_open_ms'] is not None:need(a==state['last_open_ms']+DAY,'BAR_GAP_REPEAT_OR_REORDER')
 else:need(a==b['warmup_start_open_ms'],'UNDECLARED_WARMUP_START')
 phase=x['phase'];need(phase in ('EXPOSED_PREHEAT','SYNTHETIC_OBSERVATION','ARRIVAL_REFERENCE_OBSERVATION'),'PHASE')
 if phase=='EXPOSED_PREHEAT':
  need(state['observed_count']==0 and z<=b['warmup_end_exclusive_ms'] and x['received_mono_ns'] is None,'PREHEAT_BOUNDARY')
 else:
  need(state['warmup_count']>=MIN_WARMUP and a>=b['warmup_end_exclusive_ms'],'OBSERVATION_BEFORE_WARMUP')
  rx=x['received_mono_ns'];need(type(rx)is int and rx>b['observation_session_start_mono_ns'] and (state['last_receive_mono_ns'] is None or rx>state['last_receive_mono_ns']),'OBSERVATION_ORDER')
 need(type(x['ohlc'])is list and len(x['ohlc'])==4 and all(type(q)is str and 1<=len(q)<=64 for q in x['ohlc']),'OHLC_TYPE')
 o,h,l,c=map(F,x['ohlc']);need(0<l<=min(o,c)<=max(o,c)<=h,'OHLC')
 return a,z,o,h,l,c,phase
def advance(state,x):
 a,z,o,h,l,c,phase=bar_check(state,x)
 p=None if state['prior_close'] is None else F(state['prior_close'])
 tr=h-l if p is None else max(h-l,abs(h-p),abs(l-p))
 seed=[F(q) for q in state['atr_seed']];atr=None if state['atr'] is None else F(state['atr'])
 upper=None if state['upper'] is None else F(state['upper']);lower=None if state['lower'] is None else F(state['lower'])
 direction=state['direction'];st=None
 if atr is None:seed.append(tr)
 if atr is not None or len(seed)==10:
  first=atr is None;atr=sum(seed)/10 if first else (atr*9+tr)/10
  bu=(h+l)/2+3*atr;bl=(h+l)/2-3*atr
  upper=bu if first or bu<upper or p>upper else upper
  lower=bl if first or bl>lower or p<lower else lower
  direction=1 if first else (-1 if c>upper else 1) if direction==1 else (1 if c<lower else -1)
  st=int(direction==-1);seed=[]
 hh=list(map(F,state['highs']));ll=list(map(F,state['lows']));br=state['breakout'];don=None
 if len(hh)==20:
  if c>max(hh):br=1
  elif c<min(ll):br=0
  don=br
 hh=(hh+[h])[-20:];ll=(ll+[l])[-20:]
 # Exact bounded pilot arithmetic, not a proposed long-running real execution ledger.
 need(all(max(q.numerator.bit_length(),q.denominator.bit_length())<=4096 for q in [*seed,*hh,*ll,c,*([atr,upper,lower] if atr is not None else [])]),'PILOT_NUMERIC_CAPACITY')
 warm=phase=='EXPOSED_PREHEAT'
 out={**state,'last_open_ms':a,'last_receive_mono_ns':state['last_receive_mono_ns'] if warm else x['received_mono_ns'],'count':state['count']+1,'warmup_count':state['warmup_count']+int(warm),'observed_count':state['observed_count']+int(not warm),'prior_close':str(c),'atr_seed':list(map(str,seed)),'atr':None if atr is None else str(atr),'upper':None if upper is None else str(upper),'lower':None if lower is None else str(lower),'direction':direction,'highs':list(map(str,hh)),'lows':list(map(str,ll)),'breakout':br}
 # Preheat emits no live decision; future observation preserves exact source label and local receive.
 receipt={'phase':phase,'research_signals':None if warm else {'TV_ST10_3':st,'DONCHIAN20':don},'ready':out['warmup_count']>=MIN_WARMUP,'decision_eligible':False,'earliest_reference_mark_open_ms':None if warm else z+DAY,'formal_qualification':'NOT_EVALUATED','economic_scoring':False,'real_orders':0}
 return out,receipt

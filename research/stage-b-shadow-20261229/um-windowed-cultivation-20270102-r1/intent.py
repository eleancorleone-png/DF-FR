"""Bounded existing UM shared Writer callback, signed target proposals only.
No exchange/DB reader, account, fill, fee, position, risk or net economics.
Actual host must independently validate source, directory, custody and authorization.
"""
import hashlib,json,re,copy,types
from pathlib import Path
from fractions import Fraction as Q
H=Path.home()
P=Path(__file__).resolve().parent/'engine.py'
PIN='55125b6e7474ea275226608037bb5c42f5b56d49ab8c4307a699ad87ee7117fe'
def need(x,c):
 if not x:raise ValueError(c)
need(P.resolve()==P and hashlib.sha256(P.read_bytes()).hexdigest()==PIN,'R4_PIN')
G=types.ModuleType('pinned_signed_intent_r4');G.__file__=str(P);exec(compile(P.read_bytes(),str(P),'exec'),G.__dict__)
SCOPE='UM_KLINE_SIGNED_INTENT_REFERENCE_ONLY_NO_ECONOMICS'
HOST='CALLBACK_FROM_INDEPENDENT_EXISTING_UM_HOST_ONLY'
FIXTURE='SYNTHETIC_CONTROL_ONLY'
def digest(v):return hashlib.sha256(json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')).hexdigest()
def hexsha(v):return type(v)is str and re.fullmatch('[0-9a-f]{64}',v) is not None
def i(v):return type(v)is int and v>=0
def profile(p):
 need(type(p)is dict and set(p)=={'basis','risk_cap','fixed_target_ratio','attempts_per_arm_per_cycle','cycle','pool_cap'} and p['basis']=='HYPOTHETICAL_RATIO_SEARCH_SPACE_NOT_MARGIN_PERMISSION','PROFILE')
 cap,fix=map(G.q,(p['risk_cap'],p['fixed_target_ratio']))
 need(0<fix<=cap and p['attempts_per_arm_per_cycle']==2 and type(p['attempts_per_arm_per_cycle'])is int and p['cycle']==3 and type(p['cycle'])is int and 1<=p['pool_cap']<=G.MAX_POP and type(p['pool_cap'])is int,'PROFILE_RANGE')
 return copy.deepcopy(p)
def descriptor(route,cfg,prelock_digest,mode):
 # The host's already verified prelock is referenced, never authenticated
 # by a caller-generated digest alone. No launch/admission authority here.
 need(type(cfg)is dict and set(cfg)=={'identity','market_id','metadata','source'} and hexsha(prelock_digest),'SOURCE_DESCRIPTOR')
 x=cfg['identity']
 need(type(x)is dict and set(x)=={'venue','product','symbol','base_asset','quote_asset','settle_asset','contract_family','source_id','asset_key'},'IDENTITY')
 sy=x['symbol'];base=x['base_asset']
 need(type(base)is str and re.fullmatch('[A-Z0-9]{1,30}',base) and base not in ('BTC','ETH','SOL') and sy==base+'USDT','FROZEN_OR_UNSUPPORTED_SYMBOL')
 need(all(x[k]==v for k,v in {'venue':'BINANCE','product':'USDM_PERPETUAL','quote_asset':'USDT','settle_asset':'USDT','contract_family':'LINEAR','source_id':'BINANCE.USDM.PUBLIC','asset_key':None}.items()),'PRODUCT')
 need(cfg['market_id']==digest({k:x[k] for k in sorted(x) if k not in ('source_id','asset_key')}),'MARKET_ID')
 m=cfg['metadata'];need(type(m)is dict and all(m.get(k)==v for k,v in {'symbol':sy,'pair':sy,'contractType':'PERPETUAL','baseAsset':base,'quoteAsset':'USDT','marginAsset':'USDT','underlyingType':'COIN','status':'TRADING'}.items()),'PRODUCT_METADATA')
 stream=sy.lower()+'@kline_1m';need(route.market_key==('UM',sy) and route.symbol==sy and route.stream==stream and cfg['source']=='wss://fstream.binance.com/market/ws/'+stream,'LANE')
 if mode==FIXTURE:need(route.source=='fixture:UM:'+sy,'SYNTHETIC_ROUTE')
 else:
  prefix='wss://fstream.binance.com/market/stream?streams=';suffix='#lane='+sy
  need(mode==HOST and (route.source==cfg['source'] or (route.source.startswith(prefix) and route.source.endswith(suffix) and stream in route.source[len(prefix):-len(suffix)].split('/'))),'HOST_ROUTE')
 d={'scope':SCOPE,'market_id':cfg['market_id'],'instrument':copy.deepcopy(x),'source_binding':route.source,'prelock_digest':prelock_digest,'source_mode':mode,'authority':'HOLD_NOT_A_SOURCE_AUTHORIZATION'}
 return d
def bind(route,cfg,prelock_digest,model,*,mode,window_id=None):
 d=descriptor(route,cfg,prelock_digest,mode);p=profile(model);need(window_id is None or hexsha(window_id),'WINDOW_ID');d=dict(d,window_id=window_id) if window_id is not None else d;did=digest(d);pid=digest(p)
 def consume(state,event,*,window_phase='NORMAL'):
  need(window_phase=='NORMAL' or window_id is not None and window_phase in ('FLAT_LOCK','FINAL_SETTLE'),'WINDOW_PHASE')
  # Existing shared native writer supplies its validated event, invokes pure
  # consumer in same atomic raw+receipt+state transaction and witnesses
  # before subsequent receive. This function alone cannot create that proof.
  need(type(event)is dict and set(event)=={'session_id','record_index','received_mono_ns','open_ms','event_ms','open','close'},'EVENT_SCHEMA')
  sid=event['session_id'];idx=event['record_index'];rx=event['received_mono_ns'];label=event['open_ms'];ev=event['event_ms']
  need(type(sid)is str and re.fullmatch('GEN-[1-9][0-9]*-SEG-[1-9][0-9]*',sid) and all(i(v) for v in (idx,rx,label,ev)) and idx>0 and rx>0 and label%60000==0 and ev>=label+59999,'EVENT_ID')
  close=G.q(event['close']);need(close>0 and G.q(event['open'])>0,'KLINE_PRICE')
  if state is None:
   need(idx==1 or window_id is not None,'SEGMENT_START');s={'scope':SCOPE,'descriptor_id':did,'model_id':pid,'session':sid,'index':0,'last_label':None,'last_event':None,'last_rx':None,'marks':[],'pool':{a:{} for a in G.ARMS},'attempts':{a:0 for a in G.ARMS}}
  else:
   need(state['scope']==SCOPE and state['descriptor_id']==did and state['model_id']==pid and state['session']==sid and type(state['index'])is int and idx==state['index']+1 and label==state['last_label']+60000 and ev>state['last_event'] and rx>state['last_rx'],'SEGMENT_CONTINUITY')
   s=copy.deepcopy(state)
  # Close price is a feature, NOT a mark, executable price or fill. No
  # isolated/cross account assumptions are applied to these ratio-only intents.
  s['marks']=(s['marks']+[str(close)])[-(max(G.LOOKBACKS)+1):]
  rp={'max_nominal_exposure_ratio':p['risk_cap'],'fixed_target_ratio':p['fixed_target_ratio']}
  arms={}
  for arm,b in s['pool'].items():
   attempts=[]
   if arm!='cash' and window_phase=='NORMAL' and (idx-1)%p['cycle']==0:
    for slot in range(p['attempts_per_arm_per_cycle']):
     spec=G.generated(arm,idx,slot,None) # no economic feedback, no fake paternity/selection
     cid=digest({'market_id':d['market_id'],'model_id':pid,'arm':arm,'spec':spec})
     accepted=cid not in b and len(b)<p['pool_cap'];attempts.append({'id':cid,'spec':spec,'accepted':accepted})
     if accepted:b[cid]=spec
   s['attempts'][arm]+=len(attempts)
   targets={}
   for cid,spec in b.items():
    original_ratio=G.ratio(arm,spec,s['marks'],rp);need(abs(original_ratio)<=G.q(p['risk_cap']),'REFERENCE_CAP');ratio=original_ratio if window_phase=='NORMAL' else Q(0)
    targets[cid]={'ratio':str(ratio),'intent_id':digest({'descriptor_id':did,'session':sid,'index':idx,'candidate':cid,'ratio':str(ratio)}),'quantity':None,'status':'PROPOSED_RATIO_ONLY_NOT_POSITION'}
    if window_phase!='NORMAL':targets[cid].update(predeclared_window_override=True,unmodified_strategy_ratio=str(original_ratio),override_reason='COMMON_WINDOW_END_NOT_STRATEGY_SIGNAL')
   if arm=='cash':
    # Explicit not-trading proposal only; not a fabricated portfolio return.
    cid=digest({'market_id':d['market_id'],'model_id':pid,'arm':'cash','spec':'NO_RISK'})
    targets[cid]={'ratio':'0','intent_id':digest({'descriptor_id':did,'session':sid,'index':idx,'candidate':cid,'ratio':'0'}),'quantity':None,'status':'PROPOSED_RATIO_ONLY_NOT_POSITION'}
   arms[arm]={'attempts':attempts,'targets':targets,'selection':'NOT_EVALUATED','economic_feedback':None,'fee':None,'funding':None,'net':None}
  s.update(index=idx,last_label=label,last_event=ev,last_rx=rx)
  rec={'scope':SCOPE,'descriptor_id':did,'model_id':pid,'source_mode':mode,'session':sid,'record_index':idx,'decision_phase':'SIGNED_RATIO_PROPOSALS_ONLY','feature_kind':'CLOSED_KLINE_PRICE_NOT_EXECUTION_MARK','arms':arms,'funding_status':'UNKNOWN_NOT_SETTLED','margin_status':'UNKNOWN_NOT_EVALUATED','execution_reference':None,'quantity':None,'pnl':None,'actual_authority':'HOLD','formal_qualification':'NOT_EVALUATED','real_orders':0,'actual_fills':0}
  if window_id is not None:rec.update(window_id=window_id,window_phase=window_phase)
  return {'state':s,'receipt':rec}
 return consume
if __name__=='__main__':raise SystemExit(78)

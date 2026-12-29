"""One new separately prelocked Binance WS diagnostic; no strategy/orders, no retry."""
import os,sys,time,ssl,signal,json,hashlib,stat,urllib.request
from decimal import Decimal,InvalidOperation
from pathlib import Path
import websocket
R=Path('/home/northstarlab/df-fr-binance-ws-diagnostic-r2-20261229-private')
LOCK=Path('/home/northstarlab/df-fr-prospective-reference-weight-r1-20261229-private')
LOCK_MS=1798541240380
REF_SHA='85336d8c3622a48767df9f6109701d3c2368049aa389008a1b52a248040e252b'
REF_CODE_SHA='a1d0b7c6dfb2b486386b2e9711227b7a57de7058f228a59922f023bda26ea6b2'
URL='wss://data-stream.binance.vision:443/ws/solusdt@kline_1m'
SCOPE='PUBLIC_ONLY_LOCAL_PROSPECTIVE_CLOSED_BAR_DIAGNOSTIC_NOT_EXECUTION'
VERSION='1.9.2';MAX_SECONDS=150;MAX_DELTA=15000
ERRORS=('MESSAGE_TYPE_LENGTH','JSON_DUPLICATE_KEY','JSON_NONFINITE','JSON_PARSE','EVENT_SCHEMA','EVENT_TYPE','SYMBOL','KLINE_SCHEMA','KLINE_SYMBOL','INTERVAL','CLOSED_FLAG','TIMESTAMP_TYPE','MINUTE_ALIGNMENT_DURATION','EVENT_BEFORE_OPEN','EVENT_AFTER_LOCAL_RECEIVE','CLOSED_EVENT_BEFORE_END','LOCAL_RECEIVE_BEFORE_END','LOCAL_RECEIVE_LATE','LOCAL_RECEIVE_BEFORE_CONNECT','OHLCV_FIELD','OHLCV_DECIMAL','OHLCV_RELATION','BAR_SEQUENCE','RECEIVE_SEQUENCE','EVENT_SEQUENCE','PRIVATE_IO','LOCAL_CLOCK_REGRESSION','LOCAL_PREPARATION','LOCAL_READBACK')
class ContractError(ValueError):
 def __init__(self,code):
  self.code=code if code in ERRORS else 'LOCAL_PREPARATION'
  super().__init__(self.code)
def need(x,c='LOCAL_PREPARATION'):
 if not x:raise ContractError(c)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def now():return time.time_ns()//1000000
def exclusive(p,v):
 with p.open('x') as f:json.dump(v,f,sort_keys=True,allow_nan=False);f.write('\n');f.flush();os.fsync(f.fileno())
 need(stat.S_IMODE(p.stat().st_mode)==0o600,'PRIVATE_IO')
def safe_json(t):
 need(type(t) is str and 0<len(t)<=65536,'MESSAGE_TYPE_LENGTH')
 def pairs(xs):
  d=dict(xs);need(len(xs)==len(d),'JSON_DUPLICATE_KEY');return d
 try:return json.loads(t,object_pairs_hook=pairs,parse_constant=lambda _:(_ for _ in ()).throw(ContractError('JSON_NONFINITE')))
 except ContractError:raise
 except (ValueError,TypeError,RecursionError):raise ContractError('JSON_PARSE') from None
def validate(wire,rx,connected,counts=None,lock_ms=LOCK_MS):
 o=safe_json(wire)
 need(type(o) is dict,'EVENT_SCHEMA');need(o.get('e')=='kline','EVENT_TYPE');need(o.get('s')=='SOLUSDT','SYMBOL')
 k=o.get('k');need(type(k) is dict,'KLINE_SCHEMA');need(k.get('s')=='SOLUSDT','KLINE_SYMBOL');need(k.get('i')=='1m','INTERVAL');need(type(k.get('x')) is bool,'CLOSED_FLAG')
 if counts is not None:counts['closed_flag_frames' if k['x'] else 'unclosed_flag_frames']+=1
 start,end,event=k.get('t'),k.get('T'),o.get('E')
 need(all(type(t) is int for t in (start,end,event,rx,connected)),'TIMESTAMP_TYPE')
 need(start%60000==0 and end-start==59999,'MINUTE_ALIGNMENT_DURATION')
 need(start<=event,'EVENT_BEFORE_OPEN');need(event<=rx,'EVENT_AFTER_LOCAL_RECEIVE')
 if not k['x']:return None
 if start<=lock_ms or end+1<=connected:
  if counts is not None:counts['closed_before_window_frames']+=1
  return None
 if counts is not None:counts['eligible_closed_frames']+=1
 need(event>=end,'CLOSED_EVENT_BEFORE_END');need(rx>=end+1,'LOCAL_RECEIVE_BEFORE_END')
 need(rx-(end+1)<=MAX_DELTA,'LOCAL_RECEIVE_LATE');need(rx>=connected,'LOCAL_RECEIVE_BEFORE_CONNECT')
 val={}
 for q in ('o','h','l','c','v','q'):
  s=k.get(q);need(type(s) is str and 1<=len(s)<=64,'OHLCV_FIELD')
  try:d=Decimal(s)
  except (InvalidOperation,ValueError):raise ContractError('OHLCV_DECIMAL') from None
  need(d.is_finite() and d>=0,'OHLCV_DECIMAL');val[q]=d
 need(0<val['l']<=min(val['o'],val['c'])<=max(val['o'],val['c'])<=val['h'],'OHLCV_RELATION')
 return {'received_ms':rx,'connected_ms':connected,'event_ms':event,'open_ms':start,'close_inclusive_ms':end,'end_exclusive_ms':end+1,'payload':o,'wire_text':wire}
def contiguous(prior,v):
 need(v['open_ms']==prior['open_ms']+60000 and prior['received_ms']<v['end_exclusive_ms'],'BAR_SEQUENCE')
 need(v['received_ms']>prior['received_ms'],'RECEIVE_SEQUENCE')
 need(v['event_ms']>prior['event_ms'],'EVENT_SEQUENCE')
def controls():
 t=((LOCK_MS//60000)+1)*60000;c=t-1;closed=t+60000
 p={'e':'kline','E':closed+1,'s':'SOLUSDT','k':{'t':t,'T':closed-1,'s':'SOLUSDT','i':'1m','x':True,'o':'1','h':'2','l':'1','c':'2','v':'5','q':'6'}}
 f=lambda z:json.dumps(z,separators=(',',':'))
 n=0
 a=validate(f(p),closed+10,c);need(a and a['end_exclusive_ms']==closed);n+=1
 z=json.loads(f(p));z['k']['x']=False;need(validate(f(z),closed+10,c) is None);n+=1
 z=json.loads(f(p));need(validate(f(z),closed+10,c,lock_ms=t) is None);n+=1
 for variant,code in [('message','MESSAGE_TYPE_LENGTH'),('json','JSON_PARSE'),('duplicate','JSON_DUPLICATE_KEY'),('nonfinite','JSON_NONFINITE'),('event','EVENT_TYPE'),('symbol','SYMBOL'),('inner_symbol','KLINE_SYMBOL'),('interval','INTERVAL'),('closedflag','CLOSED_FLAG'),('timestamp','TIMESTAMP_TYPE'),('duration','MINUTE_ALIGNMENT_DURATION'),('before_open','EVENT_BEFORE_OPEN'),('future_event','EVENT_AFTER_LOCAL_RECEIVE'),('early_event','CLOSED_EVENT_BEFORE_END'),('early_receive','LOCAL_RECEIVE_BEFORE_END'),('late_receive','LOCAL_RECEIVE_LATE'),('badfield','OHLCV_FIELD'),('baddecimal','OHLCV_DECIMAL'),('bad_ohlc','OHLCV_RELATION')]:
  z=json.loads(f(p));rx=closed+10;raw=None
  if variant=='message':raw=b'not text'
  if variant=='json':raw='{'
  if variant=='duplicate':raw='{"a":1,"a":2}'
  if variant=='nonfinite':raw='{"a":NaN}'
  if variant=='event':z['e']='OTHER'
  if variant=='symbol':z['s']='OTHER'
  if variant=='inner_symbol':z['k']['s']='OTHER'
  if variant=='interval':z['k']['i']='5m'
  if variant=='closedflag':z['k']['x']=1
  if variant=='timestamp':z['E']=True
  if variant=='duration':z['k']['T']-=1
  if variant=='before_open':z['E']=t-1
  if variant=='future_event':z['E']=rx+1
  if variant=='early_event':z['E']=closed-2
  if variant=='early_receive':z['E']=closed-1;rx=closed-1
  if variant=='late_receive':rx=closed+15001
  if variant=='badfield':z['k']['v']=None
  if variant=='baddecimal':z['k']['v']='NaN'
  if variant=='bad_ohlc':z['k']['l']='3'
  try:validate(f(z) if raw is None else raw,rx,c)
  except ContractError as e:need(e.code==code);n+=1
  else:raise ValueError('CONTROL_UNEXPECTED')
 z=json.loads(f(p));z['E']+=60000;z['k']['t']+=60000;z['k']['T']+=60000
 b=validate(f(z),closed+60010,c);contiguous(a,b);n+=1
 for q,code in [(a,'BAR_SEQUENCE'),({**b,'received_ms':a['received_ms']},'RECEIVE_SEQUENCE'),({**b,'event_ms':a['event_ms']},'EVENT_SEQUENCE')]:
  try:contiguous(a,q)
  except ContractError as e:need(e.code==code);n+=1
  else:raise ValueError('CONTROL_SEQUENCE_UNEXPECTED')
 return n
class Deadline(Exception):pass
def alarm(*_):raise Deadline()
def network_class(e):
 if isinstance(e,websocket.WebSocketTimeoutException):return 'WS_TIMEOUT'
 if isinstance(e,websocket.WebSocketConnectionClosedException):return 'WS_CLOSED'
 if isinstance(e,websocket.WebSocketProtocolException):return 'WS_PROTOCOL'
 if isinstance(e,websocket.WebSocketPayloadException):return 'WS_PAYLOAD'
 if isinstance(e,ssl.SSLError):return 'WS_TLS'
 if isinstance(e,OSError):return 'WS_OS_NETWORK_OR_IO'
 if isinstance(e,websocket.WebSocketException):return 'WS_LIBRARY'
 return 'UNKNOWN_LOCAL_EXCEPTION_CLASS'
def main(mode):
 os.umask(0o077);sys.dont_write_bytecode=True
 need(R.is_dir() and not R.is_symlink() and stat.S_IMODE(R.stat().st_mode)==0o700)
 synthetic=controls()
 if mode=='controls':
  receipt={'status':'PASS_SYNTHETIC_DIAGNOSTIC_ONLY','checks':synthetic,'market_connections':0,'raw_values_output':0}
  exclusive(R/'synthetic-technical-receipt.json',receipt);print(json.dumps(receipt,sort_keys=True));return
 need(mode=='capture' and not urllib.request.getproxies() and websocket.__version__==VERSION)
 need(sha(LOCK/'protocol.json')==REF_SHA and sha(LOCK/'reference.py')==REF_CODE_SHA)
 need(json.loads((LOCK/'lock.json').read_bytes())=={'code_sha256':REF_CODE_SHA,'locked_ms':LOCK_MS,'protocol_sha256':REF_SHA})
 p={'schema':'DF-FR.BINANCE.LOCAL.PUBLIC.WS.DIAGNOSTIC.v2','scope':SCOPE,'endpoint':URL,'symbol':'SOLUSDT','interval_seconds':60,'max_seconds':MAX_SECONDS,'max_closed_rows':2,'receive_delay_ms_max':MAX_DELTA,'reference_prelock_ms':LOCK_MS,'reference_protocol_sha256':REF_SHA,'source_code_sha256':sha(Path(__file__)),'client_version':VERSION,'operation':'new independently locked single connection; no redirect/reconnect/alternate host; same strict source/time contract; no login or account','data_custody':'local private only; static diagnostic categories/counts; no raw or derived economic values/hashes transmitted','real_orders':0,'decision_eligible':False,'formal_qualification':'NOT_EVALUATED'}
 exclusive(R/'capture-protocol.json',p)
 begin=now();need(begin>LOCK_MS)
 exclusive(R/'capture-lock.json',{'locked_ms':begin,'capture_protocol_sha256':sha(R/'capture-protocol.json'),'reference_prelock_ms':LOCK_MS})
 dest=R/'closed.private.jsonl';out=R/'capture-technical-receipt.json'
 counts={'received_messages':0,'closed_flag_frames':0,'unclosed_flag_frames':0,'closed_before_window_frames':0,'eligible_closed_frames':0}
 receipt={'scope':SCOPE,'status':'HOLD_WS_NOT_COMPLETE','failure_category':'NONE','last_stage':'BEFORE_CONNECT','connection_attempts':0,'closed_records':0,'connected':False,'source_clock_verified':False,'closed_after_connect_verified':False,'strict_unique_contiguous_verified':False,'local_private_readback_verified':False,'synthetic_checks':synthetic,'counts':counts,'raw_market_values_output':0,'economic_values_output':0,'derived_economic_hashes_output':0,'credentials_used':False,'real_orders':0,'new_paid_cost':0,'virtual_fills':False,'formal_qualification':'NOT_EVALUATED'}
 ws=None;rows=[];websocket.enableTrace(False)
 with dest.open('x',encoding='utf8') as f:
  need(stat.S_IMODE(dest.stat().st_mode)==0o600,'PRIVATE_IO')
  deadline=time.monotonic()+MAX_SECONDS
  signal.signal(signal.SIGALRM,alarm);signal.setitimer(signal.ITIMER_REAL,MAX_SECONDS)
  try:
   receipt['connection_attempts']=1;receipt['last_stage']='CONNECT'
   ws=websocket.create_connection(URL,timeout=10,redirect_limit=0,sslopt={'cert_reqs':ssl.CERT_REQUIRED,'check_hostname':True})
   need(ws.connected and ws.getstatus()==101)
   connected=now();receipt['connected']=True;need(connected>=begin,'LOCAL_CLOCK_REGRESSION')
   previous=None
   while len(rows)<2:
    remaining=deadline-time.monotonic()
    if remaining<=0:raise Deadline()
    receipt['last_stage']='RECEIVE';ws.settimeout(remaining)
    wire=ws.recv();rx=now();counts['received_messages']+=1
    if time.monotonic()>deadline:raise Deadline()
    receipt['last_stage']='VALIDATE';v=validate(wire,rx,connected,counts)
    if v is None:continue
    if previous is not None:contiguous(previous,v)
    receipt['last_stage']='PRIVATE_PERSIST'
    try:f.write(json.dumps(v,sort_keys=True,allow_nan=False)+'\n');f.flush();os.fsync(f.fileno())
    except OSError:raise ContractError('PRIVATE_IO') from None
    rows.append(v);previous=v;receipt['closed_records']=len(rows)
   receipt.update(status='PASS_LOCAL_TWO_PROSPECTIVE_CLOSED_BARS_ONLY',source_clock_verified=True,closed_after_connect_verified=True,strict_unique_contiguous_verified=True,last_stage='CAPTURE_DONE')
  except Deadline:receipt.update(status='HOLD_WS_DEADLINE_NO_RETRY',failure_category='DEADLINE')
  except ContractError as e:receipt.update(status='HOLD_WS_STRICT_CONTRACT_NO_RETRY',failure_category=e.code)
  except websocket.WebSocketBadStatusException as e:
   receipt.update(status='HOLD_WS_HTTP_REJECTION_NO_RETRY',failure_category='WS_HTTP_REJECTED')
   if type(e.status_code) is int:receipt['http_status']=e.status_code
  except Exception as e:receipt.update(status='HOLD_WS_NETWORK_OR_RUNTIME_NO_RETRY',failure_category=network_class(e))
  finally:
   signal.setitimer(signal.ITIMER_REAL,0)
   if ws is not None:ws.shutdown()
 if receipt['status']=='PASS_LOCAL_TWO_PROSPECTIVE_CLOSED_BARS_ONLY':
  try:
   local=[safe_json(x) for x in dest.read_text().splitlines()]
   need(local==rows and len(local)==2 and stat.S_IMODE(dest.stat().st_mode)==0o600,'LOCAL_READBACK')
   for q in local:need(validate(q['wire_text'],q['received_ms'],q['connected_ms'])==q,'LOCAL_READBACK')
   contiguous(*local);receipt['local_private_readback_verified']=True
  except Exception:receipt.update(status='HOLD_WS_LOCAL_READBACK_NO_RETRY',failure_category='LOCAL_READBACK')
 exclusive(out,receipt);print(json.dumps(receipt,sort_keys=True))
if __name__=='__main__':
 try:main(sys.argv[1])
 except Exception:
  print(json.dumps({'status':'HOLD_WS_PREPARATION_OR_IO_NO_RETRY','raw_market_values_output':0,'economic_values_output':0,'derived_economic_hashes_output':0,'real_orders':0}));raise SystemExit(1) from None

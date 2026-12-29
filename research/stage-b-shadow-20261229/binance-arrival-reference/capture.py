"""One bounded arrival-ordered reference observation; absolute clock remains HOLD."""
import os,sys,time,ssl,signal,json,hashlib,stat,urllib.request,tempfile
from decimal import Decimal,InvalidOperation
from pathlib import Path
import websocket
R=Path('/home/northstarlab/df-fr-binance-arrival-reference-20261229-private')
URL='wss://data-stream.binance.vision:443/ws/solusdt@kline_1m'
PROTOCOL_SHA='78c8e632c75059bc035f6656cd5ef27cba20fb2d26a25ebbb88bc8892a0178d9'
SCOPE='ARRIVAL_ORDER_REFERENCE_ONLY'
VERSION='1.9.2';MAX_SECONDS=210;MAX_CLOSED=3
ACCOUNTS=[['cash-fixed-v1','0'],['quarter-fixed-v1','1/4']]
ERRORS=('MESSAGE_TYPE_LENGTH','JSON_INVALID','EVENT_TYPE_OR_SCHEMA','SYMBOL','KLINE_SCHEMA','INTERVAL','CLOSED_FLAG','TIMESTAMP_TYPE','MINUTE_ALIGNMENT_DURATION','SOURCE_EVENT_BEFORE_OPEN','SOURCE_CLOSED_EVENT_BEFORE_END','OHLCV_FIELD','OHLCV_DECIMAL','OHLCV_RELATION','SOURCE_BAR_SEQUENCE','SOURCE_EVENT_SEQUENCE','MONOTONIC_SEQUENCE','DECISION_ORDER','PRIVATE_IO','LOCAL_READBACK','LOCAL_PREPARATION')
class ContractError(ValueError):
 def __init__(self,c):
  self.code=c if c in ERRORS else 'LOCAL_PREPARATION';super().__init__(self.code)
def need(x,c='LOCAL_PREPARATION'):
 if not x:raise ContractError(c)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def fsync_dir(p):
 fd=os.open(str(p),os.O_RDONLY|os.O_DIRECTORY)
 try:os.fsync(fd)
 finally:os.close(fd)
def exclusive(p,v):
 with p.open('x') as f:json.dump(v,f,sort_keys=True,allow_nan=False);f.write('\n');f.flush();os.fsync(f.fileno())
 fsync_dir(p.parent)
 need(stat.S_IMODE(p.stat().st_mode)==0o600,'PRIVATE_IO')
def safe_json(t):
 need(type(t) is str and 0<len(t)<=65536,'MESSAGE_TYPE_LENGTH')
 def pairs(xs):
  d=dict(xs);need(len(xs)==len(d),'JSON_INVALID');return d
 try:return json.loads(t,object_pairs_hook=pairs,parse_constant=lambda _:(_ for _ in ()).throw(ContractError('JSON_INVALID')))
 except ContractError:raise
 except (ValueError,TypeError,RecursionError):raise ContractError('JSON_INVALID') from None
def validate(wire,rx_wall,rx_mono,connected_wall,connected_mono,index,lock_wall):
 o=safe_json(wire)
 need(type(o) is dict and o.get('e')=='kline','EVENT_TYPE_OR_SCHEMA');need(o.get('s')=='SOLUSDT','SYMBOL')
 k=o.get('k');need(type(k) is dict,'KLINE_SCHEMA');need(k.get('s')=='SOLUSDT','SYMBOL');need(k.get('i')=='1m','INTERVAL');need(type(k.get('x')) is bool,'CLOSED_FLAG')
 start,end,event=k.get('t'),k.get('T'),o.get('E')
 need(all(type(t) is int for t in (start,end,event,rx_wall,rx_mono,connected_wall,connected_mono,lock_wall)),'TIMESTAMP_TYPE')
 need(start%60000==0 and end-start==59999,'MINUTE_ALIGNMENT_DURATION')
 need(start<=event,'SOURCE_EVENT_BEFORE_OPEN')
 need(rx_mono>connected_mono,'MONOTONIC_SEQUENCE')
 rx_ms=rx_wall//1000000;cn_ms=connected_wall//1000000;lk_ms=lock_wall//1000000
 # Previous strict raw cross-clock comparison is measured separately, never
 # granted as eligibility. No cross-domain offset or tolerance is applied.
 raw_strict=(event<=rx_ms)
 if not k['x']:return None,raw_strict
 need(event>=end,'SOURCE_CLOSED_EVENT_BEFORE_END')
 raw_strict=bool(raw_strict and start>lk_ms and end+1>cn_ms and rx_ms>=end+1 and rx_ms-(end+1)<=15000 and rx_ms>=cn_ms)
 val={}
 for q in ('o','h','l','c','v','q'):
  s=k.get(q);need(type(s) is str and 1<=len(s)<=64,'OHLCV_FIELD')
  try:d=Decimal(s)
  except (InvalidOperation,ValueError):raise ContractError('OHLCV_DECIMAL') from None
  need(d.is_finite() and d>=0,'OHLCV_DECIMAL');val[q]=d
 need(0<val['l']<=min(val['o'],val['c'])<=max(val['o'],val['c'])<=val['h'],'OHLCV_RELATION')
 return {'record_index':index,'received_wall_ns':rx_wall,'received_mono_ns':rx_mono,'connected_wall_ns':connected_wall,'connected_mono_ns':connected_mono,'event_ms':event,'open_ms':start,'close_inclusive_ms':end,'end_exclusive_ms':end+1,'payload':o,'wire_text':wire,'raw_cross_clock_strict_diagnostic_pass':raw_strict},raw_strict
def contiguous(prior,v):
 need(v['open_ms']==prior['open_ms']+60000 and v['record_index']==prior['record_index']+1,'SOURCE_BAR_SEQUENCE')
 need(v['event_ms']>prior['event_ms'],'SOURCE_EVENT_SEQUENCE')
 need(v['received_mono_ns']>prior['received_mono_ns'],'MONOTONIC_SEQUENCE')
def fixed_decision(path,m1):
 # No source price/value enters this function.
 d=time.monotonic_ns();need(d>m1,'DECISION_ORDER')
 decision={'schema':'DF-FR.ARRIVAL.REFERENCE.FIXED_TARGET.DECISION.v1','scope':SCOPE,'first_closed_received_mono_ns':m1,'decision_mono_ns':d,'targets':ACCOUNTS,'decision_rule':'PRELOCKED_FIXED_NOT_PRICE_DEPENDENT','real_orders':0,'virtual_fills':False}
 exclusive(path/'decision.private.json',decision)
 # Post-fsync timestamp is witnessed in a second exclusive receipt.
 committed=time.monotonic_ns();need(committed>d,'DECISION_ORDER')
 marker={'schema':'DF-FR.ARRIVAL.REFERENCE.FIXED_TARGET.COMMIT.v1','decision_committed_mono_ns':committed,'decision_mono_ns':d,'first_closed_received_mono_ns':m1}
 exclusive(path/'decision-commit.private.json',marker)
 need(time.monotonic_ns()>committed,'DECISION_ORDER')
 return decision,marker
def check_order(rows,decision,marker):
 need(len(rows)==3,'DECISION_ORDER')
 m1,m2,m3=[r['received_mono_ns'] for r in rows]
 d=decision['decision_mono_ns'];c=marker['decision_committed_mono_ns']
 need(m1<d<c<m2<m3 and decision['first_closed_received_mono_ns']==m1 and marker['first_closed_received_mono_ns']==m1 and marker['decision_mono_ns']==d,'DECISION_ORDER')
 need(decision=={'schema':'DF-FR.ARRIVAL.REFERENCE.FIXED_TARGET.DECISION.v1','scope':SCOPE,'first_closed_received_mono_ns':m1,'decision_mono_ns':d,'targets':ACCOUNTS,'decision_rule':'PRELOCKED_FIXED_NOT_PRICE_DEPENDENT','real_orders':0,'virtual_fills':False},'DECISION_ORDER')
 need(marker=={'schema':'DF-FR.ARRIVAL.REFERENCE.FIXED_TARGET.COMMIT.v1','decision_committed_mono_ns':c,'decision_mono_ns':d,'first_closed_received_mono_ns':m1},'DECISION_ORDER')
 contiguous(rows[0],rows[1]);contiguous(rows[1],rows[2])
def controls():
 t=1_700_000_040_000;need(t%60000==0)
 # Intentionally source E ahead of local wall: old strict diagnostic false,
 # arrival-only reference passes source-domain and local monotonic contracts.
 p={'e':'kline','E':t+60000,'s':'SOLUSDT','k':{'t':t,'T':t+59999,'s':'SOLUSDT','i':'1m','x':True,'o':'1','h':'2','l':'1','c':'2','v':'5','q':'6'}}
 f=lambda z:json.dumps(z,separators=(',',':'))
 wall=(t+50000)*1000000;cn=(t+10000)*1000000;lk=(t-1000)*1000000
 n=0
 a,raw=validate(f(p),wall,200,cn,100,1,lk);need(a and not raw);n+=1
 z=json.loads(f(p));z['k']['x']=False;r,_=validate(f(z),wall,201,cn,100,1,lk);need(r is None);n+=1
 for case,code in [('symbol','SYMBOL'),('interval','INTERVAL'),('duration','MINUTE_ALIGNMENT_DURATION'),('sourceevent','SOURCE_CLOSED_EVENT_BEFORE_END'),('eventbeforeopen','SOURCE_EVENT_BEFORE_OPEN'),('ohlc','OHLCV_RELATION'),('mono','MONOTONIC_SEQUENCE'),('type','TIMESTAMP_TYPE')]:
  z=json.loads(f(p));mono=200
  if case=='symbol':z['s']='OTHER'
  if case=='interval':z['k']['i']='5m'
  if case=='duration':z['k']['T']-=1
  if case=='sourceevent':z['E']=t+1
  if case=='eventbeforeopen':z['E']=t-1
  if case=='ohlc':z['k']['l']='3'
  if case=='mono':mono=90
  if case=='type':z['k']['T']=False
  try:validate(f(z),wall,mono,cn,100,1,lk)
  except ContractError as e:need(e.code==code);n+=1
  else:raise ValueError('CONTROL')
 rows=[a]
 for j,mono in [(1,500),(2,900)]:
  z=json.loads(f(p));z['E']+=60000*j;z['k']['t']+=60000*j;z['k']['T']+=60000*j
  r,_=validate(f(z),wall+60000000000*j,mono,cn,100,j+1,lk);contiguous(rows[-1],r);rows.append(r);n+=1
 d={'schema':'DF-FR.ARRIVAL.REFERENCE.FIXED_TARGET.DECISION.v1','scope':SCOPE,'first_closed_received_mono_ns':200,'decision_mono_ns':300,'targets':ACCOUNTS,'decision_rule':'PRELOCKED_FIXED_NOT_PRICE_DEPENDENT','real_orders':0,'virtual_fills':False}
 c={'schema':'DF-FR.ARRIVAL.REFERENCE.FIXED_TARGET.COMMIT.v1','decision_committed_mono_ns':400,'decision_mono_ns':300,'first_closed_received_mono_ns':200}
 check_order(rows,d,c);n+=1
 for bad,cde in [([{**rows[0]},rows[0],rows[2]],'DECISION_ORDER'),(rows,'DECISION_ORDER')]:
  try:check_order(bad,d,{**c,'decision_committed_mono_ns':600})
  except ContractError as e:need(e.code==cde);n+=1
  else:raise ValueError('CONTROL')
 # Actual local exclusive write/fsync/readback on synthetic timestamps only.
 with tempfile.TemporaryDirectory(dir=R,prefix='synthetic-private-') as tmp:
  m1=time.monotonic_ns()-1000000
  td,tc=fixed_decision(Path(tmp),m1)
  need(json.loads((Path(tmp)/'decision.private.json').read_bytes())==td and json.loads((Path(tmp)/'decision-commit.private.json').read_bytes())==tc and m1<td['decision_mono_ns']<tc['decision_committed_mono_ns']);n+=1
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
 need(sha(R/'protocol.json')==PROTOCOL_SHA)
 synthetic=controls()
 if mode=='controls':
  result={'status':'PASS_SYNTHETIC_ARRIVAL_REFERENCE_ONLY','checks':synthetic,'market_connections':0,'raw_values_output':0,'absolute_cross_clock_qualification':'HOLD'}
  exclusive(R/'capture-synthetic-technical-receipt.json',result);print(json.dumps(result,sort_keys=True));return
 need(mode=='capture' and not urllib.request.getproxies() and websocket.__version__==VERSION)
 # Reference lock check is completed by fixed peer prelock contract.
 lock=R/'lock.json';need(lock.is_file() and not lock.is_symlink())
 zl=json.loads(lock.read_bytes());need(zl=={'protocol_sha256':PROTOCOL_SHA,'code_sha256':'60c58c4607b8507f7829ef89377fe620d8f2ba463d6f8409f38d94136c1f5720','locked_ms':1798542418780})
 need(sha(R/'reference.py')==zl['code_sha256'])
 reference_wall=zl['locked_ms']*1000000
 start_wall=time.time_ns();start_mono=time.monotonic_ns()
 exclusive(R/'capture-lock.json',{'schema':'DF-FR.ARRIVAL.REFERENCE.CAPTURE.LOCK.v1','capture_code_sha256':sha(Path(__file__)),'protocol_sha256':PROTOCOL_SHA,'reference_lock_sha256':sha(lock),'locked_wall_ns':start_wall,'locked_mono_ns':start_mono,'absolute_cross_clock_qualification':'HOLD'})
 dest=R/'closed.private.jsonl';out=R/'capture-technical-receipt.json'
 counts={'received_messages':0,'validated_frames':0,'closed_flag_frames':0,'unclosed_flag_frames':0,'raw_cross_clock_fail_frames':0}
 receipt={'scope':SCOPE,'status':'HOLD_ARRIVAL_NOT_COMPLETE','failure_category':'NONE','last_stage':'BEFORE_CONNECT','connection_attempts':0,'connected':False,'closed_records':0,'counts':counts,'decision_persisted':False,'decision_order_verified':False,'source_intra_clock_verified':False,'monotonic_arrival_order_verified':False,'local_private_readback_verified':False,'absolute_cross_clock_qualification':'HOLD','source_delay_qualification':'UNKNOWN','raw_cross_clock_strict_all_observed_frames':None,'formal_qualification':'NOT_EVALUATED','synthetic_checks':synthetic,'raw_market_values_output':0,'economic_values_output':0,'derived_economic_hashes_output':0,'credentials_used':False,'real_orders':0,'new_paid_cost':0,'virtual_fills':False}
 ws=None;rows=[];decision=marker=None;websocket.enableTrace(False)
 with dest.open('x',encoding='utf8') as f:
  need(stat.S_IMODE(dest.stat().st_mode)==0o600,'PRIVATE_IO');fsync_dir(R)
  deadline=time.monotonic()+MAX_SECONDS
  signal.signal(signal.SIGALRM,alarm);signal.setitimer(signal.ITIMER_REAL,MAX_SECONDS)
  try:
   receipt['connection_attempts']=1;receipt['last_stage']='CONNECT'
   ws=websocket.create_connection(URL,timeout=10,redirect_limit=0,sslopt={'cert_reqs':ssl.CERT_REQUIRED,'check_hostname':True})
   need(ws.connected and ws.getstatus()==101)
   connected_mono=time.monotonic_ns();connected_wall=time.time_ns()
   need(connected_mono>start_mono,'MONOTONIC_SEQUENCE');receipt['connected']=True;last_mono=connected_mono
   while len(rows)<MAX_CLOSED:
    remaining=deadline-time.monotonic()
    if remaining<=0:raise Deadline()
    receipt['last_stage']='RECEIVE';ws.settimeout(remaining)
    wire=ws.recv();rx_mono=time.monotonic_ns();rx_wall=time.time_ns();counts['received_messages']+=1
    if time.monotonic()>deadline:raise Deadline()
    need(rx_mono>last_mono,'MONOTONIC_SEQUENCE');last_mono=rx_mono
    receipt['last_stage']='VALIDATE'
    v,raw=validate(wire,rx_wall,rx_mono,connected_wall,connected_mono,len(rows)+1,reference_wall)
    counts['validated_frames']+=1
    if not raw:counts['raw_cross_clock_fail_frames']+=1
    if v is None:counts['unclosed_flag_frames']+=1;continue
    counts['closed_flag_frames']+=1
    if rows:contiguous(rows[-1],v)
    if rows:need(marker is not None and v['received_mono_ns']>marker['decision_committed_mono_ns'],'DECISION_ORDER')
    receipt['last_stage']='PRIVATE_PERSIST'
    try:f.write(json.dumps(v,sort_keys=True,allow_nan=False)+'\n');f.flush();os.fsync(f.fileno())
    except OSError:raise ContractError('PRIVATE_IO') from None
    rows.append(v);receipt['closed_records']=len(rows)
    if len(rows)==1:
     receipt['last_stage']='FIXED_DECISION_PERSIST'
     decision,marker=fixed_decision(R,v['received_mono_ns']);receipt['decision_persisted']=True
   check_order(rows,decision,marker)
   receipt.update(status='PASS_LOCAL_THREE_ARRIVAL_ORDERED_CLOSED_REFERENCE_ONLY',decision_order_verified=True,source_intra_clock_verified=True,monotonic_arrival_order_verified=True,last_stage='CAPTURE_DONE')
  except Deadline:receipt.update(status='HOLD_ARRIVAL_DEADLINE_NO_RETRY',failure_category='DEADLINE')
  except ContractError as e:receipt.update(status='HOLD_ARRIVAL_CONTRACT_NO_RETRY',failure_category=e.code)
  except websocket.WebSocketBadStatusException as e:
   receipt.update(status='HOLD_ARRIVAL_HTTP_REJECTION_NO_RETRY',failure_category='WS_HTTP_REJECTED')
   if type(e.status_code) is int:receipt['http_status']=e.status_code
  except Exception as e:receipt.update(status='HOLD_ARRIVAL_NETWORK_OR_RUNTIME_NO_RETRY',failure_category=network_class(e))
  finally:
   signal.setitimer(signal.ITIMER_REAL,0)
   if ws is not None:ws.shutdown()
 if counts['received_messages']>0 and counts['validated_frames']==counts['received_messages']:receipt['raw_cross_clock_strict_all_observed_frames']=counts['raw_cross_clock_fail_frames']==0
 if receipt['status']=='PASS_LOCAL_THREE_ARRIVAL_ORDERED_CLOSED_REFERENCE_ONLY':
  try:
   local=[json.loads(x) for x in dest.read_text().splitlines()]
   need(local==rows and len(local)==3 and stat.S_IMODE(dest.stat().st_mode)==0o600,'LOCAL_READBACK')
   for q in local:
    v,_=validate(q['wire_text'],q['received_wall_ns'],q['received_mono_ns'],q['connected_wall_ns'],q['connected_mono_ns'],q['record_index'],reference_wall)
    need(v==q,'LOCAL_READBACK')
   ld=json.loads((R/'decision.private.json').read_bytes());lc=json.loads((R/'decision-commit.private.json').read_bytes())
   need(ld==decision and lc==marker,'LOCAL_READBACK');check_order(local,ld,lc)
   receipt['local_private_readback_verified']=True
  except Exception:receipt.update(status='HOLD_ARRIVAL_LOCAL_READBACK_NO_RETRY',failure_category='LOCAL_READBACK')
 exclusive(out,receipt);print(json.dumps(receipt,sort_keys=True))
if __name__=='__main__':
 try:main(sys.argv[1])
 except Exception:
  print(json.dumps({'status':'HOLD_ARRIVAL_PREPARATION_OR_IO_NO_RETRY','raw_market_values_output':0,'economic_values_output':0,'derived_economic_hashes_output':0,'real_orders':0}));raise SystemExit(1) from None

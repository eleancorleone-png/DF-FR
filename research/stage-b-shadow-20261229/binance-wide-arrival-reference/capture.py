"""One bounded, 12-candidate arrival-reference program; absolute clock HOLD."""
import os,sys,time,ssl,signal,json,hashlib,stat,urllib.request,tempfile
from decimal import Decimal,InvalidOperation
from pathlib import Path
import websocket
R=Path('/home/northstarlab/df-fr-binance-wide-arrival-reference-20261229-private')
URL='wss://data-stream.binance.vision:443/ws/solusdt@kline_1m'
PROTOCOL_SHA='eb7df5f0d37364765b1f25cfa09ed93c30287efe358c5da323ceb6f1c92e3c94'
REF_SHA='83506d51eaa54893d2c9f15c48743a3c97d294cc33cbb8135eb61e4121300ba8'
REF_LOCK_MS=1798543007843
SEED=Path('/home/northstarlab/df-fr-wide-shadow-seeds-20261229-private/candidate-seeds.json')
SEED_SHA='029cc1099e93a69741486885f02f0e3258c87ff64c81d7ec5548dd793634c902'
SCOPE='ARRIVAL_WIDE_REFERENCE_ONLY'
VERSION='1.9.2';MAX_SECONDS=900;MAX_CLOSED=12
DECISION_INDEXES=tuple(range(6,11))
ERRORS=('MESSAGE_TYPE_LENGTH','JSON_INVALID','EVENT_TYPE_OR_SCHEMA','SYMBOL','KLINE_SCHEMA','INTERVAL','CLOSED_FLAG','TIMESTAMP_TYPE','MINUTE_ALIGNMENT_DURATION','SOURCE_EVENT_BEFORE_OPEN','SOURCE_CLOSED_EVENT_BEFORE_END','OHLCV_FIELD','OHLCV_DECIMAL','OHLCV_RELATION','SOURCE_BAR_SEQUENCE','SOURCE_EVENT_SEQUENCE','MONOTONIC_SEQUENCE','DECISION_ORDER','SIGNAL_TARGET_CONTRACT','PRIVATE_IO','LOCAL_READBACK','LOCAL_PREPARATION')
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

def seed_ids():
 need(sha(SEED)==SEED_SHA,'SIGNAL_TARGET_CONTRACT')
 o=json.loads(SEED.read_bytes());rs=o.get('rows')
 need(type(rs) is list and len(rs)==12 and [x['label'] for x in rs[:2]]==['cash','long'],'SIGNAL_TARGET_CONTRACT')
 ids=[x['native_candidate_id'] for x in rs]
 need(len(set(ids))==12 and all(type(x) is str and len(x)==64 for x in ids),'SIGNAL_TARGET_CONTRACT')
 return ids
def checked_targets(ts,ids):
 need(type(ts) is list and len(ts)==12,'SIGNAL_TARGET_CONTRACT')
 need(all(type(x) is dict and set(x)=={'candidate_id','target'} and x['target'] in ('0','1/4') for x in ts),'SIGNAL_TARGET_CONTRACT')
 need([x['candidate_id'] for x in ts]==ids and ts[0]['target']=='0' and ts[1]['target']=='1/4','SIGNAL_TARGET_CONTRACT')
 return ts
def decision_paths(path,i):
 need(i in DECISION_INDEXES,'DECISION_ORDER')
 return path/f'decision-{i:02}.private.json',path/f'decision-{i:02}-commit.private.json'
def fixed_decision(path,rows,signal,ids):
 i=len(rows);m=rows[-1]['received_mono_ns'];dp,cp=decision_paths(path,i)
 # Signal sees exactly the already received prefix. No later marks or economic score.
 try:ts=checked_targets(signal(rows),ids)
 except Exception:raise ContractError('SIGNAL_TARGET_CONTRACT') from None
 d=time.monotonic_ns();need(d>m,'DECISION_ORDER')
 dec={'schema':'DF-FR.ARRIVAL.WIDE.TARGET.DECISION.v1','scope':SCOPE,'after_record_index':i,'prior_receive_mono_ns':m,'decisions':ts,'decision_mono_ns':d,'real_orders':0,'virtual_fills':False}
 exclusive(dp,dec)
 committed=time.monotonic_ns();need(committed>d,'DECISION_ORDER')
 marker={'schema':'DF-FR.ARRIVAL.WIDE.TARGET.COMMIT.v1','after_record_index':i,'prior_receive_mono_ns':m,'decision_mono_ns':d,'decision_committed_mono_ns':committed}
 exclusive(cp,marker);need(time.monotonic_ns()>committed,'DECISION_ORDER')
 return dec,marker
def check_order(rows,decisions,markers,signal,ids):
 need(len(rows)==MAX_CLOSED and len(decisions)==len(markers)==len(DECISION_INDEXES),'DECISION_ORDER')
 for a,b in zip(rows,rows[1:]):contiguous(a,b)
 for i,d,c in zip(DECISION_INDEXES,decisions,markers):
  m=rows[i-1]['received_mono_ns'];n=rows[i]['received_mono_ns']
  need(set(d)=={'schema','scope','after_record_index','prior_receive_mono_ns','decisions','decision_mono_ns','real_orders','virtual_fills'},'DECISION_ORDER')
  need(d['schema']=='DF-FR.ARRIVAL.WIDE.TARGET.DECISION.v1' and d['scope']==SCOPE and d['after_record_index']==i and d['prior_receive_mono_ns']==m and d['real_orders']==0 and d['virtual_fills'] is False,'DECISION_ORDER')
  need(set(c)=={'schema','after_record_index','prior_receive_mono_ns','decision_mono_ns','decision_committed_mono_ns'},'DECISION_ORDER')
  need(c['schema']=='DF-FR.ARRIVAL.WIDE.TARGET.COMMIT.v1' and c['after_record_index']==i and c['prior_receive_mono_ns']==m and c['decision_mono_ns']==d['decision_mono_ns'],'DECISION_ORDER')
  need(m<d['decision_mono_ns']<c['decision_committed_mono_ns']<n,'DECISION_ORDER')
  try:need(d['decisions']==checked_targets(signal(rows[:i]),ids),'SIGNAL_TARGET_CONTRACT')
  except Exception:raise ContractError('SIGNAL_TARGET_CONTRACT') from None
def progress(receipt,reference_status='PENDING_UNTIL_COMPLETE'):
 # Fixed public-safe per-process technical state projection; no timestamps, values, targets or paths.
 state={k:receipt[k] for k in ('scope','status','connection_attempts','connected','closed_records','decision_records','absolute_cross_clock_qualification','source_delay_qualification','formal_qualification','real_orders','virtual_fills','raw_market_values_output','economic_values_output','derived_economic_hashes_output')}
 need(reference_status in ('PENDING_UNTIL_COMPLETE','NOT_RUN_CAPTURE_HOLD','PASS_LOCAL_WIDE_ARRIVAL_REFERENCE_ONLY_ABSOLUTE_CLOCK_HOLD','HOLD_LOCAL_WIDE_REFERENCE'))
 state['reference_calculation_status']=reference_status
 tmp=R/'run-state-technical.json.tmp'
 exclusive(tmp,state);os.replace(tmp,R/'run-state-technical.json');fsync_dir(R)
def controls(ids):
 t=1_700_000_040_000;need(t%60000==0)
 p={'e':'kline','E':t+60000,'s':'SOLUSDT','k':{'t':t,'T':t+59999,'s':'SOLUSDT','i':'1m','x':True,'o':'1','h':'2','l':'1','c':'2','v':'5','q':'6'}}
 f=lambda z:json.dumps(z,separators=(',',':'))
 wall=(t+50000)*1000000;cn=(t+10000)*1000000;lk=(t-1000)*1000000
 n=0
 a,raw=validate(f(p),wall,200,cn,100,1,lk);need(a and not raw);n+=1
 for case,code in [('symbol','SYMBOL'),('interval','INTERVAL'),('duration','MINUTE_ALIGNMENT_DURATION'),('sourceevent','SOURCE_CLOSED_EVENT_BEFORE_END'),('ohlc','OHLCV_RELATION'),('mono','MONOTONIC_SEQUENCE')]:
  z=json.loads(f(p));mono=200
  if case=='symbol':z['s']='OTHER'
  if case=='interval':z['k']['i']='5m'
  if case=='duration':z['k']['T']-=1
  if case=='sourceevent':z['E']=t+1
  if case=='ohlc':z['k']['l']='3'
  if case=='mono':mono=90
  try:validate(f(z),wall,mono,cn,100,1,lk)
  except ContractError as e:need(e.code==code);n+=1
  else:raise ValueError('CONTROL')
 def signal_stub(rows):
  need(len(rows) in DECISION_INDEXES)
  return [{'candidate_id':id,'target':'1/4' if j%2 else '0'} for j,id in enumerate(ids)]
 rows=[];ds=[];cs=[];conmono=time.monotonic_ns()
 with tempfile.TemporaryDirectory(dir=R,prefix='synthetic-wide-private-') as tmp:
  for j in range(MAX_CLOSED):
   z=json.loads(f(p));z['E']+=60000*j;z['k']['t']+=60000*j;z['k']['T']+=60000*j
   v,_=validate(f(z),wall+60000000000*j,time.monotonic_ns(),cn,conmono,j+1,lk)
   if rows:contiguous(rows[-1],v)
   rows.append(v)
   if len(rows) in DECISION_INDEXES:
    d,c=fixed_decision(Path(tmp),rows,signal_stub,ids)
    dp,cp=decision_paths(Path(tmp),len(rows))
    need(json.loads(dp.read_bytes())==d and json.loads(cp.read_bytes())==c);n+=1;ds.append(d);cs.append(c)
  check_order(rows,ds,cs,signal_stub,ids);n+=1
  # Reject wrong target, candidate order, late commit, gaps and omitted decision.
  for bad in ('wrong_target','wrong_id','cash_wrong','late_commit','gap','missing'):
   dd=json.loads(json.dumps(ds));cc=json.loads(json.dumps(cs));rr=json.loads(json.dumps(rows))
   if bad=='wrong_target':dd[0]['decisions'][2]['target']='1'
   elif bad=='wrong_id':dd[0]['decisions'][2]['candidate_id']='unknown'
   elif bad=='cash_wrong':dd[0]['decisions'][0]['target']='1/4'
   elif bad=='late_commit':cc[0]['decision_committed_mono_ns']=rr[6]['received_mono_ns']
   elif bad=='gap':rr[7]['open_ms']+=60000
   elif bad=='missing':dd.pop()
   try:check_order(rr,dd,cc,signal_stub,ids)
   except ContractError:n+=1
   else:raise ValueError('CONTROL')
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
 need(sha(R/'protocol.json')==PROTOCOL_SHA);ids=seed_ids();synthetic=controls(ids)
 if mode=='controls':
  result={'status':'PASS_SYNTHETIC_WIDE_ARRIVAL_REFERENCE_ONLY','checks':synthetic,'candidates':len(ids),'market_connections':0,'raw_values_output':0,'absolute_cross_clock_qualification':'HOLD'}
  exclusive(R/'capture-synthetic-technical-receipt.json',result);print(json.dumps(result,sort_keys=True));return
 need(mode=='capture' and not urllib.request.getproxies() and websocket.__version__==VERSION)
 lock=R/'lock.json';need(lock.is_file() and not lock.is_symlink())
 zl=json.loads(lock.read_bytes());need(zl=={'protocol_sha256':PROTOCOL_SHA,'code_sha256':REF_SHA,'locked_ms':REF_LOCK_MS})
 need(sha(R/'reference.py')==REF_SHA)
 import reference
 need(Path(reference.__file__).resolve()==(R/'reference.py').resolve() and sha(Path(reference.__file__))==REF_SHA)
 # Pin seed/library contract before acquisition. Routine never sees real market values here.
 need([r['native_candidate_id'] for r in reference.seed_rows()]==ids,'SIGNAL_TARGET_CONTRACT')
 reference_wall=REF_LOCK_MS*1000000
 start_wall=time.time_ns();start_mono=time.monotonic_ns()
 exclusive(R/'capture-lock.json',{'schema':'DF-FR.ARRIVAL.WIDE.REFERENCE.CAPTURE.LOCK.v1','capture_code_sha256':sha(Path(__file__)),'protocol_sha256':PROTOCOL_SHA,'reference_lock_sha256':sha(lock),'seed_sha256':SEED_SHA,'locked_wall_ns':start_wall,'locked_mono_ns':start_mono,'absolute_cross_clock_qualification':'HOLD'})
 dest=R/'closed.private.jsonl';out=R/'capture-technical-receipt.json'
 counts={'received_messages':0,'validated_frames':0,'closed_flag_frames':0,'unclosed_flag_frames':0,'raw_cross_clock_fail_frames':0}
 receipt={'scope':SCOPE,'status':'RUNNING_ARRIVAL_WIDE_REFERENCE','failure_category':'NONE','last_stage':'BEFORE_CONNECT','connection_attempts':0,'connected':False,'closed_records':0,'decision_records':0,'candidates':12,'counts':counts,'decision_persisted':False,'decision_order_verified':False,'source_intra_clock_verified':False,'monotonic_arrival_order_verified':False,'local_private_readback_verified':False,'absolute_cross_clock_qualification':'HOLD','source_delay_qualification':'UNKNOWN','raw_cross_clock_strict_all_observed_frames':None,'formal_qualification':'NOT_EVALUATED','synthetic_checks':synthetic,'raw_market_values_output':0,'economic_values_output':0,'derived_economic_hashes_output':0,'credentials_used':False,'real_orders':0,'new_paid_cost':0,'virtual_fills':False}
 progress(receipt)
 ws=None;rows=[];ds=[];cs=[];websocket.enableTrace(False)
 with dest.open('x',encoding='utf8') as f:
  need(stat.S_IMODE(dest.stat().st_mode)==0o600,'PRIVATE_IO');fsync_dir(R)
  deadline=time.monotonic()+MAX_SECONDS
  signal.signal(signal.SIGALRM,alarm);signal.setitimer(signal.ITIMER_REAL,MAX_SECONDS)
  try:
   receipt['connection_attempts']=1;receipt['last_stage']='CONNECT';progress(receipt)
   ws=websocket.create_connection(URL,timeout=10,redirect_limit=0,sslopt={'cert_reqs':ssl.CERT_REQUIRED,'check_hostname':True})
   need(ws.connected and ws.getstatus()==101)
   connected_mono=time.monotonic_ns();connected_wall=time.time_ns()
   need(connected_mono>start_mono,'MONOTONIC_SEQUENCE');receipt['connected']=True;last_mono=connected_mono;progress(receipt)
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
    if len(rows) in DECISION_INDEXES:need(cs and cs[-1]['after_record_index']==len(rows) and v['received_mono_ns']>cs[-1]['decision_committed_mono_ns'],'DECISION_ORDER')
    receipt['last_stage']='PRIVATE_PERSIST'
    try:f.write(json.dumps(v,sort_keys=True,allow_nan=False)+'\n');f.flush();os.fsync(f.fileno())
    except OSError:raise ContractError('PRIVATE_IO') from None
    rows.append(v);receipt['closed_records']=len(rows)
    if len(rows) in DECISION_INDEXES:
     receipt['last_stage']='FIXED_SEED_DECISION_PERSIST'
     d,c=fixed_decision(R,rows,reference.signal_targets,ids);ds.append(d);cs.append(c);receipt['decision_records']=len(ds)
    progress(receipt)
   check_order(rows,ds,cs,reference.signal_targets,ids)
   receipt.update(status='PASS_LOCAL_TWELVE_ARRIVAL_WIDE_REFERENCE_ONLY',decision_persisted=True,decision_order_verified=True,source_intra_clock_verified=True,monotonic_arrival_order_verified=True,last_stage='CAPTURE_DONE')
  except Deadline:receipt.update(status='HOLD_ARRIVAL_WIDE_DEADLINE_NO_RETRY',failure_category='DEADLINE')
  except ContractError as e:receipt.update(status='HOLD_ARRIVAL_WIDE_CONTRACT_NO_RETRY',failure_category=e.code)
  except websocket.WebSocketBadStatusException as e:
   receipt.update(status='HOLD_ARRIVAL_WIDE_HTTP_REJECTION_NO_RETRY',failure_category='WS_HTTP_REJECTED')
   if type(e.status_code) is int:receipt['http_status']=e.status_code
  except Exception as e:receipt.update(status='HOLD_ARRIVAL_WIDE_NETWORK_OR_RUNTIME_NO_RETRY',failure_category=network_class(e))
  finally:
   signal.setitimer(signal.ITIMER_REAL,0)
   if ws is not None:ws.shutdown()
 if counts['received_messages']>0 and counts['validated_frames']==counts['received_messages']:receipt['raw_cross_clock_strict_all_observed_frames']=counts['raw_cross_clock_fail_frames']==0
 if receipt['status']=='PASS_LOCAL_TWELVE_ARRIVAL_WIDE_REFERENCE_ONLY':
  try:
   local=[json.loads(x) for x in dest.read_text().splitlines()]
   need(local==rows and len(local)==MAX_CLOSED and stat.S_IMODE(dest.stat().st_mode)==0o600,'LOCAL_READBACK')
   for q in local:
    v,_=validate(q['wire_text'],q['received_wall_ns'],q['received_mono_ns'],q['connected_wall_ns'],q['connected_mono_ns'],q['record_index'],reference_wall)
    need(v==q,'LOCAL_READBACK')
   ld=[];lc=[]
   for i in DECISION_INDEXES:
    dp,cp=decision_paths(R,i)
    need(stat.S_IMODE(dp.stat().st_mode)==stat.S_IMODE(cp.stat().st_mode)==0o600,'LOCAL_READBACK')
    ld.append(json.loads(dp.read_bytes()));lc.append(json.loads(cp.read_bytes()))
   need(ld==ds and lc==cs,'LOCAL_READBACK');check_order(local,ld,lc,reference.signal_targets,ids)
   receipt['local_private_readback_verified']=True
  except Exception:receipt.update(status='HOLD_ARRIVAL_WIDE_LOCAL_READBACK_NO_RETRY',failure_category='LOCAL_READBACK')
 exclusive(out,receipt);progress(receipt);print(json.dumps(receipt,sort_keys=True))
 # Same isolated local process, no network. Only the prelocked reference path.
 if receipt['status']=='PASS_LOCAL_TWELVE_ARRIVAL_WIDE_REFERENCE_ONLY':
  try:
   result=reference.run_once();ref_status=result.get('status')
   need(ref_status in ('PASS_LOCAL_WIDE_ARRIVAL_REFERENCE_ONLY_ABSOLUTE_CLOCK_HOLD','HOLD_LOCAL_WIDE_REFERENCE'))
  except Exception:ref_status='HOLD_LOCAL_WIDE_REFERENCE'
  progress(receipt,ref_status)
 else:progress(receipt,'NOT_RUN_CAPTURE_HOLD')
if __name__=='__main__':
 try:main(sys.argv[1])
 except Exception:
  print(json.dumps({'status':'HOLD_ARRIVAL_WIDE_PREPARATION_OR_IO_NO_RETRY','raw_market_values_output':0,'economic_values_output':0,'derived_economic_hashes_output':0,'real_orders':0}));raise SystemExit(1) from None

"""One-shot, authorized offline-custody spot closed-bar qualification. No strategy or orders."""
import os,sys,time,ssl,signal,json,hashlib,stat,urllib.request
from decimal import Decimal
from pathlib import Path
import websocket
R=Path('/home/northstarlab/df-fr-binance-ws-qualification-20261229-private')
LOCK=Path('/home/northstarlab/df-fr-prospective-reference-weight-20261229-private')
LOCK_MS=1798541019535
REF_SHA='85336d8c3622a48767df9f6109701d3c2368049aa389008a1b52a248040e252b'
REF_CODE_SHA='a1d0b7c6dfb2b486386b2e9711227b7a57de7058f228a59922f023bda26ea6b2'
URL='wss://data-stream.binance.vision:443/ws/solusdt@kline_1m'
SCOPE='PUBLIC_ONLY_LOCAL_PROSPECTIVE_CLOSED_BAR_QUALIFICATION_NOT_EXECUTION'
VERSION='1.9.2';MAX_SECONDS=150;MAX_DELTA=15000
def need(x):
 if not x:raise ValueError('LOCAL_CONTRACT')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def now():return time.time_ns()//1000000
def exclusive(p,v):
 with p.open('x') as f:json.dump(v,f,sort_keys=True,allow_nan=False);f.write('\n');f.flush();os.fsync(f.fileno())
 need(stat.S_IMODE(p.stat().st_mode)==0o600)
def safe_json(t):
 need(type(t) is str and 0<len(t)<=65536)
 def pairs(xs):
  d=dict(xs);need(len(xs)==len(d));return d
 return json.loads(t,object_pairs_hook=pairs,parse_constant=lambda _:(_ for _ in ()).throw(ValueError('NONFINITE')))
def validate(wire,rx,connected):
 o=safe_json(wire)
 need(type(o) is dict and o.get('e')=='kline' and o.get('s')=='SOLUSDT')
 k=o['k'];need(type(k) is dict and k['s']=='SOLUSDT' and k['i']=='1m' and type(k['x']) is bool)
 start,end,event=k['t'],k['T'],o['E']
 need(all(type(t) is int for t in (start,end,event,rx,connected)) and start%60000==0 and end-start==59999 and start<=event and event<=rx)
 if not k['x']:return None
 if start<=LOCK_MS or end+1<=connected:return None
 need(event>=end and rx>=end+1 and rx-(end+1)<=MAX_DELTA and rx>=connected)
 val={}
 for q in ('o','h','l','c','v','q'):
  s=k[q];need(type(s) is str and 1<=len(s)<=64)
  d=Decimal(s);need(d.is_finite() and d>=0);val[q]=d
 need(0<val['l']<=min(val['o'],val['c'])<=max(val['o'],val['c'])<=val['h'])
 return {'received_ms':rx,'connected_ms':connected,'event_ms':event,'open_ms':start,'close_inclusive_ms':end,'end_exclusive_ms':end+1,'payload':o,'wire_text':wire}
def contiguous(prior,v):
 need(v['open_ms']==prior['open_ms']+60000 and prior['received_ms']<v['end_exclusive_ms'] and v['received_ms']>prior['received_ms'] and v['event_ms']>prior['event_ms'])
def controls():
 t=((LOCK_MS//60000)+1)*60000
 c=t-1;closed=t+60000
 p={'e':'kline','E':closed+1,'s':'SOLUSDT','k':{'t':t,'T':closed-1,'s':'SOLUSDT','i':'1m','x':True,'o':'1','h':'2','l':'1','c':'2','v':'5','q':'6'}}
 f=lambda z:json.dumps(z,separators=(',',':'))
 a=validate(f(p),closed+10,c);need(a and a['end_exclusive_ms']==closed)
 z=json.loads(f(p));z['k']['x']=False;need(validate(f(z),closed+10,c) is None)
 for q in ('symbol','duration','early_receive','late_receive','future_event','bad_ohlc'):
  z=json.loads(f(p));rx=closed+10
  if q=='symbol':z['s']='OTHER'
  if q=='duration':z['k']['T']-=1
  if q=='early_receive':rx=closed-1
  if q=='late_receive':rx=closed+15001
  if q=='future_event':z['E']=rx+1
  if q=='bad_ohlc':z['k']['l']='3'
  try:validate(f(z),rx,c)
  except ValueError:pass
  else:raise ValueError('CONTROL_UNEXPECTED')
 z=json.loads(f(p));z['E']+=60000;z['k']['t']+=60000;z['k']['T']+=60000
 b=validate(f(z),closed+60010,c);contiguous(a,b)
 try:contiguous(a,a)
 except ValueError:pass
 else:raise ValueError('CONTROL_DUPLICATE')
 return 10
class Deadline(Exception):pass
def alarm(*_):raise Deadline()
def main():
 os.umask(0o077);sys.dont_write_bytecode=True
 need(R.is_dir() and not R.is_symlink() and stat.S_IMODE(R.stat().st_mode)==0o700 and not urllib.request.getproxies())
 need(websocket.__version__==VERSION)
 need(sha(LOCK/'protocol.json')==REF_SHA and sha(LOCK/'reference.py')==REF_CODE_SHA)
 need(json.loads((LOCK/'lock.json').read_bytes())=={'code_sha256':REF_CODE_SHA,'locked_ms':LOCK_MS,'protocol_sha256':REF_SHA})
 synthetic=controls()
 p={'schema':'DF-FR.BINANCE.LOCAL.PUBLIC.WS.QUALIFICATION.v1','scope':SCOPE,'endpoint':URL,'symbol':'SOLUSDT','interval_seconds':60,'max_seconds':MAX_SECONDS,'max_closed_rows':2,'receive_delay_ms_max':MAX_DELTA,'reference_prelock_ms':LOCK_MS,'reference_protocol_sha256':REF_SHA,'source_code_sha256':sha(Path(__file__)),'client_version':VERSION,'operation':'single connection, raw subscription by URL, no reconnect or alternate host, no login or account, only postlock bars closed after connection','data_custody':'local private only; zero raw/derived economic values/hashes sent outside','real_orders':0,'decision_eligible':False,'formal_qualification':'NOT_EVALUATED'}
 exclusive(R/'capture-protocol.json',p)
 begin=now();need(begin>LOCK_MS)
 exclusive(R/'capture-lock.json',{'locked_ms':begin,'capture_protocol_sha256':sha(R/'capture-protocol.json'),'reference_prelock_ms':LOCK_MS})
 dest=R/'closed.private.jsonl';out=R/'capture-technical-receipt.json'
 receipt={'scope':SCOPE,'status':'HOLD_WS_NOT_COMPLETE','connection_attempts':0,'closed_records':0,'connected':False,'source_clock_verified':False,'closed_after_connect_verified':False,'strict_unique_contiguous_verified':False,'local_private_readback_verified':False,'synthetic_checks':synthetic,'raw_market_values_output':0,'economic_values_output':0,'derived_economic_hashes_output':0,'credentials_used':False,'real_orders':0,'new_paid_cost':0,'virtual_fills':False,'formal_qualification':'NOT_EVALUATED'}
 ws=None;rows=[]
 websocket.enableTrace(False)
 with dest.open('x',encoding='utf8') as f:
  need(stat.S_IMODE(dest.stat().st_mode)==0o600)
  deadline=time.monotonic()+MAX_SECONDS
  signal.signal(signal.SIGALRM,alarm);signal.setitimer(signal.ITIMER_REAL,MAX_SECONDS)
  try:
   receipt['connection_attempts']=1
   ws=websocket.create_connection(URL,timeout=10,redirect_limit=0,sslopt={'cert_reqs':ssl.CERT_REQUIRED,'check_hostname':True})
   need(ws.connected and ws.getstatus()==101)
   connected=now();receipt['connected']=True;need(connected>=begin)
   previous=None
   while len(rows)<2:
    remaining=deadline-time.monotonic()
    if remaining<=0:raise Deadline()
    ws.settimeout(remaining)
    wire=ws.recv();rx=now()
    need(time.monotonic()<=deadline)
    v=validate(wire,rx,connected)
    if v is None:continue
    if previous is not None:contiguous(previous,v)
    f.write(json.dumps(v,sort_keys=True,allow_nan=False)+'\n');f.flush();os.fsync(f.fileno())
    rows.append(v);previous=v;receipt['closed_records']=len(rows)
   receipt.update(status='PASS_LOCAL_TWO_PROSPECTIVE_CLOSED_BARS_ONLY',source_clock_verified=True,closed_after_connect_verified=True,strict_unique_contiguous_verified=True)
  except Deadline:receipt['status']='HOLD_WS_DEADLINE_NO_RETRY'
  except websocket.WebSocketBadStatusException as e:
   receipt['status']='HOLD_WS_HTTP_REJECTION_NO_RETRY'
   if type(e.status_code) is int:receipt['http_status']=e.status_code
  except Exception:
   receipt['status']='HOLD_WS_NETWORK_OR_CONTRACT_NO_RETRY'
  finally:
   signal.setitimer(signal.ITIMER_REAL,0)
   if ws is not None:ws.shutdown()
 if receipt['status']=='PASS_LOCAL_TWO_PROSPECTIVE_CLOSED_BARS_ONLY':
  try:
   local=[safe_json(x) for x in dest.read_text().splitlines()]
   need(local==rows and len(local)==2 and stat.S_IMODE(dest.stat().st_mode)==0o600)
   for q in local:need(validate(q['wire_text'],q['received_ms'],q['connected_ms'])==q)
   contiguous(*local);receipt['local_private_readback_verified']=True
  except Exception:receipt['status']='HOLD_WS_LOCAL_READBACK_NO_RETRY'
 exclusive(out,receipt);print(json.dumps(receipt,sort_keys=True))
if __name__=='__main__':
 try:main()
 except Exception:
  print(json.dumps({'status':'HOLD_WS_PREPARATION_OR_IO_NO_RETRY','raw_market_values_output':0,'economic_values_output':0,'derived_economic_hashes_output':0,'real_orders':0}));raise SystemExit(1) from None

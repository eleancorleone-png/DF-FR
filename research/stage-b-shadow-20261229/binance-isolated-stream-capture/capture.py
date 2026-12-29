"""Isolated capture only. Never qualifies data; no scores/orders or network retries."""
import os,sys,time,ssl,signal,json,hashlib,stat,urllib.request,importlib.util
from pathlib import Path
from decimal import Decimal,InvalidOperation
R=Path(__file__).resolve().parent
OLD=Path('/home/northstarlab/df-fr-binance-ws-diagnostic-r2-20261229-private/capture.py')
OLD_SHA='ac2e0b50ce87c6e1ad589e8452dcf79e852d6004020caa1d5367c3cb89bc5649'
SCOPE='QUARANTINED_CLOCK_UNCERTAIN'
def h(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def old():
 assert OLD.is_file() and not OLD.is_symlink() and h(OLD)==OLD_SHA
 s=importlib.util.spec_from_file_location('strict_original',OLD);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def structural(m,wire):
 o=m.safe_json(wire)
 m.need(type(o) is dict,'EVENT_SCHEMA');m.need(o.get('e')=='kline','EVENT_TYPE');m.need(o.get('s')=='SOLUSDT','SYMBOL')
 k=o.get('k');m.need(type(k) is dict,'KLINE_SCHEMA');m.need(k.get('s')=='SOLUSDT','KLINE_SYMBOL');m.need(k.get('i')=='1m','INTERVAL');m.need(type(k.get('x')) is bool,'CLOSED_FLAG')
 a,b,e=k.get('t'),k.get('T'),o.get('E')
 m.need(all(type(v) is int for v in (a,b,e)),'TIMESTAMP_TYPE')
 m.need(a%60000==0 and b-a==59999,'MINUTE_ALIGNMENT_DURATION');m.need(a<=e,'EVENT_BEFORE_OPEN')
 if k['x']:m.need(e>=b,'CLOSED_EVENT_BEFORE_END')
 val={}
 for q in ('o','h','l','c','v','q'):
  v=k.get(q);m.need(type(v) is str and 1<=len(v)<=64,'OHLCV_FIELD')
  try: z=Decimal(v)
  except (InvalidOperation,ValueError):raise m.ContractError('OHLCV_DECIMAL') from None
  m.need(z.is_finite() and z>=0,'OHLCV_DECIMAL');val[q]=z
 m.need(0<val['l']<=min(val['o'],val['c'])<=max(val['o'],val['c'])<=val['h'],'OHLCV_RELATION')
 return o
def newstate():return {'all_passed':True,'strict_qualified_closed':0,'previous_strict':None,'reject_counts':{}}
def observe(m,state,wire,wall,mono,connect_wall,connect_mono,prev_mono,seq,lock_ms):
 m.need(type(mono) is int and mono>connect_mono and mono>prev_mono,'RECEIVE_SEQUENCE')
 o=structural(m,wire);k=o['k']
 # Original validation function is never weakened; this diagnostic has no authority.
 try:
  v=m.validate(wire,wall,connect_wall,lock_ms=lock_ms)
  if v is not None:
   if state['previous_strict'] is not None:m.contiguous(state['previous_strict'],v)
   state['previous_strict']=v;state['strict_qualified_closed']+=1
 except m.ContractError as x:
  state['all_passed']=False
  state['reject_counts'][x.code]=state['reject_counts'].get(x.code,0)+1
  if x.code not in {'EVENT_AFTER_LOCAL_RECEIVE','LOCAL_RECEIVE_BEFORE_END','LOCAL_RECEIVE_LATE','LOCAL_RECEIVE_BEFORE_CONNECT','BAR_SEQUENCE','RECEIVE_SEQUENCE','EVENT_SEQUENCE'}:raise
 return {'schema':'df-fr/private-quarantine-observation/v1','scope':SCOPE,'decision_eligible':False,'formal_qualification':'NOT_EVALUATED','economic_scoring':False,'real_orders':0,'seq':seq,'received_wall_ms_unqualified':wall,'received_monotonic_ns':mono,'wire':wire} if k['x'] else None
def closed_pair(m,rows):
 if len(rows)!=2:return False
 p=[structural(m,r['wire']) for r in rows]
 return (all(x['k']['x'] for x in p) and p[1]['k']['t']==p[0]['k']['t']+60000 and p[1]['E']>p[0]['E'] and rows[1]['seq']>rows[0]['seq'] and rows[1]['received_monotonic_ns']>rows[0]['received_monotonic_ns'])
def exclusive(name,obj):
 p=R/name
 with p.open('x') as f:json.dump(obj,f,allow_nan=False,sort_keys=True);f.write('\n');f.flush();os.fsync(f.fileno())
 assert stat.S_IMODE(p.stat().st_mode)==0o600
def controls(m):
 n=0; t=180000;lock=120001;connect=170000
 def wire(t,e,x=True):
  return json.dumps({'e':'kline','E':e,'s':'SOLUSDT','k':{'t':t,'T':t+59999,'s':'SOLUSDT','i':'1m','x':x,'o':'1','h':'2','l':'1','c':'2','v':'5','q':'6'}})
 s=newstate();a=observe(m,s,wire(t,t+60000),t+60010,200,connect,100,100,1,lock)
 b=observe(m,s,wire(t+60000,t+120000),t+120010,300,connect,100,200,2,lock)
 assert closed_pair(m,[a,b]) and s['all_passed'] and s['strict_qualified_closed']==2;n+=1
 s=newstate();assert observe(m,s,wire(t,t+10,False),t+9,150,connect,100,100,1,lock) is None
 assert not s['all_passed'] and s['reject_counts']=={'EVENT_AFTER_LOCAL_RECEIVE':1};n+=1
 a=observe(m,s,wire(t,t+60000),t+60010,200,connect,100,150,2,lock)
 b=observe(m,s,wire(t+60000,t+120000),t+120010,300,connect,100,200,3,lock)
 assert closed_pair(m,[a,b]) and not s['all_passed'] and all(r['decision_eligible'] is False and r['economic_scoring'] is False for r in (a,b));n+=1
 assert not closed_pair(m,[a,a]);n+=1
 for raw,mono,code in [(wire(t,t+60000),150,'RECEIVE_SEQUENCE'),(wire(t,t+60000).replace('SOLUSDT','OTHER'),200,'SYMBOL'),('{',200,'JSON_PARSE'),(wire(t,t+59998),200,'CLOSED_EVENT_BEFORE_END')]:
  try:observe(m,newstate(),raw,t+60010,mono,connect,100,150,2,lock)
  except m.ContractError as e:assert e.code==code;n+=1
  else:raise AssertionError('bad control')
 return n
def prepare(m):
 assert R.is_dir() and not R.is_symlink() and stat.S_IMODE(R.stat().st_mode)==0o700
 assert m.websocket.__version__=='1.9.2'
 p=json.loads((R/'protocol.json').read_bytes());k=json.loads((R/'lock.json').read_bytes())
 assert h(R/'protocol.json')==k['protocol_sha256'] and h(Path(__file__))==k['code_sha256'] and p['strict_sha256']==OLD_SHA
 return k
def run(m,k,n):
 assert not urllib.request.getproxies()
 state=newstate();rows=[];ws=None;seq=0;mono=0
 receipt={'scope':SCOPE,'status':'HOLD_CAPTURE_INCOMPLETE','failure_category':'NONE','connections':0,'closed_records':0,'received_frames':0,'raw_market_values_output':0,'economic_values_output':0,'derived_hashes_output':0,'real_orders':0,'virtual_fills':0,'decision_eligible':False,'formal_qualification':'NOT_EVALUATED','economic_scoring':False,'source_clock_verified':False,'strict_window_all_passed':False,'private_readback':False,'synthetic_checks':n}
 path=R/'quarantine.private.jsonl'
 with path.open('x') as f:
  assert stat.S_IMODE(path.stat().st_mode)==0o600
  deadline=time.monotonic()+150;signal.signal(signal.SIGALRM,m.alarm);signal.setitimer(signal.ITIMER_REAL,150)
  try:
   receipt['connections']=1
   ws=m.websocket.create_connection(m.URL,timeout=10,redirect_limit=0,sslopt={'cert_reqs':ssl.CERT_REQUIRED,'check_hostname':True})
   m.need(ws.connected and ws.getstatus()==101,'LOCAL_PREPARATION');receipt['http_status']=101
   cmono=time.monotonic_ns();cwall=m.now();mono=cmono
   while len(rows)<2:
    remaining=deadline-time.monotonic()
    if remaining<=0:raise m.Deadline()
    ws.settimeout(remaining);wire=ws.recv();rxmono=time.monotonic_ns();rxwall=m.now()
    if time.monotonic()>deadline:raise m.Deadline()
    seq+=1;receipt['received_frames']=seq
    v=observe(m,state,wire,rxwall,rxmono,cwall,cmono,mono,seq,k['locked_ms']);mono=rxmono
    if v is None:continue
    if rows:m.need(closed_pair(m,[rows[0],v]),'BAR_SEQUENCE')
    f.write(json.dumps(v,sort_keys=True,allow_nan=False)+'\n');f.flush();os.fsync(f.fileno());rows.append(v);receipt['closed_records']=len(rows)
   receipt['status']='PASS_LOCAL_QUARANTINE_CAPTURE_ONLY'
  except m.Deadline:receipt['failure_category']='DEADLINE'
  except m.ContractError as e:receipt['failure_category']=e.code
  except m.websocket.WebSocketBadStatusException as e:
   receipt['failure_category']='WS_HTTP_REJECTED'
   if type(e.status_code) is int:receipt['http_status']=e.status_code
  except Exception as e:receipt['failure_category']=m.network_class(e)
  finally:
   signal.setitimer(signal.ITIMER_REAL,0)
   if ws is not None:ws.shutdown()
 receipt['strict_window_all_passed']=bool(state['all_passed'] and state['strict_qualified_closed']==2 and receipt['status'].startswith('PASS'))
 receipt['strict_rejection_counts']=state['reject_counts']
 try:
  local=[m.safe_json(x) for x in path.read_text().splitlines()]
  assert local==rows and stat.S_IMODE(path.stat().st_mode)==0o600
  if len(rows)==2:assert closed_pair(m,local)
  receipt['private_readback']=True
 except Exception:receipt['status']='HOLD_PRIVATE_READBACK';receipt['failure_category']='LOCAL_READBACK'
 return receipt
if __name__=='__main__':
 os.umask(0o077);sys.dont_write_bytecode=True
 try:
  m=old();k=prepare(m);n=controls(m)
  if sys.argv[1]=='controls':
   out={'status':'PASS_SYNTHETIC_QUARANTINE_GUARDS','checks':n,'connections':0,'real_orders':0,'economic_scoring':False};name='controls.json'
  else:
   assert sys.argv[1]=='capture' and (R/'controls.json').is_file();out=run(m,k,n);name='technical.json'
  exclusive(name,out);print(json.dumps(out,sort_keys=True))
 except Exception:print(json.dumps({'status':'HOLD_LOCAL_PREPARATION','raw_market_values_output':0,'economic_values_output':0,'derived_hashes_output':0,'real_orders':0}));raise SystemExit(1) from None

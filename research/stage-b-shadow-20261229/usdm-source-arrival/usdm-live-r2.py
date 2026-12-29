"""One-shot USD-M technical source intake. No strategy economy or trading."""
import os,sys,time,ssl,signal,json,stat,hashlib,urllib.request
from decimal import Decimal
from pathlib import Path
import importlib.util,websocket
BASE=Path(__file__).resolve().parent
JOURNAL=Path('/home/northstarlab/df-fr-shared-arrival-journal-20261229-private/journal.py')
PARSER=Path('/home/northstarlab/df-fr-binance-arrival-reference-20261229-private/capture.py')
PINS={JOURNAL:'0480500ca1190c976b0e72642b1afaf8bca41170059ba1e9d91793211d2465bc',PARSER:'4bcc7e9380e7a1b3fa449b90a4d2f8d774000da24961c69e3fe678cb2455d0b3',BASE/'SOURCE-PLAN.md':'11ba2a22ce5c5aae022e6a86687fa9c017783b357c40dad8a79eb6ac3cbb2bc1'}
PINS[BASE/'SOURCE-PLAN-R1.md']='8c12ea0e6dcd5bc5d0f8be484717220227fb6c1c6d0f6c5862e16cc227d9a4bc'
PINS[BASE/'SOURCE-PLAN-R2.md']='ac3aa147b7e2b2066a378c1d3d9092457d3b66714e369d75556adea8ac4efa57'
REST='https://fapi.binance.com/fapi/v1/exchangeInfo'
WS='wss://fstream.binance.com/market/ws/solusdt@kline_1m'
SCOPE='USDM_ARRIVAL_SOURCE_ONLY'
META_MAX=8*1024*1024
SECONDS=210
BARS=3
def need(ok,code='PREPARATION'):
 if not ok:raise ValueError(code)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def load(name,path):
 need(sha(path)==PINS[path])
 s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def safe_json(s):
 def pairs(xs):
  d=dict(xs);need(len(d)==len(xs),'DUPLICATE_KEY');return d
 return json.loads(s,object_pairs_hook=pairs,parse_constant=lambda x:(_ for _ in ()).throw(ValueError('NONFINITE')))
def save(path,v):
 with path.open('x') as f:
  json.dump(v,f,sort_keys=True,allow_nan=False);f.write('\n');f.flush();os.fsync(f.fileno())
 fd=os.open(path.parent,os.O_RDONLY|os.O_DIRECTORY)
 try:os.fsync(fd)
 finally:os.close(fd)
 need(stat.S_IMODE(path.stat().st_mode)==0o600)
def root(path):
 p=Path(path);need(p.is_absolute() and p.parent==BASE and not p.is_symlink() and p.is_dir() and stat.S_IMODE(p.stat().st_mode)==0o700)
 return p
def identity():
 return {str(k):sha(k) for k in (*PINS,Path(__file__))}
def preflight():
 need(not urllib.request.getproxies() and websocket.__version__=='1.9.2','NETWORK_ENVIRONMENT')
 need(all(k.is_file() and not k.is_symlink() and sha(k)==v for k,v in PINS.items()),'SOURCE_PIN')
 need(stat.S_IMODE(BASE.stat().st_mode)==0o700)
def positive(x):
 need(type(x) is str and 1<=len(x)<=64,'FILTER_FORMAT');d=Decimal(x);need(d.is_finite() and d>0,'FILTER_VALUE');return d
def select_meta(obj):
 need(type(obj) is dict and type(obj.get('symbols')) is list,'META_SCHEMA')
 matches=[r for r in obj['symbols'] if type(r) is dict and r.get('symbol')=='SOLUSDT']
 need(len(matches)==1,'META_UNIQUE_SYMBOL');r=matches[0]
 fixed={'symbol':'SOLUSDT','pair':'SOLUSDT','contractType':'PERPETUAL','baseAsset':'SOL','quoteAsset':'USDT','marginAsset':'USDT','status':'TRADING'}
 need(all(r.get(k)==v for k,v in fixed.items()),'META_IDENTITY')
 fs=r.get('filters');need(type(fs) is list,'META_FILTERS');f={}
 for a in fs:
  need(type(a) is dict and type(a.get('filterType')) is str and a['filterType'] not in f,'META_FILTERS');f[a['filterType']]=a
 for k,fields in [('PRICE_FILTER',('minPrice','maxPrice','tickSize')),('LOT_SIZE',('minQty','maxQty','stepSize'))]:
  need(k in f,'META_REQUIRED_FILTER');v=[positive(f[k].get(x)) for x in fields]
  need(v[0]<=v[1] and v[2]<=v[1],'META_FILTER_RANGE')
 if 'MIN_NOTIONAL' in f:positive(f['MIN_NOTIONAL'].get('notional',f['MIN_NOTIONAL'].get('minNotional')))
 elif 'NOTIONAL' in f:positive(f['NOTIONAL'].get('minNotional'))
 else:raise ValueError('META_REQUIRED_NOTIONAL')
 return {**fixed,'filters':fs}
class NoRedirect(urllib.request.HTTPRedirectHandler):
 def redirect_request(self,*a,**k):raise ValueError('REDIRECT_FORBIDDEN')
def prepare(p):
 preflight();p=root(p)
 need(not any(p.iterdir()),'NOT_EMPTY')
 lock={'status':'PRELOCKED_NOT_STARTED','code_pins':identity(),'scope':SCOPE,'rest':REST,'ws':WS,'symbol':'SOLUSDT','max_metadata_gets':1,'max_ws_connections':1,'max_seconds':SECONDS,'max_closed':BARS,'wall_ns':time.time_ns(),'mono_ns':time.monotonic_ns()}
 save(p/'prelock.json',lock);return {'status':lock['status'],'prelock_sha256':sha(p/'prelock.json'),'market_requests':0}
def lock_check(p,pin):
 preflight();p=root(p);l=p/'prelock.json';need(sha(l)==pin,'PRELOCK_PIN')
 o=safe_json(l.read_bytes());need(o['code_pins']==identity() and o['status']=='PRELOCKED_NOT_STARTED' and o['scope']==SCOPE and o['rest']==REST and o['ws']==WS and o['max_seconds']==SECONDS and o['max_closed']==BARS and o['max_metadata_gets']==o['max_ws_connections']==1,'PRELOCK_CONTENT')
 return o
def reserve(p,name,pin):
 save(p/name,{'stage':name,'prelock_sha256':pin,'reserved_mono_ns':time.monotonic_ns()})
def metadata(p,pin,getter):
 lock_check(p,pin);reserve(p,'metadata-reservation.json',pin)
 out={'status':'HOLD_METADATA_NO_RETRY','metadata_attempts':0,'identity_matches':0,'raw_market_values_output':0,'economic_values_output':0,'real_orders':0,'ws_connections':0}
 try:
  out['metadata_attempts']=1
  selected=select_meta(getter())
  save(p/'metadata-private.json',selected)
  save(p/'metadata-lock-private.json',{'prelock_sha256':pin,'metadata_sha256':sha(p/'metadata-private.json'),'locked_mono_ns':time.monotonic_ns(),'source':REST})
  out.update(status='PASS_METADATA_IDENTITY_ONLY',identity_matches=1)
 except Exception:pass
 save(p/'metadata-technical.json',out);return out
def get_metadata():
 ctx=ssl.create_default_context()
 opener=urllib.request.build_opener(NoRedirect(),urllib.request.HTTPSHandler(context=ctx))
 # No redirect, no credential/key headers, no retry. Proxy absence is preflighted.
 req=urllib.request.Request(REST,method='GET',headers={'Accept':'application/json'})
 with opener.open(req,timeout=15) as r:
  need(r.status==200 and r.geturl()==REST,'HTTP_STATUS')
  data=r.read(META_MAX+1);need(len(data)<=META_MAX,'HTTP_CAP')
 return safe_json(data)
def market_binding(p,pin):
 lock_check(p,pin)
 q=safe_json((p/'metadata-technical.json').read_bytes());need(q['status']=='PASS_METADATA_IDENTITY_ONLY' and q['identity_matches']==1)
 m=p/'metadata-private.json';l=safe_json((p/'metadata-lock-private.json').read_bytes())
 need(l['prelock_sha256']==pin and l['metadata_sha256']==sha(m) and l['source']==REST,'METADATA_LOCK')
 select_meta({'symbols':[safe_json(m.read_bytes())]})
 return l
def validate_frame(P,wire,*args):
 o=P.safe_json(wire);need(type(o) is dict and ('st' not in o or type(o['st']) is int and o['st']==1),'UM_TYPE')
 # Kline schema has no mandatory type discriminator in current public documentation.
 return P.validate(wire,*args)
class Anchor:
 # Tracks only first source-label context; never feeds anchor values to consumer.
 def __init__(self):
  self.first=None;self.last_event=None;self.k=None;self.later=False;self.latest_label=None
 def accept(self,raw):
  k=raw['k'];t=k['t'];e=raw['E']
  if self.first is None:
   self.first=t;self.k=k;self.last_event=e;self.latest_label=t
   return False
  need(t>=self.first and t>=self.latest_label,'SOURCE_ORDER')
  need(e>=self.last_event,'SOURCE_EVENT_ORDER')
  if t==self.first:
   need(not self.later,'SOURCE_ORDER')
   need(all(k.get(x)==self.k.get(x) for x in ('s','i','t','T')) and Decimal(k['o'])==Decimal(self.k['o']),'ANCHOR_IDENTITY_CONFLICT')
   if self.k['x']:
    need(k['x'] and k==self.k,'ANCHOR_CLOSED_CONFLICT')
   elif e==self.last_event:
    need(k==self.k,'ANCHOR_SAME_EVENT_CONFLICT')
   self.k=k;self.last_event=e
   return False
  if not self.later:need(t==self.first+60000,'SOURCE_GAP')
  if e==self.last_event:need(k==self.k,'SOURCE_SAME_EVENT_CONFLICT')
  self.later=True;self.latest_label=t;self.last_event=e;self.k=k
  return True
def alarm(*_):raise TimeoutError('DEADLINE')
def stream(p,pin):
 market_binding(p,pin);reserve(p,'ws-reservation.json',pin)
 J=load('isolated_usdm_live_journal',JOURNAL);P=load('isolated_usdm_live_parser',PARSER)
 J.R=p;J.SOURCE=WS;J.SCOPES=(SCOPE,)
 J.validator=lambda:lambda wire,*args:validate_frame(P,wire,*args)
 db=p/'live.sqlite';J.init(db,SCOPE,BARS)
 out={'status':'HOLD_WS_NO_RETRY','ws_connections':0,'connected':False,'closed':0,'unclosed':0,'initial_label_skips':0,'duplicate':0,'raw_market_values_output':0,'economic_values_output':0,'derived_economic_hashes_output':0,'real_orders':0,'virtual_fills':0,'absolute_clock':'HOLD','source_delay':'UNKNOWN','qualification':'NOT_EVALUATED'}
 def consumer(state,e):
  i=e['record_index'];need((state is None and i==1) or (state['i']==i-1 and state['session']==e['session_id']))
  return {'state':{'i':i,'session':e['session_id']},'receipt':{'technical_index':i,'scope':'SOURCE_ONLY'}}
 prewall=time.time_ns();premono=time.monotonic_ns();deadline=premono+SECONDS*10**9
 ws=None;anchor=Anchor();last=None
 signal.signal(signal.SIGALRM,alarm);signal.setitimer(signal.ITIMER_REAL,SECONDS)
 try:
  websocket.enableTrace(False);out['ws_connections']=1
  ws=websocket.create_connection(WS,timeout=10,redirect_limit=0,sslopt={'cert_reqs':ssl.CERT_REQUIRED,'check_hostname':True})
  need(ws.connected and ws.getstatus()==101,'CONNECT');out['connected']=True
  cw=time.time_ns();cn=time.monotonic_ns()
  with J.Writer(db,cn,cw,prewall) as w:
   while out['closed']<BARS:
    rem=(deadline-time.monotonic_ns())/1e9
    if rem<=0:raise TimeoutError()
    ws.settimeout(rem);wire=ws.recv();rw=time.time_ns();rm=time.monotonic_ns()
    v,_=validate_frame(P,wire,rw,rm,cw,cn,1,prewall)
    raw=P.safe_json(wire);topic=raw['k']['t']
    if not anchor.accept(raw):
     out['initial_label_skips']+=1;continue
    if v is None:out['unclosed']+=1;continue
    if last is not None and topic!=last and topic!=last+60000:raise ValueError('SOURCE_GAP')
    if last is None and topic!=anchor.first+60000:raise ValueError('SOURCE_GAP')
    r=w.observe(wire,rw,rm,consumer)
    if r['status']=='REPLAY_NO_RECOMPUTE':out['duplicate']+=1;continue
    need(r['status']=='COMMITTED_SHARED_OBSERVATION_AND_CONSUMER','JOURNAL_HOLD')
    out['closed']+=1;last=topic
  out['status']='PASS_BOUNDED_SOURCE_ONLY'
 except (TimeoutError,websocket.WebSocketTimeoutException):out['status']='HOLD_DEADLINE_NO_RETRY'
 except Exception:out['status']='HOLD_SOURCE_OR_NETWORK_NO_RETRY'
 finally:
  signal.setitimer(signal.ITIMER_REAL,0)
  if ws is not None:
   try:ws.shutdown()
   except Exception:out['status']='HOLD_CLOSE_UNKNOWN_NO_RETRY'
 out['journal']=J.status(db)
 save(p/'ws-technical.json',out);return out
def main():
 os.umask(0o077)
 try:
  mode=sys.argv[1];p=root(sys.argv[2])
  if mode=='prepare':o=prepare(p)
  elif mode=='metadata':
   signal.signal(signal.SIGALRM,alarm);signal.setitimer(signal.ITIMER_REAL,15)
   try:o=metadata(p,sys.argv[3],get_metadata)
   finally:signal.setitimer(signal.ITIMER_REAL,0)
  elif mode=='stream':o=stream(p,sys.argv[3])
  else:raise ValueError('MODE')
  print(json.dumps(o,sort_keys=True))
 except Exception:
  print(json.dumps({'status':'HOLD_PREPARATION_OR_RESERVATION_NO_RETRY','raw_market_values_output':0,'economic_values_output':0,'real_orders':0}));raise SystemExit(1) from None
if __name__=='__main__':main()


"""One fixed public Binance daily warmup request; local only, no economics."""
import os,sys,json,time,ssl,signal,stat,hashlib,re,urllib.request,urllib.error,urllib.parse,importlib.util
from pathlib import Path
from fractions import Fraction as F
import preflight as p
R=Path(__file__).resolve().parent
OLD=Path('/home/northstarlab/df-fr-universe-spot-narrow-20261229-private/spot-narrow.py')
WARM=Path('/home/northstarlab/df-fr-daily-prototype-material-20261229-private/daily-warmup.py')
PINS={OLD:'15bd12100e879ff6ae91ea3233b756ef84b518738f2b1005af1420e07c30539c',WARM:'384f40dc62e046b2372dc8e4707e99498b8a02292f00ba359800894f7a5e9118'}
MAX_BYTES=1024*1024;MAX_SECONDS=25
BASE='https://data-api.binance.vision/api/v3/klines'
DEC=re.compile(r'(?:0|[1-9][0-9]*)(?:\.[0-9]+)?\Z')
def h(x):return hashlib.sha256(x.read_bytes()).hexdigest()
def load(path,name):
 assert h(path)==PINS[path]
 s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
# Daily warmup is fixed original local module. Transport reused from approved narrow source pattern.
warm=load(WARM,'daily_warmup')
assert h(OLD)==PINS[OLD]
class Stop(ValueError):
 def __init__(self,code):self.code=code;super().__init__(code)
class Deadline(Exception):pass
def alarm(*_):raise Deadline()
class NoRedirect(urllib.request.HTTPRedirectHandler):
 def redirect_request(self,*a,**k):return None
def need(x,msg):
 if not x:raise Stop(msg)
def save(name,obj):
 f=R/name
 with f.open('x') as q:json.dump(obj,q,sort_keys=True,allow_nan=False);q.write('\n');q.flush();os.fsync(q.fileno())
 need(stat.S_IMODE(f.stat().st_mode)==0o600,'PRIVATE_IO')
def save_raw(name,raw):
 f=R/name
 with f.open('xb') as q:q.write(raw);q.flush();os.fsync(q.fileno())
 need(stat.S_IMODE(f.stat().st_mode)==0o600,'PRIVATE_IO')
def validate_binding(b):
 need(type(b)is dict and b['source_id']=='BINANCE.SPOT.PUBLIC' and b['product']=='SPOT' and b['quote_asset']=='USDT' and b['symbol']==b['base_asset']+'USDT' and b['base_asset'] not in ('BTC','ETH','SOL') and re.fullmatch(r'[A-Z0-9]{1,30}USDT',b['symbol']) and b['timeframe_seconds']==86400,'BINDING')
 need((b['warmup_start_ms'],b['warmup_end_exclusive_ms'],b['fixed_days'])==(p.START,p.END,p.DAYS) and b['scope']=='HISTORICAL_PREHEAT_ONLY_NOT_INDEPENDENT','BINDING_WINDOW')
def url(b):
 validate_binding(b)
 return BASE+'?'+urllib.parse.urlencode({'symbol':b['symbol'],'interval':'1d','startTime':b['warmup_start_ms'],'endTime':b['warmup_end_exclusive_ms']-1,'timeZone':'0','limit':b['fixed_days']})
def fetch(expected):
 need(expected.startswith(BASE+'?symbol='),'ENDPOINT')
 if urllib.request.getproxies():raise Stop('CONFIGURED_PROXY_NOT_USED')
 opener=urllib.request.build_opener(NoRedirect(),urllib.request.HTTPSHandler(context=ssl.create_default_context()))
 req=urllib.request.Request(expected,headers={'Accept':'application/json','User-Agent':'DF-FR-Public-Daily-Warmup/1.0'},method='GET')
 signal.signal(signal.SIGALRM,alarm);signal.setitimer(signal.ITIMER_REAL,MAX_SECONDS)
 try:
  with opener.open(req,timeout=MAX_SECONDS) as f:
   need(f.status==200 and f.geturl()==expected,'HTTP_OR_REDIRECT');raw=f.read(MAX_BYTES+1)
  need(0<len(raw)<=MAX_BYTES,'RESPONSE_SIZE');return raw,time.monotonic_ns()
 except urllib.error.HTTPError as e:raise Stop('HTTP_'+str(e.code) if e.code in (403,451,429,418) else 'HTTP_REJECTED') from None
 except (Deadline,TimeoutError):raise Stop('TIMEOUT') from None
 except Stop:raise
 except Exception:raise Stop('PUBLIC_NETWORK_OR_TLS') from None
 finally:signal.setitimer(signal.ITIMER_REAL,0)
def parse(raw):
 need(type(raw)is bytes and 0<len(raw)<=MAX_BYTES,'RESPONSE_SIZE')
 def pairs(xs):
  d=dict(xs);need(len(d)==len(xs),'DUPLICATE_JSON');return d
 try:return json.loads(raw,object_pairs_hook=pairs,parse_constant=lambda x:(_ for _ in ()).throw(Stop('NONFINITE_JSON')))
 except Stop:raise
 except Exception:raise Stop('JSON_INVALID') from None
def fnum(s):
 need(type(s)is str and 0<len(s)<=64 and DEC.fullmatch(s),'NUMERIC_FIELD');return F(s)
def state_only(raw,b,received):
 validate_binding(b);need(type(received)is int and received>0,'RECEIPT_MONO')
 rows=parse(raw);need(type(rows)is list and len(rows)==p.DAYS,'COMPLETE_WINDOW')
 wb={'source_id':b['source_id'],'symbol':b['symbol'],'timeframe_seconds':86400,'warmup_start_open_ms':p.START,'warmup_end_exclusive_ms':p.END,'observation_session_start_mono_ns':received}
 # observation_session_start is only a private preheat receipt witness here, not a live session authorization.
 st=warm.fresh(wb);n=0
 for i,r in enumerate(rows):
  need(type(r)is list and len(r)==12,'KLINE_FIELDS')
  a=r[0];z=r[6];need(type(a)is int and type(z)is int and a==p.START+i*p.DAY and z==a+p.DAY-1 and z<p.END,'KLINE_WINDOW')
  o,h,l,c,v,quote,takerbase,takerquote=map(fnum,[r[1],r[2],r[3],r[4],r[5],r[7],r[9],r[10]])
  need(0<l<=min(o,c)<=max(o,c)<=h and 0<=takerbase<=v and 0<=takerquote<=quote and type(r[8])is int and r[8]>=0,'OHLCV_RELATION')
  ev={'source_id':b['source_id'],'symbol':b['symbol'],'timeframe_seconds':86400,'open_ms':a,'end_exclusive_ms':z+1,'closed':True,'ohlc':r[1:5],'phase':'EXPOSED_PREHEAT','received_mono_ns':None}
  st,receipt=warm.advance(st,ev)
  need(receipt['research_signals'] is None and receipt['earliest_reference_mark_open_ms'] is None and receipt['economic_scoring'] is False and receipt['decision_eligible'] is False and receipt['real_orders']==0,'WARMUP_NO_DECISION');n+=1
 need(st['warmup_count']==p.DAYS and st['observed_count']==0 and st['last_open_ms']==p.END-p.DAY and st['atr'] is not None and len(st['highs'])==20,'WARMUP_STATE')
 return st,n
def run(b,get,actual=False):
 out={'status':'HOLD','requests':0,'warmup_bars':0,'state_ready':False}
 try:
  expected=url(b);out['requests']=1;raw,mono=get(expected)
  if actual:save_raw('daily-klines.private.json',raw);save('request-receipt.private.json',{'request_url':expected,'received_mono_ns':mono,'scope':'LOCAL_PREHEAT_ONLY'})
  st,n=state_only(raw,b,mono)
  if actual:
   save('warmup-state.private.json',st);need(json.loads((R/'warmup-state.private.json').read_bytes())==st,'PRIVATE_READBACK')
  out.update(status='PASS_LOCAL_DAILY_PREHEAT_STATE_ONLY',warmup_bars=n,state_ready=True,observed_count=0)
  return out
 except Stop as e:out['reason']=e.code
 except (ValueError,ArithmeticError,TypeError,KeyError,OSError):out['reason']='LOCAL_WARMUP_CONTRACT_HOLD'
 except Exception:out['reason']='UNKNOWN_SCOPE_HOLD'
 return out
def main():
 os.umask(0o077);sys.dont_write_bytecode=True
 lock=json.loads((R/'lock.json').read_bytes());priv=json.loads((R/'private-lock.json').read_bytes())
 need(lock['code_sha256']==h(Path(__file__)) and lock['protocol_sha256']==h(R/'protocol.json') and lock['mock_sha256']==h(R/'mock-technical.json') and lock['preflight_sha256']==h(R/'preflight-technical.json') and priv['binding_sha256']==h(R/'binding.private.json'),'LOCK')
 auth=json.loads((R/'authorization.json').read_bytes());need(auth=={'scope':'ONE_DAILY_PUBLIC_PREHEAT_GET_ONLY',**{k:lock[k] for k in ('code_sha256','protocol_sha256','mock_sha256','preflight_sha256')}},'AUTH')
 need(time.time_ns()//1000000-p.END>6*60*60*1000,'CURRENT_DAY_GUARD')
 b=json.loads((R/'binding.private.json').read_bytes());need(b==p.bind(),'BINDING_CHANGED')
 need(json.loads((R/'preflight-technical.json').read_bytes())['new_get_required_for_preheat'] is True,'GET_NOT_NEEDED')
 save('attempt-reservation.json',{'scope':auth['scope'],'one_shot':True,'network_before_reservation':0})
 out=run(b,fetch,True);out.update(scope='LOCAL_EXPOSED_PREHEAT_ONLY',market_values_output=0,source_time_values_output=0,data_hashes_output=0,economic_values_output=0,economic_scoring=False,new_ws_connections=0,real_orders=0,formal_qualification='NOT_EVALUATED',independent_financial_evidence='NOT_ESTABLISHED',actual_live_service_consumption='NOT_CONNECTED')
 save('technical.json',out);print(json.dumps(out,sort_keys=True))
if __name__=='__main__':
 try:need(sys.argv[1]=='actual','MODE');main()
 except Exception:print(json.dumps({'status':'HOLD_LOCAL_PREPARATION','market_values_output':0,'real_orders':0}));raise SystemExit(1) from None

"""One-shot original-machine public Spot observation. No account, orders or retries."""
import os,sys,time,json,ssl,signal,stat,hashlib,subprocess,urllib.request
from pathlib import Path
import driver as D
import journal as J
import websocket
CROOT=Path('/home/northstarlab/df-fr-shared-arrival-decimal-r1-20261229-private')
sys.path.insert(0,str(CROOT))
import consumer_decimal as C
R=Path(__file__).resolve().parent
PY=Path('/home/northstarlab/df-fr-wide-shadow-synthetic-20261229-private/readside-r1/venv/bin/python')
WSLIB='/home/northstarlab/df-fr-binance-ws-qualification-20261229-private/venv/lib/python3.12/site-packages'
PINS={R/'driver.py':'8a4fbbc083d918a7fce42bdf2a756955d2fcec994ef5aeba960ed09c80354e20',R/'controls.py':'912adfffb431ab4f932a35b8c318eb692a8d82288954f60d1ed0d1e5db11d2c0',R/'protocol.json':'8c3cc3f99523a76e50d0955a7082dc8a9560cf3139a19c617b840fd63cbeb98e',Path(J.__file__):'0480500ca1190c976b0e72642b1afaf8bca41170059ba1e9d91793211d2465bc',Path(C.__file__):'88b22f172202031356043350cfe54424fc926652b84435523a25773744dab37a'}
SCOPE='ARRIVAL_REFERENCE_LOCAL_SOURCE_ONLY'
URL='wss://data-stream.binance.vision:443/ws/solusdt@kline_1m'
ABS='HOLD'
def need(x):
 if not x:raise ValueError('RUN_PREPARATION')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def identities():return {str(p):sha(p) for p in (*PINS,Path(__file__))}
def preflight():
 need(R.is_dir() and not R.is_symlink() and stat.S_IMODE(R.stat().st_mode)==0o700)
 need(not urllib.request.getproxies() and websocket.__version__=='1.9.2' and PY.is_file() and Path('/usr/bin/timeout').is_file())
 need(all(p.is_file() and not p.is_symlink() and sha(p)==h for p,h in PINS.items()))
 need(J.SOURCE==URL and D.MAX_CLOSED==60 and D.MAX_SECONDS==3900 and len(C.candidates())==12)
 need(json.loads((R/'controls-technical.json').read_bytes())['status']=='PASS_SYNTHETIC_DECIMAL_R1_BOUNDED_INTEGRATION_ONLY')
 need(os.statvfs(R).f_bavail*os.statvfs(R).f_frsize>=100*1024*1024)
def reserve():
 preflight()
 need(all(not (R/x).exists() for x in ('prelock.json','launch-reservation-technical.json','live.sqlite','run-technical.json')))
 D.save_receipt(R/'prelock.json',{'status':'PRELOCKED_NOT_STARTED','code_pins':identities(),'locked_wall_ns':time.time_ns(),'scope':SCOPE,'market':'BINANCE_SPOT','symbol':'SOLUSDT','interval':'1m','max_closed':60,'max_network_seconds':3900,'connection_attempts':1})
 print(json.dumps({'status':'PRELOCKED_NOT_STARTED','market_connections':0,'economic_values_output':0}))
def lock_check():
 preflight();l=json.loads((R/'prelock.json').read_bytes())
 need(l['status']=='PRELOCKED_NOT_STARTED' and l['code_pins']==identities() and l['scope']==SCOPE and l['max_closed']==60 and l['max_network_seconds']==3900 and l['connection_attempts']==1)
 return l
class Feed:
 def __init__(self,ws):self.ws=ws
 def recv(self,remaining):
  self.ws.settimeout(remaining)
  try:return self.ws.recv()
  except websocket.WebSocketTimeoutException:raise TimeoutError() from None
 def close(self):self.ws.shutdown()
def alarm(*_):raise TimeoutError('BOUND')
def run_live():
 lock_check();need((R/'launch-reservation-technical.json').is_file() and not (R/'run-started-technical.json').exists())
 out=R/'run-technical.json';path=R/'live.sqlite'
 need(not path.exists() and not out.exists())
 D.save_receipt(R/'run-started-technical.json',{'status':'ONE_SHOT_RUN_STARTED','market_connections':0,'economic_values_output':0})
 J.init(path,SCOPE,60)
 receipt={'status':'HOLD_NOT_CONNECTED_NO_RETRY','scope':SCOPE,'market':'BINANCE_SPOT','symbol':'SOLUSDT','interval':'1m','connection_attempts':0,'connected':False,'economic_values_output':0,'raw_market_values_output':0,'derived_economic_hashes_output':0,'real_orders':0,'virtual_fills':0,'absolute_cross_clock_qualification':ABS,'formal_qualification':'NOT_EVALUATED'}
 websocket.enableTrace(False);ws=None;start=time.monotonic_ns()
 signal.signal(signal.SIGALRM,alarm);signal.setitimer(signal.ITIMER_REAL,3900)
 try:
  receipt['connection_attempts']=1
  ws=websocket.create_connection(URL,timeout=10,redirect_limit=0,sslopt={'cert_reqs':ssl.CERT_REQUIRED,'check_hostname':True})
  need(ws.connected and ws.getstatus()==101)
  receipt['connected']=True
  q=D.run(path,Feed(ws),C.advance,60,3900,scope=SCOPE,started_mono=start)
  ws=None
  q['connection_attempts']=1;q['market_requests']=1
  q['journal']['market_requests']=0 # journal has no networking
  receipt['driver']=q
  receipt['status']=q['status']
 except websocket.WebSocketBadStatusException as e:
  receipt['status']='HOLD_HTTP_REJECTION_NO_RETRY'
  if type(e.status_code) is int:receipt['http_status']=e.status_code
 except TimeoutError:receipt['status']='HOLD_DEADLINE_NO_RETRY'
 except Exception:receipt['status']='HOLD_NETWORK_OR_RUNTIME_NO_RETRY'
 finally:
  signal.setitimer(signal.ITIMER_REAL,0)
  if ws is not None:
   try:ws.shutdown()
   except Exception:receipt['status']='HOLD_CLOSE_UNKNOWN_NO_RETRY'
 receipt['market_requests']=receipt['connection_attempts']
 D.save_receipt(out,receipt);print(json.dumps(receipt,sort_keys=True))
def launch():
 lock_check();need(all(not (R/x).exists() for x in ('launch-reservation-technical.json','launch-technical.json','run-started-technical.json','run-technical.json','live.sqlite','process.private.stdout','process.private.stderr')))
 D.save_receipt(R/'launch-reservation-technical.json',{'status':'ONE_SHOT_RESERVED','scope':SCOPE,'code_pins':identities(),'market_connections':0})
 env=os.environ.copy();env['PYTHONPATH']=WSLIB;env['PYTHONDONTWRITEBYTECODE']='1'
 with (R/'process.private.stdout').open('xb') as a,(R/'process.private.stderr').open('xb') as b:
  proc=subprocess.Popen(['/usr/bin/timeout','--signal=TERM','--kill-after=5s','3910s',str(PY),str(Path(__file__)),'run'],cwd=R,env=env,stdin=subprocess.DEVNULL,stdout=a,stderr=b,start_new_session=True,close_fds=True)
 result={'status':'ONE_SHOT_BOUNDED_PROCESS_STARTED','pid':proc.pid,'market_connections_by_launcher':0,'max_network_seconds':3900,'watchdog_seconds':3910,'watchdog_grace_seconds':5,'economic_values_output':0,'real_orders':0}
 D.save_receipt(R/'launch-technical.json',result);print(json.dumps(result,sort_keys=True))
if __name__=='__main__':
 os.umask(0o077)
 try:
  mode=sys.argv[1]
  if mode=='reserve':reserve()
  elif mode=='launch':launch()
  elif mode=='run':run_live()
  else:raise ValueError()
 except Exception:
  print(json.dumps({'status':'HOLD_PREPARATION_OR_IO_NO_RETRY','economic_values_output':0,'real_orders':0}));raise SystemExit(1) from None

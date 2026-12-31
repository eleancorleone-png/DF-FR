import os,time,json,sys,sqlite3,signal,subprocess,hashlib,types,ssl
from pathlib import Path
from unittest.mock import patch
import combined as c
from controls import fake_row
D=Path(__file__).resolve().parent;A=Path.home()/'df-fr-pfr-spot-long-resident-20270101-private-r2'
os.umask(0o077)
def case(kind):
 d=D/('actual-feed-'+kind);d.mkdir(mode=0o700)
 p,t,s,j,b,m=c.modules();c.R=d;c.DURATION=1
 c.modules=lambda:(p,t,s,j,b,m);c.prior_exclusion=lambda p:set()
 p.ROOT=d;(d/'source-fences').mkdir(mode=0o700)
 req=[];conn=[];stops=[]
 c.fetch_once=lambda _:(req.append(1) or json.dumps({'symbols':[fake_row(i) for i in range(2)]}).encode())
 c.save(d/'directory-authorized.json',c.auth(c.DIRECTORY_SCOPE))
 assert c.directory()['selected']==2
 cfg=c.private(d/'batch-prelock.private.json')
 c.save(d/'run-authorized.json',{**c.auth(c.RUN_SCOPE),'selected_count':2,'prelock_private_sha':c.sha(d/'batch-prelock.private.json')})
 def frame(q,i):
  start=1700000040000+i*60000
  return json.dumps({'stream':q.lower()+'@kline_1m','data':{'e':'kline','E':start+60000,'s':q,'k':{'s':q,'t':start,'T':start+59999,'i':'1m','x':True,'o':'1','h':'2','l':'1','c':'2','v':'3','q':'4'}}})
 syms=cfg['symbols'];frames=[frame(q,0) for q in syms]
 # Preserve actual transport Feed.recv and actual signal handler. Only socket IO mocked.
 import websocket
 from websocket import ABNF
 def connect(*args,**kwargs):
  conn.append(1);w=t.ObservedWebSocket();w.connected=True;w.sock=object()
  w.getstatus=lambda:101
  w.settimeout=lambda _:None
  w.shutdown=lambda:None
  def recv_data_frame(control_frame=False):
   if frames:return ABNF.OPCODE_TEXT,types.SimpleNamespace(data=frames.pop(0))
   if kind.startswith('term'):
    os.kill(os.getpid(),signal.SIGTERM);stops.append(c.STOP)
   if kind=='term_timeout':raise websocket.WebSocketTimeoutException('synthetic')
   if kind=='term_tls':raise ssl.SSLEOFError('synthetic')
   if kind=='unknown':raise RuntimeError('synthetic')
   if kind=='deadline_data':time.sleep(1.02)
   return ABNF.OPCODE_TEXT,types.SimpleNamespace(data=frame(syms[0],1))
  w.recv_data_frame=recv_data_frame
  return w
 t.connect=connect
 with patch.object(c.urllib.request,'getproxies',return_value={}):
  z=c.run()
 expected={'term_data':'STOPPED_REQUESTED','term_timeout':'STOPPED_REQUESTED','term_tls':'HOLD_BOUNDED_SOURCE_OR_DURABILITY','unknown':'HOLD_BOUNDED_SOURCE_OR_DURABILITY','deadline_data':'PASS_PFR_FRESH_BOUNDED_SPOT_SOURCE_ONLY'}[kind]
 assert z['status']==expected,(kind,z['status'])
 assert z['closed_unique']==z['durable_witnesses']==2 and len(req)==len(conn)==1
 assert bool(stops)==kind.startswith('term') and all(stops)
 for i in range(2):
  with sqlite3.connect((d/('lane-%03d'%i)/'live.sqlite').as_uri()+'?mode=ro',uri=True) as db:
   assert db.execute('select count(*),count(witness_mono) from observations').fetchone()==(1,1)
   assert db.execute("select count(*) from sessions where state='ACTIVE'").fetchone()==(0,)
 if kind=='term_timeout':
  e=json.loads((d/'transport-failures-technical.jsonl').read_text().splitlines()[0]);assert e['category']=='TRANSPORT_TIMEOUT'
 try:c.run()
 except Exception:pass
 else:raise AssertionError('retry')
 assert len(conn)==1
 return {'status':expected,'witnesses':2,'actual_transport_feed':True,'actual_requests':0}
if len(sys.argv)>1:
 print(json.dumps(case(sys.argv[1])));raise SystemExit
n=0
def ck(x):
 global n
 assert x;n+=1
ck(c.sha(A/'combined.py')=='9fad6f73a7ab0a56f3ff11a4e8668594a45fe4a1acd4344ac3ba1df3c310b919' and c.sha(D/'combined.py')==c.sha(A/'combined.py'))
c.host_guard();p,*_=c.modules();exc=c.prior_exclusion(p)
old={x[:-4] for x in c.private(c.OLD/'batch-prelock.private.json')['symbols']};prior={x[:-4] for x in c.private(c.PRIOR_PASS/'batch-prelock.private.json')['symbols']}
ck(len(exc)==81 and len(old)==len(prior)==30 and not old&prior and old|prior|c.FROZEN<=exc)
ck(c.CAP==30 and c.DURATION==1800 and c.EPOCH_MARGIN==20 and c.AGE==7200*10**9)
ck(c.MIN_D_FREE==10*1024**3)
unit=(A/'df-fr-pfr-spot-long-resident.service').read_text()
ck('Restart=no' in unit and 'RuntimeMaxSec=1860s' in unit and 'TimeoutStopSec=30s' in unit and 'NoNewPrivileges=true' in unit)
for x in ('directory-authorized.json','directory-attempt.json','metadata.private.json','batch-prelock.private.json','directory-technical.json','run-authorized.json','run-attempt.json','run-technical.json'):
 ck(not (A/x).exists())
ck(not list(A.glob('lane-*/live.sqlite')))
r=subprocess.run([sys.executable,'-B',str(A/'stage_gate.py')],capture_output=True,text=True,check=True)
gate=json.loads(r.stdout);ck(gate['status']=='HOLD_FRESH_DIRECTORY_REQUIRED' and gate['prior_exclusion_count']==81 and gate['market_requests']==gate['actual_connections']==gate['real_orders']==0)
cfg={'boot':'fixture','received_mono':0,'received_wall':0};seconds=1820*10**9
ck(c.lease_remaining(cfg,'fixture',c.AGE-seconds,c.AGE-seconds)==seconds)
ck(c.lease_remaining(cfg,'fixture',c.AGE-seconds+1,c.AGE-seconds)<seconds)
def reject(fn,reason):
 try:fn()
 except ValueError as e:ck(str(e)==reason)
 else:raise AssertionError(reason)
reject(lambda:c.lease_remaining(cfg,'changed',0,0),'METADATA_CLOCK_OR_BOOT')
ck(c.receive_cutoff(1_000_000_000,10,10+3_000_000_000)==1)
reject(lambda:c.receive_cutoff(1,10,10),'NOMINAL_EPOCH_END')
c.request_stop();reject(lambda:c.receive_cutoff(10,10,100),'STOP_REQUESTED');c.STOP=False
with patch.object(c.shutil,'disk_usage',return_value=types.SimpleNamespace(free=c.MIN_D_FREE-1)):reject(c.disk_guard,'D_PHYSICAL_CAPACITY')
with patch.object(c.shutil,'disk_usage',return_value=types.SimpleNamespace(free=c.MIN_D_FREE)):c.disk_guard();ck(True)
# Replayed unchanged author suites, separately stored in isolated directory.
for f,k in [('technical.json',36),('gate-technical.json',7),('proof-regression-technical.json',72)]:
 data=json.loads((D/f).read_text());ck(data['checks']==k and data['actual_market_requests']==data['actual_socket_connections']==0)
cases={}
for kind in ('term_data','term_timeout','term_tls','unknown','deadline_data'):
 rr=subprocess.run([sys.executable,'-B',__file__,kind],capture_output=True,text=True,timeout=12)
 if rr.returncode:print('HOLD_DIRECTED',kind,rr.stderr.splitlines()[-1] if rr.stderr else 'NO_STDERR');raise SystemExit(1)
 cases[kind]=json.loads(rr.stdout);ck(cases[kind]['actual_requests']==0)
print(json.dumps({'status':'GO_BOUNDED_LONG_RESIDENT_R2_COLD','independent_checks':n,'replayed_prior_checks':115,'actual_feed_cases':cases,'prior_excluded':len(exc),'actual_stage_gate':gate['status'],'market_requests':0,'real_orders':0,'actual_authorizations_created':0,'actual_deployment':False},sort_keys=True))

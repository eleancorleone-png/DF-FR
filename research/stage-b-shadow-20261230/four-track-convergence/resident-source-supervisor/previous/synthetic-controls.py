"""Synthetic D-backed supervisor controls, no network (socket blocked in test)."""
import ast,errno,hashlib,json,os,socket,subprocess,sys,time
from unittest.mock import patch
from pathlib import Path
from contextlib import ExitStack
from decimal import Decimal,InvalidOperation
import supervised as V
H=Path.home();ROOT=V.R/'synthetic-controls';SRC=H/'df-fr-market-scale-native-20261230-synthetic'
BOOT='synthetic-boot'
def forbidden(*a,**kw):raise AssertionError('NO_NETWORK_IN_SYNTHETIC')
socket.create_connection=forbidden
j=V.load('synthetic_J',SRC/'journal_candidate.py','7a337880a140beceb53697be572e632d2b259d25d0b903e6f015689665756fc1')
b=V.load('synthetic_B',SRC/'shared_bridge.py','e5e6eca28a377fe9e9292ad9902f99c76ad00514edf9295f4c730fabf691cf74')
ns={'json':json,'Decimal':Decimal,'InvalidOperation':InvalidOperation}
need=V.need
need(V.sha(SRC/'capture.py')=='4bcc7e9380e7a1b3fa449b90a4d2f8d774000da24961c69e3fe678cb2455d0b3')
need(V.sha(SRC/'parser.py')=='f7b44eea4418b804c6660ae383a049110151671afae66ebcaac6e87a1da69ab6')
nodes=[]
for node in ast.parse((SRC/'capture.py').read_text()).body:
 if isinstance(node,ast.Assign) and any(isinstance(x,ast.Name) and x.id=='ERRORS' for x in node.targets):nodes.append(node)
 if isinstance(node,(ast.ClassDef,ast.FunctionDef)) and node.name in ('ContractError','need','safe_json'):nodes.append(node)
exec(compile(ast.Module(body=nodes,type_ignores=[]),'synthetic-pinned','exec'),ns)
exec(compile((SRC/'parser.py').read_text(),'synthetic-parser','exec'),ns)
parse,safe=ns['validate'],ns['safe_json']
symbols=['FIX%04dUSDT'%k for k in range(30)]
class C:WS='fixture://combined/'
cfg={'symbols':symbols}
class T:
 TRANSIENT=V.TRANSIENT_RECEIVE
 EX_CLASSES={'WebSocketTimeoutException','TimeoutError'}
def route(q):
 url=C.WS+'/'.join(a.lower()+'@kline_1m' for a in symbols)
 return b.BoundRoute('FIXTURE_SHARD',('SPOT',q),url+'#lane='+q,q,q.lower()+'@kline_1m',parse,safe,lambda raw:raw.get('s')==q)
def wire(r,t):
 raw={'e':'kline','E':t+60000,'s':r.symbol,'k':{'s':r.symbol,'t':t,'T':t+59999,'i':'1m','x':True,'o':'1','h':'2','l':'1','c':'2','v':'3','q':'4'}}
 return json.dumps({'stream':r.stream,'data':raw})
def advance(state,event):
 return {'state':{'count':(state or {'count':0})['count']+1},'receipt':{'index':event['record_index']}}
def connection(cat,cl=None,number=None,status=None):return {'category':cat,'exception_class':cl,'errno':number,'http_status':status}
SUCCESS=connection('HANDSHAKE_101',status=101)
TIMEOUT=connection('TIMEOUT','WebSocketTimeoutException')
BROKEN=connection('UNKNOWN','UNCLASSIFIED_EXCEPTION')
def worker(root,kind,clock,idx):
 # Real separate invocation: writes one reservation and isolated native DBs.
 inv=V.attempts(root,BOOT,clock,clock)
 need(inv[0]==idx and inv[2]==0)
 a=V.reserve(root,idx,BOOT);j.R=a;V.mkdir(a/'lanes')
 V.save(a/'start-authorized.json',{'scope':'FRESH_AUTHORIZED_GENERATION','attempt':idx,'authority_private_sha256':'fixture-authority'})
 V.mkdir(a/'epochs');V.mkdir(a/'epochs/epoch-001');ep=a/'epochs/epoch-001'
 V.save(ep/'attempt.json',{'epoch':1,'attempts_reserved':1,'no_retry_in_process':True})
 if kind=='crash':os._exit(77)
 rs=[]
 for i,q in enumerate(symbols):
  path=a/'lanes'/('lane-%03d'%i);V.mkdir(path);path=path/'live.sqlite';r=route(q);rs.append((r,path))
  j.init(path,'SYNTHETIC_CONTROL',512,source=r.source)
 if kind=='success':
  with ExitStack() as s:
   cn,cw=time.monotonic_ns(),time.time_ns();lw=0
   lanes=[b.Lane(r,s.enter_context(r.writer(j,path,cn,cw,lw)),advance) for r,path in rs]
   bridge=b.SharedReceiveBridge(lanes,safe);t=1700000040000+idx*600000
   for l in lanes:
    need(bridge.receive_once(lambda:wire(l.route,t))['status']=='COMMITTED_SHARED_OBSERVATION_AND_CONSUMER')
   # explicit discontinuity within one source generation; no prior consumer carry
   for l in lanes:
    need(bridge.receive_once(lambda:wire(l.route,t+120000))['status']=='COMMITTED_SHARED_OBSERVATION_AND_CONSUMER')
  proof=V.verify_db(j,cfg,C,None,None,a,True)
  tech={'status':'NORMAL_ROTATION','restart_allowed':True,'attempts':1,'handshake_101':1,'frames':60,'healthy_lanes':30,'blocked_lanes':0,'new_durable_witnesses':60,'cumulative_witnesses':60};rc=75
  conn=SUCCESS
 else:
  proof=V.verify_db(j,cfg,C,None,None,a,False)
  tech={'status':'HOLD_SOURCE_OR_DURABILITY','restart_allowed':False,'attempts':1,'handshake_101':0,'frames':0};rc=78
  conn=TIMEOUT if kind=='timeout' else BROKEN
 tech.update(epoch=1,selected=30,real_orders=0,market_values_output=0,data_hashes_output=0)
 V.save(ep/'technical.json',tech)
 V.save(ep/'terminal.private.json',{'epoch':1,'restart':'ALLOW_CONTROLLED_75' if tech['restart_allowed'] else 'PREVENT_78','all_witnessed':kind=='success','blocked':[],'cumulative_witnesses':proof['witnesses'],'reason':tech['status']})
 outcome=V.result(V.summary(tech),conn,proof,None,rc)
 V.terminal(a,idx,BOOT,outcome,clock+1,clock+1,proof,conn,tech,None,rc)
if len(sys.argv)>1:
 worker(Path(sys.argv[2]),sys.argv[1],int(sys.argv[3]),int(sys.argv[4]));sys.exit(0)
checks=[]
def check(name,expr):
 need(expr,name);checks.append(name)
def refused(name,fn):
 try:fn()
 except Exception:checks.append(name)
 else:raise AssertionError(name)
def call(p,kind,t,i):
 return subprocess.run([sys.executable,'-B',__file__,kind,str(p),str(t),str(i)],check=False,capture_output=True,timeout=45).returncode
os.umask(0o077);V.mkdir(ROOT)
a=ROOT/'normal-recovery';V.mkdir(a)
clock=10**12
check('first successful generation actual subprocess',call(a,'success',clock,1)==0)
p=a/'attempt-001';old=V.read(p/'terminal.json');check('native DB witnesses',old['proof']=={'verified':True,'lanes':30,'sessions':30,'witnesses':60,'each_witness':True,'blocked':0})
check('cooldown enforced',V.attempts(a,BOOT,clock+10**9,clock+10**9)[2]>59)
# Actual transient handshake (typed fixture), then automatic next process at allowed cooldown.
clock+=61*10**9
check('typed timeout generation',call(a,'timeout',clock,2)==0)
second=V.read(a/'attempt-002/terminal.json');check('timeout no invented observations',second['outcome']=='TRANSIENT' and second['proof']['sessions']==second['proof']['witnesses']==0)
check('not global retry',V.attempts(a,BOOT,clock+10**9,clock+10**9)[1:]==(1,59.000000001))
clock+=61*10**9
check('next actual process recovers',call(a,'success',clock,3)==0)
third=V.read(a/'attempt-003/terminal.json')
check('recovered independent fresh generation',third['outcome']=='NORMAL' and third['proof']['witnesses']==60 and third['gap_before_this_epoch'] is True)
check('predecessor no mutation',V.read(p/'terminal.json')==old)
V.verify_prior(a,cfg,C,None,None,j,T,'fixture-authority');check('actual prior native witness verification',True)
refused('prior authorization mismatch',lambda:V.verify_prior(a,cfg,C,None,None,j,T,'wrong-authority'))
# Source status mock cannot approve nonexistent transport log or unknown receipt
trans={'status':'TRANSIENT_RECEIVE','restart_allowed':True,'attempts':1,'handshake_101':1,'frames':60}
check('typed established transient allowed',V.result(trans,SUCCESS,old['proof'],'TRANSPORT_TIMEOUT',75)=='TRANSIENT')
check('unclassified established transient held',V.result(trans,SUCCESS,old['proof'],None,75)=='HOLD')
check('blocked lane forbids retry',V.result(trans,SUCCESS,{**old['proof'],'blocked':1},'TRANSPORT_TIMEOUT',75)=='HOLD')
for phase in (1,3):
 x=a/('attempt-%03d'%phase);j.R=x
 for i,q in enumerate(symbols):
  path=x/'lanes'/('lane-%03d'%i)/'live.sqlite';r=route(q)
  with j.opened(path,'ro',source=r.source) as db:
   check('fresh session %d %d'%(phase,i),db.execute('SELECT generation,state FROM sessions').fetchall()==[(1,'CLOSED')])
   check('gap and consumer reset %d %d'%(phase,i),db.execute('SELECT state,last_index FROM segments ORDER BY segment').fetchall()==[('GAP',1),('CLOSED',1)])
check('normal reset failure counter',V.attempts(a,BOOT,clock+61*10**9,clock+61*10**9)[1]==0)
refused('cross boot refused',lambda:V.attempts(a,'different',clock+61*10**9,clock+61*10**9))
refused('clock rollback refused',lambda:V.attempts(a,BOOT,clock,clock))
# Unknown failures stop; reservation without terminal survives process death.
for name,kind,rc in [('unknown','unknown',0),('crash','crash',77)]:
 x=ROOT/name;V.mkdir(x)
 check(name+' actual subprocess',call(x,kind,clock,1)==rc)
 refused(name+' no next attempt',lambda x=x:V.attempts(x,BOOT,clock+61*10**9,clock+61*10**9))
x=ROOT/'failure-cap';V.mkdir(x)
check('first timeout cap',call(x,'timeout',clock,1)==0)
check('second timeout cap',call(x,'timeout',clock+61*10**9,2)==0)
refused('bounded consecutive attempts',lambda:V.attempts(x,BOOT,clock+122*10**9,clock+122*10**9))
for label,conn in [
 ('HTTP429',connection('HTTP_STATUS','WebSocketBadStatusException',status=429)),
 ('HTTP418',connection('HTTP_STATUS','WebSocketBadStatusException',status=418)),
 ('HTTP503',connection('HTTP_STATUS','WebSocketBadStatusException',status=503)),
 ('TLS',connection('TLS_CERTIFICATE','SSLCertVerificationError')),
 ('DNS',connection('DNS_ADDRESS','WebSocketAddressException')),
 ('UNKNOWN',BROKEN),
 ('PROTOCOL',connection('WEBSOCKET_PROTOCOL_OR_OTHER','WebSocketException')),
 ('PERMISSION',connection('SOCKET_OR_OS','OSError',errno.EACCES)),
 ('GENERIC_IO',connection('SOCKET_OR_OS','OSError',errno.ECONNRESET))]:
 check(label+' no retry',not V.classify_retry(conn))
check('typed socket reset only',V.classify_retry(connection('SOCKET_CONNECT','ConnectionResetError',errno.ECONNRESET)))
# OS flock conflict and lock release (second process uses same helper/entry module).
x=ROOT/'fence';V.mkdir(x);f=x/'writerlock'
with ExitStack() as st:
 V.lock(f,st)
 launch=[sys.executable,'-B','-c','from contextlib import ExitStack; import supervised as V; from pathlib import Path; import sys; s=ExitStack(); V.lock(Path(sys.argv[1]),s,True)',str(f)]
 check('OS fence conflict',subprocess.run(launch,capture_output=True).returncode!=0)
check('OS fence released',subprocess.run(launch,capture_output=True).returncode==0)
# Mock systemd status to verify actual invocation guard rejects drop-ins/env.
lines={'FragmentPath':str(V.UNIT),'MainPID':str(os.getpid()),'ExecMainPID':str(os.getpid()),'DropInPaths':'','Environment':'PYTHONPATH=/home/northstarlab/df-fr-binance-ws-qualification-20261229-private/venv/lib/python3.12/site-packages PYTHONDONTWRITEBYTECODE=1','EnvironmentFiles':'','UnsetEnvironment':'','Restart':'no'}
mock=lambda z:'\n'.join(k+'='+v for k,v in z.items())
with patch('subprocess.check_output',return_value=mock(lines)):V.unit_guard();check('actual unit shape gate',True)
with patch('subprocess.check_output',return_value=mock({**lines,'DropInPaths':'/fixture'})):refused('unsupported dropin',V.unit_guard)
with patch('subprocess.check_output',return_value=mock({**lines,'Environment':lines['Environment']+' HTTPS_PROXY=foo'})):refused('proxy override',V.unit_guard)
# Metadata lease actual durable files, fake transport only; old source validators.
f=V.load('metadata_reconnect',V.F/'reconnect.py',V.FPIN)
d=V.load('metadata_diagnostic',f.D/'diagnostic.py',f.DPIN)
n=V.load('metadata_renewal',d.PREV/'renewal_r2r1.py',d.PIN)
r=n.fixed();c=r.original();p,t,s,j,b,m=c.modules()
rows=[]
for q in symbols:
 rows.append({'symbol':q,'baseAsset':q[:-4],'quoteAsset':'USDT','status':'TRADING','isSpotTradingAllowed':True,'baseAssetPrecision':8,'quoteAssetPrecision':8,'quotePrecision':8,'filters':[{'filterType':'PRICE_FILTER','tickSize':'0.01'},{'filterType':'LOT_SIZE','stepSize':'0.01','minQty':'1','maxQty':'10000'},{'filterType':'MIN_NOTIONAL','minNotional':'1'}]})
raw=json.dumps({'symbols':rows}).encode()
x=ROOT/'metadata';V.mkdir(x);V.R=x
V.save(x/'baseline-catalog',raw)
c.AGE=(2*(r.LIMIT+r.EPOCH_MARGIN)+100)*10**9
cfg={'symbols':symbols,'boot':c.boot(),'metadata_received_mono':time.monotonic_ns()-200*10**9,'metadata_received_wall':time.time_ns()-200*10**9}
calls=[]
def fetch(_):calls.append(1);return raw
c.fetch_once=fetch
chosen=V.metadata_lease(c,n,r,m,s,p,cfg,x/'baseline-catalog')
check('one metadata renewal actually persisted',len(calls)==1 and V.read(x/'lease-001/terminal.json')['result']=='PASS')
check('reuse fresh lease no GET',V.metadata_lease(c,n,r,m,s,p,cfg,x/'baseline-catalog')==chosen and len(calls)==1)
# Purposefully corrupted independent fixture: valid hash but different precision.
lease=x/'lease-001';old_rows=json.loads(raw);old_rows['symbols'][0]['filters'][0]['tickSize']='0.001'
change=json.dumps(old_rows).encode();(lease/'catalog.private.json').write_bytes(change)
term=V.read(lease/'terminal.json');term['metadata_private_sha256']=V.sha(lease/'catalog.private.json');(lease/'terminal.json').write_text(json.dumps(term))
refused('altered catalog hash self-consistency insufficient',lambda:V.metadata_lease(c,n,r,m,s,p,cfg,x/'baseline-catalog'))
check('altered catalog no GET',len(calls)==1)
x=ROOT/'metadata-failure';V.mkdir(x);V.R=x;V.save(x/'baseline-catalog',raw)
def fail(_):calls.append(1);raise TimeoutError()
c.fetch_once=fail
refused('failed directory preserves reservation',lambda:V.metadata_lease(c,n,r,m,s,p,cfg,x/'baseline-catalog'))
count=len(calls)
refused('no repeat failed directory',lambda:V.metadata_lease(c,n,r,m,s,p,cfg,x/'baseline-catalog'))
check('directory budget not reused',len(calls)==count)
out={'status':'PASS_SYNTHETIC_SUPERVISOR_CONTROLS','checks':len(checks),'fresh_success_generations':2,'native_witnesses':120,'typed_handshake_failures_no_data':3,'actual_process_crash':1,'metadata_fake_transport_only':True,'actual_network_requests':0,'actual_activation':False,'real_orders':0}
V.save(ROOT/'technical.json',out);print(json.dumps(out,sort_keys=True))


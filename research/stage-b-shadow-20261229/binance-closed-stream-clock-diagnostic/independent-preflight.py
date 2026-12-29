import ast,json,hashlib,sys,ssl,random,stat
from decimal import Decimal,InvalidOperation
from pathlib import Path
import websocket
R=Path(__file__).resolve().parent;O=R.parent/'df-fr-binance-ws-qualification-20261229-private';L=R.parent/'df-fr-prospective-reference-weight-r1-20261229-private'
checks=0
def ck(v):
 global checks
 checks+=1
 if not v:raise AssertionError
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text())
try:
 old=ast.parse((O/'capture.py').read_text());new=ast.parse((R/'capture.py').read_text())
 # Compile only the guard functions, never import/run a capture.
 def env(t,lock,modern):
  names=['need','safe_json','validate','contiguous']
  if modern:names+=['ContractError','network_class']
  body=[x for x in t.body if isinstance(x,(ast.FunctionDef,ast.ClassDef)) and x.name in names]
  if modern:body=[x for x in t.body if isinstance(x,ast.Assign) and any(isinstance(a,ast.Name) and a.id=='ERRORS' for a in x.targets)]+body
  n={'json':json,'Decimal':Decimal,'InvalidOperation':InvalidOperation,'LOCK_MS':lock,'MAX_DELTA':15000,'websocket':websocket,'ssl':ssl}
  exec(compile(ast.Module(body=body,type_ignores=[]),'synthetic-guards-only','exec'),n)
  return n
 ref=read(L/'lock.json');ck(ref['locked_ms']==1798541240380 and sha(L/'protocol.json')==ref['protocol_sha256'] and sha(L/'reference.py')==ref['code_sha256'])
 for k in ['protocol.json','reference.py']:ck((L/k).read_bytes()==(L.parent/'df-fr-prospective-reference-weight-20261229-private'/k).read_bytes())
 ck(stat.S_IMODE(R.stat().st_mode)==0o700)
 a=env(old,ref['locked_ms'],False);b=env(new,ref['locked_ms'],True)
 def outcome(n,x,y,z):
  try:
   v=n['validate'](x,y,z);return ('skip' if v is None else 'accept',v)
  except Exception:return ('reject',None)
 t=((ref['locked_ms']//60000)+1)*60000;end=t+59999
 rng=random.Random(117)
 for j in range(600):
  k={'e':'kline','s':'SOLUSDT','E':end+1,'k':{'s':'SOLUSDT','i':'1m','x':True,'t':t,'T':end,'o':'2','h':'3','l':'1','c':'2','v':'5','q':'8'}}
  rx=end+3;conn=t-1
  for _ in range(j%5):
   i=rng.randrange(12)
   if i==0:k['k']['x']=rng.choice([True,False,1,None])
   if i==1:k['k']['t']+=rng.choice([-60000,-1,1])
   if i==2:k['E']+=rng.choice([-60001,-1,1,100000])
   if i==3:rx+=rng.choice([-60000,-3,-2,14998,15000,15002])
   if i==4:conn+=rng.choice([-60000,10000,60001])
   if i==5:k['k']['i']='5m'
   if i==6:k['k']['s']='OTHER'
   if i==7:k['s']='OTHER'
   if i==8:k['k']['h']=rng.choice(['0','NaN','-1',None,'1x'])
   if i==9:k['k']['c']=rng.choice(['0','3','NaN','Infinity'])
   if i==10:k['k']['q']=rng.choice(['-1','0','1e500','nan',None])
   if i==11:k['k'].pop('v',None)
  x=json.dumps(k);ck(outcome(a,x,rx,conn)==outcome(b,x,rx,conn))
 for x in ['','{','{"a":NaN}','{"a":1,"a":2}',b'raw',[]]:ck(outcome(a,x,end+3,t-1)==outcome(b,x,end+3,t-1))
 for n in ['WebSocketTimeoutException','WebSocketConnectionClosedException','WebSocketProtocolException','WebSocketPayloadException','WebSocketException']:ck(hasattr(websocket,n))
 for e,code in [(websocket.WebSocketTimeoutException('synthetic'),'WS_TIMEOUT'),(websocket.WebSocketConnectionClosedException('synthetic'),'WS_CLOSED'),(websocket.WebSocketProtocolException('synthetic'),'WS_PROTOCOL'),(websocket.WebSocketPayloadException('synthetic'),'WS_PAYLOAD'),(ssl.SSLError('synthetic'),'WS_TLS'),(OSError('synthetic'),'WS_OS_NETWORK_OR_IO'),(RuntimeError('synthetic'),'UNKNOWN_LOCAL_EXCEPTION_CLASS')]:ck(b['network_class'](e)==code)
 def calls(t,name):return [x for x in ast.walk(t) if isinstance(x,ast.Call) and isinstance(x.func,ast.Attribute) and x.func.attr==name]
 for n in ['create_connection','recv','shutdown']:ck(len(calls(new,n))==1)
 for n in ['send','reconnect']:ck(len(calls(new,n))==0)
 ck(ast.dump(calls(old,'create_connection')[0])==ast.dump(calls(new,'create_connection')[0]))
 out={'status':'PASS_STATIC_AND_SYNTHETIC_DIAGNOSTIC_EQUIVALENCE','checks':checks,'guard_comparison_cases':606,'network_connections':0,'code_sha256':sha(R/'capture.py'),'no_market_value_output':True,'limits':'No market replay; strict original contract on fabricated messages; no actual result inferred'}
 with (R/'independent-preflight.json').open('x') as f:json.dump(out,f,sort_keys=True);f.write('\n')
 print(json.dumps(out,sort_keys=True))
except Exception:
 print(json.dumps({'status':'HOLD_DIAGNOSTIC_COLD_PREFLIGHT','checks':checks,'network_connections':0}));sys.exit(1)


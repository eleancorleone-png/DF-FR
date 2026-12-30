"""Bounded single combined SPOT source pilot. No operation on import.
Metadata and source launch separately authorized; only private originals on D.
"""
import os,sys,json,time,stat,hashlib,ssl,signal,urllib.request,urllib.error,importlib.util,re
from pathlib import Path
from contextlib import ExitStack
H=Path.home();R=Path(__file__).resolve().parent
N=H/'df-fr-market-scale-native-20261230-synthetic'
P=H/'df-fr-shared-arrival-journal-20261229-private/spot-parameterized-r1/service.py'
T=H/'df-fr-shared-transport-r2-20261229-private/transport_r2.py'
SN=H/'df-fr-universe-public-snapshot-20261229-private/snapshot.py'
PIN={P:'08dcd21e525eb9ab24d0913147261f89ce70d592c2a91d8199c7c2aa34a0d98d',T:'d345c7dab19f90685f274426e3f5be8264357b13c8cfd4e375854c43c2daedc3',SN:'a937f46298e5f1fb2c6c2630ee8c223e08bd7d9bcf1dd83aa50bb6bc76142051',N/'journal_candidate.py':'7a337880a140beceb53697be572e632d2b259d25d0b903e6f015689665756fc1',N/'shared_bridge.py':'e5e6eca28a377fe9e9292ad9902f99c76ad00514edf9295f4c730fabf691cf74',N/'scale.py':'0c11a43b8b7ab80118bae052a3b12e3a2425eab88c6e4fb88039eadb4f0dba35'}
META='https://data-api.binance.vision/api/v3/exchangeInfo?showPermissionSets=false&symbolStatus=TRADING'
WS='wss://data-stream.binance.vision:443/stream?streams='
CAP=30;DURATION=480;AGE=7200*10**9;SCOPE='ARRIVAL_REFERENCE_LOCAL_SOURCE_ONLY'
VALID=re.compile(r'[A-Z0-9]{1,30}USDT\Z');FROZEN={'BTC','ETH','SOL'}
def need(x,c='LOCAL_PREPARATION'):
 if not x:raise ValueError(c)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def load(n,p):
 need(p.is_file() and not p.is_symlink() and sha(p)==PIN[p],'CODE_PIN')
 s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);sys.modules[n]=m;s.loader.exec_module(m);return m
def safe_dir(p):need(p.is_dir() and not p.is_symlink() and stat.S_IMODE(p.stat().st_mode)==0o700,'PRIVATE_DIRECTORY')
def private(p):
 need(p.is_file() and not p.is_symlink() and stat.S_IMODE(p.stat().st_mode)==0o600,'PRIVATE_FILE')
 return json.loads(p.read_bytes())
def save(p,x):
 safe_dir(p.parent)
 raw=x if type(x)is bytes else (json.dumps(x,sort_keys=True,allow_nan=False)+'\n').encode()
 fd=os.open(p,os.O_CREAT|os.O_EXCL|os.O_WRONLY|os.O_NOFOLLOW,0o600)
 try:
  with os.fdopen(fd,'wb') as f:f.write(raw);f.flush();os.fsync(f.fileno())
 finally:
  d=os.open(p.parent,os.O_DIRECTORY);os.fsync(d);os.close(d)
def boot():return Path('/proc/sys/kernel/random/boot_id').read_text().strip()
def source_pins():return {str(p):h for p,h in PIN.items()}
def auth(k):return {'scope':k,'code_sha256':sha(Path(__file__)),'source_code_pins':source_pins()}
def modules():
 sys.path.insert(0,str(SN.parent));m=load('batch_snapshot_original',SN);sys.path.pop(0)
 return load('batch_P',P),load('batch_T',T),load('batch_S',N/'scale.py'),load('batch_J',N/'journal_candidate.py'),load('batch_B',N/'shared_bridge.py'),m
def prior_exclusion(p):
 # Never enumerate private market values to output. Preserve all older bound
 # source identities, including stale HOLD/failed lanes, in local exclusion.
 out=set(FROZEN);f=p.ROOT/'source-fences';safe_dir(f)
 for a in f.glob('*.lock'):
  need(a.is_file() and not a.is_symlink() and VALID.fullmatch(a.stem),'FENCE_NAME');out.add(a.stem[:-4])
 for a in (P.parent/'lane-01/binding.private.json',P.parent.parent/'spot-expansion-r2/lane-02/binding.private.json',P.parent.parent/'spot-metadata-refresh-lane-r1/lane-03/binding.private.json',H/'df-fr-usdm-parameterized-source-20261229-private/lane-002/config.private.json',H/'df-fr-usdm-expansion-r2-20261229-private/lane-003/binding.private.json',H/'df-fr-coinm-source-20261229-private/perp/binding.private.json',H/'df-fr-coinm-source-20261229-private/dated/binding.private.json'):
  y=private(a)['identity'];need(type(y.get('base_asset'))is str,'OLD_IDENTITY');out.add(y['base_asset'])
 # Exclude any earlier exact Spot refresh/bounded candidate even if unused.
 a=H/'df-fr-spot-metadata-refresh-20261230-private/prelock.private.json'
 y=private(a)['identity'];need(type(y.get('base_asset'))is str,'OLD_IDENTITY');out.add(y['base_asset'])
 y=private(H/'df-fr-daily-prototype-public-warmup-20261229-private/binding.private.json');need(type(y.get('base_asset'))is str,'OLD_DAILY_IDENTITY');out.add(y['base_asset'])
 return out
def choose(info,S,P,excluded):
 need(type(info)is dict and type(info.get('symbols'))is list,'METADATA_SCHEMA')
 rows=info['symbols'];need(len(rows)>0,'EMPTY_METADATA')
 # R2 normalization ensures product/status/precision identity, no liquidity claim.
 eligible=S.catalog('SPOT',rows,0);cands=[];by={x['symbol']:x for x in rows}
 for i in eligible:
  if not i.eligible or i.quote!='USDT' or i.base in excluded or not VALID.fullmatch(i.symbol) or i.symbol!=i.base+'USDT':continue
  fs={f['filterType']:f for f in by[i.symbol]['filters']};price,lot,n=fs['PRICE_FILTER'],fs['LOT_SIZE'],fs.get('NOTIONAL',fs.get('MIN_NOTIONAL'))
  try:need(P.decval(price['tickSize'])>0 and P.decval(lot['stepSize'])>0 and P.decval(lot['maxQty'])>=P.decval(lot['minQty']) and P.decval(n['minNotional'])>=0)
  except Exception:continue
  cands.append(i)
 plans,defer=S.plan(cands,CAP,CAP);need(len(plans)==1 and 1<len(plans[0][1])<=CAP,'NOT_BATCH_ELIGIBLE')
 return [i.symbol for i in plans[0][1]],len(cands)
def fetch_once(m):
 # Reuses pinned transport policy; single distinct compact query, no retry.
 need(not urllib.request.getproxies(),'CONFIGURED_PROXY_NOT_USED')
 opener=urllib.request.build_opener(m.NoRedirect(),urllib.request.HTTPSHandler(context=ssl.create_default_context()))
 req=urllib.request.Request(META,headers={'Accept':'application/json','User-Agent':'DF-FR-Public-Research-Snapshot/1.0'},method='GET')
 signal.signal(signal.SIGALRM,m.alarm);signal.setitimer(signal.ITIMER_REAL,m.MAX_SECONDS)
 try:
  with opener.open(req,timeout=m.MAX_SECONDS) as f:
   need(f.status==200 and f.geturl()==META,'HTTP_OR_REDIRECT')
   b=f.read(m.MAX_BYTES+1)
  need(0<len(b)<=m.MAX_BYTES,'RESPONSE_SIZE')
  return b
 finally:signal.setitimer(signal.ITIMER_REAL,0)
def directory():
 safe_dir(R);p,t,s,j,b,m=modules()
 need(private(R/'directory-authorized.json')==auth('ONE_COMPACT_SPOT_METADATA_GET_ONLY'),'AUTH')
 need(not urllib.request.getproxies(),'PROXY')
 save(R/'directory-attempt.json',{'requests_reserved':1,'scope':'ONE_COMPACT_SPOT_METADATA_GET_ONLY'})
 try:raw=fetch_once(m)
 except Exception as e:
  reason='HTTP_'+str(e.code) if isinstance(e,urllib.error.HTTPError) and e.code in (403,451,429,418) else 'HTTP_REJECTED' if isinstance(e,urllib.error.HTTPError) else 'TIMEOUT' if isinstance(e,(TimeoutError,m.Deadline)) else str(e) if type(e)is ValueError and str(e) in ('RESPONSE_SIZE','HTTP_OR_REDIRECT','CONFIGURED_PROXY_NOT_USED') else 'PUBLIC_NETWORK_OR_TLS'
  out={'status':'HOLD_DIRECTORY_ONCE','reason':reason,'requests':1,'connections':0,'market_values_output':0,'real_orders':0};save(R/'directory-technical.json',out);return out
 tm=time.monotonic_ns();tw=time.time_ns();save(R/'metadata.private.json',raw)
 exc=prior_exclusion(p);selected,eligible=choose(m.parse(raw),s,p,exc)
 cfg={'schema':'LOCAL_BATCH_PRELOCK_V1','boot':boot(),'received_mono':tm,'received_wall':tw,'excluded':sorted(exc),'symbols':selected,'private_catalog_sha':sha(R/'metadata.private.json'),'source_code_pins':source_pins(),'author_code_sha256':sha(Path(__file__)),'rank':'UNKNOWN'}
 save(R/'batch-prelock.private.json',cfg)
 out={'status':'PASS_BATCH_DIRECTORY_PRELOCK_ONLY','requests':1,'eligible_metadata':eligible,'selected':len(selected),'rank':'UNKNOWN','market_values_output':0,'connections':0,'real_orders':0};save(R/'directory-technical.json',out);return out
def config():
 p,t,s,j,b,m=modules();cfg=private(R/'batch-prelock.private.json')
 need(cfg['schema']=='LOCAL_BATCH_PRELOCK_V1' and cfg['boot']==boot() and 0<=time.monotonic_ns()-cfg['received_mono']<=AGE and 0<=time.time_ns()-cfg['received_wall']<=AGE,'METADATA_STALE')
 need(cfg['private_catalog_sha']==sha(R/'metadata.private.json') and cfg['source_code_pins']==source_pins() and cfg['author_code_sha256']==sha(Path(__file__)),'PRELOCK_PIN')
 exc=prior_exclusion(p);need(sorted(exc)==cfg['excluded'],'SOURCE_EXCLUSION_CHANGED')
 selected,_=choose(m.parse((R/'metadata.private.json').read_bytes()),s,p,exc);need(selected==cfg['symbols'],'CATALOG_RECOMPUTE')
 return (p,t,s,j,b,m),cfg
def run():
 safe_dir(R);mods,cfg=config();p,t,s,j,b,m=mods
 need(private(R/'run-authorized.json')=={**auth('ONE_COMBINED_SPOT_SOURCE_BOUNDED'),'selected_count':len(cfg['symbols']),'prelock_private_sha':sha(R/'batch-prelock.private.json')},'AUTH')
 need(p.websocket.__version__=='1.9.2' and not urllib.request.getproxies(),'NETWORK_ENV')
 # Validate fixed consumer before source request.
 need(len(p.C.candidates())==12,'MATERIAL')
 j.R=R;symbols=cfg['symbols'];url=WS+'/'.join(q.lower()+'@kline_1m' for q in symbols)
 out={'status':'HOLD','attempts':0,'handshake_101':0,'selected':len(symbols),'received_frames':0,'durable_witnesses':0,'closed_unique':0,'actual_lane_receipt_count':0,'local_held_lanes':0,'raw_market_values_output':0,'data_hashes_output':0,'economic_values_output':0,'real_orders':0}
 class LimitedSocket(t.ObservedWebSocket):
  def __init__(self,*args,**kw):super().__init__(*args,**kw);self.budget=s.ControlWindow(('SPOT','MARKET_DATA_ONLY'))
  def send_frame(self,frame):
   from websocket import ABNF
   kind='PONG' if frame.opcode==ABNF.OPCODE_PONG else 'PING' if frame.opcode==ABNF.OPCODE_PING else 'CONTROL'
   need(self.budget.allow(time.monotonic_ns(),kind),'OUTBOUND_RATE_LIMIT_HOLD')
   return super().send_frame(frame)
 # Preserve exact transport adapter; one class selection before connection.
 t.ObservedWebSocket=LimitedSocket
 ws=None;lanes=[]
 try:
  with ExitStack() as stack:
   # All symbols locked before any network. New/existing overlap fails closed.
   for q in symbols:
    fd=p.shared_fence(q);stack.callback(os.close,fd)
   for i,q in enumerate(symbols):
    path=R/('lane-%03d'%i);path.mkdir(mode=0o700)
    source=url+'#lane='+q;need(len(source)<=1024,'SOURCE_BINDING_LENGTH')
    route=b.BoundRoute('SPOT_COMBINED_BOUNDED',('SPOT',q),source,q,q.lower()+'@kline_1m',p.validate,p.P.safe_json,lambda raw,q=q:raw.get('s')==q)
    db=path/'live.sqlite';j.init(db,SCOPE,512,source=source);lanes.append((route,db))
   save(R/'run-attempt.json',{'requests_reserved':1,'retries':0,'scope':'ONE_COMBINED_SPOT_SOURCE_BOUNDED'})
   # lock witness before 101 receipt, all lane clocks identical.
   lw=time.time_ns();out['attempts']=1;p.websocket.enableTrace(False)
   ws=t.connect(url,timeout=10,redirect_limit=0,sslopt={'cert_reqs':ssl.CERT_REQUIRED,'check_hostname':True})
   need(ws.connected and ws.getstatus()==101,'CONNECT');out['handshake_101']=1
   cn,cw=time.monotonic_ns(),time.time_ns();writers=[b.Lane(r,stack.enter_context(r.writer(j,db,cn,cw,lw)),p.C.advance) for r,db in lanes]
   bridge=b.SharedReceiveBridge(writers,p.P.safe_json);feed=t.Feed(ws,R/'transport-failures-technical.jsonl');deadline=cn+DURATION*10**9
   while time.monotonic_ns()<deadline:
    remaining=(deadline-time.monotonic_ns())/1e9
    if remaining<=0:break
    try:
     v=bridge.receive_once(lambda:feed.recv(min(10,remaining)))
    except t.ReceiveOutcome as e:
     if e.category=='TRANSPORT_TIMEOUT' and remaining<=10 and time.monotonic_ns()>=deadline:break
     raise
    out['received_frames']+=1
    if bridge.stopped:raise ValueError('SHARD_HOLD')
   out['local_held_lanes']=len(bridge.blocked)
   out['status']='CLOSED_BOUNDED_SESSION'
 except Exception:
  out['status']='HOLD_BOUNDED_SOURCE_OR_DURABILITY'
 finally:
  if ws is not None:
   try:ws.shutdown()
   except Exception:out['status']='HOLD_TRANSPORT_SHUTDOWN'
  try:
   for route,db in lanes:
    q=j.status(db,source=route.source)
    need(q['sqlite_integrity_pass'] and q['active_sessions']==0,'JOURNAL_INTEGRITY_OR_ACTIVE')
    out['durable_witnesses']+=q['persisted_commit_witnesses'];out['closed_unique']+=q['closed_unique_records'];out['actual_lane_receipt_count']+=int(q['persisted_commit_witnesses']>0)
   if out['status']=='CLOSED_BOUNDED_SESSION' and out['closed_unique']==out['durable_witnesses'] and out['actual_lane_receipt_count']==len(symbols) and out['local_held_lanes']==0:out['status']='PASS_BOUNDED_BATCH_SOURCE_REFERENCE_ONLY'
   elif out['status']=='CLOSED_BOUNDED_SESSION':out['status']='HOLD_INCOMPLETE_BATCH_OR_LOCAL_LANES'
  except Exception:out['status']='HOLD_JOURNAL_READBACK'
  save(R/'run-technical.json',out)
 return out
if __name__=='__main__':
 os.umask(0o077);sys.dont_write_bytecode=True
 try:
  if sys.argv[1:]==['directory']:out=directory()
  elif sys.argv[1:]==['run']:out=run()
  else:raise ValueError('MODE')
  print(json.dumps(out,sort_keys=True));sys.exit(0 if out['status'].startswith('PASS_') else 78)
 except Exception:
  print('HOLD_LOCAL_PREPARATION_OR_AUTH');sys.exit(78)

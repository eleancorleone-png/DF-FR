"""Bounded single combined SPOT source pilot. No operation on import.
Metadata and source launch separately authorized; only private originals on D.
"""
import os,sys,json,time,stat,hashlib,ssl,signal,urllib.request,urllib.error,importlib.util,re,shutil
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
CAP=30;DURATION=5400;AGE=7200*10**9;SCOPE='ARRIVAL_REFERENCE_LOCAL_SOURCE_ONLY'
OLD=H/'df-fr-market-scale-combined-spot-r1-20261230-private'
OLD_PIN='8d365ed7f594aedce0636c8245f58c71ac141286918dfb9365bd3ce84aa02f89'
OLD_TERMINAL=H/'df-fr-resident-spot-r3r1-reboot-actual-cold-20261231/actual-cold-technical.json'
OLD_TERMINAL_PIN='f2b46f0f2fead7970cd37d39cd476994b06b09e561525eaa7188c3e2df262ea8'
PRIOR_PASS=H/'df-fr-pfr-fresh-spot-staging-20261231-private-r3'
PRIOR_PASS_PIN='5b90d206795a062d95fe2ba9831bbbe20bae55808814c16150b20724b3b0f9bb'
PRIOR_CODE_PIN='089e82b4fb6e4b40e7066ea259ecdea82713acd88b11c467c6a393ba07f3adcd'
LONG_CODE=H/'df-fr-pfr-spot-long-resident-20270101-private-r2/combined.py'
LONG_PRIOR=LONG_CODE.parent
PREVIOUS_APPROVAL=R/'previous-cold-approved.private.json'
PREVIOUS_COLD=R/'previous-cold-readback.safe.json'
LONG_CODE_PIN='9fad6f73a7ab0a56f3ff11a4e8668594a45fe4a1acd4344ac3ba1df3c310b919'
MIN_D_FREE=10*1024**3;EPOCH_MARGIN=20;STOP=False
class NominalDeadline(ValueError):pass
class StopRequested(ValueError):pass
def request_stop(*_):
 global STOP
 STOP=True
DIRECTORY_SCOPE='PFR_PREHEAT_RESIDENT_SPOT_DIRECTORY_GET_ONLY';RUN_SCOPE='PFR_PREHEAT_RESIDENT_SPOT_SOURCE_ONLY_5400'
VALID=re.compile(r'[A-Z0-9]{1,30}USDT\Z');FROZEN={'BTC','ETH','SOL'}
def need(x,c='LOCAL_PREPARATION'):
 if not x:raise ValueError(c)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def load(n,p):
 need(p.is_file() and not p.is_symlink() and sha(p)==PIN[p],'CODE_PIN')
 s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);sys.modules[n]=m;s.loader.exec_module(m);return m
def safe_dir(p):need(p.is_dir() and not p.is_symlink() and stat.S_IMODE(p.stat().st_mode)==0o700,'PRIVATE_DIRECTORY')
def private_bytes(p):
 # Verify the opened inode, not a prior lstat; do not follow symlinks.
 fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
 try:
  st=os.fstat(fd)
  need(stat.S_ISREG(st.st_mode) and stat.S_IMODE(st.st_mode)==0o600,'PRIVATE_FILE')
  with os.fdopen(os.dup(fd),'rb') as f:return f.read(16*1024*1024+1)
 finally:os.close(fd)
def private(p):
 return json.loads(private_bytes(p))
def save(p,x):
 safe_dir(p.parent)
 raw=x if type(x)is bytes else (json.dumps(x,sort_keys=True,allow_nan=False)+'\n').encode()
 fd=os.open(p,os.O_CREAT|os.O_EXCL|os.O_WRONLY|os.O_NOFOLLOW,0o600)
 try:
  with os.fdopen(fd,'wb') as f:f.write(raw);f.flush();os.fsync(f.fileno())
 finally:
  d=os.open(p.parent,os.O_DIRECTORY);os.fsync(d);os.close(d)
def boot():return Path('/proc/sys/kernel/random/boot_id').read_text().strip()
def source_pins():return {**{str(p):h for p,h in PIN.items()},str(OLD/'combined.py'):OLD_PIN,str(OLD_TERMINAL):OLD_TERMINAL_PIN,str(PRIOR_PASS/'combined.py'):PRIOR_CODE_PIN,str(PRIOR_PASS/'run-technical.json'):PRIOR_PASS_PIN,str(LONG_CODE):LONG_CODE_PIN,**predecessor_pins()}
def predecessor_pins():
 _,pins=long_predecessor();return pins
def auth(k):return {'scope':k,'code_sha256':sha(Path(__file__)),'source_code_pins':source_pins()}
def modules():
 sys.path.insert(0,str(SN.parent));m=load('batch_snapshot_original',SN);sys.path.pop(0)
 p=load('batch_P',P)
 need(all(f.is_file() and not f.is_symlink() and sha(f)==h for f,h in {**p.PINS,**p.G.PINS,**p.C.PINS}.items()),'TRANSITIVE_CODE_PIN')
 return p,load('batch_T',T),load('batch_S',N/'scale.py'),load('batch_J',N/'journal_candidate.py'),load('batch_B',N/'shared_bridge.py'),m
def host_guard():
 need((OLD/'combined.py').is_file() and not (OLD/'combined.py').is_symlink() and sha(OLD/'combined.py')==OLD_PIN,'PARENT_PIN')
 need(OLD_TERMINAL.is_file() and not OLD_TERMINAL.is_symlink() and sha(OLD_TERMINAL)==OLD_TERMINAL_PIN,'OLD_TERMINAL_PIN')
 z=json.loads(OLD_TERMINAL.read_bytes())
 need(z.get('restart')=='NOT_ALLOWED' and z.get('last_hold',{}).get('transport_category')=='UNKNOWN_TRANSPORT' and z.get('outcomes',{}).get('HOLD')==1,'OLD_HOLD_RETAINED')
 need(sha(PRIOR_PASS/'combined.py')==PRIOR_CODE_PIN and sha(PRIOR_PASS/'run-technical.json')==PRIOR_PASS_PIN,'PRIOR_SUCCESS_PIN')
 z=private(PRIOR_PASS/'run-technical.json')
 need(z.get('status')=='PASS_PFR_FRESH_BOUNDED_SPOT_SOURCE_ONLY' and z['selected']==z['actual_lane_receipt_count']==30 and z['closed_unique']==z['durable_witnesses']==240 and z['local_held_lanes']==0,'PRIOR_SUCCESS_NOT_OLD_HOLD')
 a=private(PRIOR_PASS/'run-authorized.json');prior=private(PRIOR_PASS/'batch-prelock.private.json')
 need(a=={'scope':'PFR_ONE_FRESH_SPOT_SOURCE_ONLY_BOUNDED','code_sha256':PRIOR_CODE_PIN,'source_code_pins':prior['source_code_pins'],'selected_count':30,'prelock_private_sha':hashlib.sha256(private_bytes(PRIOR_PASS/'batch-prelock.private.json')).hexdigest()},'PRIOR_PASS_PRELOCK_BINDING')
 long_predecessor()
 disk_guard()
def long_predecessor():
 # Prior source success, not automatic re-run: exact one reserved attempt and pinned private identity.
 safe_dir(LONG_PRIOR);need(sha(LONG_CODE)==LONG_CODE_PIN,'LONG_PRIOR_CODE')
 approval_raw=private_bytes(PREVIOUS_APPROVAL);approval=json.loads(approval_raw)
 cold_raw=private_bytes(PREVIOUS_COLD);cold=json.loads(cold_raw)
 raw=private_bytes(LONG_PRIOR/'run-technical.json');z=json.loads(raw)
 prior_raw=private_bytes(LONG_PRIOR/'batch-prelock.private.json');prior=json.loads(prior_raw)
 auth_raw=private_bytes(LONG_PRIOR/'run-authorized.json');a=json.loads(auth_raw)
 nums=('selected','actual_lane_receipt_count','closed_unique','durable_witnesses','attempts','handshake_101','local_held_lanes','real_orders','raw_market_values_output','economic_values_output','data_hashes_output')
 need(type(z)is dict and all(type(z.get(k))is int for k in nums) and z['status']=='PASS_PFR_FRESH_BOUNDED_SPOT_SOURCE_ONLY' and z['selected']==z['actual_lane_receipt_count']==30 and z['closed_unique']==z['durable_witnesses'] and z['closed_unique']>=30 and z['attempts']==z['handshake_101']==1 and all(z[k]==0 for k in nums[6:]),'LONG_PRIOR_NOT_COMPLETE')
 syms=prior.get('symbols');need(type(syms)is list and len(syms)==30 and len(set(syms))==30 and all(type(x)is str and VALID.fullmatch(x) for x in syms),'LONG_PRIOR_COHORT')
 need(a=={'scope':'PFR_LONG_RESIDENT_SPOT_SOURCE_ONLY_1800','code_sha256':LONG_CODE_PIN,'source_code_pins':prior['source_code_pins'],'selected_count':30,'prelock_private_sha':hashlib.sha256(private_bytes(LONG_PRIOR/'batch-prelock.private.json')).hexdigest()},'LONG_PRIOR_AUTH')
 v=private(LONG_PRIOR/'run-attempt.json');need(type(v.get('connections_reserved'))is int and type(v.get('retries'))is int and v=={'connections_reserved':1,'retries':0,'scope':'PFR_LONG_RESIDENT_SPOT_SOURCE_ONLY_1800'},'LONG_PRIOR_RESERVATION')
 h=lambda data:hashlib.sha256(data).hexdigest()
 expected_cold={'schema':'PFR_PREDECESSOR_COLD_READBACK_V1','status':'PASS_INDEPENDENT_PREDECESSOR_READBACK','predecessor_code_sha256':LONG_CODE_PIN,'terminal_sha256':h(raw),'selected':30,'actual_lanes':30,'closed_unique':z['closed_unique'],'durable_witnesses':z['durable_witnesses'],'active_sessions':0,'released_writer_locks':30,'released_source_fences':30,'independent_checks':cold.get('independent_checks'),'real_orders':0,'economic_values_output':0}
 integers=('selected','actual_lanes','closed_unique','durable_witnesses','active_sessions','released_writer_locks','released_source_fences','independent_checks','real_orders','economic_values_output')
 need(type(cold)is dict and all(type(cold.get(k))is int for k in integers) and cold['independent_checks']>0 and cold==expected_cold,'PREVIOUS_COLD_READBACK')
 expected_approval={'schema':'PFR_PREDECESSOR_ROOT_APPROVAL_V1','scope':RUN_SCOPE,'predecessor_code_sha256':LONG_CODE_PIN,'predecessor_terminal_sha256':h(raw),'predecessor_prelock_private_sha256':h(prior_raw),'predecessor_auth_private_sha256':h(auth_raw),'independent_receipt_path':str(PREVIOUS_COLD),'independent_receipt_sha256':h(cold_raw),'selected':30,'durable_witnesses':z['durable_witnesses'],'independent_status':'PASS_INDEPENDENT_PREDECESSOR_READBACK'}
 need(type(approval)is dict and type(approval.get('selected'))is int and type(approval.get('durable_witnesses'))is int and approval==expected_approval,'PREVIOUS_ROOT_APPROVAL')
 return syms,{str(LONG_PRIOR/'run-technical.json'):approval['predecessor_terminal_sha256'],str(PREVIOUS_COLD):approval['independent_receipt_sha256'],str(PREVIOUS_APPROVAL):h(approval_raw)}
def disk_guard():need(shutil.disk_usage('/mnt/d').free>=MIN_D_FREE,'D_PHYSICAL_CAPACITY')
def lease_remaining(cfg,now_boot,now_mono,now_wall):
 m,w=cfg.get('received_mono'),cfg.get('received_wall')
 need(cfg.get('boot')==now_boot and all(type(x) is int for x in (m,w,now_mono,now_wall)) and 0<=m<=now_mono and 0<=w<=now_wall,'METADATA_CLOCK_OR_BOOT')
 return min(AGE-(now_mono-m),AGE-(now_wall-w))
def remaining(cfg):return lease_remaining(cfg,boot(),time.monotonic_ns(),time.time_ns())
def receive_cutoff(remaining_ns,now,deadline):
 need(remaining_ns>0 and type(now)is int,'SOURCE_LEASE_OR_CLOCK')
 if STOP:raise StopRequested('STOP_REQUESTED')
 if now>=deadline:raise NominalDeadline('NOMINAL_EPOCH_END')
 return min(10,remaining_ns/1e9,(deadline-now)/1e9)
def bounded_receive(feed,deadline,cfg):
 budget=receive_cutoff(remaining(cfg),time.monotonic_ns(),deadline)
 wire=feed.recv(budget)
 # A late frame must never enter the writer; no attempt to reconstruct a gap.
 receive_cutoff(remaining(cfg),time.monotonic_ns(),deadline)
 return wire
def technical_consumer(state,event):
 i=event['record_index'];sid=event['session_id']
 need((state is None and i==1) or (type(state)is dict and state.get('index')==i-1 and state.get('session')==sid),'SOURCE_TECHNICAL_SEQUENCE')
 return {'state':{'index':i,'session':sid},'receipt':{'record_index':i,'scope':'PFR_SPOT_SOURCE_ONLY_NO_ECONOMICS'}}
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
 # Explicitly retain every prior bounded cohort identity, even if its source
 # fence is missing after a future external change. Never display identities.
 old=private(OLD/'batch-prelock.private.json');syms=old.get('symbols')
 need(type(syms)is list and len(syms)==30 and len(set(syms))==30 and all(type(x)is str and VALID.fullmatch(x) for x in syms),'OLD_COHORT')
 out.update(x[:-4] for x in syms)
 prior=private(PRIOR_PASS/'batch-prelock.private.json');syms=prior.get('symbols')
 need(type(syms)is list and len(syms)==30 and len(set(syms))==30 and all(type(x)is str and VALID.fullmatch(x) for x in syms),'PREVIOUS_PASS_COHORT')
 out.update(x[:-4] for x in syms)
 long_syms,_=long_predecessor();need(not set(long_syms)&(set(old['symbols'])|set(prior['symbols'])),'LONG_PRIOR_PREVIOUS_DUP')
 out.update(x[:-4] for x in long_syms)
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
 plans,defer=S.plan(cands,CAP,CAP);need(len(plans)==1 and len(plans[0][1])==CAP,'NOT_BATCH_ELIGIBLE')
 selected=[]
 for i in plans[0][1]:
  tentative=selected+[i.symbol]
  url=WS+'/'.join(q.lower()+'@kline_1m' for q in tentative)
  if any(len(url+'#lane='+q)>1024 for q in tentative):break
  selected=tentative
 need(len(selected)==CAP,'SOURCE_BINDING_WIDTH_OR_LENGTH')
 return selected,len(cands)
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
 safe_dir(R);host_guard();p,t,s,j,b,m=modules()
 need(private(R/'directory-authorized.json')==auth(DIRECTORY_SCOPE),'AUTH')
 need(not urllib.request.getproxies(),'PROXY')
 save(R/'directory-attempt.json',{'requests_reserved':1,'scope':DIRECTORY_SCOPE})
 try:raw=fetch_once(m)
 except Exception as e:
  reason='HTTP_'+str(e.code) if isinstance(e,urllib.error.HTTPError) and e.code in (403,451,429,418) else 'HTTP_REJECTED' if isinstance(e,urllib.error.HTTPError) else 'TIMEOUT' if isinstance(e,(TimeoutError,m.Deadline)) else str(e) if type(e)is ValueError and str(e) in ('RESPONSE_SIZE','HTTP_OR_REDIRECT','CONFIGURED_PROXY_NOT_USED') else 'PUBLIC_NETWORK_OR_TLS'
  out={'status':'HOLD_DIRECTORY_ONCE','reason':reason,'requests':1,'connections':0,'market_values_output':0,'real_orders':0};save(R/'directory-technical.json',out);return out
 tm=time.monotonic_ns();tw=time.time_ns();save(R/'metadata.private.json',raw)
 exc=prior_exclusion(p);selected,eligible=choose(m.parse(raw),s,p,exc)
 cfg={'schema':'LOCAL_BATCH_PRELOCK_V1','boot':boot(),'received_mono':tm,'received_wall':tw,'excluded':sorted(exc),'symbols':selected,'eligible_metadata':eligible,'private_catalog_sha':sha(R/'metadata.private.json'),'source_code_pins':source_pins(),'author_code_sha256':sha(Path(__file__)),'rank':'UNKNOWN'}
 save(R/'batch-prelock.private.json',cfg)
 out={'status':'PASS_BATCH_DIRECTORY_PRELOCK_ONLY','requests':1,'eligible_metadata':eligible,'selected':len(selected),'rank':'UNKNOWN','market_values_output':0,'connections':0,'real_orders':0};save(R/'directory-technical.json',out);return out
def directory_proof(cfg,min_lease=None):
 # Both direct actual run and read-only stage gate require this complete
 # immutable proof; a prelock or separate run approval is not sufficient.
 safe_dir(R)
 need(type(cfg)is dict and private(R/'batch-prelock.private.json')==cfg,'DIRECTORY_PRELOCK')
 need(cfg.get('schema')=='LOCAL_BATCH_PRELOCK_V1' and remaining(cfg)>=((DURATION+EPOCH_MARGIN)*10**9 if min_lease is None else min_lease),'METADATA_STALE_OR_LEASE')
 need(cfg.get('source_code_pins')==source_pins() and cfg.get('author_code_sha256')==sha(Path(__file__)),'PRELOCK_PIN')
 syms=cfg.get('symbols');eligible=cfg.get('eligible_metadata')
 need(type(syms)is list and len(syms)==CAP and all(type(x)is str and VALID.fullmatch(x) for x in syms) and len(set(syms))==len(syms) and type(eligible)is int and eligible>=len(syms),'DIRECTORY_SELECTION')
 need(private(R/'directory-authorized.json')==auth(DIRECTORY_SCOPE),'DIRECTORY_AUTH')
 a=private(R/'directory-attempt.json')
 need(type(a)is dict and type(a.get('requests_reserved'))is int and a=={'requests_reserved':1,'scope':DIRECTORY_SCOPE},'DIRECTORY_RESERVATION')
 raw=private_bytes(R/'metadata.private.json')
 need(0<len(raw)<=16*1024*1024 and hashlib.sha256(raw).hexdigest()==cfg.get('private_catalog_sha'),'DIRECTORY_RAW_PIN')
 z=private(R/'directory-technical.json')
 expected={'status':'PASS_BATCH_DIRECTORY_PRELOCK_ONLY','requests':1,'eligible_metadata':eligible,'selected':len(syms),'rank':'UNKNOWN','market_values_output':0,'connections':0,'real_orders':0}
 need(type(z)is dict and all(type(z.get(k)) is int for k in ('requests','eligible_metadata','selected','market_values_output','connections','real_orders')) and z==expected,'DIRECTORY_TERMINAL_PASS')
 return raw
def config():
 p,t,s,j,b,m=modules();cfg=private(R/'batch-prelock.private.json')
 raw=directory_proof(cfg)
 exc=prior_exclusion(p);need(sorted(exc)==cfg['excluded'],'SOURCE_EXCLUSION_CHANGED')
 selected,eligible=choose(m.parse(raw),s,p,exc);need(selected==cfg['symbols'] and eligible==cfg['eligible_metadata'],'CATALOG_RECOMPUTE')
 return (p,t,s,j,b,m),cfg
def run():
 safe_dir(R);host_guard();mods,cfg=config();p,t,s,j,b,m=mods
 signal.signal(signal.SIGTERM,request_stop);signal.signal(signal.SIGINT,request_stop)
 need(private(R/'run-authorized.json')=={**auth(RUN_SCOPE),'selected_count':len(cfg['symbols']),'prelock_private_sha':sha(R/'batch-prelock.private.json')},'AUTH')
 need(p.websocket.__version__=='1.9.2' and not urllib.request.getproxies(),'NETWORK_ENV')
 # No economics or candidate generator: new source-only technical consumer.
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
 directory_proof(cfg) # exact proof recheck before reservation
 need(not STOP,'STOP_BEFORE_RESERVATION')
 save(R/'run-attempt.json',{'connections_reserved':1,'retries':0,'scope':RUN_SCOPE})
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
   host_guard();directory_proof(cfg) # recheck same bytes and lease under fresh lane fences
   if STOP:raise StopRequested('STOP_PRECONNECT')
   # lock witness before 101 receipt, all lane clocks identical.
   lw=time.time_ns();out['attempts']=1;p.websocket.enableTrace(False)
   ws=t.connect(url,timeout=10,redirect_limit=0,sslopt={'cert_reqs':ssl.CERT_REQUIRED,'check_hostname':True})
   need(ws.connected and ws.getstatus()==101,'CONNECT');out['handshake_101']=1
   cn,cw=time.monotonic_ns(),time.time_ns();writers=[b.Lane(r,stack.enter_context(r.writer(j,db,cn,cw,lw)),technical_consumer) for r,db in lanes]
   bridge=b.SharedReceiveBridge(writers,p.P.safe_json);feed=t.Feed(ws,R/'transport-failures-technical.jsonl');deadline=cn+DURATION*10**9
   next_disk_check=cn+60*10**9
   while time.monotonic_ns()<deadline and not STOP:
    if time.monotonic_ns()>=next_disk_check:
     disk_guard();next_disk_check=time.monotonic_ns()+60*10**9
    remaining_seconds=(deadline-time.monotonic_ns())/1e9
    if remaining_seconds<=0:break
    try:
     v=bridge.receive_once(lambda:bounded_receive(feed,deadline,cfg))
    except (NominalDeadline,StopRequested):break
    except t.ReceiveOutcome as e:
     if e.category=='TRANSPORT_TIMEOUT' and (STOP or (remaining_seconds<=10 and time.monotonic_ns()>=deadline)):break
     raise
    out['received_frames']+=1
    if bridge.stopped:raise ValueError('SHARD_HOLD')
   out['local_held_lanes']=len(bridge.blocked)
   out['status']='STOPPED_REQUESTED' if STOP else 'CLOSED_BOUNDED_SESSION'
 except StopRequested:
  out['status']='STOPPED_REQUESTED'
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
   if out['status']=='CLOSED_BOUNDED_SESSION' and out['closed_unique']==out['durable_witnesses'] and out['actual_lane_receipt_count']==len(symbols) and out['local_held_lanes']==0:out['status']='PASS_PFR_FRESH_BOUNDED_SPOT_SOURCE_ONLY'
   elif out['status']=='CLOSED_BOUNDED_SESSION':out['status']='HOLD_INCOMPLETE_BATCH_OR_LOCAL_LANES'
   elif out['status']=='STOPPED_REQUESTED' and out['closed_unique']!=out['durable_witnesses']:out['status']='HOLD_STOP_DURABILITY_UNKNOWN'
  except Exception:out['status']='HOLD_JOURNAL_READBACK'
  save(R/'run-technical.json',out)
 return out
if __name__=='__main__':
 os.umask(0o077);sys.dont_write_bytecode=True
 try:
  if sys.argv[1:]==['directory']:out=directory()
  elif sys.argv[1:]==['run']:out=run()
  else:raise ValueError('MODE')
  print(json.dumps(out,sort_keys=True));sys.exit(0 if out['status'].startswith('PASS_') or out['status']=='STOPPED_REQUESTED' else 78)
 except Exception:
  print('HOLD_LOCAL_PREPARATION_OR_AUTH');sys.exit(78)

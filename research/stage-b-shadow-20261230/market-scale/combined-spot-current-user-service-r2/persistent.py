"""Persistent current-user combined Spot research candidate.
No network on import, prepare, or preflight. Explicit bounded proof prerequisite.
Fixed cohort and one durable DB per lane across independent epochs; no warmup splice.
"""
import os,sys,json,time,ssl,signal,urllib.request,importlib.util,stat,fcntl
from pathlib import Path
from contextlib import ExitStack
R=Path(__file__).resolve().parent;H=Path.home()
OLD=H/'df-fr-market-scale-combined-spot-r1-20261230-private'
OLD_PIN='8d365ed7f594aedce0636c8245f58c71ac141286918dfb9365bd3ce84aa02f89'
LIMIT=480;MAX_EPOCHS=15;CAPACITY=512;EPOCH_MARGIN=20
class Termination(Exception):pass
class NominalDeadline(Exception):pass
def need(x,c='LOCAL_PREPARATION'):
 if not x:raise ValueError(c)
def sha(p):
 import hashlib
 return hashlib.sha256(p.read_bytes()).hexdigest()
def original():
 f=OLD/'combined.py';need(f.is_file() and not f.is_symlink() and sha(f)==OLD_PIN,'OLD_CODE')
 sp=importlib.util.spec_from_file_location('bounded_original',f);m=importlib.util.module_from_spec(sp);sp.loader.exec_module(m);return m
def auth(c):return {'scope':'OWNER_AUTHORIZED_CURRENT_USER_COMBINED_SPOT_SERVICE','service_code_sha256':sha(Path(__file__)),'bounded_code_sha256':OLD_PIN,'unit_sha256':sha(R/'df-fr-spot-combined-r1.service'),'binding_private_sha256':c.sha(R/'binding.private.json')}
def terminal_pass(r,n):
 return r.get('status')=='PASS_BOUNDED_BATCH_SOURCE_REFERENCE_ONLY' and r.get('attempts')==r.get('handshake_101')==1 and r.get('selected')==r.get('actual_lane_receipt_count')==n and r.get('local_held_lanes')==0 and type(r.get('closed_unique')) is int and r['closed_unique']==r.get('durable_witnesses') and r['closed_unique']>=n and r.get('real_orders')==0
def remaining_ns(boot_id,mono,wall,now_boot,now_mono,now_wall,age):
 if boot_id!=now_boot or any(type(v)is not int for v in (mono,wall,now_mono,now_wall,age)) or not(0<=mono<=now_mono and 0<=wall<=now_wall):return -1
 return min(age-(now_mono-mono),age-(now_wall-wall))
def remaining(c,cfg):
 return remaining_ns(cfg['boot'],cfg['metadata_received_mono'],cfg['metadata_received_wall'],c.boot(),time.monotonic_ns(),time.time_ns(),c.AGE)
def enough_epoch(c,cfg):return remaining(c,cfg)>=(LIMIT+EPOCH_MARGIN)*10**9
def identity_base(c,f,selected):
 data=c.private(f)
 if type(data.get('symbols'))is list:
  syms=data['symbols'];need(all(type(x)is str and c.VALID.fullmatch(x) for x in syms),'SOURCE_IDENTITY_SCHEMA')
  need(not ({q[:-4] for q in syms}&selected),'SOURCE_IDENTITY_SELECTED_OVERLAP')
 else:
  x=data.get('identity',data);need(type(x)is dict and type(x.get('base_asset'))is str and type(x.get('symbol'))is str,'SOURCE_IDENTITY_SCHEMA')
  need(x['base_asset'] not in selected and not any(x['symbol']==q+'USDT' for q in selected),'SOURCE_IDENTITY_SELECTED_OVERLAP')
def identity_census(c,p,selected):
 # Independently inspect registered source bindings, not merely union with
 # our own existing fence names. The bounded predecessor is one exact allowed
 # source path; all other candidate/active/HOLD bindings are disjoint.
 required={p.ROOT/'lane-01/binding.private.json',p.ROOT.parent/'spot-expansion-r2/lane-02/binding.private.json',p.ROOT.parent/'spot-metadata-refresh-lane-r1/lane-03/binding.private.json',H/'df-fr-usdm-parameterized-source-20261229-private/lane-002/config.private.json',H/'df-fr-usdm-expansion-r2-20261229-private/lane-003/binding.private.json',H/'df-fr-coinm-source-20261229-private/perp/binding.private.json',H/'df-fr-coinm-source-20261229-private/dated/binding.private.json',H/'df-fr-spot-metadata-refresh-20261230-private/prelock.private.json',H/'df-fr-daily-prototype-public-warmup-20261229-private/binding.private.json'}
 paths=set(required)
 for pattern in ('df-fr-spot-*','df-fr-usdm-*','df-fr-coinm-*','df-fr-daily-prototype*','df-fr-market-scale-*','df-fr-shared-arrival-journal-*'):
  for top in H.glob(pattern):
   if top in (R,OLD) or not top.is_dir() or top.is_symlink():continue
   for name in ('binding.private.json','config.private.json','batch-prelock.private.json'):
    for glob in (name,'*/'+name,'*/*/'+name,'*/*/*/'+name):
     for f in top.glob(glob):
      need(not f.is_symlink() and f.is_file() and f.resolve().is_relative_to(top.resolve()),'SOURCE_IDENTITY_PATH')
      paths.add(f)
 pins={}
 for f in sorted(paths):
  identity_base(c,f,selected);pins[str(f)]=c.sha(f)
 return pins
def bounded_fences_released(p,symbols):
 # No creation, deletion, ownership transfer or actual source access.
 root=p.ROOT/'source-fences';need(root.is_dir() and not root.is_symlink() and stat.S_IMODE(root.stat().st_mode)==0o700,'SOURCE_FENCE_ROOT')
 with ExitStack() as stack:
  for q in symbols:
   fd=os.open(root/(q+'.lock'),os.O_RDWR|os.O_NOFOLLOW);stack.callback(os.close,fd)
   st=os.fstat(fd);need(stat.S_ISREG(st.st_mode) and stat.S_IMODE(st.st_mode)==0o600,'SOURCE_FENCE_MODE')
   fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
 return True
def receive_budget(deadline,now,meta_remaining):
 need(meta_remaining>0,'HOLD_METADATA_EXPIRY')
 if now>=deadline:raise NominalDeadline('NOMINAL_ROTATION_CUTOFF')
 return min(10,(deadline-now)/1e9,meta_remaining/1e9)
def bounded_receive(feed,deadline,metadata_remaining,mono=time.monotonic_ns):
 budget=receive_budget(deadline,mono(),metadata_remaining())
 wire=feed.recv(budget)
 # A recv may consume control frames and return late despite socket timeout.
 # Drop the late frame before SharedReceiveBridge can reach Writer/consumer.
 receive_budget(deadline,mono(),metadata_remaining())
 return wire
def config(require_bound=False):
 c=original();p,t,s,j,b,m=c.modules();cfg=c.private(OLD/'batch-prelock.private.json')
 need(cfg['schema']=='LOCAL_BATCH_PRELOCK_V1' and cfg['boot']==c.boot() and 0<=time.monotonic_ns()-cfg['received_mono']<=c.AGE and 0<=time.time_ns()-cfg['received_wall']<=c.AGE,'METADATA_STALE')
 need(cfg['private_catalog_sha']==c.sha(OLD/'metadata.private.json') and cfg['source_code_pins']==c.source_pins() and cfg['author_code_sha256']==OLD_PIN,'PRELOCK_PIN')
 selected,_=c.choose(m.parse((OLD/'metadata.private.json').read_bytes()),s,p,set(cfg['excluded']));need(selected==cfg['symbols'],'CATALOG_RECOMPUTE')
 # Bounded session created one persistent fence file per symbol; all prior
 # exclusions must still exist, no unreviewed overlapping sources.
 expected=set(cfg['excluded'])|{q[:-4] for q in selected};need(p.ROOT.is_dir() and expected<=c.prior_exclusion(p),'SOURCE_EXCLUSION_CHANGED')
 proof=c.private(OLD/'run-technical.json');need(terminal_pass(proof,len(selected)),'BOUNDED_NOT_COMPLETE')
 identity_pins=identity_census(c,p,{q[:-4] for q in selected})
 need(all(f.is_file() and not f.is_symlink() and sha(f)==v for f,v in {**p.PINS,**p.G.PINS,**p.C.PINS}.items()),'TRANSITIVE_PIN')
 if not require_bound:need(bounded_fences_released(p,selected),'BOUNDED_FENCE_NOT_RELEASED')
 url=c.WS+'/'.join(q.lower()+'@kline_1m' for q in selected)
 # Only count/status from old completed bounded DBs. No old state reused.
 j.R=OLD;w=0
 for i,q in enumerate(selected) if not require_bound else []:
  db=OLD/('lane-%03d'%i)/'live.sqlite';v=j.status(db,source=url+'#lane='+q)
  need(v['sqlite_integrity_pass'] and v['active_sessions']==0 and v['closed_unique_records']==v['persisted_commit_witnesses']>0 and v['hold_segments']==0,'OLD_LANE_NOT_CLOSED');w+=v['persisted_commit_witnesses']
 if not require_bound:need(w==proof['durable_witnesses'],'OLD_WITNESS_COUNTS')
 binding={'schema':'COMBINED_CURRENT_USER_PERSISTENT_V1','source_prelock_private_sha':c.sha(OLD/'batch-prelock.private.json'),'bounded_technical_sha':c.sha(OLD/'run-technical.json'),'bounded_code_sha':OLD_PIN,'symbols':selected,'boot':cfg['boot'],'metadata_received_mono':cfg['received_mono'],'metadata_received_wall':cfg['received_wall'],'service_code_sha':sha(Path(__file__)),'unit_sha':sha(R/'df-fr-spot-combined-r1.service'),'source_code_pins':c.source_pins(),'scope':c.SCOPE,'max_epochs':MAX_EPOCHS,'duration':LIMIT,'capacity':CAPACITY,'source_identity_pins_private':identity_pins,'transitive_sources':{str(f):v for f,v in {**p.PINS,**p.G.PINS,**p.C.PINS}.items()}}
 if require_bound:
  fixed=c.private(R/'binding.private.json')
  previous=fixed.get('source_identity_pins_private');need(type(previous)is dict and all(identity_pins.get(k)==v for k,v in previous.items()),'PRIOR_SOURCE_IDENTITY_CHANGED')
  binding['source_identity_pins_private']=previous
  need(fixed==binding,'PRIVATE_BINDING_CHANGED')
 need(enough_epoch(c,binding),'HOLD_METADATA_FULL_EPOCH_UNAVAILABLE')
 j.R=R
 return c,(p,t,s,j,b,m),binding
def prepare():
 c,mods,bind=config();c.safe_dir(R)
 need(not any((R/x).exists() for x in ('binding.private.json','start-authorized.json','epochs','lanes')),'ALREADY_PREPARED')
 c.save(R/'binding.private.json',bind)
 out={'status':'PASS_PERSISTENT_PRELOCK_ONLY','selected':len(bind['symbols']),'bounded_closed_proof':True,'bounded_fence_release_verified':True,'source_identity_path_count':len(bind['source_identity_pins_private']),'transitive_pin_count':len(bind['transitive_sources']),'new_connection_requests':0,'actual_activation':False,'market_values_output':0,'data_hashes_output':0,'real_orders':0};c.save(R/'prepare-technical.json',out);return out
def previous(c,epochs,n):
 names=sorted(x.name for x in epochs.iterdir())
 need(names==['epoch-%03d'%i for i in range(1,len(names)+1)] and len(names)<MAX_EPOCHS,'EPOCH_CAP_OR_LAYOUT')
 if not names:return 1,set(),0
 prior_blocked=set();prior_w=0
 for i,name in enumerate(names,1):
  e=epochs/name;c.safe_dir(e)
  attempt=c.private(e/'attempt.json');end=c.private(e/'terminal.private.json')
  need(attempt=={'epoch':i,'attempts_reserved':1,'no_retry_in_process':True} and end['epoch']==i and end['restart']=='ALLOW_CONTROLLED_75' and end['all_witnessed'] is True,'UNCERTAIN_PRIOR_EPOCH')
  need(type(end['blocked'])is list and len(set(end['blocked']))==len(end['blocked']) and all(type(z)is int and 0<=z<n for z in end['blocked']),'BLOCKED_LIST')
  need(prior_blocked<=set(end['blocked']) and type(end['cumulative_witnesses'])is int and end['cumulative_witnesses']>=prior_w,'PRIOR_HISTORY_ORDER');prior_blocked=set(end['blocked']);prior_w=end['cumulative_witnesses']
 last=c.private(epochs/names[-1]/'terminal.private.json')
 need(type(last['cumulative_witnesses'])is int and last['cumulative_witnesses']>=0,'WITNESS_COUNT')
 return len(names)+1,set(last['blocked']),last['cumulative_witnesses']
def mkdir(p):
 if not p.exists():p.mkdir(mode=0o700)
 need(p.is_dir() and not p.is_symlink() and stat.S_IMODE(p.stat().st_mode)==0o700,'PRIVATE_DIR')
def term(*_):raise Termination('STOP_REQUESTED')
def _run_locked():
 c,mods,cfg=config(True);p,t,s,j,b,m=mods
 need(c.private(R/'start-authorized.json')==auth(c),'AUTH')
 need(p.websocket.__version__=='1.9.2' and not urllib.request.getproxies(),'NETWORK_ENV')
 need(len(p.C.candidates())==12,'MATERIAL');signal.signal(signal.SIGTERM,term);signal.signal(signal.SIGINT,term)
 mkdir(R/'epochs');mkdir(R/'lanes')
 symbols=cfg['symbols'];url=c.WS+'/'.join(q.lower()+'@kline_1m' for q in symbols)
 ep,blocked,old_w=previous(c,R/'epochs',len(symbols));need(len(blocked)<len(symbols),'ALL_LANES_HELD')
 e=R/'epochs'/('epoch-%03d'%ep)
 ws=None;lanes=[];bridge=None;result='HOLD_LOCAL_PREPARATION';attempted=False;established=False;safe_exit=False;new_blocked=set(blocked);frame_count=0;baseline=[]
 class LimitedSocket(t.ObservedWebSocket):
  def __init__(self,*args,**kw):super().__init__(*args,**kw);self.budget=s.ControlWindow(('SPOT','MARKET_DATA_ONLY'))
  def send_frame(self,frame):
   from websocket import ABNF
   kind='PONG' if frame.opcode==ABNF.OPCODE_PONG else 'PING' if frame.opcode==ABNF.OPCODE_PING else 'CONTROL'
   need(self.budget.allow(time.monotonic_ns(),kind),'OUTBOUND_RATE_LIMIT_HOLD')
   return super().send_frame(frame)
 t.ObservedWebSocket=LimitedSocket
 try:
  with ExitStack() as stack:
   for q in symbols:
    fd=p.shared_fence(q);stack.callback(os.close,fd)
   for i,q in enumerate(symbols):
    d=R/'lanes'/('lane-%03d'%i);db=d/'live.sqlite';source=url+'#lane='+q
    need(len(source)<=1024,'SOURCE_BINDING_LENGTH')
    if ep==1:need(not d.exists(),'FIRST_LANE_ALREADY_EXISTS');mkdir(d);j.init(db,c.SCOPE,CAPACITY,source=source)
    else:
     c.safe_dir(d);v=j.status(db,source=source)
     need(v['sqlite_integrity_pass'] and v['active_sessions']==0 and v['closed_unique_records']==v['persisted_commit_witnesses'] and v['sessions']==ep-1,'PRIOR_JOURNAL_OR_GENERATION_UNKNOWN')
    v=j.status(db,source=source);baseline.append(v['persisted_commit_witnesses'])
    route=b.BoundRoute('SPOT_COMBINED_CURRENT_USER',('SPOT',q),source,q,q.lower()+'@kline_1m',p.validate,p.P.safe_json,lambda raw,q=q:raw.get('s')==q);lanes.append((route,db))
   need(sum(baseline)==old_w,'PRIOR_WITNESS_TOTAL')
   # Reserve only after all lanes fenced and initialized/verified.
   need(enough_epoch(c,cfg),'HOLD_METADATA_FULL_EPOCH_UNAVAILABLE')
   e.mkdir(mode=0o700);c.save(e/'attempt.json',{'epoch':ep,'attempts_reserved':1,'no_retry_in_process':True})
   lw=time.time_ns();attempted=True;p.websocket.enableTrace(False)
   ws=t.connect(url,timeout=10,redirect_limit=0,sslopt={'cert_reqs':ssl.CERT_REQUIRED,'check_hostname':True});stack.callback(ws.shutdown)
   need(ws.connected and ws.getstatus()==101,'CONNECT');established=True
   cn,cw=time.monotonic_ns(),time.time_ns()
   writers=[b.Lane(r,stack.enter_context(r.writer(j,db,cn,cw,lw)),p.C.advance) for r,db in lanes]
   need(all(l.writer.generation==ep for l in writers),'NEW_EPOCH_GENERATION')
   bridge=b.SharedReceiveBridge(writers,p.P.safe_json);bridge.blocked={writers[i].route.stream for i in blocked}
   feed=t.Feed(ws,e/'transport-failures-technical.jsonl');deadline=cn+min(LIMIT*10**9,remaining(c,cfg))
   need(deadline>cn,'HOLD_METADATA_EXPIRY')
   while time.monotonic_ns()<deadline:
    remain=(deadline-time.monotonic_ns())/1e9
    if remain<=0:break
    try:bridge.receive_once(lambda:bounded_receive(feed,deadline,lambda:remaining(c,cfg)))
    except NominalDeadline:break # no writer call, close as normal rotation; normal completeness guard remains
    except t.ReceiveOutcome as ex:
     if ex.category=='TRANSPORT_TIMEOUT' and remain<=10 and time.monotonic_ns()>=deadline:break
     # only established, classified transient receive errors; no HTTP/TLS retry.
     if ex.category in t.TRANSIENT:result='TRANSIENT_RECEIVE';safe_exit=True;break
     raise
    frame_count+=1
    if bridge.stopped:raise ValueError('SHARD_HOLD')
   else:pass
   if result!='TRANSIENT_RECEIVE':result='NORMAL_ROTATION';safe_exit=True
   new_blocked={i for i,l in enumerate(writers) if l.route.stream in bridge.blocked}
 except Termination:
  result='STOP_REQUESTED';safe_exit=False
 except Exception:
  result='HOLD_SOURCE_OR_DURABILITY';safe_exit=False
 # Socket shutdown and lane+source fence releases follow ExitStack LIFO;
 # shutdown failure is handled by the outer exception as HOLD before release.
 # Any crash/no attempt terminal or uncertainty => no automatic reconnect.
 if not e.exists():return 78
 counts=[];integrity=True
 try:
  for route,db in lanes:
   v=j.status(db,source=route.source);need(v['sqlite_integrity_pass'] and v['active_sessions']==0 and v['persisted_commit_witnesses']==v['closed_unique_records'] and v['sessions']==ep,'POST_JOURNAL')
   counts.append(v['persisted_commit_witnesses'])
 except Exception:integrity=False
 healthy=set(range(len(symbols)))-new_blocked
 safe_exit=bool(safe_exit and attempted and established and integrity and len(counts)==len(symbols) and healthy and all(counts[i]>=baseline[i] for i in range(len(symbols))))
 if result=='NORMAL_ROTATION' and (not safe_exit or any(counts[i]<=baseline[i] for i in healthy)):safe_exit=False;result='HOLD_ROTATION_NO_CLOSED_LANE'
 cut_ok=remaining(c,cfg)>0
 if not cut_ok or not enough_epoch(c,cfg):safe_exit=False;result='HOLD_METADATA_EXPIRY_OR_FULL_EPOCH_UNAVAILABLE'
 if ep>=MAX_EPOCHS:safe_exit=False;result='HOLD_CONNECTION_EPOCH_BUDGET'
 v={'epoch':ep,'restart':'ALLOW_CONTROLLED_75' if safe_exit else 'PREVENT_78','all_witnessed':integrity,'blocked':sorted(new_blocked),'cumulative_witnesses':sum(counts),'reason':result}
 c.save(e/'terminal.private.json',v)
 public={'status':result,'restart_allowed':safe_exit,'epoch':ep,'attempts':int(attempted),'handshake_101':int(established),'selected':len(symbols),'healthy_lanes':len(healthy),'blocked_lanes':len(new_blocked),'frames':frame_count,'new_durable_witnesses':sum(counts)-sum(baseline) if integrity else None,'cumulative_witnesses':sum(counts) if integrity else None,'actual_lane_count_with_new_witness':sum(x>y for x,y in zip(counts,baseline)) if integrity else None,'market_values_output':0,'data_hashes_output':0,'real_orders':0}
 c.save(e/'technical.json',public);print(json.dumps(public,sort_keys=True))
 return 75 if safe_exit else 78
def run():
 c=original();c.safe_dir(R)
 need((R/'start-authorized.json').is_file(),'AUTH_ABSENT')
 fd=os.open(R/'service.writerlock',os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW,0o600)
 try:
  st=os.fstat(fd);need(stat.S_ISREG(st.st_mode) and stat.S_IMODE(st.st_mode)==0o600,'LOCK_MODE')
  fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
  return _run_locked()
 finally:os.close(fd)
if __name__=='__main__':
 os.umask(0o077);sys.dont_write_bytecode=True
 try:
  if sys.argv[1:]==['prepare']:print(json.dumps(prepare(),sort_keys=True))
  elif sys.argv[1:]==['run']:sys.exit(run())
  else:raise ValueError('MODE')
 except Exception as ex:print(str(ex) if type(ex)is ValueError and str(ex) in ('HOLD_METADATA_FULL_EPOCH_UNAVAILABLE','METADATA_STALE','SOURCE_IDENTITY_SELECTED_OVERLAP','PRIOR_SOURCE_IDENTITY_CHANGED') else 'HOLD_LOCAL_PREPARATION_OR_AUTH');sys.exit(78)

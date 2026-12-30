"""One real UM source-only bounded candidate; no network on import.
Consumes exact local R2 actual directory, not the synthetic pair scope.
"""
import os,sys,json,time,ssl,stat,hashlib,urllib.request,importlib.util
from pathlib import Path
from contextlib import ExitStack
R=Path(__file__).resolve().parent;H=Path.home()
D=H/'df-fr-market-scale-um-directory-r2-20261230-private/directory.py'
DPIN='f4a47c68a60a29ebe28f66fb68eeea4d6b950355ee8d367c3e8ddf54cef5c5ab'
N=H/'df-fr-market-scale-native-20261230-synthetic'
SHARED='ARRIVAL_REFERENCE_LOCAL_SOURCE_ONLY';LIMIT=240;MARGIN=20;AGE=600*10**9
class Deadline(Exception):pass
def need(x,c='LOCAL_PREPARATION'):
 if not x:raise ValueError(c)
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def directory():
 need(D.is_file() and not D.is_symlink() and sha(D)==DPIN,'DIR_PIN')
 spec=importlib.util.spec_from_file_location('um_actual_directory_r2',D);d=importlib.util.module_from_spec(spec);sys.modules[spec.name]=d;spec.loader.exec_module(d);return d
def age_left(d,a,b):
 if d.boot()!=a['boot'] or a['boot']!=b['boot']:return -1
 mn,wn=time.monotonic_ns(),time.time_ns()
 if any(mn<x['end_mono'] or wn<x['end_wall'] for x in (a,b)):return -1
 return min([AGE-(mn-x['end_mono']) for x in (a,b)]+[AGE-(wn-x['end_wall']) for x in (a,b)])
def census(d,sp,c,P,own):
 pins=sp.identity_census(c,P,set());need(str(own) in pins,'CURRENT_PRELOCK_CENSUS')
 pins.pop(str(own));excluded=set(c.prior_exclusion(P))
 for path in pins:
  x=c.private(Path(path))
  if type(x.get('symbols'))is list:excluded.update(q[:-4] for q in x['symbols'])
  else:excluded.add(x.get('identity',x)['base_asset'])
 return pins,excluded
def verify():
 d=directory();u,p,s,S,sp,c,P,snap=d.modules()
 Droot=d.R;d.strict_dir(Droot)
 old=Droot/'batch-prelock.private.json';lock=d.private(old);tech=d.private(Droot/'technical.json')
 need(tech.get('status')=='PASS_ACTUAL_DUAL_FULL_DIRECTORY_PRELOCK_METADATA_ONLY' and tech.get('requests')==2 and tech.get('selected')==10 and tech.get('actual_connections')==0,'DIRECTORY_TECH')
 need(d.private(Droot/'directory-attempt.json')=={'scope':d.SCOPE,'request_budget':2,'no_retry':True} and d.private(Droot/'directory-authorized.json')==d.auth(),'DIRECTORY_AUTH_ATTEMPT')
 need(lock['scope']=='ACTUAL_DUAL_DIRECTORY_METADATA_PRELOCK_ONLY_NO_WS' and lock['author_code_sha256']==DPIN and lock['source_code_pins']==d.auth()['pins'] and lock['execution_authorized'] is False,'PRIVATE_PRELOCK')
 # Read exact originals only locally; verify immutable receipt/raw byte pins.
 raw=[];st=[]
 for role in ('UM','CM'):
  f=Droot/(role+'-raw.private.json');rf=Droot/(role+'-receipt.private.json')
  need(f.is_file() and not f.is_symlink() and stat.S_IMODE(f.stat().st_mode)==0o600 and sha(f)==lock['raw_private_sha'][role] and sha(rf)==lock['receipt_private_sha'][role],'PRIVATE_CUSTODY')
  raw.append(f.read_bytes());st.append(d.private(rf))
 ur,cr=raw;a,b=st
 need(d.pair_valid(a,b,ur,cr,lock['epoch'],d.boot(),time.monotonic_ns(),time.time_ns()) and lock['boot']==d.boot(),'DIRECTORY_PAIR')
 need(age_left(d,a,b)>=(LIMIT+MARGIN)*10**9,'HOLD_METADATA_NOT_ENOUGH_WINDOW')
 cfg,ut,ct,elig,overlap,uu,uc=d.select(u,p,s,S,ur,cr,set(lock['excluded_bases_private']))
 need(cfg==lock['candidate_configs_private'] and [x['identity']['symbol']for x in cfg]==lock['symbols'] and len(cfg)==10,'PRELOCK_RECOMPUTE')
 need((ut,ct,elig,overlap,uu,uc)==tuple(tech[k]for k in ('um_directory_symbols','cm_directory_symbols','eligible_um_symbols','cross_product_symbol_overlap','unsupported_non_ascii_or_encoding_um','unsupported_non_ascii_or_encoding_cm')),'DIRECTORY_COUNT_RECOMPUTE')
 pins,ex=census(d,sp,c,P,old)
 need(all(pins.get(k)==v for k,v in lock['source_identity_pins_private'].items()),'PRIOR_SOURCE_CHANGED')
 need(not {x['identity']['base_asset']for x in cfg}&ex,'CURRENT_SOURCE_OVERLAP')
 us=d.full_symbols(u,S,u.full_raw(ur),'UM');cs=d.full_symbols(u,S,u.full_raw(cr),'CM')
 need(all(x['identity']['symbol'] in us and x['identity']['symbol'] not in cs for x in cfg),'UNIQUE_UM')
 # Source and transport pins already traced by directory and existing modules.
 j=u.load('um_actual_bounded_writer',N/'journal_candidate.py');B=u.load('um_actual_bounded_route',N/'shared_bridge.py');t=u.load('um_actual_bounded_transport',u.T)
 return d,u,p,s,S,P,j,B,t,cfg,a,b,us,cs,old
def auth(d,old):
 return {'scope':'OWNER_AUTHORIZED_ONE_UM_COMBINED_BOUNDED_SOURCE_ONLY','code_sha256':sha(Path(__file__)),'directory_code_sha256':DPIN,'prelock_private_sha256':sha(old),'selected_count':10,'connection_budget':1,'duration':LIMIT,'no_retry':True}
def guard_fields(raw,sym):return type(raw)is dict and raw.get('s')==sym and ('st' not in raw or type(raw['st'])is int and raw['st']==1)
def route_parser(p,s,sym,us,cs,d,a,b):
 base=p.select_parser(s,sym)
 def parse(expected,wire,rx_wall,rx_mono,cw,cn,idx,lw):
  need(expected==sym and sym in us and sym not in cs and d.boot()==a['boot']==b['boot'] and all(0<=rx_mono-z['end_mono']<=AGE and 0<=rx_wall-z['end_wall']<=AGE for z in (a,b)),'UM_DIRECTORY_SCOPE')
  return base(s.P,wire,rx_wall,rx_mono,cw,cn,idx,lw)
 return parse
def bounded_recv(feed,deadline,meta_remaining,mono=time.monotonic_ns):
 def remaining():
  left=meta_remaining();need(left>0,'HOLD_METADATA_EXPIRY')
  now=mono()
  if now>=deadline:raise Deadline('NOMINAL_CUTOFF')
  return min(10,left/1e9,(deadline-now)/1e9)
 v=feed.recv(remaining());remaining();return v
def run():
 d,u,p,s,S,P,j,B,t,cfg,a,b,us,cs,old=verify();d.strict_dir(R)
 need(d.private(R/'start-authorized.json')==auth(d,old),'AUTH')
 need(not urllib.request.getproxies() and s.websocket.__version__=='1.9.2','NETWORK_ENV')
 syms=[x['identity']['symbol']for x in cfg];url=u.UM_WS+'/'.join(q.lower()+'@kline_1m' for q in syms)
 j.R=R;out={'status':'HOLD','selected':len(syms),'attempts':0,'handshake_101':0,'received_frames':0,'closed_unique':0,'durable_witnesses':0,'actual_lane_receipt_count':0,'local_held_lanes':0,'market_values_output':0,'data_hashes_output':0,'economic_evaluations':0,'real_orders':0}
 class Limited(t.ObservedWebSocket):
  def __init__(self,*args,**kw):super().__init__(*args,**kw);self.budget=S.ControlWindow(('UM','MARKET'))
  def send_frame(self,frame):
   from websocket import ABNF
   kind='PONG' if frame.opcode==ABNF.OPCODE_PONG else 'PING' if frame.opcode==ABNF.OPCODE_PING else 'CONTROL'
   need(self.budget.allow(time.monotonic_ns(),kind),'RATE_HOLD')
   return super().send_frame(frame)
 t.ObservedWebSocket=Limited;lanes=[];ws=None
 try:
  with ExitStack() as stack:
   # Same existing shared source fence as Spot, no concurrent same-base.
   for q in syms:fd=P.shared_fence(q);stack.callback(os.close,fd)
   for i,q in enumerate(syms):
    path=R/('lane-%03d'%i);path.mkdir(mode=0o700)
    source=url+'#lane='+q;need(len(source)<=1024,'SOURCE_BINDING')
    route=B.BoundRoute('UM_COMBINED_BOUNDED',('UM',q),source,q,q.lower()+'@kline_1m',route_parser(p,s,q,us,cs,d,a,b),s.P.safe_json,lambda raw,q=q:guard_fields(raw,q))
    db=path/'live.sqlite';j.init(db,SHARED,512,source=source);lanes.append((route,db))
   need(age_left(d,a,b)>=(LIMIT+MARGIN)*10**9,'HOLD_METADATA_NOT_ENOUGH_WINDOW')
   d.save(R/'run-attempt.json',{'requests_reserved':1,'retries':0,'scope':'ONE_UM_COMBINED_BOUNDED_SOURCE_ONLY'})
   lw=time.time_ns();out['attempts']=1;s.websocket.enableTrace(False)
   ws=t.connect(url,timeout=10,redirect_limit=0,sslopt={'cert_reqs':ssl.CERT_REQUIRED,'check_hostname':True});stack.callback(ws.shutdown)
   need(ws.connected and ws.getstatus()==101,'CONNECT');out['handshake_101']=1
   cn,cw=time.monotonic_ns(),time.time_ns();need(age_left(d,a,b)>=LIMIT*10**9,'HOLD_METADATA_NOT_ENOUGH_WINDOW')
   writers=[B.Lane(r,stack.enter_context(r.writer(j,db,cn,cw,lw)),s.technical_consumer) for r,db in lanes]
   br=B.SharedReceiveBridge(writers,s.P.safe_json);feed=t.Feed(ws,R/'transport-failures-technical.jsonl');deadline=cn+LIMIT*10**9
   while time.monotonic_ns()<deadline:
    try:br.receive_once(lambda:bounded_recv(feed,deadline,lambda:age_left(d,a,b)))
    except Deadline:break
    except t.ReceiveOutcome as e:
     if e.category=='TRANSPORT_TIMEOUT' and time.monotonic_ns()>=deadline:break
     raise
    out['received_frames']+=1;need(not br.stopped,'SHARD_HOLD')
   out['local_held_lanes']=len(br.blocked);out['status']='CLOSED_BOUNDED'
 except Exception:out['status']='HOLD_BOUNDED_SOURCE_OR_DURABILITY'
 try:
  for route,db in lanes:
   v=j.status(db,source=route.source)
   need(v['sqlite_integrity_pass'] and v['active_sessions']==0,'JOURNAL_READBACK')
   out['closed_unique']+=v['closed_unique_records'];out['durable_witnesses']+=v['persisted_commit_witnesses'];out['actual_lane_receipt_count']+=int(v['persisted_commit_witnesses']>0)
  if out['status']=='CLOSED_BOUNDED' and out['closed_unique']==out['durable_witnesses'] and out['actual_lane_receipt_count']==len(syms) and out['local_held_lanes']==0:out['status']='PASS_BOUNDED_UM_COMBINED_SOURCE_ONLY'
  elif out['status']=='CLOSED_BOUNDED':out['status']='HOLD_INCOMPLETE_OR_LOCAL_LANES'
 except Exception:out['status']='HOLD_JOURNAL_READBACK'
 d.save(R/'technical.json',out);return out
if __name__=='__main__':
 os.umask(0o077);sys.dont_write_bytecode=True
 try:
  if sys.argv[1:]==['preflight']:
   d,u,p,s,S,P,j,B,t,cfg,a,b,us,cs,old=verify()
   out={'status':'PASS_UM_ACTUAL_PRELOCK_RUNTIME_READBACK_ONLY','selected':len(cfg),'full_pair_pinned':True,'remaining_seconds':int(age_left(d,a,b)/1e9),'actual_connections':0,'actual_market_requests':0,'real_orders':0}
  elif sys.argv[1:]==['run']:out=run()
  else:raise ValueError('MODE')
  print(json.dumps(out,sort_keys=True));sys.exit(0 if out['status'].startswith('PASS_') else 78)
 except Exception as ex:print(str(ex) if type(ex)is ValueError and str(ex) in ('HOLD_METADATA_NOT_ENOUGH_WINDOW','CURRENT_SOURCE_OVERLAP','PRIOR_SOURCE_CHANGED') else 'HOLD_LOCAL_PREPARATION_OR_AUTH');sys.exit(78)

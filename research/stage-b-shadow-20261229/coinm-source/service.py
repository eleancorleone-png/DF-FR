"""Parameterized CM perpetual/dated source-only candidate. No automatic rollover."""
import os,sys,json,hashlib,stat,time,ssl,urllib.request,re,importlib.util
from pathlib import Path
sys.dont_write_bytecode=True
R=Path(__file__).resolve().parent
DIR=R.parent/'df-fr-coinm-directory-20261229-private'
CONTRACT=DIR/'source-contract.py'
TRANSPORT=R.parent/'df-fr-shared-transport-r2-20261229-private/transport_r2.py'
PINS={CONTRACT:'602be6d9736571ac755bc8632d4d4c78cf3ea74d710993414b2363134c096849',TRANSPORT:'d345c7dab19f90685f274426e3f5be8264357b13c8cfd4e375854c43c2daedc3',DIR/'actual-custody-technical.json':'a22358e65d42c7f681c755f9a8e42bff341984f44a31f487cc1360ac02b73477'}
DAY=86400000
MODES={'perp':'COINM_PERPETUAL','dated':'COINM_DELIVERY'}
PRIVATE=('proposals.private.json','cm-metadata.private.json')
def need(v,code='LOCAL_PREPARATION'):
 if not v:raise ValueError(code)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def load(n,p):
 need(p.is_file() and not p.is_symlink() and sha(p)==PINS[p],'PIN')
 s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def read(p):
 need(p.is_file() and not p.is_symlink() and stat.S_IMODE(p.stat().st_mode)==0o600,'PRIVATE_INPUT')
 return json.loads(p.read_bytes())
def root(mode):
 need(mode in MODES,'MODE')
 p=R/mode;need(p.is_dir() and not p.is_symlink() and stat.S_IMODE(p.stat().st_mode)==0o700,'ROOT');return p
def digest(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')).hexdigest()
def expiry(c,wall_ms):
 return c['identity']['product']=='COINM_PERPETUAL' or type(c['terms']['delivery_ms']) is int and wall_ms<c['terms']['delivery_ms']-DAY
def source_config(mode,p,meta):
 need(mode in MODES and type(p)is dict and type(meta)is dict and type(meta.get('symbols'))is list,'SCHEMA')
 plan=p['plan'];need(plan['schema']=='df-fr/research-universe-proposals/v1' and len(plan['selected_market_ids'])==2,'PLAN')
 a=[x for x in p['terms'] if x['identity']['product']==MODES[mode]];need(len(a)==1,'TERMS')
 c=a[0];x=c['identity'];v=c['terms'];base=x['base_asset'];symbol=x['symbol']
 need(base not in ('BTC','ETH','SOL') and re.fullmatch(r'[A-Z0-9]{1,30}',base) is not None,'FROZEN')
 need(x=={'venue':'BINANCE','product':MODES[mode],'symbol':symbol,'base_asset':base,'quote_asset':'USD','settle_asset':base,'contract_family':'INVERSE','source_id':'BINANCE.COINM.PUBLIC','asset_key':None},'PRODUCT')
 need(symbol==base+'USD_PERP' if mode=='perp' else re.fullmatch(re.escape(base)+'USD_[0-9]{6}',symbol) is not None,'SYMBOL')
 i=digest({k:x[k] for k in sorted(x) if k not in ('asset_key','source_id')})
 r=[z for z in plan['rows'] if z['market_id']==i]
 need(i in plan['selected_market_ids'] and len(r)==1 and r[0]['identity']==x and r[0]['disposition']=='RESEARCH_OBSERVATION_PROPOSAL_ONLY' and r[0]['execution_authorized'] is False and r[0]['compatible_material_ids']==[] and r[0]['formal_qualification']=='NOT_EVALUATED','PLAN_SCOPE')
 z=[a for a in meta['symbols'] if a.get('symbol')==symbol];need(len(z)==1,'META_IDENTITY');m=z[0]
 need(m['pair']==base+'USD'==v['pair'] and m['baseAsset']==base and m['quoteAsset']=='USD' and m['marginAsset']==base==v['margin_asset'] and m['underlyingType']=='COIN' and m['contractStatus']=='TRADING' and type(m['contractSize'])is int and m['contractSize']>0 and m['contractSize']==v['contract_size_quote'],'INVERSE_TERMS')
 need(m['contractType']==v['contract_type'] and (m['contractType']=='PERPETUAL' and v['delivery_ms'] is None if mode=='perp' else m['contractType'] in ('CURRENT_QUARTER','NEXT_QUARTER') and m['deliveryDate']==v['delivery_ms'] and type(v['delivery_ms'])is int and v['delivery_ms']>m['onboardDate']),'CONTRACT_EXPIRY')
 return {'identity':x,'terms':v,'market_id':i,'source':'wss://dstream.binance.com/ws/'+symbol.lower()+'@kline_1m','scope':MODES[mode]+'_ARRIVAL_SOURCE_ONLY','directory_cutoff_mono_ns':p['snapshot_cutoff_mono_ns'],'absolute_clock':'HOLD','status_freshness':'SNAPSHOT_ONLY_NOT_CONTEMPORANEOUS'}
def trace(mode):
 for p,h in PINS.items():need(sha(p)==h,'PIN')
 k=read(DIR/'actual-custody-technical.json');need(k['status']=='PASS_LOCAL_CM_PRIVATE_CUSTODY_CHECK_ONLY' and k['selected_product_families']==2 and k['selected_nonfrozen_distinct_bases'],'DIRECTORY_RECEIPT')
 a,b=[read(DIR/n) for n in PRIVATE]
 return source_config(mode,a,b)
def codes():return {p.name:sha(p) for p in (*PINS,Path(__file__))}
def lock(mode,c):
 return {'mode':mode,'private_config_sha256':digest(c),'private_source_sha256':{n:sha(DIR/n) for n in PRIVATE},'code_sha256':codes()}
def bind(c,p,synthetic=False):
 C=load('cm_pinned_contract',CONTRACT);T=load('cm_shared_transport',TRANSPORT)
 scope='SYNTHETIC_CONTROL' if synthetic else c['scope'];S=C.bind(c['identity']['symbol'],p,scope)
 S.SCOPE=scope;S.J.SCOPES=(scope,)
 S.D.validate_frame=lambda P,wire,*args:S.J.validator()(wire,*args)
 S.TRANSIENT=set(T.TRANSIENT)|{'NORMAL_CONNECTION_ROTATION'}
 S.PERMANENT=set(S.PERMANENT)|T.PERMANENT|{'DELIVERY_EXPIRY_HOLD'}
 S.classify=lambda e:'DELIVERY_EXPIRY_HOLD' if isinstance(e,Expiry) else T.classify(e)
 def advance(state,event):
  z=S.technical_consumer(state,event);z['receipt']['scope']='CM_SOURCE_ONLY_NO_ECONOMICS';return z
 return S,T,advance
class Expiry(Exception):pass
class ExpiryFeed:
 def __init__(self,feed,c,wall=lambda:time.time_ns()//1000000):self.feed=feed;self.c=c;self.wall=wall
 def recv(self,remaining):
  if not expiry(self.c,self.wall()):raise Expiry()
  wire=self.feed.recv(remaining)
  if not expiry(self.c,self.wall()):raise Expiry()
  return wire
def prepare(mode):
 p=root(mode);need(not any(p.iterdir()),'NOT_EMPTY')
 c=trace(mode);now=time.monotonic_ns()
 need(type(c['directory_cutoff_mono_ns'])is int and 0<=now-c['directory_cutoff_mono_ns']<=2*3600*10**9,'DIRECTORY_AGE_UNKNOWN')
 need(expiry(c,time.time_ns()//1000000),'DELIVERY_EXPIRY_HOLD')
 S,T,_=bind(c,p);S.marker(p,'binding.private.json',c);S.marker(p,'prelock.private.json',lock(mode,c))
 out={'status':'PRELOCKED_CM_SOURCE_ONLY','product':MODES[mode],'identity_verified':True,'expiry_guard_pass':True,'snapshot_only':True,'market_requests':0,'network_connections':0,'market_values_output':0,'source_time_values_output':0,'data_hashes_output':0,'real_orders':0,'economic_calculations':0}
 S.marker(p,'prepare-technical.json',out);return out
def live(mode):
 p=root(mode);c=read(p/'binding.private.json')
 need(c==trace(mode) and read(p/'prelock.private.json')==lock(mode,c),'PRIVATE_BINDING_CHANGED')
 S,T,advance=bind(c,p)
 need(read(p/'start-authorized.json')=={'status':'OWNER_AUTHORIZED_CM_SOURCE_ONLY','mode':mode,'service_code_sha256':sha(Path(__file__))},'AUTH')
 need(not urllib.request.getproxies() and S.websocket.__version__=='1.9.2','NETWORK_ENV')
 if not expiry(c,time.time_ns()//1000000):return S.persist_permanent(p,'DELIVERY_EXPIRY_HOLD')
 fd=S.lock(p);db=p/'live.sqlite';ws=None;log=p/'transport-failures-technical.jsonl'
 try:
  if not S.guarded(p,db,S.SCOPE):return S.persist_permanent(p,'JOURNAL_HOLD')
  if not db.exists():S.J.init(db,S.SCOPE,S.CAPACITY)
  S.websocket.enableTrace(False)
  try:
   ws=T.connect(S.SOURCE,timeout=10,redirect_limit=0,sslopt={'cert_reqs':ssl.CERT_REQUIRED,'check_hostname':True})
   need(ws.connected and ws.getstatus()==101,'CONNECT')
   cn=time.monotonic_ns();cw=time.time_ns()
   reason=S.consume_session(p,db,ExpiryFeed(T.Feed(ws,log),c),advance,cn,cw,cn+S.ROTATE_SECONDS*10**9)
  except Exception as e:
   reason=S.classify(e)
   if not isinstance(e,(Expiry,T.ReceiveOutcome)):
    try:T.record_failure(log,reason,T.cls(e))
    except Exception:reason='DURABILITY_UNKNOWN'
  if ws is not None:
   try:ws.shutdown()
   except Exception:reason='DURABILITY_UNKNOWN'
  if reason in S.TRANSIENT:return S.EXIT_TRANSIENT
  return S.persist_permanent(p,reason if reason in S.PERMANENT else 'LOCAL_PREPARATION')
 finally:os.close(fd)
if __name__=='__main__':
 os.umask(0o077)
 try:
  cmd,mode=sys.argv[1:]
  if cmd=='prepare':print(json.dumps(prepare(mode),sort_keys=True))
  elif cmd=='run':sys.exit(live(mode))
  else:raise ValueError('MODE')
 except Exception:print(json.dumps({'status':'HOLD_CM_SOURCE_PREPARATION_OR_RUN','market_values_output':0,'real_orders':0}));sys.exit(78)


"""One new Spot lane, reusing the fixed parameterized parser, journal, reference consumer and R2 transport."""
import os,sys,json,hashlib,time,stat,ssl,urllib.request,importlib.util
from pathlib import Path
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parent
BASE=ROOT.parent
PARAM=BASE/'spot-parameterized-r1/service.py'
TRANSPORT=Path.home()/'df-fr-shared-transport-r2-20261229-private/transport_r2.py'
PROPOSAL=Path.home()/'df-fr-combined-source-capacity-20261229-private'
DIRECTORY=Path.home()/'df-fr-universe-spot-narrow-20261229-private'
INPUTS=(PROPOSAL/'technical-proposals.private.json',DIRECTORY/'metadata.private.json',DIRECTORY/'shortlist.private.json',BASE/'spot-parameterized-r1/lane-01/binding.private.json',Path.home()/'df-fr-usdm-parameterized-source-20261229-private/lane-002/config.private.json',Path.home()/'df-fr-coinm-source-20261229-private/perp/binding.private.json',Path.home()/'df-fr-coinm-source-20261229-private/dated/binding.private.json')
PINS={PARAM:'08dcd21e525eb9ab24d0913147261f89ce70d592c2a91d8199c7c2aa34a0d98d',TRANSPORT:'d345c7dab19f90685f274426e3f5be8264357b13c8cfd4e375854c43c2daedc3',PROPOSAL/'metadata-proposals-technical.json':'a3a4d7ecf8ea24d8d532e47b931a3c63b843335f860a48ad69a5548d27a70812'}
def need(v,c='LOCAL_PREPARATION'):
 if not v:raise ValueError(c)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def load(n,p):
 need(sha(p)==PINS[p],'PIN');s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def private(p):
 need(p.is_file() and not p.is_symlink() and stat.S_IMODE(p.stat().st_mode)==0o600,'PRIVATE_INPUT');return json.loads(p.read_bytes())
def root():
 p=ROOT/'lane-02';need(p.is_dir() and not p.is_symlink() and stat.S_IMODE(p.stat().st_mode)==0o700,'LANE');return p
def trace():
 for p,h in PINS.items():need(sha(p)==h,'PIN')
 P=load('spot_expansion_pinned_parameterized',PARAM)
 a,m,t,*bound=[private(p)for p in INPUTS]
 need(a['schema']=='METADATA_ONLY_DEFERRED_TECHNICAL_PROPOSALS' and a['snapshot_current_status']=='UNKNOWN' and a['not_a_quality_ranking'],'PLAN_SCOPE')
 items=a['proposals']['SPOT'];need(len(items)==2,'PLAN_COUNT')
 c=items[0];x=c['identity'];b=x['base_asset'];symbol=x['symbol']
 need(c['status']=='METADATA_ONLY_NOT_CURRENTLY_PROVEN' and c['source_service']=='NOT_CONNECTED' and not c['execution_authorized'] and c['formal_qualification']=='NOT_EVALUATED','SCOPE')
 excluded={'BTC','ETH','SOL'}|{z['identity']['base_asset'] for z in bound}
 need(b not in excluded and symbol==b+'USDT' and P.SYMBOL.fullmatch(symbol),'FROZEN_EXISTING_HOLD')
 need(x=={'venue':'BINANCE','product':'SPOT','symbol':symbol,'base_asset':b,'quote_asset':'USDT','settle_asset':'USDT','contract_family':'NONE','source_id':'BINANCE.SPOT.PUBLIC','asset_key':None},'PRODUCT')
 need(t['scope']=='PROVISIONAL_NOT_MARKET_IDENTITY' and symbol in t['symbol_names'] and type(t['source_receipt_mono_ns'])is int,'SHORTLIST')
 z=[q for q in m['symbols']if q['symbol']==symbol];need(len(z)==1,'META_UNIQUE');z=z[0]
 need(z['baseAsset']==b and z['quoteAsset']=='USDT' and z['status']=='TRADING' and z['isSpotTradingAllowed'] is True,'META')
 f={v['filterType']:v for v in z['filters']};need(len(f)==len(z['filters']),'FILTERS');price,lot,notional=f['PRICE_FILTER'],f['LOT_SIZE'],f.get('NOTIONAL',f.get('MIN_NOTIONAL'))
 need(P.decval(price['tickSize'])>0 and P.decval(lot['stepSize'])>0 and P.decval(lot['maxQty'])>=P.decval(lot['minQty']) and P.decval(notional['minNotional'])>=0,'FILTER_DOMAIN')
 ids=sorted(q['native_candidate_id']for q in P.C.candidates());need(len(ids)==len(set(ids))==12,'CANDIDATES')
 cfg={'scope':P.SCOPE,'identity':x,'market_id':P.identity_id(x),'source':'wss://data-stream.binance.vision:443/ws/'+symbol.lower()+'@kline_1m','interval_seconds':60,'candidate_ids':ids,'fees':['0','1/400'],'formal_qualification':'NOT_EVALUATED','actual_service_consumption':'NOT_CONNECTED','source_receipt_mono_ns':t['source_receipt_mono_ns'],'status_freshness':'SNAPSHOT_ONLY_NOT_CONTEMPORANEOUS'}
 return P,cfg
def freshness(cfg):
 return 0<=time.monotonic_ns()-cfg['source_receipt_mono_ns']<=2*3600*10**9 and 0<=time.time()-(DIRECTORY/'shortlist.private.json').stat().st_mtime<=2*3600
def pins(cfg):
 return {'private_config':cfg,'private_input_sha256':{str(p):sha(p) for p in INPUTS},'code_sha256':sha(Path(__file__)),'source_pins':{str(p):h for p,h in PINS.items()}}
def bind_runtime(P,cfg,p,synthetic=False):
 T=load('new_spot_shared_transport_r2',TRANSPORT)
 P.configure(cfg['identity']['symbol']);P.J.R=p;need(P.J.SOURCE==cfg['source'],'SOURCE')
 P.G.classify=T.classify;P.G.TRANSIENT=set(T.TRANSIENT)|{'SOURCE_SHUTDOWN','NORMAL_CONNECTION_ROTATION'};P.G.PERMANENT=set(P.G.PERMANENT)|T.PERMANENT
 need(all(sha(q)==h for q,h in P.G.PINS.items()),'PIN')
 if synthetic:P.J.SCOPES=('SYNTHETIC_CONTROL',)
 return T
def prepare():
 p=root();need(not any(p.iterdir()),'NOT_EMPTY');P,cfg=trace();need(freshness(cfg),'DIRECTORY_AGE_UNKNOWN')
 bind_runtime(P,cfg,p)
 P.G.marker(p,'binding.private.json',cfg);P.G.marker(p,'prelock.private.json',pins(cfg))
 out={'status':'PRELOCKED_ONE_NEW_SPOT_REFERENCE_SOURCE_ONLY','identity_verified':True,'candidate_structures':12,'interval_seconds':60,'local_directory_age_within_2h':True,'current_status_freshness':'UNKNOWN','market_requests':0,'source_connections':0,'market_values_output':0,'data_hashes_output':0,'economic_values_output':0,'real_orders':0,'formal_qualification':'NOT_EVALUATED'}
 P.G.marker(p,'prepare-technical.json',out);return out
def live():
 p=root();P,cfg=trace();need(private(p/'binding.private.json')==cfg and private(p/'prelock.private.json')==pins(cfg),'PRIVATE_LOCK')
 a=private(p/'start-authorized.json');need(a=={'status':'OWNER_AUTHORIZED_ONE_NEW_SPOT_REFERENCE_SOURCE_ONLY','lane':'lane-02','service_code_sha256':sha(Path(__file__))},'AUTH')
 db=p/'live.sqlite'
 need(db.exists() or freshness(cfg),'DIRECTORY_AGE_UNKNOWN')
 need(P.websocket.__version__=='1.9.2' and not urllib.request.getproxies(),'NETWORK_ENV')
 T=bind_runtime(P,cfg,p)
 # Use existing Spot family fence in original parameterized runner; do not
 # modify its implementation or currently healthy lane. Fence is used only if launched.
 fd=P.shared_fence(cfg['identity']['symbol']);ws=None;log=p/'transport-failures-technical.jsonl'
 try:
  if not P.G.guarded(p,db,P.SCOPE):return P.G.persist_permanent(p,'JOURNAL_HOLD')
  if not db.exists():P.J.init(db,P.SCOPE,P.G.CAPACITY)
  P.websocket.enableTrace(False)
  try:
   ws=T.connect(P.J.SOURCE,timeout=10,redirect_limit=0,sslopt={'cert_reqs':ssl.CERT_REQUIRED,'check_hostname':True})
   need(ws.connected and ws.getstatus()==101,'CONNECT')
   cn=time.monotonic_ns();cw=time.time_ns()
   reason=P.G.consume_session(p,db,T.Feed(ws,log),P.C.advance,cn,cw,cn+P.G.ROTATE_SECONDS*10**9)
  except Exception as e:
   reason=T.classify(e)
   if not isinstance(e,T.ReceiveOutcome):
    try:T.record_failure(log,reason,T.cls(e))
    except Exception:reason='DURABILITY_UNKNOWN'
  if ws is not None:
   try:ws.shutdown()
   except Exception:reason='DURABILITY_UNKNOWN'
  if reason in P.G.TRANSIENT:return P.G.EXIT_TRANSIENT
  return P.G.persist_permanent(p,reason if reason in P.G.PERMANENT else 'LOCAL_PREPARATION')
 finally:os.close(fd)
if __name__=='__main__':
 os.umask(0o077)
 try:
  if sys.argv[1:] == ['prepare']:print(json.dumps(prepare(),sort_keys=True))
  elif sys.argv[1:] == ['run']:sys.exit(live())
  else:raise ValueError('MODE')
 except Exception:print(json.dumps({'status':'HOLD_LOCAL_PREPARATION_OR_RUN','market_values_output':0,'real_orders':0}));sys.exit(78)


"""Private parameterized Binance Spot 1m reference lane; no source contact when binding or testing."""
import os,sys,json,re,stat,hashlib,time,ssl,fcntl,urllib.request,importlib.util
from pathlib import Path
from decimal import Decimal,InvalidOperation
ROOT=Path(__file__).resolve().parent
BASE=ROOT.parent
OLD=BASE/'spot-service-r1/service.py'
PARSER=Path('/home/northstarlab/df-fr-binance-arrival-reference-20261229-private/capture.py')
PROPOSALS=Path('/home/northstarlab/df-fr-universe-spot-narrow-20261229-private')
PINS={OLD:'489904fdd65f70dd4d56dc97e1741ae217a606d5ca67984d6ad628395d734c49',PARSER:'4bcc7e9380e7a1b3fa449b90a4d2f8d774000da24961c69e3fe678cb2455d0b3'}
def need(x):
 if not x:raise ValueError('LOCAL_PREPARATION')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def load_module(name,p):
 need(sha(p)==PINS[p])
 s=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
G=load_module('pinned_spot_service',OLD);P=load_module('pinned_spot_parser',PARSER)
J=G.J;C=G.C;websocket=G.websocket
SCOPE='ARRIVAL_REFERENCE_LOCAL_SOURCE_ONLY'
SYMBOL=re.compile(r'[A-Z0-9]{1,30}USDT\Z');LANE=re.compile(r'lane-[0-9]{2}\Z')
def decval(x):
 need(type(x) is str and 0<len(x)<=64)
 d=Decimal(x);need(d.is_finite() and d>=0 and len(d.as_tuple().digits)<=64 and -64<=d.adjusted()<=64);return d
def identity_id(x):
 return hashlib.sha256(json.dumps({k:x[k] for k in x if k not in ('asset_key','source_id')},sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')).hexdigest()
def private(p):
 need(p.is_file() and not p.is_symlink() and stat.S_IMODE(p.stat().st_mode)==0o600)
 return json.loads(p.read_bytes())
def bind_proposal():
 a=private(PROPOSALS/'proposals.private.json');m=private(PROPOSALS/'metadata.private.json');t=private(PROPOSALS/'technical.json')
 need(t['status']=='PASS_LOCAL_SHORTLIST_RESEARCH_PROPOSAL_ONLY' and t['selected']==1 and t['metadata_verified']==8 and t['requests']==2)
 need(a['budget']=={'used_streams':1,'used_cost_units':1,'unused_cost_units':0,'max_streams':1,'max_cost_units':1} and a['actual_service_consumption']=='NOT_CONNECTED')
 need(len(a['selected_market_ids'])==1)
 mid=a['selected_market_ids'][0];rs=[r for r in a['rows'] if r['market_id']==mid];need(len(rs)==1)
 r=rs[0];x=r['identity'];symbol=x['symbol']
 need(SYMBOL.fullmatch(symbol) and symbol[:-4] not in ('BTC','ETH','SOL'))
 need(x=={'venue':'BINANCE','product':'SPOT','symbol':symbol,'base_asset':symbol[:-4],'quote_asset':'USDT','settle_asset':'USDT','contract_family':'NONE','source_id':'BINANCE.SPOT.PUBLIC','asset_key':None} and identity_id(x)==mid)
 need(r['disposition']=='RESEARCH_OBSERVATION_PROPOSAL_ONLY' and r['execution_authorized'] is False and r['formal_qualification']=='NOT_EVALUATED')
 ids=sorted(q['native_candidate_id'] for q in C.candidates());need(len(ids)==len(set(ids))==12 and r['compatible_material_ids']==ids)
 z=[q for q in m['symbols'] if q['symbol']==symbol];need(len(z)==1);z=z[0]
 need(z['baseAsset']+z['quoteAsset']==symbol and z['baseAsset']==symbol[:-4] and z['quoteAsset']=='USDT' and z['status']=='TRADING' and z['isSpotTradingAllowed'] is True)
 f={v['filterType']:v for v in z['filters']};need(len(f)==len(z['filters']))
 price,lot,notional=f['PRICE_FILTER'],f['LOT_SIZE'],f.get('NOTIONAL',f.get('MIN_NOTIONAL'))
 need(decval(price['tickSize'])>0 and decval(lot['stepSize'])>0 and decval(lot['maxQty'])>=decval(lot['minQty']) and decval(notional['minNotional'])>=0)
 return {'scope':SCOPE,'identity':x,'market_id':mid,'source':'wss://data-stream.binance.vision:443/ws/'+symbol.lower()+'@kline_1m','interval_seconds':60,'candidate_ids':ids,'fees':['0','1/400'],'formal_qualification':'NOT_EVALUATED','actual_service_consumption':'NOT_CONNECTED'}
def lane_path(lane,create=False):
 need(type(lane) is str and LANE.fullmatch(lane))
 r=ROOT/lane
 if create:r.mkdir(mode=0o700)
 need(r.is_dir() and not r.is_symlink() and stat.S_IMODE(r.stat().st_mode)==0o700)
 return r
def bind(lane):
 cfg=bind_proposal()
 for r in ROOT.glob('lane-*'):
  if (r/'binding.private.json').exists():need(private(r/'binding.private.json')['source']!=cfg['source'])
 r=lane_path(lane,True)
 G.marker(r,'binding.private.json',cfg)
 G.marker(r,'binding-technical.json',{'status':'PASS_PRIVATE_SPOT_LANE_BINDING_ONLY','source_identity_verified':True,'non_sol_non_frozen':True,'candidate_structures':12,'interval_seconds':60,'market_connections':0,'raw_market_values_output':0,'economic_values_output':0,'data_hashes_output':0,'formal_qualification':'NOT_EVALUATED'})
 print(json.dumps({'status':'PASS_PRIVATE_SPOT_LANE_BINDING_ONLY','market_connections':0,'market_values_output':0,'symbol_values_output':0}))
def validate(symbol,wire,rx_wall,rx_mono,connected_wall,connected_mono,index,lock_wall):
 # Existing pinned Spot parser contract; only symbol literals parameterized.
 o=P.safe_json(wire)
 P.need(type(o) is dict and o.get('e')=='kline','EVENT_TYPE_OR_SCHEMA');P.need(o.get('s')==symbol,'SYMBOL')
 k=o.get('k');P.need(type(k) is dict,'KLINE_SCHEMA');P.need(k.get('s')==symbol,'SYMBOL');P.need(k.get('i')=='1m','INTERVAL');P.need(type(k.get('x')) is bool,'CLOSED_FLAG')
 start,end,event=k.get('t'),k.get('T'),o.get('E')
 P.need(all(type(t) is int for t in (start,end,event,rx_wall,rx_mono,connected_wall,connected_mono,lock_wall)),'TIMESTAMP_TYPE')
 P.need(start%60000==0 and end-start==59999,'MINUTE_ALIGNMENT_DURATION')
 P.need(start<=event,'SOURCE_EVENT_BEFORE_OPEN');P.need(rx_mono>connected_mono,'MONOTONIC_SEQUENCE')
 rx_ms=rx_wall//1000000;cn_ms=connected_wall//1000000;lk_ms=lock_wall//1000000
 raw_strict=(event<=rx_ms)
 if not k['x']:return None,raw_strict
 P.need(event>=end,'SOURCE_CLOSED_EVENT_BEFORE_END')
 raw_strict=bool(raw_strict and start>lk_ms and end+1>cn_ms and rx_ms>=end+1 and rx_ms-(end+1)<=15000 and rx_ms>=cn_ms)
 val={}
 for q in ('o','h','l','c','v','q'):
  s=k.get(q);P.need(type(s) is str and 1<=len(s)<=64,'OHLCV_FIELD')
  try:d=Decimal(s)
  except (InvalidOperation,ValueError):raise P.ContractError('OHLCV_DECIMAL') from None
  P.need(d.is_finite() and d>=0,'OHLCV_DECIMAL');val[q]=d
 P.need(0<val['l']<=min(val['o'],val['c'])<=max(val['o'],val['c'])<=val['h'],'OHLCV_RELATION')
 return {'record_index':index,'received_wall_ns':rx_wall,'received_mono_ns':rx_mono,'connected_wall_ns':connected_wall,'connected_mono_ns':connected_mono,'event_ms':event,'open_ms':start,'close_inclusive_ms':end,'end_exclusive_ms':end+1,'payload':o,'wire_text':wire,'raw_cross_clock_strict_diagnostic_pass':raw_strict},raw_strict
def configure(symbol):
 need(SYMBOL.fullmatch(symbol))
 J.R=ROOT;J.SOURCE='wss://data-stream.binance.vision:443/ws/'+symbol.lower()+'@kline_1m';J.SCOPES=(SCOPE,'SYNTHETIC_CONTROL')
 J.validator=lambda:lambda wire,*args:validate(symbol,wire,*args)
def shared_fence(symbol):
 need(SYMBOL.fullmatch(symbol));r=ROOT/'source-fences'
 need(r.is_dir() and not r.is_symlink() and stat.S_IMODE(r.stat().st_mode)==0o700)
 p=r/(symbol+'.lock');fd=os.open(p,os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW,0o600)
 try:need(stat.S_ISREG(os.fstat(fd).st_mode) and stat.S_IMODE(os.fstat(fd).st_mode)==0o600);fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
 except Exception:os.close(fd);raise
 return fd
def run(lane):
 r=lane_path(lane);db=r/'live.sqlite';cfg=private(r/'binding.private.json');symbol=cfg['identity']['symbol']
 try:
  need(cfg==bind_proposal())
  need(all(sha(p)==v for p,v in G.PINS.items()) and websocket.__version__=='1.9.2' and not urllib.request.getproxies())
  configure(symbol);need(J.SOURCE==cfg['source'])
 except Exception:return G.persist_permanent(r,'LOCAL_PREPARATION')
 a=private(r/'start-authorized.private.json')
 need(a=={'status':'OWNER_AUTHORIZED_SPOT_PARAMETERIZED_REFERENCE_LANE','lane':lane,'binding':cfg,'code_sha256':sha(Path(__file__))})
 fd=shared_fence(symbol);ws=None
 try:
  if not G.guarded(r,db,SCOPE):return G.persist_permanent(r,'JOURNAL_HOLD')
  if not db.exists():J.init(db,SCOPE,G.CAPACITY)
  websocket.enableTrace(False)
  try:
   ws=websocket.create_connection(J.SOURCE,timeout=10,redirect_limit=0,sslopt={'cert_reqs':ssl.CERT_REQUIRED,'check_hostname':True})
   need(ws.connected and ws.getstatus()==101)
   cn=time.monotonic_ns();cw=time.time_ns()
   reason=G.consume_session(r,db,G.Feed(ws),C.advance,cn,cw,cn+G.ROTATE_SECONDS*10**9)
  except Exception as e:reason=G.classify(e)
  if ws is not None:
   try:ws.shutdown()
   except Exception:reason='DURABILITY_UNKNOWN'
  if reason in G.TRANSIENT:return G.EXIT_TRANSIENT
  return G.persist_permanent(r,reason if reason in G.PERMANENT else 'LOCAL_PREPARATION')
 finally:os.close(fd)
if __name__=='__main__':
 os.umask(0o077)
 try:
  if sys.argv[1]=='bind':bind(sys.argv[2])
  elif sys.argv[1]=='run':sys.exit(run(sys.argv[2]))
  else:raise ValueError()
 except Exception:
  print(json.dumps({'status':'HOLD_LOCAL_PREPARATION_NO_AUTOMATIC_RETRY','market_values_output':0,'symbol_values_output':0}));sys.exit(G.EXIT_PERMANENT)

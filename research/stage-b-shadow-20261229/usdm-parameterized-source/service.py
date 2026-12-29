"""Parameterized USD-M source-only service candidate; no market values emitted."""
import os,sys,ssl,json,re,stat,hashlib,time,urllib.request,importlib.util
from pathlib import Path
R=Path(__file__).resolve().parent
OLD=Path('/home/northstarlab/df-fr-usdm-arrival-synthetic-20261229-private/usdm-service-r1/service.py')
UNIVERSE=Path('/home/northstarlab/df-fr-universe-public-snapshot-20261229-private')
PARSER=R/'parameterized-parser.py'
PINS={OLD:'e71aea697d4e575a37273b9abf8add0389e4c28e720659a56dbf0bb5efcd4f47',PARSER:'f7b44eea4418b804c6660ae383a049110151671afae66ebcaac6e87a1da69ab6'}
def need(b,c='LOCAL_PREPARATION'):
 if not b:raise ValueError(c)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def digest(o):return hashlib.sha256(json.dumps(o,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')).hexdigest()
def load(name,p):
 need(sha(p)==PINS[p],'PIN')
 s=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def root(lane):
 need(re.fullmatch(r'lane-[0-9]{3}',lane) is not None,'LANE')
 p=R/lane
 need(p.is_dir() and not p.is_symlink() and stat.S_IMODE(p.stat().st_mode)==0o700,'LANE_ROOT')
 return p
def srcs():
 return [UNIVERSE/x for x in ('proposals.private.json','USDM_PERPETUAL-metadata.private.json','independent-actual-receipt.json')]
def source_config(plans,meta,positive):
 need(type(plans)is dict and type(meta)is dict and type(meta.get('symbols'))is list,'META_SCHEMA')
 plan=plans.get('USDM_PERPETUAL');need(type(plan)is dict and plan.get('schema')=='df-fr/research-universe-proposals/v1','PLAN_SCHEMA')
 ids=plan['selected_market_ids'];need(type(ids)is list and len(ids)==1,'PLAN_SELECTED')
 rows=[r for r in plan['rows'] if r['market_id']==ids[0]];need(len(rows)==1,'PLAN_IDENTITY')
 row=rows[0];x=row['identity'];need(row['disposition']=='RESEARCH_OBSERVATION_PROPOSAL_ONLY' and row['execution_authorized'] is False and row['formal_qualification']=='NOT_EVALUATED' and row['compatible_material_ids']==[],'PLAN_SCOPE')
 keys={'venue','product','symbol','base_asset','quote_asset','settle_asset','contract_family','source_id','asset_key'}
 need(set(x)==keys and digest({k:x[k] for k in sorted(keys-{'source_id','asset_key'})})==ids[0],'IDENTITY_DIGEST')
 need(all(x[k]==v for k,v in {'venue':'BINANCE','product':'USDM_PERPETUAL','quote_asset':'USDT','settle_asset':'USDT','contract_family':'LINEAR','source_id':'BINANCE.USDM.PUBLIC'}.items()),'PRODUCT')
 b=x['base_asset'];sy=x['symbol']
 need(type(b)is str and b not in ('BTC','ETH','SOL') and re.fullmatch(r'[A-Z0-9]{1,30}',b) is not None and sy==b+'USDT','FROZEN_OR_UNSUPPORTED_SYMBOL')
 rows=[m for m in meta['symbols'] if type(m)is dict and m.get('symbol')==sy];need(len(rows)==1,'META_UNIQUE')
 m=rows[0]
 spec={'symbol':sy,'pair':sy,'contractType':'PERPETUAL','baseAsset':b,'quoteAsset':'USDT','marginAsset':'USDT','underlyingType':'COIN','status':'TRADING'}
 need(all(m.get(k)==v for k,v in spec.items()),'MARKET_IDENTITY')
 f={}
 for a in m['filters']:
  need(type(a)is dict and type(a.get('filterType'))is str and a['filterType'] not in f,'FILTERS');f[a['filterType']]=a
 for k,fields in [('PRICE_FILTER',('minPrice','maxPrice','tickSize')),('LOT_SIZE',('minQty','maxQty','stepSize'))]:
  v=[positive(f[k].get(z)) for z in fields];need(v[0]<=v[1] and v[2]<=v[1],'FILTER_RANGE')
 if 'MIN_NOTIONAL' in f:positive(f['MIN_NOTIONAL'].get('notional',f['MIN_NOTIONAL'].get('minNotional')))
 elif 'NOTIONAL' in f:positive(f['NOTIONAL'].get('minNotional'))
 else:raise ValueError('NOTIONAL')
 return {'identity':x,'market_id':ids[0],'metadata':{**spec,'filters':m['filters']},'source':'wss://fstream.binance.com/market/ws/'+sy.lower()+'@kline_1m'}
def trace_config(S):
 files=srcs()
 for p in files:need(p.is_file() and not p.is_symlink() and stat.S_IMODE(p.stat().st_mode)==0o600,'PRIVATE_SOURCE')
 a,b,c=[json.loads(p.read_bytes()) for p in files]
 need(c['status']=='PASS_LOCAL_READONLY_PROPOSAL_SCOPE' and c['checks']==3803 and c['selected']==1 and c['market_values_output']==c['data_hashes_output']==0,'COLD_RECEIPT')
 return source_config(a,b,S.D.positive)
def select_parser(S,symbol):
 m=load('parameterized_common_kline',PARSER)
 m.safe_json=S.P.safe_json;m.need=S.P.need;m.ContractError=S.P.ContractError
 def validate(P,wire,*args):
  o=P.safe_json(wire);need(type(o)is dict and ('st' not in o or type(o['st']) is int and o['st']==1),'UM_TYPE')
  return m.validate(symbol,wire,*args)
 return validate
def bind_runtime(S,p,c):
 S.R=p;S.SOURCE=c['source'];S.J.R=p;S.J.SOURCE=c['source']
 S.D.validate_frame=select_parser(S,c['identity']['symbol'])
 S.J.validator=lambda:lambda wire,*args:S.D.validate_frame(S.P,wire,*args)
 return S
def prepare(lane):
 p=root(lane);need(not any(p.iterdir()),'NOT_EMPTY')
 S=load('prepare_usdm_service',OLD)
 c=trace_config(S)
 S.marker(p,'config.private.json',c)
 lock={'private_config_sha256':sha(p/'config.private.json'),'private_input_sha256':{x.name:sha(x) for x in srcs()},'code_sha256':{str(x):sha(x) for x in (*PINS,Path(__file__))},'lane':lane}
 S.marker(p,'prelock.private.json',lock)
 out={'status':'PRELOCKED_USDM_SELECTED_SOURCE_ONLY','lane':lane,'selected_count':1,'identity_matches':1,'not_sol_or_frozen':True,'market_requests':0,'ws_connections':0,'market_values_output':0,'source_time_values_output':0,'data_hashes_output':0,'economic_calculations':0,'real_orders':0,'formal_qualification':'NOT_EVALUATED','rule_freshness':'SNAPSHOT_ONLY_NOT_CONTEMPORANEOUS'}
 S.marker(p,'prepare-technical.json',out);return out
def verified_config(S,p,lane):
 c=json.loads((p/'config.private.json').read_bytes());q=json.loads((p/'prelock.private.json').read_bytes())
 need(q=={'private_config_sha256':sha(p/'config.private.json'),'private_input_sha256':{x.name:sha(x) for x in srcs()},'code_sha256':{str(x):sha(x) for x in (*PINS,Path(__file__))},'lane':lane},'PRIVATE_LOCK')
 need(c==trace_config(S),'PRIVATE_METADATA_CHANGED')
 return c
def run(lane):
 p=root(lane);S=load('isolated_usdm_source_service',OLD)
 try:
  need(not urllib.request.getproxies() and S.websocket.__version__=='1.9.2','NETWORK_ENV')
  c=verified_config(S,p,lane);S=bind_runtime(S,p,c)
 except Exception:return S.persist_permanent(p,'LOCAL_PREPARATION')
 a=p/'cutover-authorized.json';need(a.is_file() and not a.is_symlink() and stat.S_IMODE(a.stat().st_mode)==0o600)
 need(json.loads(a.read_bytes())=={'status':'OWNER_AUTHORIZED_PARAMETERIZED_USDM_SOURCE_ONLY','lane':lane,'service_code_sha256':sha(Path(__file__)),'prior_source_unconnected':True},'CUTOVER')
 fd=S.lock(p);db=p/'live.sqlite';ws=None
 try:
  if not S.guarded(p,db,S.SCOPE):return S.persist_permanent(p,'JOURNAL_HOLD')
  if not db.exists():S.J.init(db,S.SCOPE,S.CAPACITY)
  S.websocket.enableTrace(False)
  try:
   ws=S.websocket.create_connection(S.SOURCE,timeout=10,redirect_limit=0,sslopt={'cert_reqs':ssl.CERT_REQUIRED,'check_hostname':True})
   need(ws.connected and ws.getstatus()==101,'CONNECT')
   cn=time.monotonic_ns();cw=time.time_ns()
   reason=S.consume_session(p,db,S.Feed(ws),S.technical_consumer,cn,cw,cn+S.ROTATE_SECONDS*10**9)
  except Exception as e:reason=S.classify(e)
  if ws is not None:
   try:ws.shutdown()
   except Exception:reason='DURABILITY_UNKNOWN'
  if reason in S.TRANSIENT:return S.EXIT_TRANSIENT
  return S.persist_permanent(p,reason if reason in S.PERMANENT else 'LOCAL_PREPARATION')
 finally:os.close(fd)
if __name__=='__main__':
 os.umask(0o077)
 try:
  mode,lane=sys.argv[1:]
  if mode=='prepare':print(json.dumps(prepare(lane),sort_keys=True))
  elif mode=='run':sys.exit(run(lane))
  else:raise ValueError('MODE')
 except Exception:
  if mode=='prepare':print(json.dumps({'status':'HOLD_PREPARATION_NO_RETRY','market_requests':0,'market_values_output':0,'data_hashes_output':0,'real_orders':0}))
  sys.exit(78)


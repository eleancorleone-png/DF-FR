"""Bounded public COIN-M metadata + at most one BBO per distinct product family.
No source connection, account, execution, economic score or data export.
"""
import os,sys,json,time,hashlib,stat,re,urllib.parse,importlib.util
from decimal import Decimal,localcontext,Context
from pathlib import Path
R=Path(__file__).resolve().parent
sys.dont_write_bytecode=True
OLD=R.parent/'df-fr-universe-public-snapshot-20261229-private'
PINS={'snapshot.py':'a937f46298e5f1fb2c6c2630ee8c223e08bd7d9bcf1dd83aa50bb6bc76142051','universe.py':'ee854e9280bbc44a04b43b40db1c7090e68e1c9b3963e5f3f4378ae0f33c5424'}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
assert all(sha(OLD/n)==h for n,h in PINS.items())
sys.path.insert(0,str(OLD))
import universe as U
s=importlib.util.spec_from_file_location('pinned_public_snapshot_transport',OLD/'snapshot.py');A=importlib.util.module_from_spec(s);s.loader.exec_module(A)
assert Path(U.__file__).resolve()==OLD/'universe.py'
META='https://dapi.binance.com/dapi/v1/exchangeInfo'
BOOK='https://dapi.binance.com/dapi/v1/ticker/bookTicker'
SOURCE='BINANCE.COINM.PUBLIC'
METRIC=SOURCE+'.BBO'
FROZEN={'BTC','ETH','SOL'}
FAMILIES=('COINM_PERPETUAL','COINM_DELIVERY')
DAY=86400000
MAX_BYTES=4*1024*1024
class Stop(ValueError):
 def __init__(self,code):self.code=code;super().__init__(code)
def require(v,c):
 if not v:raise Stop(c)
def save(n,obj,raw=False):
 p=R/n
 with p.open('xb' if raw else 'x') as f:
  if raw:f.write(obj)
  else:json.dump(obj,f,sort_keys=True,allow_nan=False);f.write('\n')
  f.flush();os.fsync(f.fileno())
 require(stat.S_IMODE(p.stat().st_mode)==0o600,'PRIVATE_OUTPUT')
 fd=os.open(R,os.O_DIRECTORY)
 try:os.fsync(fd)
 finally:os.close(fd)
def fetch(url):
 # Exact allowlist. The only computed path is one symbol encoded by this
 # module from validated public metadata; no caller parameter or alternate host.
 A.ENDPOINTS={'PROBE':(url,)}
 A.MAX_BYTES=MAX_BYTES
 if url!=META:
  q=urllib.parse.parse_qs(urllib.parse.urlsplit(url).query,strict_parsing=True)
  require(set(q)=={'symbol'} and len(q['symbol'])==1 and re.fullmatch(r'[A-Z0-9_]{1,64}',q['symbol'][0]) is not None and url==BOOK+'?'+urllib.parse.urlencode({'symbol':q['symbol'][0]}),'ENDPOINT')
  require(not any(q['symbol'][0].startswith(b+'USD_') for b in FROZEN),'FROZEN_OR_EXISTING')
 try:return A.fetch(url)
 except A.Stop as e:raise Stop(e.code) from None
def parse(raw):
 require(type(raw)is bytes and 0<len(raw)<=MAX_BYTES,'RESPONSE_SIZE')
 try:return A.parse(raw)
 except A.Stop as e:raise Stop(e.code) from None
def normalize(info,now_ms):
 require(type(info)is dict and type(info.get('symbols'))is list,'META_SCHEMA')
 seen=set();rows=[];excluded={'frozen_or_existing':0,'nonmatching':0,'not_trading':0,'expiry_near_or_unknown':0}
 for x in info['symbols']:
  require(type(x)is dict and type(x.get('symbol'))is str and type(x.get('baseAsset'))is str,'META_IDENTITY')
  sym=x['symbol'];base=x['baseAsset'];require(sym not in seen,'META_DUPLICATE');seen.add(sym)
  if base in FROZEN:excluded['frozen_or_existing']+=1;continue
  typ=x.get('contractType')
  if x.get('quoteAsset')!='USD' or x.get('marginAsset')!=base or x.get('underlyingType')!='COIN' or typ not in ('PERPETUAL','CURRENT_QUARTER','NEXT_QUARTER'):
   excluded['nonmatching']+=1;continue
  require(re.fullmatch(r'[A-Z0-9]{1,30}',base) is not None and x.get('pair')==base+'USD','META_PAIR')
  product='COINM_PERPETUAL' if typ=='PERPETUAL' else 'COINM_DELIVERY'
  require(sym==base+'USD_PERP' if product=='COINM_PERPETUAL' else re.fullmatch(re.escape(base)+'USD_[0-9]{6}',sym) is not None,'META_CONTRACT_SYMBOL')
  require(type(x.get('contractStatus'))is str and type(x.get('contractSize'))is int and x['contractSize']>0,'META_CONTRACT_TERMS')
  if x['contractStatus']!='TRADING':excluded['not_trading']+=1;continue
  onboard=x.get('onboardDate');delivery=x.get('deliveryDate')
  require(type(onboard)is int and 10**12<=onboard<10**13 and type(delivery)is int and 10**12<=delivery<10**13,'META_CONTRACT_CLOCK')
  # Dated contracts are not rolled automatically. A locally conservative one-day
  # remaining-life screen is observational only, not a trusted venue clock.
  if onboard>now_ms or (product=='COINM_DELIVERY' and (delivery<=onboard or delivery<=now_ms+DAY)):
   excluded['expiry_near_or_unknown']+=1;continue
  ident={'venue':'BINANCE','product':product,'symbol':sym,'base_asset':base,'quote_asset':'USD','settle_asset':base,'contract_family':'INVERSE','source_id':SOURCE,'asset_key':None}
  U.identity(ident)
  rows.append({'identity':ident,'terms':{'contract_type':typ,'contract_size_quote':x['contractSize'],'margin_asset':base,'pair':x['pair'],'onboard_ms':onboard,'delivery_ms':delivery if product=='COINM_DELIVERY' else None,'expiry_clock':'SOURCE_LABEL_WITH_LOCAL_CONSERVATIVE_GUARD_NOT_EXECUTION_PROOF'}})
 return rows,excluded
def shortlist(rows):
 # Metadata-order-independent deterministic first (NOT a ranking, no quality claim).
 out=[];used=set()
 for f in FAMILIES:
  choices=sorted((r for r in rows if r['identity']['product']==f and r['identity']['base_asset'] not in used),key=lambda r:r['identity']['symbol'])
  if choices:
   out.append(choices[0]);used.add(choices[0]['identity']['base_asset'])
 return out
def bbo(raw,contract,mono,clock):
 # single-symbol query may be a singleton list; never accept unrelated symbols.
 if type(raw)is list:require(len(raw)==1,'BBO_CARDINALITY');raw=raw[0]
 x=contract['identity'];require(type(raw)is dict and raw.get('symbol')==x['symbol'] and raw.get('pair')==contract['terms']['pair'],'BBO_IDENTITY')
 require(type(raw.get('time'))is int and 10**12<=raw['time']<10**13,'BBO_CLOCK')
 try:
  bid=U.dc(raw['bidPrice']);ask=U.dc(raw['askPrice'])
  bq=U.dc(raw['bidQty']);aq=U.dc(raw['askQty'])
 except Exception:raise Stop('BBO_FIELDS') from None
 require(0<bid<=ask and bq>0 and aq>0,'BBO_DOMAIN')
 with localcontext(Context(prec=28)):
  val=str(Decimal(20000)*(ask-bid)/(ask+bid))
 return {'value':val,'unit':'BBO_SPREAD_BP','currency':'BP','source_id':METRIC,'clock_id':clock,'received_mono_ns':mono,'semantics_verified':True,'subject_kind':'MARKET','subject_id':U.identity(x)}
def run(get,actual=False,now_ms=None):
 receipt={'status':'HOLD','requests':0,'selected':0}
 try:
  receipt['requests']+=1;raw,imono=get(META)
  if actual:save('cm-metadata.private.json',raw,True)
  now=time.time_ns()//1000000 if now_ms is None else now_ms
  rows,exclude=normalize(parse(raw),now)
  picked=shortlist(rows)
  receipt.update(eligible_metadata_count=len(rows),eligible_product_counts={f:sum(r['identity']['product']==f for r in rows) for f in FAMILIES},shortlist_count=len(picked),excluded=exclude)
  if not picked:receipt['status']='PASS_NO_ELIGIBLE_METADATA_MARKETS';return receipt,None
  metrics=[];clock='ONE_PROCESS_MONOTONIC';last=imono
  for j,c in enumerate(picked):
   url=BOOK+'?'+urllib.parse.urlencode({'symbol':c['identity']['symbol']})
   receipt['requests']+=1;raw,mono=get(url)
   if actual:save('bbo-'+str(j+1)+'.private.json',raw,True)
   require(type(mono)is int and mono>last and mono-imono<=60*10**9,'PIT_RECEIPT_BOUND')
   last=mono;metrics.append({'identity':c['identity'],'status':'TRADING','status_clock_id':clock,'status_received_mono_ns':imono,'metrics':{f:bbo(parse(raw),c,mono,clock) if f=='spread_bp' else None for f in U.FIELDS},'cost_units':1})
  cut=time.monotonic_ns() if actual else last+1
  require(last<=cut<=imono+60*10**9,'PIT_RECEIPT_BOUND')
  cfg={'clock_id':clock,'as_of_mono_ns':cut,'max_age_ns':60*10**9,'market_sources':[SOURCE],'metric_sources':{f:[METRIC] if f=='spread_bp' else [] for f in U.FIELDS},'allowed_products':list(FAMILIES),'allowed_quotes':['USD'],'frozen_base_assets':list(FROZEN),'frozen_market_keys':[],'max_streams':2,'max_cost_units':2,'max_products_per_asset':1,'timeframe_seconds':60}
  plan=U.select(metrics,cfg,[]) # no existing CM-specific strategy material falsely claimed
  receipt.update(status='PASS_LOCAL_CM_METADATA_BBO_PROPOSALS_ONLY',selected=len(plan['selected_market_ids']))
  return receipt,{'plan':plan,'terms':picked,'clock_id':clock,'snapshot_cutoff_mono_ns':cut}
 except Stop as e:receipt['reason']=e.code
 except Exception:receipt['reason']='LOCAL_CONTRACT_HOLD'
 return receipt,None
def main():
 os.umask(0o077)
 require(R.is_dir() and not R.is_symlink() and stat.S_IMODE(R.stat().st_mode)==0o700,'PRIVATE_ROOT')
 lock=json.loads((R/'lock.json').read_bytes())
 require(lock=={'code_sha256':sha(Path(__file__)),'protocol_sha256':sha(R/'protocol.json'),'mock_sha256':sha(R/'mock-technical.json')},'SOURCE_LOCK')
 auth=json.loads((R/'authorization.json').read_bytes())
 require(auth=={'scope':'ONE_BOUNDED_CM_METADATA_BBO_BATCH_ONLY',**lock},'AUTH')
 save('attempt-reservation.json',{'scope':auth['scope'],'one_shot':True,'max_requests':3,'connections':0})
 receipt,plan=run(fetch,True)
 if plan is not None:save('proposals.private.json',plan)
 receipt.update(market_values_output=0,source_time_values_output=0,data_hashes_output=0,economic_values_output=0,new_ws_connections=0,account_calls=0,real_orders=0,formal_qualification='NOT_EVALUATED',actual_source_service_consumption='NOT_CONNECTED')
 save('technical.json',receipt);print(json.dumps(receipt,sort_keys=True))
if __name__=='__main__':
 try:require(sys.argv[1]=='actual','MODE');main()
 except Exception:print(json.dumps({'status':'HOLD_LOCAL_PREPARATION','market_values_output':0,'real_orders':0}));sys.exit(1)


"""New narrow Spot catalog snapshot; no old retry, no USD-M calls, no WS/accounts/orders."""
import os,sys,json,time,ssl,signal,stat,hashlib,re,urllib.request,urllib.error,urllib.parse,importlib.util
from pathlib import Path
import universe as u
R=Path(__file__).resolve().parent
OLD=Path('/home/northstarlab/df-fr-universe-public-snapshot-20261229-private')
OLD_SHA='a937f46298e5f1fb2c6c2630ee8c223e08bd7d9bcf1dd83aa50bb6bc76142051'
RESOURCE_SHA='a3e3bdf1e20a07ebe0ab590d8bd12a014648e4f86bbf05e9436b9c49ab8492e3'
TICKER='https://data-api.binance.vision/api/v3/ticker/24hr?type=MINI&symbolStatus=TRADING'
METADATA='https://data-api.binance.vision/api/v3/exchangeInfo'
MAX_SHORTLIST=8;MAX_BYTES=16*1024*1024;MAX_SECONDS=25;AGE_NS=60*10**9
FROZEN={'BTC','ETH'};EXISTING={'SOL'};SYMBOL=re.compile(r'[A-Z0-9]{1,30}USDT\Z')
def h(p):return hashlib.sha256(p.read_bytes()).hexdigest()
assert h(OLD/'snapshot.py')==OLD_SHA
s=importlib.util.spec_from_file_location('prior_snapshot',OLD/'snapshot.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
Stop=m.Stop
def save(name,obj):
 p=R/name
 with p.open('x') as f:json.dump(obj,f,sort_keys=True,allow_nan=False);f.write('\n');f.flush();os.fsync(f.fileno())
 assert stat.S_IMODE(p.stat().st_mode)==0o600
def save_raw(name,raw):
 p=R/name
 with p.open('xb') as f:f.write(raw);f.flush();os.fsync(f.fileno())
 assert stat.S_IMODE(p.stat().st_mode)==0o600
def shortlist(ticks):
 if type(ticks)is not list:raise Stop('TICKER_SCHEMA')
 seen=set();valid=[];excluded={'unmatched_suffix':0,'frozen_or_existing':0,'unusable_ticker':0,'not_shortlisted':0}
 for x in ticks:
  if type(x)is not dict or type(x.get('symbol'))is not str or x['symbol'] in seen:raise Stop('TICKER_IDENTITY_CONFLICT')
  name=x['symbol'];seen.add(name)
  if not SYMBOL.fullmatch(name):excluded['unmatched_suffix']+=1;continue
  if name[:-4] in FROZEN|EXISTING:excluded['frozen_or_existing']+=1;continue
  if type(x.get('openTime'))is not int or type(x.get('closeTime'))is not int or x['closeTime']-x['openTime'] not in (86399999,86400000) or type(x.get('count'))is not int or x['count']<=0:
   excluded['unusable_ticker']+=1;continue
  try:v=u.dc(x.get('quoteVolume'))
  except (ArithmeticError,ValueError):excluded['unusable_ticker']+=1;continue
  if not v:excluded['unusable_ticker']+=1;continue
  valid.append((v,name,x))
 valid.sort(key=lambda q:(q[0].copy_negate(),q[1]));excluded['not_shortlisted']=max(0,len(valid)-MAX_SHORTLIST)
 return [x[2] for x in valid[:MAX_SHORTLIST]],excluded
def metadata_url(names):
 if type(names)is not list or not 1<=len(names)<=MAX_SHORTLIST or len(set(names))!=len(names) or not all(type(x)is str and SYMBOL.fullmatch(x) and x[:-4] not in FROZEN|EXISTING for x in names):raise Stop('SHORTLIST_IDENTITY')
 return METADATA+'?'+urllib.parse.urlencode({'symbols':json.dumps(names,separators=(',',':')),'showPermissionSets':'false'})
def market_filters(z):
 try:
  fs=z['filters'];assert type(fs)is list and all(type(x)is dict and type(x.get('filterType'))is str for x in fs)
  f={x['filterType']:x for x in fs};assert len(f)==len(fs)
  a=f['PRICE_FILTER'];b=f['LOT_SIZE'];c=f.get('NOTIONAL',f.get('MIN_NOTIONAL'))
  assert u.dc(a['tickSize'])>0 and u.dc(b['stepSize'])>0 and u.dc(b['maxQty'])>=u.dc(b['minQty']) and u.dc(c['minNotional'])>=0
  return True
 except (KeyError,TypeError,ValueError,ArithmeticError,AssertionError):return False
def metadata_filter(info,names):
 if type(info)is not dict or type(info.get('symbols'))is not list:raise Stop('METADATA_SCHEMA')
 seen=set();rows=[];excluded=0
 for z in info['symbols']:
  if type(z)is not dict or any(type(z.get(k))is not str for k in ('symbol','baseAsset','quoteAsset','status')):raise Stop('METADATA_IDENTITY_SCHEMA')
  symbol=z['symbol']
  if symbol in seen or symbol not in names:raise Stop('METADATA_IDENTITY_CONFLICT')
  seen.add(symbol)
  if z['quoteAsset']!='USDT' or z['baseAsset']+z['quoteAsset']!=symbol or z['baseAsset'] in FROZEN|EXISTING or z['isSpotTradingAllowed'] is not True or z['status']!='TRADING' or not market_filters(z):excluded+=1;continue
  rows.append(z)
 return {'symbols':rows},excluded,len(set(names)-seen)
def fetch(url,expected):
 if url!=expected or (url!=TICKER and not url.startswith(METADATA+'?symbols=')):raise Stop('ENDPOINT_NOT_ALLOWED')
 if urllib.request.getproxies():raise Stop('CONFIGURED_PROXY_NOT_USED')
 opener=urllib.request.build_opener(m.NoRedirect(),urllib.request.HTTPSHandler(context=ssl.create_default_context()))
 req=urllib.request.Request(url,headers={'Accept':'application/json','User-Agent':'DF-FR-Public-Research-Snapshot/1.0'},method='GET')
 signal.signal(signal.SIGALRM,m.alarm);signal.setitimer(signal.ITIMER_REAL,MAX_SECONDS)
 try:
  with opener.open(req,timeout=MAX_SECONDS) as f:
   if f.status!=200 or f.geturl()!=url:raise Stop('HTTP_OR_REDIRECT')
   raw=f.read(MAX_BYTES+1)
  if not 0<len(raw)<=MAX_BYTES:raise Stop('RESPONSE_SIZE')
  return raw,time.monotonic_ns()
 except urllib.error.HTTPError as e:raise Stop('HTTP_'+str(e.code) if e.code in (403,451,429,418) else 'HTTP_REJECTED') from None
 except (m.Deadline,TimeoutError):raise Stop('TIMEOUT') from None
 except Stop:raise
 except Exception:raise Stop('PUBLIC_NETWORK_OR_TLS') from None
 finally:signal.setitimer(signal.ITIMER_REAL,0)
def run(get,actual=False):
 receipt={'status':'HOLD','requests':0,'shortlisted':0,'metadata_verified':0,'selected':0}
 try:
  receipt['requests']+=1;raw,tmono=get(TICKER,TICKER);ticks=m.parse(raw);short,ex=shortlist(ticks)
  receipt.update(shortlisted=len(short),preselection_exclusions=ex)
  if actual:save_raw('ticker.private.json',raw)
  if not short:receipt['status']='PASS_NO_PROVISIONAL_SHORTLIST';return receipt,None
  names=[x['symbol'] for x in short];url=metadata_url(names)
  if actual:save('shortlist.private.json',{'symbol_names':names,'source_receipt_mono_ns':tmono,'scope':'PROVISIONAL_NOT_MARKET_IDENTITY'})
  receipt['requests']+=1;raw,imono=get(url,url);info=m.parse(raw);meta,exmeta,missing=metadata_filter(info,names)
  if actual:save_raw('metadata.private.json',raw)
  receipt.update(metadata_verified=len(meta['symbols']),metadata_rejected=exmeta,metadata_missing=missing)
  cut=time.monotonic_ns() if actual else imono+1
  if not tmono<=imono<=cut or cut-tmono>AGE_NS:raise Stop('SNAPSHOT_STALE')
  rows,_=m.normalize('SPOT',meta,short,imono,tmono,'ONE_PROCESS_MONOTONIC')
  cfg={'clock_id':'ONE_PROCESS_MONOTONIC','as_of_mono_ns':cut,'max_age_ns':AGE_NS,'market_sources':[m.SOURCES['SPOT']],'metric_sources':{f:[m.SOURCES['SPOT']+'.TICKER24'] if f=='quote_turnover' else [] for f in u.FIELDS},'allowed_products':['SPOT'],'allowed_quotes':['USDT'],'frozen_base_assets':['BTC','ETH'],'frozen_market_keys':[],'max_streams':1,'max_cost_units':1,'max_products_per_asset':1,'timeframe_seconds':60}
  plan=u.select(rows,cfg,m.material());receipt.update(status='PASS_LOCAL_SHORTLIST_RESEARCH_PROPOSAL_ONLY',selected=len(plan['selected_market_ids']))
  return receipt,plan
 except Stop as e:receipt['reason']=e.code
 except Exception:receipt['reason']='LOCAL_SCHEMA_OR_IO_HOLD'
 return receipt,None
def main():
 os.umask(0o077);sys.dont_write_bytecode=True
 assert R.is_dir() and not R.is_symlink() and stat.S_IMODE(R.stat().st_mode)==0o700
 lock=json.loads((R/'lock.json').read_bytes());assert h(R/'universe.py')=='ee854e9280bbc44a04b43b40db1c7090e68e1c9b3963e5f3f4378ae0f33c5424' and h(OLD/'resource-technical.json')==RESOURCE_SHA
 assert lock['code_sha256']==h(Path(__file__)) and lock['protocol_sha256']==h(R/'protocol.json') and lock['mock_sha256']==h(R/'mock-technical.json') and lock['prior_resource_sha256']==RESOURCE_SHA
 auth=json.loads((R/'authorization.json').read_bytes());assert auth=={'scope':'ONE_NARROW_SPOT_SNAPSHOT_ONLY',**{k:lock[k] for k in ('code_sha256','protocol_sha256','mock_sha256','prior_resource_sha256')}}
 assert json.loads((R/'mock-technical.json').read_bytes())['status']=='PASS_MOCK_NARROW_SPOT_ONLY' and json.loads((OLD/'resource-technical.json').read_bytes())['budget']['SPOT']==1
 save('attempt-reservation.json',{'one_shot':True,'scope':auth['scope'],'connections_requested':0})
 receipt,plan=run(fetch,True)
 if plan is not None:save('proposals.private.json',plan)
 out={**receipt,'scope':'NARROW_SPOT_METADATA_ONLY','market_values_output':0,'price_values_output':0,'source_time_values_output':0,'data_hashes_output':0,'real_orders':0,'new_ws_connections':0,'formal_qualification':'NOT_EVALUATED','actual_service_consumption':'NOT_CONNECTED'}
 save('technical.json',out);print(json.dumps(out,sort_keys=True))
if __name__=='__main__':
 try:assert sys.argv[1]=='actual';main()
 except Exception:print(json.dumps({'status':'HOLD_LOCAL_PREPARATION','market_values_output':0,'real_orders':0}));raise SystemExit(1) from None

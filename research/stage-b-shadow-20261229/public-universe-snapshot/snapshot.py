"""One-shot public metadata/ticker research proposal program. No accounts, orders or WS."""
import os,sys,json,time,ssl,signal,stat,hashlib,urllib.request,urllib.error,subprocess,shutil
from pathlib import Path
import universe as u
R=Path(__file__).resolve().parent
PINS={'universe.py':'ee854e9280bbc44a04b43b40db1c7090e68e1c9b3963e5f3f4378ae0f33c5424'}
SEEDS=Path('/home/northstarlab/df-fr-wide-shadow-seeds-20261229-private/candidate-seeds.json')
DAILY=Path('/home/northstarlab/df-fr-daily-prototype-material-20261229-private/prototype-material.json')
PIN_SEEDS='029cc1099e93a69741486885f02f0e3258c87ff64c81d7ec5548dd793634c902'
PIN_DAILY='e66128917b85f329b3cfd05154ea09cc7a4c52aac31269af7a7bc5fb03e4e44e'
ENDPOINTS={
 'SPOT':('https://data-api.binance.vision/api/v3/exchangeInfo','https://data-api.binance.vision/api/v3/ticker/24hr'),
 'USDM_PERPETUAL':('https://fapi.binance.com/fapi/v1/exchangeInfo','https://fapi.binance.com/fapi/v1/ticker/24hr')}
SOURCES={'SPOT':'BINANCE.SPOT.PUBLIC','USDM_PERPETUAL':'BINANCE.USDM.PUBLIC'}
MAX_BYTES=16*1024*1024;MAX_SECONDS=25;AGE_NS=60*10**9
class Stop(ValueError):
 def __init__(self,code):self.code=code;super().__init__(code)
class NoRedirect(urllib.request.HTTPRedirectHandler):
 def redirect_request(self,*a,**k):return None
class Deadline(Exception):pass
def alarm(*_):raise Deadline()
def h(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def save(name,obj):
 p=R/name
 with p.open('x') as f:json.dump(obj,f,sort_keys=True,allow_nan=False);f.write('\n');f.flush();os.fsync(f.fileno())
 assert stat.S_IMODE(p.stat().st_mode)==0o600
def save_raw(name,b):
 p=R/name
 with p.open('xb') as f:f.write(b);f.flush();os.fsync(f.fileno())
 assert stat.S_IMODE(p.stat().st_mode)==0o600
def parse(raw):
 if type(raw)is not bytes or not 0<len(raw)<=MAX_BYTES:raise Stop('RESPONSE_SIZE')
 def pairs(xs):
  d=dict(xs)
  if len(d)!=len(xs):raise Stop('DUPLICATE_JSON')
  return d
 try:return json.loads(raw,object_pairs_hook=pairs,parse_constant=lambda _:(_ for _ in ()).throw(Stop('NONFINITE_JSON')))
 except Stop:raise
 except (ValueError,UnicodeError,TypeError,RecursionError):raise Stop('INVALID_JSON') from None
def fetch(url):
 if url not in {x for z in ENDPOINTS.values() for x in z}:raise Stop('ENDPOINT_NOT_ALLOWED')
 if urllib.request.getproxies():raise Stop('CONFIGURED_PROXY_NOT_USED')
 opener=urllib.request.build_opener(NoRedirect(),urllib.request.HTTPSHandler(context=ssl.create_default_context()))
 req=urllib.request.Request(url,headers={'Accept':'application/json','User-Agent':'DF-FR-Public-Research-Snapshot/1.0'},method='GET')
 signal.signal(signal.SIGALRM,alarm);signal.setitimer(signal.ITIMER_REAL,MAX_SECONDS)
 try:
  with opener.open(req,timeout=MAX_SECONDS) as f:
   if f.status!=200 or f.geturl()!=url:raise Stop('HTTP_OR_REDIRECT')
   raw=f.read(MAX_BYTES+1)
  if not 0<len(raw)<=MAX_BYTES:raise Stop('RESPONSE_SIZE')
  return raw,time.monotonic_ns()
 except urllib.error.HTTPError as e:raise Stop('HTTP_'+str(e.code) if e.code in (403,451,429,418) else 'HTTP_REJECTED') from None
 except (Deadline,TimeoutError):raise Stop('TIMEOUT') from None
 except Stop:raise
 except Exception:raise Stop('PUBLIC_NETWORK_OR_TLS') from None
 finally:signal.setitimer(signal.ITIMER_REAL,0)
def material():
 assert h(SEEDS)==PIN_SEEDS and h(DAILY)==PIN_DAILY
 ss=json.loads(SEEDS.read_bytes())['rows'];dd=json.loads(DAILY.read_bytes())['entries'];assert len(ss)==12 and len(dd)==6
 return [{'candidate_id':r['native_candidate_id'],'product':'SPOT','timeframe_seconds':60,'source_ids':[SOURCES['SPOT']]} for r in ss]+[{'candidate_id':r['candidate_id'],'product':'SPOT','timeframe_seconds':86400,'source_ids':[SOURCES['SPOT']]} for r in dd]
def normalize(product,info,tickers,imono,tmono,clock):
 if type(info)is not dict or type(info.get('symbols'))is not list or type(tickers)is not list:raise Stop('MARKET_RESPONSE_SCHEMA')
 tmap={}
 for t in tickers:
  if type(t)is not dict or type(t.get('symbol'))is not str or t['symbol'] in tmap:raise Stop('TICKER_IDENTITY_CONFLICT')
  tmap[t['symbol']]=t
 seen=set();rows=[];excluded={'existing_sol':0,'nonmatching_product_or_quote':0}
 for z in info['symbols']:
  if type(z)is not dict or any(type(z.get(k))is not str for k in ('symbol','baseAsset','quoteAsset','status')):raise Stop('METADATA_IDENTITY_SCHEMA')
  symbol=z['symbol'];base=z['baseAsset'];quote=z['quoteAsset']
  if symbol in seen:raise Stop('METADATA_IDENTITY_CONFLICT')
  seen.add(symbol)
  if quote!='USDT' or (product=='SPOT' and z.get('isSpotTradingAllowed') is not True) or (product!='SPOT' and (z.get('contractType')!='PERPETUAL' or z.get('marginAsset')!='USDT' or z.get('underlyingType')!='COIN')):
   excluded['nonmatching_product_or_quote']+=1;continue
  if symbol=='SOLUSDT':excluded['existing_sol']+=1;continue
  x={'venue':'BINANCE','product':product,'symbol':symbol,'base_asset':base,'quote_asset':quote,'settle_asset':quote,'contract_family':'NONE' if product=='SPOT' else 'LINEAR','source_id':SOURCES[product],'asset_key':None}
  id=u.identity(x);t=tmap.get(symbol);metric=None
  if t is not None and type(t.get('quoteVolume'))is str and type(t.get('openTime'))is int and type(t.get('closeTime'))is int and t['closeTime']>t['openTime']:
   # Official rolling quote-volume semantics. Source labels stay private. Availability uses local receipt.
   metric={'value':t['quoteVolume'],'unit':'QUOTE_24H_ROLLING','currency':quote,'source_id':SOURCES[product]+'.TICKER24','clock_id':clock,'received_mono_ns':tmono,'semantics_verified':True,'subject_kind':'MARKET','subject_id':id}
  rows.append({'identity':x,'status':z['status'],'status_clock_id':clock,'status_received_mono_ns':imono,'metrics':{'quote_turnover':metric,'market_cap':None,'oi_notional':None,'spread_bp':None},'cost_units':1})
 return rows,excluded
def product_run(product,budget,get,clock,save_private=False):
 if budget==0:return {'status':'SKIPPED_RESOURCE_BUDGET','requests':0},None
 receipt={'status':'HOLD','requests':0};raws=[]
 try:
  for url in ENDPOINTS[product]:
   receipt['requests']+=1;raw,mono=get(url);o=parse(raw);raws.append((o,mono))
   if save_private:save_raw(product+('-metadata.private.json' if len(raws)==1 else '-ticker.private.json'),raw)
   if len(raws)==1:
    probe,excluded=normalize(product,o,[],mono,mono,clock)
    if not any(q['identity']['base_asset'] not in ('BTC','ETH') and q['status']=='TRADING' for q in probe):
     receipt.update(status='PASS_NO_ELIGIBLE_METADATA_MARKETS',selected=0,eligible_rows=len(probe),excluded_existing_sol=excluded['existing_sol']);return receipt,None
  rows,excluded=normalize(product,raws[0][0],raws[1][0],raws[0][1],raws[1][1],clock)
  cut=time.monotonic_ns() if save_private else max(raws[0][1],raws[1][1])+1
  if cut<max(raws[0][1],raws[1][1]) or cut-min(raws[0][1],raws[1][1])>AGE_NS:raise Stop('SNAPSHOT_STALE')
  cfg={'clock_id':clock,'as_of_mono_ns':cut,'max_age_ns':AGE_NS,'market_sources':[SOURCES[product]],'metric_sources':{f:[SOURCES[product]+'.TICKER24'] if f=='quote_turnover' else [] for f in u.FIELDS},'allowed_products':[product],'allowed_quotes':['USDT'],'frozen_base_assets':['BTC','ETH'],'frozen_market_keys':[],'max_streams':budget,'max_cost_units':budget,'max_products_per_asset':1,'timeframe_seconds':60}
  # A fixed imported manifest confirms candidate identity only. New service is not authorized here.
  plan=u.select(rows,cfg,material())
  receipt.update(status='PASS_LOCAL_PUBLIC_RESEARCH_PROPOSALS_ONLY',selected=len(plan['selected_market_ids']),eligible_rows=len(rows),excluded_existing_sol=excluded['existing_sol'],nonmatching=excluded['nonmatching_product_or_quote'])
  return receipt,plan
 except Stop as e:receipt['reason']=e.code
 except (ValueError,TypeError,KeyError,ArithmeticError,OSError):receipt['reason']='LOCAL_SCHEMA_OR_IO_HOLD'
 except Exception:receipt['reason']='UNKNOWN_LOCAL_SCOPE_HOLD'
 return receipt,None
def capacity():
 # Current observed processes only; conservative bounded first proposals, not service proof.
 mem={}
 for line in Path('/proc/meminfo').read_text().splitlines():
  if line.startswith(('MemTotal:','MemAvailable:')):mem[line.split(':')[0]]=int(line.split()[1])
 launch=Path('/home/northstarlab/df-fr-shared-arrival-journal-20261229-private/bounded-spot-r2/launch-technical.json')
 spot=int(json.loads(launch.read_bytes())['pid'])
 def rss(pid):
  try:
   for l in Path('/proc/'+str(pid)+'/status').read_text().splitlines():
    if l.startswith('VmRSS:'):return int(l.split()[1])
  except OSError:pass
  return None
 try:children=list(map(int,Path('/proc/'+str(spot)+'/task/'+str(spot)+'/children').read_text().split()))
 except OSError:children=[]
 sr=sum(rss(pid) or 0 for pid in [spot,*children])
 p=subprocess.run(['systemctl','--user','show','df-fr-usdm-source.service','--property=MainPID','--value'],text=True,capture_output=True,timeout=5,check=False)
 up=int(p.stdout.strip()) if p.returncode==0 and p.stdout.strip().isdigit() else 0
 ur=rss(up);virtual_free=shutil.disk_usage(Path('/home/northstarlab')).free
 physical=json.loads((R/'physical-free.json').read_bytes());assert physical['source']=='Get-PSDrive D' and type(physical['D_free_bytes'])is int and physical['D_free_bytes']>=0
 free=min(virtual_free,physical['D_free_bytes'])
 # 256MiB per potential source; conservative max one per product at this first pilot.
 capacity_units=min(2,max(0,(mem.get('MemAvailable',0)-1024*1024)//(256*1024)),max(0,(free-1024**3)//(256*1024**2)))
 budget={'SPOT':int(capacity_units>=1),'USDM_PERPETUAL':int(capacity_units>=2)}
 return {'memory_available_kib':mem.get('MemAvailable'),'physical_D_free_bytes':physical['D_free_bytes'],'virtual_ext4_free_bytes':virtual_free,'effective_free_bytes':free,'cpu_count':os.cpu_count(),'spot_observed_rss_kib':sr if sr else None,'usdm_observed_rss_kib':ur,'pilot_reserve_mib_per_source':256,'budget':budget,'actual_streams_started':0}
def shared_lock():
 for n,v in PINS.items():assert h(R/n)==v
 l=json.loads((R/'lock.json').read_bytes());assert l['code_sha256']==h(Path(__file__)) and l['protocol_sha256']==h(R/'protocol.json') and l['resource_sha256']==h(R/'resource-technical.json') and l['mock_sha256']==h(R/'mock-technical.json')
 return l
def main():
 os.umask(0o077);sys.dont_write_bytecode=True
 assert R.is_dir() and not R.is_symlink() and stat.S_IMODE(R.stat().st_mode)==0o700
 lock=shared_lock();auth=json.loads((R/'authorization.json').read_bytes())
 assert auth=={'scope':'ONE_BATCH_PUBLIC_METADATA_ONLY','code_sha256':lock['code_sha256'],'protocol_sha256':lock['protocol_sha256'],'resource_sha256':lock['resource_sha256'],'mock_sha256':lock['mock_sha256']}
 assert (R/'mock-technical.json').is_file() and json.loads((R/'mock-technical.json').read_bytes())['status']=='PASS_MOCK_ONLY'
 budget=json.loads((R/'resource-technical.json').read_bytes())['budget'];save('attempt-reservation.json',{'scope':auth['scope'],'connections_requested':0,'one_shot':True})
 clock='ONE_PROCESS_MONOTONIC';r={};plans={}
 for product in ENDPOINTS:
  r[product],p=product_run(product,budget[product],fetch,clock,True)
  if p is not None:plans[product]=p
 if plans:save('proposals.private.json',plans)
 out={'status':'COMPLETED_PUBLIC_METADATA_SNAPSHOT_ONLY','products':r,'market_values_output':0,'price_values_output':0,'source_time_values_output':0,'data_hashes_output':0,'new_ws_connections':0,'real_orders':0,'formal_qualification':'NOT_EVALUATED','actual_source_service_consumption':'NOT_CONNECTED'}
 save('technical.json',out);print(json.dumps(out,sort_keys=True))
if __name__=='__main__':
 try:
  if sys.argv[1]=='resource':save('resource-technical.json',capacity());print((R/'resource-technical.json').read_text().strip())
  elif sys.argv[1]=='actual':main()
  else:raise ValueError
 except Exception:print(json.dumps({'status':'HOLD_LOCAL_PREPARATION','market_values_output':0,'real_orders':0}));raise SystemExit(1) from None

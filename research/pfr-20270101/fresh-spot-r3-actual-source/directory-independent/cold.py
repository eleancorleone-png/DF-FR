'''Exact current metadata-only independent cold; never print identities, hashes, values or original metadata.'''
import sys,os,stat,json,hashlib,re,time,subprocess,sqlite3
from decimal import Decimal
from pathlib import Path
H=Path.home();R=H/'df-fr-pfr-fresh-spot-staging-20261231-private-r3';D=Path(__file__).resolve().parent
sys.path.insert(0,str(R));import combined as c,stage_gate as g
checks=0;stage='code'
def ck(x):
 global checks
 assert x
 checks+=1
def read_private(p):
 fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
 try:
  st=os.fstat(fd);ck(stat.S_ISREG(st.st_mode) and stat.S_IMODE(st.st_mode)==0o600 and st.st_uid==os.getuid())
  with os.fdopen(os.dup(fd),'rb') as f:return f.read(16*1024*1024+1)
 finally:os.close(fd)
def unique(pairs):
 d={}
 for k,v in pairs:
  ck(k not in d);d[k]=v
 return d
def decval(x):
 if type(x)is not str or not 0<len(x)<=64:raise ValueError()
 q=Decimal(x)
 if not(q.is_finite() and q>=0 and len(q.as_tuple().digits)<=64 and -64<=q.adjusted()<=64):raise ValueError()
 return q
def unit(n):
 a=subprocess.run(['systemctl','--user','show',n,'-p','ActiveState','-p','SubState','-p','MainPID','-p','LoadState'],capture_output=True,text=True,timeout=3)
 return dict(x.split('=',1) for x in a.stdout.splitlines())
try:
 ck(os.getuid()==1000 and c.R==R and g.R==R and not R.is_symlink() and stat.S_IMODE(R.stat().st_mode)==0o700)
 ck(c.sha(R/'combined.py')=='089e82b4fb6e4b40e7066ea259ecdea82713acd88b11c467c6a393ba07f3adcd')
 ck(all(p.is_file() and not p.is_symlink() and c.sha(p)==v for p,v in c.PIN.items()))
 c.host_guard();p,t,s,j,b,m=c.modules()
 ck(all(f.is_file() and not f.is_symlink() and c.sha(f)==v for f,v in {**p.PINS,**p.G.PINS,**p.C.PINS}.items()))
 stage='directory'
 cfg=json.loads(read_private(R/'batch-prelock.private.json'),object_pairs_hook=unique)
 auth=json.loads(read_private(R/'directory-authorized.json'),object_pairs_hook=unique)
 att=json.loads(read_private(R/'directory-attempt.json'),object_pairs_hook=unique)
 tech=json.loads(read_private(R/'directory-technical.json'),object_pairs_hook=unique)
 raw=read_private(R/'metadata.private.json')
 ck(len(raw)>0 and len(raw)<=16*1024*1024)
 ck(auth==c.auth(c.DIRECTORY_SCOPE) and att=={'requests_reserved':1,'scope':c.DIRECTORY_SCOPE} and type(att['requests_reserved'])is int)
 ck(cfg['schema']=='LOCAL_BATCH_PRELOCK_V1' and cfg['source_code_pins']==c.source_pins() and cfg['author_code_sha256']==c.sha(R/'combined.py') and hashlib.sha256(raw).hexdigest()==cfg['private_catalog_sha'] and cfg['rank']=='UNKNOWN')
 ck(tech=={'status':'PASS_BATCH_DIRECTORY_PRELOCK_ONLY','requests':1,'eligible_metadata':499,'selected':30,'rank':'UNKNOWN','market_values_output':0,'connections':0,'real_orders':0})
 ck(all(type(tech[k])is int for k in ('requests','eligible_metadata','selected','market_values_output','connections','real_orders')))
 boot=c.boot();now=time.monotonic_ns();wall=time.time_ns()
 ck(cfg['boot']==boot and 0<=cfg['received_mono']<=now and 0<=cfg['received_wall']<=wall)
 lease=min(c.AGE-(now-cfg['received_mono']),c.AGE-(wall-cfg['received_wall']))
 ck(lease>=(c.DURATION+c.EPOCH_MARGIN)*10**9)
 stage='catalog'
 data=json.loads(raw,object_pairs_hook=unique)
 ck(type(data)is dict and type(data['symbols'])is list and len(data['symbols'])>0)
 exc=c.prior_exclusion(p)
 ck(len(exc)==51 and cfg['excluded']==sorted(exc) and c.FROZEN<=exc)
 old=json.loads(read_private(c.OLD/'batch-prelock.private.json'));prior={x[:-4] for x in old['symbols']}
 ck(len(prior)==30 and prior<=exc)
 all_symbols=set();eligible=[]
 for x in data['symbols']:
  ck(type(x)is dict and type(x.get('symbol'))is str and 0<len(x['symbol'])<=96 and x['symbol'] not in all_symbols);all_symbols.add(x['symbol'])
  fs=x.get('filters');ck(type(fs)is list and all(type(z)is dict and type(z.get('filterType'))is str for z in fs))
  fd={z['filterType']:z for z in fs};ck(len(fd)==len(fs))
  sym=x['symbol'];base=x.get('baseAsset')
  if not(type(base)is str and base and base not in exc and x.get('quoteAsset')=='USDT' and x.get('status')=='TRADING' and x.get('isSpotTradingAllowed') is True and re.fullmatch(r'[A-Z0-9]{1,30}USDT',sym) and sym==base+'USDT'):continue
  try:
   price=fd['PRICE_FILTER'];lot=fd['LOT_SIZE'];n=fd.get('NOTIONAL',fd.get('MIN_NOTIONAL'))
   if decval(price['tickSize'])<=0 or decval(lot['stepSize'])<=0 or decval(lot['maxQty'])<decval(lot['minQty']) or decval(n['minNotional'])<0:continue
  except Exception:continue
  eligible.append(sym)
 selected=[]
 for sym in sorted(eligible)[:30]:
  draft=selected+[sym];u=c.WS+'/'.join(q.lower()+'@kline_1m' for q in draft)
  if any(len(u+'#lane='+q)>1024 for q in draft):break
  selected=draft
 ck(len(eligible)==cfg['eligible_metadata']==499 and len(selected)==30 and selected==cfg['symbols'] and len(set(selected))==30 and not {q[:-4] for q in selected}&exc)
 normalized,normal_count=c.choose(m.parse(raw),s,p,exc)
 ck(normalized==selected and normal_count==len(eligible))
 ck(c.directory_proof(cfg)==raw)
 stage='service_separation'
 ck(not any((R/f).exists() or (R/f).is_symlink() for f in ('run-authorized.json','run-attempt.json','run-technical.json','transport-failures-technical.jsonl')))
 ck(not any(R.glob('lane-*')))
 u1=unit('df-fr-spot-research.service');u2=unit('df-fr-usdm-source.service');un=unit('df-fr-pfr-fresh-spot-bounded.service')
 ck(all(u.get('ActiveState')=='active' and u.get('SubState')=='running' and int(u.get('MainPID','0'))>0 for u in (u1,u2)) and u1['MainPID']!=u2['MainPID'])
 ck(un.get('LoadState')=='not-found' and un.get('ActiveState')=='inactive')
 # Current older base-source identities checked locally from existing auth
 # without reading any private actual observation rows.
 old_spot=json.loads(read_private(H/'df-fr-shared-arrival-journal-20261229-private/spot-service-r2/start-authorized.json'))
 spot_url=old_spot['source'];match=re.search(r'/([a-z0-9]+)usdt@kline_1m\Z',spot_url)
 ck(match is not None and match.group(1).upper() in exc and match.group(1).upper() not in {q[:-4] for q in selected})
 ck({'BTC','ETH','SOL'}<=exc)
 ck(all(not (p.ROOT/'source-fences'/(sym+'.lock')).exists() and not (p.ROOT/'source-fences'/(sym+'.lock')).is_symlink() for sym in selected))
 gate=g.gate()
 ck(gate['status']=='GO_PREFLIGHT_SOURCE_ONLY_NOT_AUTHORIZED_NOT_LAUNCHED' and gate['selected_count']==30 and gate['run_auth_present'] is False and gate['lease_seconds_floor']>=500)
 ck(c.boot()==boot and c.remaining(cfg)>=(c.DURATION+c.EPOCH_MARGIN)*10**9 and c.directory_proof(cfg)==raw)
 print(json.dumps({'status':'GO_ACTUAL_DIRECTORY_PRELOCK_COLD_READONLY_SOURCE_ONLY','checks':checks,'directory_requests_reserved':1,'catalog_rows':len(all_symbols),'eligible_metadata':len(eligible),'selected':len(selected),'prior_exclusion_count':len(exc),'prior_terminal_cohort_excluded':len(prior),'lease_seconds_floor':int(c.remaining(cfg)/10**9),'existing_base_source_services_running':2,'run_auth_present':False,'run_attempt_present':False,'actual_new_connections':0,'actual_new_requests':0,'raw_values_output':0,'private_hashes_output':0,'economic_values_output':0,'real_orders':0,'rank':'UNKNOWN','financial_qualification':'NOT_EVALUATED'},sort_keys=True))
except Exception as e:
 print(json.dumps({'status':'HOLD_COLD_ACTUAL_DIRECTORY_PRELOCK','stage':stage,'checks':checks,'failure_type':type(e).__name__,'actual_new_connections':0,'actual_new_requests':0,'raw_values_output':0,'private_hashes_output':0},sort_keys=True));sys.exit(1)

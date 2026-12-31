import os,sys,json,stat,time,hashlib,re,shutil
from decimal import Decimal,InvalidOperation
from pathlib import Path
P=Path.home()/'df-fr-pfr-spot-dual-shard-20270101-synthetic-r2'
sys.path.insert(0,str(P));sys.dont_write_bytecode=True
import runtime as r
n=0;stage='code'
def ck(x):
 global n
 assert x;n+=1
def readpath(p):
 s=p.lstat();ck(stat.S_ISREG(s.st_mode) and stat.S_IMODE(s.st_mode)==0o600 and s.st_uid==os.getuid())
 return json.loads(p.read_bytes())
def dec(v):
 if type(v) not in (str,int):raise ValueError
 x=Decimal(v)
 if not x.is_finite():raise ValueError
 return x
try:
 ck(r.sha(P/'runtime.py')=='05f8fba5c552e007fd89a22cb1d697653099b5c378a7a838a152a63ef232254d')
 ck(r.sha(P/'runtime_controls.py')=='f4e7912a5b3abe94cd8f68542e3271ddd2901b6837f2406dcb95454636cb0fe2')
 ck(r.sha(P/'planner.py')=='b247d3bca8b98df1db7669e6ec2e3263c458a9a4cf84ce8c8d9e1d747e96e98f')
 ck(r.sha(r.PARENT/'combined.py')==r.R3_SHA)
 m=r.r3_module();m.host_guard()
 pred,_=r.predecessor(m)
 ck(len(pred)==len(set(pred))==30)
 cold=readpath(P/'previous-cold-readback.safe.json')
 ck(cold['status']=='PASS_INDEPENDENT_PREDECESSOR_READBACK' and cold['closed_unique']==cold['durable_witnesses']==2700 and cold['independent_checks']==22000 and cold['active_sessions']==0 and cold['released_writer_locks']==cold['released_source_fences']==30)
 stage='pinned directory'
 cfg=r.validate_shared(m,before_reservation=True)
 ck(cfg==readpath(P/'shared-prelock.private.json'))
 ck(readpath(P/'directory-attempt.json')=={'requests_reserved':1,'scope':r.DIRECTORY_SCOPE})
 ck(readpath(P/'directory-authorized.json')==r.auth(m,r.DIRECTORY_SCOPE))
 tech=readpath(P/'directory-technical.json')
 ck(tech['status']=='PASS_DUAL30_DIRECTORY_PRELOCK_ONLY' and tech['requests']==1 and tech['connections']==0 and tech['selected']==60 and tech['shards']==2 and tech['eligible_count']==409 and tech['real_orders']==0)
 raw=readpath(P/'metadata.private.json')
 stage='independent semantic normalization'
 mods=m.modules();p=mods[0]
 ex=r.exclusion(m,p)
 ck(set(cfg['excluded'])==ex)
 ck(set(x[:-4] for x in pred)<=ex and set(m.FROZEN)<=ex)
 ck(all(a.stem[:-4] in ex for a in (p.ROOT/'source-fences').glob('*.lock')))
 seen=set();eligible=[]
 for z in raw['symbols']:
  sym=z['symbol'];ck(sym not in seen);seen.add(sym)
  base=z.get('baseAsset');quote=z.get('quoteAsset')
  if not (isinstance(base,str) and quote=='USDT' and base not in ex and z.get('status')=='TRADING' and z.get('isSpotTradingAllowed') is True and sym==base+'USDT' and re.fullmatch('[A-Z0-9]{1,30}USDT',sym)):continue
  fs=z.get('filters',[]);x={f['filterType']:f for f in fs};ck(len(fs)==len(x))
  try:
   q=x['PRICE_FILTER'];lot=x['LOT_SIZE'];notional=x.get('NOTIONAL',x.get('MIN_NOTIONAL'))
   if not (dec(q['tickSize'])>0 and dec(lot['stepSize'])>0 and dec(lot['maxQty'])>=dec(lot['minQty']) and dec(notional['minNotional'])>=0):continue
  except (ValueError,KeyError,TypeError,InvalidOperation):continue
  eligible.append(sym)
 ck(len(eligible)==len(set(eligible))==cfg['eligible_count']==409)
 groups=[a['symbols'] for a in cfg['shards']]
 ck(len(groups)==2 and all(len(g)==len(set(g))==30 for g in groups))
 ck(not set(groups[0])&set(groups[1]) and groups[0]+groups[1]==sorted(eligible)[:60])
 ck(not {q[:-4] for g in groups for q in g}&ex)
 for i,g in enumerate(groups):
  url=m.WS+'/'.join(q.lower()+'@kline_1m' for q in g)
  ck(cfg['shards'][i]=={'shard':i,'symbols':g,'url':url})
  ck(all(len(url+'#lane='+q)<=1024 for q in g))
 stage='freshness and custody'
 ck(cfg['boot']==m.boot() and 0<cfg['received_mono']<=time.monotonic_ns() and 0<cfg['received_wall']<=time.time_ns())
 ck(m.remaining(cfg)>=(r.DURATION+r.MARGIN)*10**9)
 ck(shutil.disk_usage('/mnt/d').free-cfg['estimated_bytes']>=10*1024**3)
 ck(cfg['estimated_bytes']==sum((r.PARENT/f'lane-{i:03d}'/'live.sqlite').stat().st_size for i in range(30))*4+64*1024**2)
 ck(all(not (P/x).exists() for x in ('pair-run-authorized.private.json','pair-attempt.json','pair-terminal.safe.json','shard-0','shard-1')))
 res={'status':'PASS_INDEPENDENT_ACTUAL_DUAL30_DIRECTORY_PRELOCK_ONLY','checks':n,'eligible':409,'selected':60,'shards':2,'per_shard':30,'directory_requests':1,'connections':0,'new_requests_by_review':0,'predecessor_witnesses':2700,'predecessor_independent_checks':22000,'same_boot':True,'runway_at_review_sufficient':True,'physical_reserve_at_review_sufficient':True,'pair_auth_absent':True,'pair_attempt_absent':True,'actual_launches':0,'raw_market_values_output':0,'economic_values_output':0,'private_hashes_output':0,'real_orders':0,'qualification':'NOT_EVALUATED'}
 out=Path.home()/'df-fr-pfr-spot-dual-shard-20270101-r2-directory-actual-cold';out.mkdir(mode=0o700)
 (out/'safe-technical.json').write_text(json.dumps(res,sort_keys=True)+'\n')
 print(json.dumps(res,sort_keys=True))
except BaseException as ex:
 print('HOLD_ACTUAL_PRELOCK',stage,type(ex).__name__,n);sys.exit(1)

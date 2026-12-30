import sys,json,time,stat,os
from decimal import Decimal
sys.path.insert(0,'/home/northstarlab/df-fr-market-scale-combined-spot-r1-20261230-private')
import combined as c
mods,cfg=c.config();p,t,s,j,b,m=mods
ck=[]
def check(v):
 ck.append(bool(v));assert v
sym=cfg['symbols'];exc=c.prior_exclusion(p)
check(len(sym)==len(set(sym))==30)
check(cfg['boot']==c.boot() and 0<=time.monotonic_ns()-cfg['received_mono']<=c.AGE and 0<=time.time_ns()-cfg['received_wall']<=c.AGE)
check(set(cfg['excluded'])==exc and c.FROZEN<=exc)
check(all(c.VALID.fullmatch(q) and q[:-4] not in exc for q in sym))
check(all(not (p.ROOT/'source-fences'/(q+'.lock')).exists() for q in sym))
check(all(not (c.R/x).exists() for x in ('run-authorized.json','run-attempt.json','run-technical.json','lane-000')))
check(len(list(c.R.glob('lane-*')))==0)
check(not c.urllib.request.getproxies() and p.websocket.__version__=='1.9.2')
check(all(p.sha(k)==v for k,v in p.G.PINS.items()) and len(p.C.candidates())==12)
u=c.WS+'/'.join(q.lower()+'@kline_1m' for q in sym)
check(all(len(u+'#lane='+q)<=1024 for q in sym))
check(len(set(q.lower()+'@kline_1m' for q in sym))==30)
# Independent direct metadata selection. All parsing and values stay on host.
obj=m.parse((c.R/'metadata.private.json').read_bytes())
eligible=[]
for r in obj['symbols']:
 z=r['symbol'];a=r.get('baseAsset')
 if not (type(a)is str and a not in exc and c.VALID.fullmatch(z) and z==a+'USDT' and r.get('quoteAsset')=='USDT' and r.get('status')=='TRADING' and r.get('isSpotTradingAllowed') is True):continue
 fs={f['filterType']:f for f in r['filters']}
 if len(fs)!=len(r['filters']):continue
 try:
  tick=p.decval(fs['PRICE_FILTER']['tickSize']);lot=fs['LOT_SIZE'];n=fs.get('NOTIONAL',fs.get('MIN_NOTIONAL'))
  good=tick>0 and p.decval(lot['stepSize'])>0 and p.decval(lot['maxQty'])>=p.decval(lot['minQty']) and p.decval(n['minNotional'])>=0
 except Exception:continue
 if good:eligible.append(z)
check(len(eligible)==529 and sorted(eligible)[:30]==sym)
tech=c.private(c.R/'directory-technical.json')
check(tech=={'status':'PASS_BATCH_DIRECTORY_PRELOCK_ONLY','requests':1,'eligible_metadata':529,'selected':30,'rank':'UNKNOWN','market_values_output':0,'connections':0,'real_orders':0})
check(c.private(c.R/'directory-attempt.json')=={'requests_reserved':1,'scope':'ONE_COMPACT_SPOT_METADATA_GET_ONLY'})
# Synthetic guard only, no actual identities used.
fake='COLDTESTUSDT'
route=b.BoundRoute('test',('SPOT',fake),'fixture:cold',fake,fake.lower()+'@kline_1m',p.validate,p.P.safe_json,lambda raw:raw.get('s')==fake)
def outer(outer,inner):return json.dumps({'stream':outer,'data':{'s':inner}})
for a,bb in (('bad@kline_1m',fake),(fake.lower()+'@kline_1m','WRONG')):
 try:route.unwrap(outer(a,bb))
 except Exception:check(True)
 else:check(False)
out={'status':'PASS_SCOPED_COMBINED_SPOT_RUN_READINESS_ONLY','checks':len(ck),'selected':len(sym),'eligible':len(eligible),'directory_requests':1,'network_requests_this_check':0,'run_auth_created':0,'source_values_output':0,'external_supervisor_required':True,'rank':'UNKNOWN'}
print(json.dumps(out,sort_keys=True))
with open('/home/northstarlab/df-fr-market-scale-combined-spot-r1-cold-20261230-synthetic/cold-run-technical.json','x') as f:json.dump(out,f,sort_keys=True);f.flush();os.fsync(f.fileno())


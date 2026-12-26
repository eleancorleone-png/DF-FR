"""Prospective read-only public order book captures with finite four-round schedule."""
from pathlib import Path
from decimal import Decimal as D
import concurrent.futures,datetime as dt,hashlib,json,time,urllib.request
P=Path(__file__).resolve().parent/'forward-book-latency-private'
P.mkdir(mode=0o700,exist_ok=False)
spec={'PF_XBTUSD':(D('1'),D('.0001')),'PF_ETHUSD':(D('.1'),D('.001'))}
def get(i,a):
 start=dt.datetime.now(dt.timezone.utc)
 url=f'https://futures.kraken.com/derivatives/api/v3/orderbook?symbol={a}'
 with urllib.request.urlopen(url,timeout=20) as r:
  assert r.status==200;b=r.read(5000001);assert len(b)<=5000000
 recv=dt.datetime.now(dt.timezone.utc);name=f'{i}-{a}.json'
 with (P/name).open('xb') as f:f.write(b)
 j=json.loads(b,parse_float=D);assert j['result']=='success'
 server=dt.datetime.fromisoformat(j['serverTime'].replace('Z','+00:00'));age=(recv-server).total_seconds()*1000
 bids=[tuple(map(D,x)) for x in j['orderBook']['bids']];asks=[tuple(map(D,x)) for x in j['orderBook']['asks']]
 tick,lot=spec[a]
 assert 0<=age<=5000 and min(len(bids),len(asks))>=20
 assert all(p>0 and q>0 and p%tick==0 and q%lot==0 for p,q in bids+asks)
 assert len({p for p,q in bids})==len(bids) and len({p for p,q in asks})==len(asks) and max(p for p,q in bids)<min(p for p,q in asks)
 return {'round':i,'asset':a,'file':name,'sha256':hashlib.sha256(b).hexdigest(),'source_url':url,'start_utc':start.isoformat(),'received_utc':recv.isoformat(),'server_utc':server.isoformat(),'age_ms':age,'levels':[len(bids),len(asks)]}
s=time.monotonic();manifest=[]
for i in range(4):
 while time.monotonic()<s+70*i:time.sleep(min(1,s+70*i-time.monotonic()))
 with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
  futures=[pool.submit(get,i,a) for a in spec]
  for f in futures:
   x=f.result();manifest.append(x);print(i,x['asset'],'CAPTURED',x['server_utc'],flush=True)
 (P/'manifest.json').write_text(json.dumps(manifest,sort_keys=True,indent=2)+'\n')

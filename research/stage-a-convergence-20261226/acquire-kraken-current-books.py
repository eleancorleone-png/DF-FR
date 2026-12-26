"""Fixed same-market current snapshot capture; persist before checking; no trading."""
import urllib.request,json,datetime as dt,hashlib,pathlib
from decimal import Decimal as D
p=pathlib.Path('.');out=[]
for a in ('PF_XBTUSD','PF_ETHUSD'):
 started=dt.datetime.now(dt.timezone.utc)
 with urllib.request.urlopen(f'https://futures.kraken.com/derivatives/api/v3/orderbook?symbol={a}',timeout=25) as r:
  assert r.status==200;b=r.read(5000001);assert len(b)<=5000000
 recv=dt.datetime.now(dt.timezone.utc);name=f'kraken-current-{a}-book-private.json'
 with (p/name).open('xb') as f:f.write(b)
 j=json.loads(b,parse_float=D);assert j['result']=='success'
 bids,asks=j['orderBook']['bids'],j['orderBook']['asks']
 z={'asset':a,'file':name,'sha256':hashlib.sha256(b).hexdigest(),'started_utc':started.isoformat(),'received_utc':recv.isoformat(),'server_time':j['serverTime'],'actual_levels':[len(bids),len(asks)],'source_bid_order_descending':bids==sorted(bids,reverse=True),'source_ask_order_ascending':asks==sorted(asks),'positive_rows':all(D(q)>0 and D(px)>0 for px,q in bids+asks),'unique_prices':len({D(x[0]) for x in bids})==len(bids) and len({D(x[0]) for x in asks})==len(asks),'uncrossed_after_semantic_sort':bool(bids and asks and max(D(x[0]) for x in bids)<min(D(x[0]) for x in asks)),'server_time_age_ms':(recv-dt.datetime.fromisoformat(j['serverTime'].replace('Z','+00:00'))).total_seconds()*1000}
 out.append(z);print(z,flush=True)
(p/'kraken-current-book-acquisition.json').write_text(json.dumps(out,sort_keys=True,indent=2))

"""Continue official public order-event listing within fixed prior interval."""
import hashlib,json,time,urllib.request,urllib.parse,urllib.error
from pathlib import Path
P=Path(__file__).resolve().parent;out=P/'kraken-public-order-continuation-private';out.mkdir(mode=0o700,exist_ok=False)
old=(P/'kraken-m2-orders-private.json').read_bytes();assert hashlib.sha256(old).hexdigest()=="e369e699a8c01592afb93c08d299b1e6c1599058056291ba0c3ec8fc75877d20"
j=json.loads(old);start=1797681600000;end=start+10000
last=j['elements'][-1]['timestamp'];token=j['continuationToken'];seen_tokens=set();events={(x['uid'],x['timestamp'],json.dumps(x['event'],sort_keys=True)) for x in j['elements']};assert len(events)==1000
manifest=[];status='HOLD_MAX_PAGES'
for i in range(1,10):
 if not token:status='LISTING_EXHAUSTED';break
 assert token not in seen_tokens;seen_tokens.add(token)
 q=urllib.parse.urlencode({'since':start,'before':end,'sort':'asc','count':1000,'continuation_token':token})
 url='https://futures.kraken.com/api/history/v3/market/PF_XBTUSD/orders?'+q
 try:
  with urllib.request.urlopen(url,timeout=25) as r:
   assert r.status==200;b=r.read(5000001);assert len(b)<=5000000
 except urllib.error.HTTPError as e:
  print('PUBLIC_HTTP_DENIED',e.code,flush=True);status='HOLD_HTTP_'+str(e.code);break
 except Exception as e:
  print('PUBLIC_FETCH_STOPPED',type(e).__name__,flush=True);status='HOLD_FETCH_'+type(e).__name__;break
 name=f'page-{i:02}.json';(out/name).write_bytes(b);z=json.loads(b);rr=z['elements'];assert z['len']==len(rr)
 ts=[x['timestamp'] for x in rr]
 assert all(start<=t<end for t in ts) and ts==sorted(ts) and (not ts or ts[0]>=last)
 keys=[(x['uid'],x['timestamp'],json.dumps(x['event'],sort_keys=True)) for x in rr];assert len(set(keys))==len(keys) and not (set(keys)&events)
 events.update(keys)
 if ts:last=ts[-1]
 token=z.get('continuationToken')
 manifest.append({'page':i,'file':name,'sha256':hashlib.sha256(b).hexdigest(),'rows':len(rr),'first':ts[0] if ts else None,'last':ts[-1] if ts else None,'continuation_present':bool(token)})
 print('page',i,'new_rows',len(rr),'cumulative',len(events),'has_more',bool(token),flush=True)
 if not token:status='LISTING_EXHAUSTED';break
 if not rr:status='HOLD_EMPTY_PAGE_WITH_TOKEN';break
 time.sleep(2)
(out/'manifest.json').write_text(json.dumps({'status':status,'original_rows':1000,'total_unique_events':len(events),'pages':manifest},sort_keys=True,indent=2)+'\n')

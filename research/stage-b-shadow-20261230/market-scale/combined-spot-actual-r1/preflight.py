import combined as c, json, os, time
from pathlib import Path
p,t,s,j,b,m=c.modules()
n=0
def ck(x):
 global n
 assert x
 n+=1
excluded=c.prior_exclusion(p)
def item(i):
 a='SYNTHFIX'+str(i)
 return {'symbol':a+'USDT','baseAsset':a,'quoteAsset':'USDT','status':'TRADING','isSpotTradingAllowed':True,'filters':[{'filterType':'PRICE_FILTER','tickSize':'0.1'},{'filterType':'LOT_SIZE','stepSize':'0.01','minQty':'0.01','maxQty':'100'},{'filterType':'MIN_NOTIONAL','minNotional':'1'}]}
rows=[item(i) for i in range(40)]
keep,num=c.choose({'symbols':rows},s,p,{'SYNTHFIX0'});ck(len(keep)==30 and num==39 and 'SYNTHFIX0USDT' not in keep)
ck(c.choose({'symbols':list(reversed(rows))},s,p,{'SYNTHFIX0'})==(keep,num))
for obj in ({'symbols':[rows[0]]},{'symbols':[rows[0],rows[0]]}):
 try:c.choose(obj,s,p,set())
 except Exception:ck(True)
 else:ck(False)
ck(len(p.C.candidates())==12 and len(excluded)>=3)
ck(not any((c.R/x).exists() for x in ('directory-authorized.json','directory-attempt.json','run-authorized.json','run-attempt.json')))
paths=[c.H/'df-fr-universe-spot-narrow-20261229-private/metadata.private.json',c.H/'df-fr-universe-spot-narrow-20261229-private/shortlist.private.json',c.H/'df-fr-spot-metadata-refresh-20261230-private/metadata.private.json',c.H/'df-fr-spot-metadata-refresh-20261230-private/receipt.private.json']
ages=[0<=time.time_ns()-x.stat().st_mtime_ns<=c.AGE for x in paths]
ck(not any(ages))
ck(c.META.startswith('https://data-api.binance.vision/api/v3/exchangeInfo?') and c.WS.startswith('wss://data-stream.binance.vision:443/stream?streams='))
# Independent source-specific outgoing frame admission policy via exact R2 ControlWindow.
w=s.ControlWindow(('SPOT','MARKET_DATA_ONLY'));ck(all(w.allow(1,'CONTROL') for _ in range(4)) and not w.allow(1,'CONTROL') and w.allow(1,'PONG') and not w.allow(1,'PONG'))
r={'status':'PASS_COMBINED_PILOT_PREFLIGHT_ONLY','checks':n,'source_pin_count':len(c.PIN),'private_exclusion_count':len(excluded),'old_catalogs_fresh':sum(ages),'synthetic_eligible':num,'synthetic_selected':len(keep),'actual_market_requests':0,'actual_connections':0,'real_orders':0,'authorization':'ABSENT','first_operation':'HOLD_FRESH_COMPACT_DIRECTORY_AUTH_AND_COLD_REVIEW','actual_runtime_consumer_anchor_count':12}
c.save(c.R/'preflight-technical.json',r)
print(json.dumps(r,sort_keys=True))

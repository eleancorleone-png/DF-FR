from pathlib import Path
import os,json,copy,sqlite3,hashlib
from unittest.mock import patch
import combined as c,stage_gate as g
D=Path(__file__).resolve().parent
os.umask(0o077)
checks=0
def ck(v):
 global checks
 assert v
 checks+=1
def denied(fn):
 try:fn()
 except Exception:ck(True)
 else:raise AssertionError('unexpected acceptance')
p,t,s,j,b,m=c.modules()
excluded=c.prior_exclusion(p)
ck(len(excluded)==51 and len(c.source_pins())==8)
# No actual request; only fixture symbols and isolated fence root.
d=D/'synthetic-bypass';d.mkdir(mode=0o700);(d/'source-fences').mkdir(mode=0o700)
c.R=d;g.R=d;p.ROOT=d;c.modules=lambda:(p,t,s,j,b,m);c.prior_exclusion=lambda _:set()
def row(i):
 base='COLDPFRFIX'+str(i)
 return {'symbol':base+'USDT','baseAsset':base,'quoteAsset':'USDT','status':'TRADING','isSpotTradingAllowed':True,'filters':[{'filterType':'PRICE_FILTER','tickSize':'0.1'},{'filterType':'LOT_SIZE','stepSize':'0.01','minQty':'0.01','maxQty':'100'},{'filterType':'MIN_NOTIONAL','minNotional':'1'}]}
raw=json.dumps({'symbols':[row(1),row(2)]}).encode()
mock_requests=[];mock_connections=[]
c.fetch_once=lambda _: (mock_requests.append(1) or raw)
c.save(d/'directory-authorized.json',c.auth(c.DIRECTORY_SCOPE))
with patch.object(c.urllib.request,'getproxies',return_value={}):ck(c.directory()['selected']==2)
ck(len(mock_requests)==1)
# Preserve then remove ONLY synthetic fixture's authorization, attempt and terminal,
# retaining rooted mock metadata and its exact prelock.
for f in ('directory-authorized.json','directory-attempt.json','directory-technical.json'):
 (d/f).rename(d/(f+'.synthetic-preserved'))
denied(g.gate)
cfg=c.private(d/'batch-prelock.private.json')
c.save(d/'run-authorized.json',{**c.auth(c.RUN_SCOPE),'selected_count':2,'prelock_private_sha':c.sha(d/'batch-prelock.private.json')})
def mock_connect(*args,**kwargs):
 mock_connections.append(1);raise RuntimeError('MOCK_STOP_BEFORE_ANY_SOCKET')
t.connect=mock_connect
with patch.object(c.urllib.request,'getproxies',return_value={}):
 out=c.run()
 denied(c.run)
ck(len(mock_connections)==1 and out['attempts']==1 and out['handshake_101']==0 and (d/'run-attempt.json').is_file())
ck(c.private(d/'run-attempt.json')=={'connections_reserved':1,'retries':0,'scope':c.RUN_SCOPE})
ck(len(mock_requests)==1)
# Independent control-window rolling limit, no hidden extra pong/control.
w=s.ControlWindow(('SPOT','MARKET_DATA_ONLY'))
ck(all(w.allow(100,'CONTROL') for _ in range(4)));ck(not w.allow(100,'PING'));ck(w.allow(100,'PONG'));ck(not w.allow(100,'PONG'))
ck(not w.allow(1000000099,'CONTROL'));ck(w.allow(1000000100,'CONTROL'))
denied(lambda:w.allow(1,'CONTROL'))
# Bound both clocks and after-receive cut.
a={'boot':'fixture','received_mono':100,'received_wall':100}
ck(c.lease_remaining(a,'fixture',200,300)==c.AGE-200)
denied(lambda:c.lease_remaining(a,'old',200,300))
denied(lambda:c.lease_remaining(a,'fixture',99,300))
denied(lambda:c.receive_cutoff(0,1,10))
denied(lambda:c.receive_cutoff(10,10,10))
print(json.dumps({'status':'HOLD_ACTUAL_RUN_DIRECTORY_GATE_BYPASS_CONFIRMED_SYNTHETIC','checks':checks,'mocked_connections':len(mock_connections),'mocked_directory_calls':len(mock_requests),'actual_market_requests':0,'actual_socket_connections':0,'actual_auth_created':False,'actual_deployment':False,'gate_advisory_refused_incomplete_directory':True,'run_reached_mock_connect_without_directory_authorization_attempt_or_pass_receipt':True,'retry_refused':True,'real_orders':0},sort_keys=True))

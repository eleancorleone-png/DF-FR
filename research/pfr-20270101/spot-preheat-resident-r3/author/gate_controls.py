from pathlib import Path
import os,json,shutil
from unittest.mock import patch
import combined as c,stage_gate as g
from fixture_predecessor import bind_synthetic_predecessor
bind_synthetic_predecessor(c)
R=Path(__file__).resolve().parent
os.umask(0o077)
p,*_=c.modules()
actual_old=c.private(c.OLD/'batch-prelock.private.json')
prev={q[:-4] for q in actual_old['symbols']}
assert len(prev)==30 and prev<=c.prior_exclusion(p)
d=R/'synthetic-ready-gate';d.mkdir(mode=0o700);c.R=d;g.R=d
calls=[];c.CAP=4 # explicitly test-only smaller synthetic fixture
def row(i):
 base='FRESHGATEFIX'+str(i)
 return {'symbol':base+'USDT','baseAsset':base,'quoteAsset':'USDT','status':'TRADING','isSpotTradingAllowed':True,
         'filters':[{'filterType':'PRICE_FILTER','tickSize':'0.1'},{'filterType':'LOT_SIZE','stepSize':'0.01','minQty':'0.01','maxQty':'100'},{'filterType':'MIN_NOTIONAL','minNotional':'1'}]}
def fixture(_):calls.append(1);return json.dumps({'symbols':[row(i) for i in range(4)]}).encode()
assert g.gate()['status']=='HOLD_FRESH_DIRECTORY_REQUIRED'
c.save(d/'directory-authorized.json',c.auth(c.DIRECTORY_SCOPE))
try:g.gate()
except Exception:pass
else:raise AssertionError('partial metadata accepted')
with patch.object(c,'fetch_once',fixture),patch.object(c.urllib.request,'getproxies',return_value={}):
 assert c.directory()['selected']==4
z=g.gate()
assert z['status']=='GO_PREFLIGHT_SOURCE_ONLY_NOT_AUTHORIZED_NOT_LAUNCHED' and z['selected_count']==4 and z['lease_seconds_floor']>=5420 and not z['run_auth_present'] and len(calls)==1
# Mutants in new disposable fixture copies; actual stage untouched.
def mutate(name,file,change):
 p=R/('synthetic-gate-'+name);p.mkdir(mode=0o700)
 for f in d.iterdir():
  if f.is_file():shutil.copy2(f,p/f.name)
 q=json.loads((p/file).read_bytes());change(q);(p/file).write_text(json.dumps(q))
 c.R=p;g.R=p
 try:g.gate()
 except Exception:return
 raise AssertionError(name)
mutate('boot','batch-prelock.private.json',lambda q:q.update(boot='NOT-THIS-BOOT'))
mutate('wrong-count','directory-technical.json',lambda q:q.update(selected=5))
mutate('wrong-reservation','directory-attempt.json',lambda q:q.update(requests_reserved=2))
c.R=d;g.R=d
c.save(d/'run-attempt.json',{'connections_reserved':1,'retries':0,'scope':c.RUN_SCOPE})
try:g.gate()
except Exception:pass
else:raise AssertionError('already reserved incorrectly allowed')
result={'status':'PASS_SYNTHETIC_STAGE_GATE_CONTROLS','checks':7,'mocked_directory_calls':1,'actual_market_requests':0,'actual_socket_connections':0,'real_orders':0,'actual_deployment':False}
with (R/'gate-technical.json').open('x') as f:json.dump(result,f,sort_keys=True);f.flush();os.fsync(f.fileno())
print(json.dumps(result,sort_keys=True))

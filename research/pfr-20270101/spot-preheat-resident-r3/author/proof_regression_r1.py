"""R3 direct-entry proof invariant; independent R2 bypass replay and mutants.
All metadata, authorizations, connections and files in this test are synthetic.
"""
from pathlib import Path
from unittest.mock import patch
import combined as c,stage_gate as g
from fixture_predecessor import bind_synthetic_predecessor
bind_synthetic_predecessor(c)
import json,os,shutil
PARENT=Path(__file__).resolve().parent
R=PARENT/'proof-regression-r1';os.umask(0o077);R.mkdir(mode=0o700)
checks=[]
def ck(name,x):
 if not x:raise AssertionError(name)
 checks.append(name)
def denied(fn):
 try:fn()
 except Exception:return True
 return False
def row(i):
 base='COLDPFRFIX'+str(i)
 return {'symbol':base+'USDT','baseAsset':base,'quoteAsset':'USDT','status':'TRADING','isSpotTradingAllowed':True,'filters':[{'filterType':'PRICE_FILTER','tickSize':'0.1'},{'filterType':'LOT_SIZE','stepSize':'0.01','minQty':'0.01','maxQty':'100'},{'filterType':'MIN_NOTIONAL','minNotional':'1'}]}
p,t,s,j,b,m=c.modules()
synthetic_excluded=c.prior_exclusion(p) # local old identity exclusion only, never emitted
c.modules=lambda:(p,t,s,j,b,m)
c.prior_exclusion=lambda _:synthetic_excluded
seed=R/'synthetic-proof-seed';seed.mkdir(mode=0o700);(seed/'source-fences').mkdir(mode=0o700)
c.R=seed;g.R=seed;p.ROOT=seed;c.CAP=2 # explicitly test-only smaller synthetic fixture
raw=json.dumps({'symbols':[row(1),row(2)]}).encode()
req=[];conn=[]
c.fetch_once=lambda _: (req.append(1) or raw)
c.save(seed/'directory-authorized.json',c.auth(c.DIRECTORY_SCOPE))
with patch.object(c.urllib.request,'getproxies',return_value={}):ck('seed directory',c.directory()['selected']==2)
ck('one mock request',len(req)==1)
cfg=c.private(seed/'batch-prelock.private.json')
c.save(seed/'run-authorized.json',{**c.auth(c.RUN_SCOPE),'selected_count':2,'prelock_private_sha':c.sha(seed/'batch-prelock.private.json')})
def mock_connect(*a,**kw):conn.append(1);raise RuntimeError('MOCK_STOP_NO_SOCKET')
t.connect=mock_connect
def fixture(name):
 d=R/('synthetic-'+name);d.mkdir(mode=0o700);(d/'source-fences').mkdir(mode=0o700)
 for x in seed.iterdir():
  if x.is_file():shutil.copy2(x,d/x.name)
 c.R=d;g.R=d;p.ROOT=d
 return d
def reject(name,change):
 d=fixture(name)
 change(d)
 with patch.object(c.urllib.request,'getproxies',return_value={}):
  ck(name+'-gate denied',denied(g.gate))
  ck(name+'-direct run denied',denied(c.run))
 ck(name+'-no attempt or connect',not (d/'run-attempt.json').exists() and not conn)
def missing(*files):
 def f(d):
  for name in files:(d/name).rename(d/(name+'.synthetic-preserved'))
 return f
def mutate(file,key,x):
 def f(d):
  q=d/file;v=json.loads(q.read_bytes());v[key]=x;q.write_text(json.dumps(v))
 return f
reject('exact-r2-counter',missing('directory-authorized.json','directory-attempt.json','directory-technical.json'))
for f in ('directory-authorized.json','directory-attempt.json','directory-technical.json','metadata.private.json','batch-prelock.private.json'):
 reject('missing-'+f.split('.')[0],missing(f))
reject('auth-scope',mutate('directory-authorized.json','scope','WRONG'))
reject('attempt-count',mutate('directory-attempt.json','requests_reserved',2))
reject('attempt-bool',mutate('directory-attempt.json','requests_reserved',True))
reject('attempt-scope',mutate('directory-attempt.json','scope','WRONG'))
reject('terminal-hold',mutate('directory-technical.json','status','HOLD'))
reject('terminal-selected',mutate('directory-technical.json','selected',3))
reject('terminal-eligible',mutate('directory-technical.json','eligible_metadata',3))
reject('terminal-order',mutate('directory-technical.json','real_orders',1))
reject('terminal-connection',mutate('directory-technical.json','connections',1))
reject('terminal-request-bool',mutate('directory-technical.json','requests',True))
reject('terminal-market-output',mutate('directory-technical.json','market_values_output',1))
reject('raw-bytes',lambda d:(d/'metadata.private.json').write_bytes(raw+b' '))
reject('raw-mode',lambda d:(d/'metadata.private.json').chmod(0o644))
def symlink(d):
 (d/'directory-technical.json').rename(d/'preserved.json');(d/'directory-technical.json').symlink_to(d/'preserved.json')
reject('terminal-symlink',symlink)
def fifo(d):
 (d/'directory-technical.json').rename(d/'preserved.json');os.mkfifo(d/'directory-technical.json',0o600)
reject('terminal-fifo',fifo)
# After reservation and under newly acquired per-lane locks, proof changed.
# Rechecked immediately before connect; reservation stays durable and no socket.
d=fixture('midstage-proof-change')
old=p.shared_fence
def change_after_fence(symbol):
 fd=old(symbol);q=d/'directory-technical.json';v=json.loads(q.read_bytes());v['connections']=1;q.write_text(json.dumps(v));return fd
p.shared_fence=change_after_fence
with patch.object(c.urllib.request,'getproxies',return_value={}):
 out=c.run()
 ck('midstage durable reservation HOLD',c.private(d/'run-attempt.json')=={'connections_reserved':1,'retries':0,'scope':c.RUN_SCOPE} and out['status']=='HOLD_BOUNDED_SOURCE_OR_DURABILITY')
 ck('midstage none connected',out['attempts']==0 and not conn)
 ck('midstage same scope denied',denied(c.run))
p.shared_fence=old
# Intact proof still gates and reaches exactly one mock connect; no retry.
d=fixture('intact-positive')
ck('intact read-only gate',g.gate()['status']=='GO_PREFLIGHT_SOURCE_ONLY_NOT_AUTHORIZED_NOT_LAUNCHED')
with patch.object(c.urllib.request,'getproxies',return_value={}):
 out=c.run();ck('intact one mocked connect',len(conn)==1 and out['attempts']==1)
 ck('same scope repeat rejected',denied(c.run) and len(conn)==1)
ck('actual staged root no authorization or attempt',not any((PARENT/f).exists() for f in ('directory-authorized.json','directory-attempt.json','run-authorized.json','run-attempt.json')))
result={'status':'PASS_R3_DIRECT_ENTRY_DIRECTORY_PROOF_INVARIANT_SYNTHETIC_ONLY','checks':len(checks),'negative_fixture_cases':21,'mocked_directory_calls':len(req),'mocked_connections':len(conn),'exact_r2_counter_rejected_before_reservation':True,'changed_proof_after_reservation_no_connect':True,'actual_market_requests':0,'actual_socket_connections':0,'actual_authorizations':0,'actual_deployment':False,'real_orders':0}
with (PARENT/'proof-regression-technical.json').open('x') as f:json.dump(result,f,sort_keys=True,indent=2);f.flush();os.fsync(f.fileno())
print(json.dumps(result,sort_keys=True))

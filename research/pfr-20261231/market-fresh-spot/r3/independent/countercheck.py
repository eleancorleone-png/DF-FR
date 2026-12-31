from pathlib import Path
import os,json,shutil,hashlib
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
ck(c.sha(c.Path(c.__file__))=='089e82b4fb6e4b40e7066ea259ecdea82713acd88b11c467c6a393ba07f3adcd')
p,t,s,j,b,m=c.modules();exc=c.prior_exclusion(p)
ck(len(exc)==51 and len(c.source_pins())==8)
seed=D/'independent-proof-seed';seed.mkdir(mode=0o700);(seed/'source-fences').mkdir(mode=0o700)
c.R=seed;g.R=seed;p.ROOT=seed;c.modules=lambda:(p,t,s,j,b,m);c.prior_exclusion=lambda _:exc
def row(i):
 base='COLDPFRTHREE'+str(i)
 return {'symbol':base+'USDT','baseAsset':base,'quoteAsset':'USDT','status':'TRADING','isSpotTradingAllowed':True,'filters':[{'filterType':'PRICE_FILTER','tickSize':'0.1'},{'filterType':'LOT_SIZE','stepSize':'0.01','minQty':'0.01','maxQty':'100'},{'filterType':'MIN_NOTIONAL','minNotional':'1'}]}
raw=json.dumps({'symbols':[row(1),row(2)]}).encode();req=[];con=[]
c.fetch_once=lambda _: (req.append(1) or raw)
c.save(seed/'directory-authorized.json',c.auth(c.DIRECTORY_SCOPE))
with patch.object(c.urllib.request,'getproxies',return_value={}):ck(c.directory()['selected']==2)
ck(g.gate()['status']=='GO_PREFLIGHT_SOURCE_ONLY_NOT_AUTHORIZED_NOT_LAUNCHED')
def connect(*a,**kw):
 con.append(1);raise RuntimeError('STOP_BEFORE_ANY_SOCKET')
t.connect=connect
def clone(tag):
 d=D/('independent-'+tag);d.mkdir(mode=0o700);(d/'source-fences').mkdir(mode=0o700)
 for f in seed.iterdir():
  if f.is_file():shutil.copy2(f,d/f.name)
 c.R=d;g.R=d;p.ROOT=d;return d
def change(d,f,**kw):
 obj=json.loads((d/f).read_bytes());obj.update(kw);(d/f).write_text(json.dumps(obj))
def authorize(d):
 f=d/'batch-prelock.private.json'
 selected=2
 c.save(d/'run-authorized.json',{**c.auth(c.RUN_SCOPE),'selected_count':selected,'prelock_private_sha':c.sha(f) if f.exists() else 'missing'})
def no_entry(tag,change_fn):
 d=clone(tag);change_fn(d);authorize(d)
 denied(g.gate)
 with patch.object(c.urllib.request,'getproxies',return_value={}):denied(c.run)
 ck(not (d/'run-attempt.json').exists() and not con)
def vanish(d):
 for f in ('directory-authorized.json','directory-attempt.json','directory-technical.json'):(d/f).rename(d/(f+'.preserved'))
no_entry('r2-bypass',vanish)
no_entry('oldboot',lambda d:change(d,'batch-prelock.private.json',boot='wrong-boot'))
no_entry('stale',lambda d:change(d,'batch-prelock.private.json',received_mono=0,received_wall=0))
no_entry('holdstatus',lambda d:change(d,'directory-technical.json',status='HOLD_DIRECTORY_ONCE'))
no_entry('countbool',lambda d:change(d,'directory-technical.json',requests=True))
no_entry('countwrong',lambda d:change(d,'directory-technical.json',selected=3))
no_entry('attemptwrong',lambda d:change(d,'directory-attempt.json',requests_reserved=2))
no_entry('wrongscope',lambda d:change(d,'directory-authorized.json',scope='wrong'))
no_entry('unsafe-mode',lambda d:(d/'metadata.private.json').chmod(0o644))
def sym(d):
 f=d/'directory-technical.json';f.rename(d/'directory-technical.orig');f.symlink_to(d/'directory-technical.orig')
no_entry('symlink',sym)
def fifo(d):
 f=d/'directory-technical.json';f.rename(d/'directory-technical.orig');os.mkfifo(f,0o600)
no_entry('fifo',fifo)
# Mutation after durable reservation and before connection while lane locks being acquired.
d=clone('midstage');authorize(d);old=p.shared_fence
calls=[]
def fence(*a,**kw):
 v=old(*a,**kw)
 if not calls:
  ck((d/'run-attempt.json').is_file())
  change(d,'directory-technical.json',status='HOLD_DIRECTORY_ONCE')
 calls.append(1);return v
with patch.object(p,'shared_fence',fence),patch.object(c.urllib.request,'getproxies',return_value={}):
 out=c.run()
 denied(c.run)
ck(not con and out['attempts']==0 and out['status'].startswith('HOLD') and (d/'run-attempt.json').is_file())
# Intact proof reaches only one mock connect and cannot reserve again.
d=clone('positive');authorize(d)
with patch.object(c.urllib.request,'getproxies',return_value={}):
 out=c.run();denied(c.run)
ck(len(con)==1 and out['attempts']==1 and out['handshake_101']==0 and c.private(d/'run-attempt.json')['retries']==0)
ck(len(req)==1)
print(json.dumps({'status':'PASS_R3_INDEPENDENT_GATE_DELTA_SYNTHETIC_ONLY','checks':checks,'negative_entry_cases':11,'exact_r2_bypass_rejected':True,'post_reservation_mutation_rejected_before_connect':True,'positive_mock_connect_once_retry_refused':True,'actual_authorizations':0,'actual_market_requests':0,'actual_socket_connections':0,'actual_deployment':False,'real_orders':0},sort_keys=True))

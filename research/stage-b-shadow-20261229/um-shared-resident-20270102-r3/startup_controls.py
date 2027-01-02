"""Exact future admission actual() control flow; all market facts and route
connector synthetic. Exercises fresh directory reproof and sole fence create."""
import os,time,tempfile,json,hashlib,sys,shutil,sqlite3
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import admission as A
U=A.U;S=A.S
def write(p,d):
 p.write_bytes(d if type(d)is bytes else json.dumps(d,sort_keys=True).encode());p.chmod(0o600)
def refuse(fn):
 try:fn()
 except (ValueError,FileExistsError):return
 raise AssertionError('false accept')
with tempfile.TemporaryDirectory(prefix='fixture-',dir=U.R) as z:
 root=Path(z);deploy=root/'future';directory=root/'directory';froot=root/'old-shared';fdir=froot/'source-fences'
 for d in (deploy,directory,froot,fdir):d.mkdir(mode=0o700)
 for n in ('admission.py','resident.py','stage_driver.py','shared_um.py'):shutil.copyfile(U.R/n,deploy/n);(deploy/n).chmod(0o600)
 sym='SYNTHETICUSDT';src='wss://fstream.binance.com/market/ws/syntheticusdt@kline_1m'
 def config(sym,base):
  return {'identity':{'symbol':sym,'base_asset':base,'quote_asset':'USDT','settle_asset':'USDT'},'market_id':'fixture-'+base,'source':'wss://fstream.binance.com/market/ws/'+sym.lower()+'@kline_1m'}
 cfg=[config(sym,'SYNTHETIC'),config('SAMPLEUSDT','SAMPLE')]
 P=SimpleNamespace(ROOT=froot);b=SimpleNamespace(boot=lambda:'fixture-boot',private_root=lambda _:None,private_file=lambda x:x.read_bytes(),parse=json.loads,ENDPOINT='https://fixture.invalid')
 p=SimpleNamespace(select_parser=lambda s,sym:lambda *args:None);s=SimpleNamespace(P=SimpleNamespace(safe_json=json.loads),websocket=SimpleNamespace(enableTrace=lambda _:None))
 CS=SimpleNamespace(ControlWindow=lambda _:None)
 j=U.pinload(U.JOURNAL,U.JOURNAL_PIN,'um_full_admission_fixture_journal')
 class WS:
  def shutdown(self):pass
 calls={'connect':0,'proof':0,'sole':0}
 def fake_connect(*args,**kw):
  calls['connect']+=1
  assert args==(src,) and kw['redirect_limit']==0 and kw['sslopt']['check_hostname'] is True
  assert A.fence_path(P,sym).is_file()
  return WS()
 t=SimpleNamespace(ObservedWebSocket=type('FakeSocket',(),{}),connect=fake_connect)
 u=SimpleNamespace(N=root,T=root/'t',full_raw=lambda _: {},load=lambda name,p:j if 'writer' in name else t)
 q=SimpleNamespace(stamp_valid=lambda *args:True,full_symbols=lambda *args:{sym,'SAMPLEUSDT'})
 scope='FIXTURE_DIRECTORY';fst={'BTC','ETH','SOL'}
 def current_census(*args):
  calls['proof']+=1
  return {},fst|{x.stem[:-4] for x in fdir.glob('*.lock')}
 orig=SimpleNamespace(SCOPE=scope,tools=lambda:(b,None,q,u,p,s,CS,None,None,P,None),authorization=lambda *args:None,census=current_census,select=lambda *_:(cfg,2,2))
 write(directory/'directory-authorized.json',{})
 write(directory/'directory-attempt.json',{'scope':scope,'public_directory_gets':1,'no_retry':True})
 st={'start_mono':time.monotonic_ns(),'start_wall':time.time_ns(),'boot':b.boot(),'epoch':'fixture'}
 st['end_mono']=time.monotonic_ns();st['end_wall']=time.time_ns()
 write(directory/'UM-raw.private.json',b'fixture')
 write(directory/'UM-receipt.private.json',st)
 write(directory/'batch-prelock.private.json',{'scope':scope,'boot':b.boot(),'execution_authorized':False,'raw_sha256':U.sha(directory/'UM-raw.private.json'),'receipt_sha256':U.sha(directory/'UM-receipt.private.json'),'census_pins':{},'excluded':sorted(fst),'configs':cfg,'symbols':[x['identity']['symbol'] for x in cfg]})
 write(directory/'technical.json',{'scope':scope,'status':'PASS_NONFROZEN_UM_DIRECTORY_PRELOCK_ONLY','requested':1,'selected':2,'total':2,'eligible':2,'ws_connections':0,'account_requests':0,'real_orders':0,'raw_values_output':0,'data_hashes_output':0})
 real_load=U.pinload
 def load(path,pin,name):return orig if path==directory/'bounded.py' else real_load(path,pin,name)
 def fake_run(**kw):
  kw['live_admission']();kw['guard']();kw['pre_connect']();ws=kw['connector']()
  with kw['writer_factory'](time.monotonic_ns(),time.time_ns()):pass
  ws.shutdown();return 'LEASE_EXHAUSTED'
 orig_fence=A.sole_fence
 def sole(P,sym):
  calls['sole']+=1;return orig_fence(P,sym)
 with patch.object(A,'R',deploy),patch.object(A,'DEPLOY',deploy),patch.object(U,'DIRECTORY_ROOT',directory),patch.object(U,'pinload',load),patch.object(A,'PY',Path(sys.executable)),patch.object(A,'PYTHONPATH',Path(os.environ['PYTHONPATH'])),patch.object(A,'unit_guard',lambda:'a'*64),patch.object(A.subprocess,'run',lambda *a,**k:SimpleNamespace(returncode=0,stdout='ext4\n')),patch.object(A.urllib.request,'getproxies',lambda:{}),patch.object(S,'run',fake_run),patch.object(A,'sole_fence',sole):
  # Independent simulated noncreating census and actual full proof.
  assert not os.path.lexists(A.fence_path(P,sym))
  _,_,_,_,_,_,_,_,_,_,_,pins=A.directory_proof()
  assert not os.path.lexists(A.fence_path(P,sym))
  route_sha=hashlib.sha256(src.encode()).hexdigest();now=time.monotonic_ns()
  review={'scope':'INDEPENDENT_CURRENT_UM_WRITER_CENSUS','boot':b.boot(),'route_sha':route_sha,'reviewed_ns':now,'known_same_route_standalone_writers_absent':True,'selected_fence_absent':True,'limit':'KNOWN_COOPERATIVE_WRITERS_ONLY'}
  A.census(review,b.boot(),route_sha,now);write(deploy/'standalone-review.private.json',review)
  ob={'namespace':str(deploy),'unit':A.UNIT,'unit_sha':'a'*64,'boot':b.boot(),'source':src,'market_id':cfg[0]['market_id'],'directory_proof_pins':pins,'review_sha':U.sha(deploy/'standalone-review.private.json'),'local_pins':{n:U.sha(deploy/n) for n in ('admission.py','resident.py','stage_driver.py','shared_um.py')},'http_dependency_sha':A.C.HTTP_PIN,'directory_capture_sha':U.DIRECTORY_PIN,'direct_route_sha':U.DIRECT_PIN}
  au={'scope':A.AUTH_SCOPE,'observed':ob,'created_mono_ns':now,'expires_mono_ns':now+3600*10**9,'lease_seconds':86400,'max_attempts':24,'max_streak':6}
  write(deploy/'source-authorized.private.json',au)
  assert A.actual()==0 and calls['connect']==calls['sole']==1 and calls['proof']==2
  assert A.fence_path(P,sym).is_file() and (deploy/'live.sqlite').is_file()
  # Existing marker must never be silently acquired, even if no owner.
  refuse(lambda:A.sole_fence(P,sym));refuse(lambda:A.directory_proof())
  assert A.fence_path(P,sym).is_file()
print('PASS source-only full valid synthetic census -> directory proof -> sole fence -> native DB -> mock connector; existing fence race HOLD; actual connections=0')

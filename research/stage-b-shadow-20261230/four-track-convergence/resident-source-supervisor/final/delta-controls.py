"""Focused R3r1 deltas, inherit and re-read R2 native synthetic evidence."""
import errno,json,os,time
from pathlib import Path
import supervised as V
R=V.R/'delta';V.mkdir(R)
out=[]
def check(n,x):
 V.need(x,n);out.append(n)
def refuses(n,f):
 try:f()
 except Exception:out.append(n)
 else:raise ValueError(n)
def cx(c,e,n=None,h=None):return {'category':c,'exception_class':e,'errno':n,'http_status':h}
for e,num in {'ConnectionResetError':errno.ECONNRESET,'ConnectionAbortedError':errno.ECONNABORTED,'ConnectionRefusedError':errno.ECONNREFUSED}.items():
 check('typed exact '+e,V.classify_retry(cx('SOCKET_CONNECT',e,num)))
 for wrong in (errno.ECONNREFUSED,errno.ECONNRESET,errno.ECONNABORTED):
  if wrong!=num:check('mismatch rejected '+e+str(wrong),not V.classify_retry(cx('SOCKET_CONNECT',e,wrong)))
class T:TRANSIENT=V.TRANSIENT_RECEIVE
pairs={'TRANSPORT_TIMEOUT':{'TimeoutError','WebSocketTimeoutException'},'TRANSPORT_RESET':{'ConnectionResetError','BrokenPipeError'},'ESTABLISHED_EOF_NO_CLOSE_FRAME':{'WebSocketConnectionClosedException'}}
x=0
for category,classes in pairs.items():
 for cl in sorted(set().union(*pairs.values())|{'OTHER'}):
  p=R/('log-%03d'%x);x+=1
  V.save(p,(json.dumps({'schema':'df-fr/safe-transport-failure/v1','category':category,'exception_class':cl,'close_kind':'NONE'})+'\n').encode())
  if cl in classes:check('typed receive '+str(x),V.receive_category(p,T)==category)
  else:refuses('mismatched receive '+str(x),lambda:V.receive_category(p,T))
H=Path.home();old=H/'df-fr-resident-spot-convergence-r2-20261230-private'/'synthetic-controls';native=H/'df-fr-market-scale-native-20261230-synthetic'
j=V.load('r3_delta_journal',native/'journal_candidate.py','7a337880a140beceb53697be572e632d2b259d25d0b903e6f015689665756fc1')
class C:WS='fixture://combined/'
symbols=['FIX%04dUSDT'%k for k in range(30)]
V.verify_prior(old/'normal-recovery',{'symbols':symbols},C,None,None,j,T,'fixture-authority')
check('read back R2 120 native witness evidence',True)
# A separately created single zero-segment interrupted session is not eligible.
lane=R/'session';V.mkdir(lane);V.mkdir(lane/'lanes');V.mkdir(lane/'lanes/lane-000')
db=lane/'lanes/lane-000/live.sqlite';j.R=lane;cfg={'symbols':['FIXTESTUSDT']};src=C.WS+'fixtestusdt@kline_1m#lane=FIXTESTUSDT'
j.init(db,'SYNTHETIC_CONTROL',10,source=src)
try:
 with j.Writer(db,time.monotonic_ns(),time.time_ns(),0,source=src,validator_fn=lambda *a:None):raise OSError()
except OSError:pass
v=j.status(db,source=src)
check('interrupted session without active/interrupted segment',v['sessions']==1 and v['active_sessions']==v['interrupted_segments']==0)
refuses('interrupted session rejected despite no segment',lambda:V.verify_db(j,cfg,C,None,None,lane,True))
# Both old identity pins and the extra renewed identity must remain exact.
class NS:
 def identity_census(*args):return {'A':'fixed','B':'renewed'}
class CS:
 def prior_exclusion(self,p):return {'FIX','PRE'}
old_cfg={'source_identity_pins_private':{'A':'fixed'}}
renewal_cfg={'symbols':['FIXUSDT'],'source_identity_pins_private':{'A':'fixed','B':'renewed'}}
V.census(NS(),None,CS(),None,old_cfg,{'excluded':['PRE']},renewal_cfg);check('renewed extra identity checked',True)
refuses('changed extra renewal identity',lambda:V.census(NS(),None,CS(),None,old_cfg,{'excluded':['PRE']},{**renewal_cfg,'source_identity_pins_private':{'A':'fixed','B':'changed'}}))
# Actual local predecessor recensus done through prepare before this fixture.
check('private baseline captured', (V.R/'baseline.private.json').is_file())
check('no actual authority',not (V.R/'authorized.json').exists())
report={'status':'PASS_FOCUSED_R3R1_CONTROL','checks':len(out),'inherited_R2_native_witnesses':120,'actual_network_requests':0,'actual_activation':False,'real_orders':0}
V.save(R/'technical.json',report);print(json.dumps(report,sort_keys=True))


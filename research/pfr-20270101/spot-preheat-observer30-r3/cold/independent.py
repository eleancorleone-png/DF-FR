import os,sys,json,ast,copy,types,time,signal,subprocess
from pathlib import Path
from unittest.mock import patch
import observer as O
os.umask(0o077)
D=Path(__file__).parent;A=Path.home()/'df-fr-pfr-spot-preheat-observer30-20270101-r3-private'
n=0
def ck(x):
 global n
 assert x;n+=1
def reject(f):
 try:f()
 except ValueError:ck(True)
 else:raise AssertionError('EXPECTED_HOLD')
ck(O.h(A/'observer.py')=='52bfe9681709c30d62301b892ba9af160fb5cd278ee8f27060fc0b9b774dd128')
ck(O.h(A/'source_adapter.py')=='3c5d7b739d35b05aa202b16990c26a2906f4ac2dcc53ef6e8e665f41b8b4b4f8')
for p in O.PINS:O.pin(p);ck(True)
ad=O.load_adapter();ck(ad.LANE_INDEX==0 and ad.LANE==O.SOURCE/'lane-000' and ad.MIN_RUNWAY_NS==1980*10**9)
ck(O.MAX_FRESH==30 and O.MAX_LATER==29 and O.MAX_REFERENCE_BARS==79 and O.MAX_POPULATION==16 and O.MAX_OBSERVATION_SECONDS==1920)
ck(not (A/'authorization.json').exists() and not (A/'native-run-private').exists())
def funcs(p):return {x.name:ast.dump(x,include_attributes=False) for x in ast.parse(p.read_text()).body if isinstance(x,ast.FunctionDef)}
p,q=funcs(O.PARENT),funcs(A/'observer.py')
for name in ['build_consumer','pending_ticket','ticket_for','wait_next','check_source_step','persist','warmup','advance_next']:ck(p[name]==q[name])
# synthetic typed chronology only
def item(i,rx):return {'event':{'record_index':i,'received_mono_ns':rx,'source':'SYNTHETIC','session_id':'SYNTHETIC'},'source_index':i+10,'seq':i+20,'witness':rx+1}
snap={'generation':1,'segment':1,'offset':10,'rows':[item(i,i*10) for i in range(1,51)],'next_source_index':61}
rows,c=O.prepare_preheat(snap,502)
ck(len(rows)==49 and rows[0]['source_index']==12 and rows[-1]['source_index']==60 and [x['event']['record_index'] for x in rows]==list(range(1,50)) and c['next_source_index']==61)
ck(len(snap['rows'])==50 and snap['rows'][1]['event']['record_index']==2)
for cut in [499,500]:reject(lambda:O.prepare_preheat(snap,cut))
nextrow=item(51,520);nextrow['event']['record_index']=50
ck(len(O.fresh_bootstrap(rows,nextrow,519))==50)
for cut in [500,520,521]:reject(lambda:O.fresh_bootstrap(rows,nextrow,cut))
bad=copy.deepcopy(nextrow);bad['source_index']+=1;reject(lambda:O.fresh_bootstrap(rows,bad,519))
e={'boot':'SYNTHETIC','pid':1,'invocation':'SYNTHETIC','start_mono_ns':1,'fragment':'SYNTHETIC'};b={'scope':'SYNTHETIC','source':'SYNTHETIC','lane_index':0}
pins={str(k):v for k,v in O.PINS.items()};a=O.authorization_value(e,b,1,1,O.h(D/'observer.py'),pins)
O.validate_authorization(a,e,b,1,1,O.h(D/'observer.py'),pins);ck(True)
for k,v in [('source','OTHER'),('lane_index',1),('generation',2),('segment',2),('max_fresh_locks',31),('source_epoch',{**e,'invocation':'OTHER'})]:
 z=dict(a);z[k]=v;reject(lambda:O.validate_authorization(z,e,b,1,1,O.h(D/'observer.py'),pins))
# Compressed child alarm exercises exact actual() catch/store path with blocking synthetic snapshot.
# This does not run a real source, invoke systemd, or prove arbitrary C/OS stall interruption.
r=D/'synthetic-alarm-r1';r.mkdir(mode=0o700)
src=O.source_module();store=src.store;store(r,'authorization.json',a)
class FA:
 def admit(self):return e,1,1
 def source_binding(self):return b
 def guard(self,x,deadline):assert x==e
 def recheck_full_window(self,*args):pass
src.guard=FA().guard;src.source_binding=FA().source_binding;src.LANE=r/'unused'
def stall(*args,**kwargs):time.sleep(.5);raise AssertionError('alarm did not interrupt')
src.snapshots=stall
with patch.object(O,'R',r),patch.object(O,'MAX_OBSERVATION_SECONDS',.05),patch.object(O,'load_adapter',lambda:types.SimpleNamespace(SourceAuthority=FA)),patch.object(O,'source_module',lambda *args:src),patch.object(O,'build_consumer',lambda *args:object()):
 t=time.monotonic()
 try:O.actual()
 except SystemExit as ex:ck(ex.code==1 and time.monotonic()-t<.5)
 else:raise AssertionError('EXPECTED_ALARM_HOLD')
run=r/'native-run-private';z=src.read(run/'terminal-hold.json');ck(z['reason_category']=='OBSERVATION_DEADLINE_HOLD' and not (run/'final-witness.json').exists() and not (run/'technical.json').exists())
ck(signal.getitimer(signal.ITIMER_REAL)==(0.0,0.0))
w=O.WRAPPER.read_text();ck("a['runtime_s']==12090" in w and "'Restart=no'" in w and "'KillMode=control-group'" in w and "'TimeoutStopSec=15s'" in w)
print(json.dumps({'status':'GO_SYNTHETIC_PREHEAT_OBSERVER30_R3_ONLY','independent_checks':n,'new_requests':0,'actual_source_reads':0,'actual_authorizations':0,'actual_deployment':False,'hard_alarm_interruptible_stall':True,'outer_wrapper_runtime_s':12090,'child_runtime_s':1920,'source_min_runway_s':1980,'qualification':'NOT_EVALUATED'},sort_keys=True))

import preflight as P
import sys,json,time,tempfile,sqlite3,os
from pathlib import Path
sys.path.insert(0,str(P.C.parent))
import observer as O
checks=0
def ok(v):
 global checks
 assert v
 checks+=1
def reject(f,msg):
 try:f()
 except ValueError as e:ok(str(e)==msg)
 else:raise AssertionError(msg)
epoch={'boot':'fixture','pid':1,'invocation':'fixture','fragment':'fixture','start_mono_ns':time.monotonic_ns()-10**9}
b={'scope':'fixture','source':'fixture'}
snap={'generation':3,'segment':5,'rows':[None]*50}
a,m=P.assemble(O,b,epoch,snap)
ok(a['scope']=='ONE_NEW_BASE_SPOT_READ_ONLY_LONG_AUTO_REFERENCE_FRESH_CUT_PILOT')
ok(a['source_epoch']==epoch and a['generation']==3 and a['segment']==5)
ok(a['pins']=={str(k):v for k,v in O.PINS.items()} and m['pins']=={**a['pins'],str(P.C):P.C_SHA})
ok(m['runtime_s']==12090 and m['kind']=='ACTUAL_FUTURE' and m['fixture_mode'] is None and m['wrapper_sha256']==P.W_SHA)
ok(P.wrapper_args('a'*64)==[str(P.PY),'-B',str(P.W),'launch',str(P.RES/'manifest.json'),'a'*64])
reject(lambda:P.wrapper_args('bad'),'MANIFEST_DIGEST')
reject(lambda:P.assemble(O,b,epoch,{**snap,'rows':[None]*49}),'PREHEAT')
reject(lambda:P.assemble(O,b,epoch,{**snap,'generation':0}),'ACTIVE_SCOPE')
with tempfile.TemporaryDirectory() as d:
 def db(name,n=50,witness=50,stale=False,gap=False,active=True):
  p=Path(d)/name;q=sqlite3.connect(p);q.executescript('create table sessions(generation,state,connected_mono);create table segments(generation,segment,state,last_index);create table observations(generation,segment,record_index,received_mono,witness_mono)')
  cn=epoch['start_mono_ns']+(100 if not stale else -100)
  q.execute("insert into sessions values(3,'ACTIVE',?)",(cn,));q.execute("insert into segments values(3,5,?,?)",('ACTIVE' if active else 'CLOSED',n))
  for i in range(1,n+1):q.execute('insert into observations values(3,5,?,?,?)',(i+(1 if gap else 0),cn+i*100,cn+i*100+1 if i<=witness else None))
  q.commit();q.close();p.chmod(0o600);return p
 ok(P.ready_counts(db('good'),epoch)==(3,5,50,50));ok(P.ready_counts(db('waiting',39,39),epoch)==(3,5,39,39));ok(P.ready_counts(db('null',50,49),epoch)==(3,5,50,49))
 reject(lambda:P.ready_counts(db('stale',stale=True),epoch),'STALE_CONNECTION')
 reject(lambda:P.ready_counts(db('gap',gap=True),epoch),'GAP')
 reject(lambda:P.ready_counts(db('inactive',active=False),epoch),'ACTIVE_SCOPE')
old={'epoch':epoch,'generation':3,'segment':5,'last_source_index':100,'last_source_receive':10,'last_source_witness':11,'last_done':12}
final={'generation':3,'segment':5,'rows':[{'source_index':101,'event':{'received_mono_ns':13},'witness':14}],'next_source_index':102}
P.verify_new_boundary(old,epoch,final,20);ok(True)
reject(lambda:P.verify_new_boundary(old,{**epoch,'boot':'other'},final,20),'PRIOR_SCOPE_CHANGED')
reject(lambda:P.verify_new_boundary(old,epoch,{**final,'segment':6},20),'PRIOR_SCOPE_CHANGED')
reject(lambda:P.verify_new_boundary(old,epoch,{**final,'rows':[{'source_index':100,'event':{'received_mono_ns':13},'witness':14}]},20),'PRIOR_FRONTIER')
reject(lambda:P.verify_new_boundary(old,epoch,{**final,'rows':[{'source_index':101,'event':{'received_mono_ns':12},'witness':14}]},20),'PRIOR_FRONTIER')
reject(lambda:P.verify_new_boundary(old,epoch,{**final,'next_source_index':100},20),'PRIOR_FRONTIER')
reject(lambda:P.verify_new_boundary(old,epoch,final,12),'PRIOR_FRONTIER')
ok(P.safe_missing(P.C.parent/'authorization.json') and P.safe_missing(P.RES))
print(json.dumps({'status':'PASS_COHORT02_PLAN_TEMPLATE_SYNTHETIC','checks':checks,'actual_markers_created':False,'market_requests':0},sort_keys=True))

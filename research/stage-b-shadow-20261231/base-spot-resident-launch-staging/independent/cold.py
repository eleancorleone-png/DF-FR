import sys,ast,json,hashlib,sqlite3,time,os,tempfile,importlib.util
from pathlib import Path
H=Path.home(); R=H/'df-fr-base-spot-resident-launch-staging-20261231'
sys.path.insert(0,str(R));import preflight as P
checks=0
def ck(v):
 global checks
 assert v;checks+=1
def reject(fn,msg):
 try:fn()
 except ValueError as e:ck(str(e)==msg)
 else:raise AssertionError('expected rejection')
ck(P.h(R/'preflight.py')=='989e668638650d22cdd255cfe0c8fec9f0c00a675b512241df2bbe0bb1a8845c')
ck(P.h(R/'controls.py')=='8820cad385ea5a9ac4f3abd99883627a79fc7266cce19176dd73f1d0a2fcd0c0')
ck(P.h(P.C)==P.C_SHA and P.h(P.W)==P.W_SHA)
code=ast.parse((R/'preflight.py').read_text())
# No direct writes or execution of submitted wrapper in helper; systemctl queries only.
for n in ast.walk(code):
 if isinstance(n,ast.Call):
  f=n.func
  if isinstance(f,ast.Attribute):ck(f.attr not in {'mkdir','write_text','write_bytes','unlink','rename','replace','chmod','execv','Popen','run','system','urlopen','connect_ex'})
ck('mode=ro' in (R/'preflight.py').read_text() and 'PRAGMA query_only=ON' in (R/'preflight.py').read_text())
plan,actual=P.prepare()
ck(actual['status'] in ('WAIT_FRESH_MATURITY','READY_PLAN_ONLY'))
ck(all(P.safe_missing(P.C.parent/x) for x in ('authorization.json','manifest.json','native-run-private')) and P.safe_missing(P.RES))
sys.path.insert(0,str(P.C.parent));import observer as O
epoch={'boot':'synthetic','pid':1,'invocation':'fixture','fragment':'fixture','start_mono_ns':time.monotonic_ns()-10**9}
b={'scope':'fixture','source':'fixture'}; snap={'generation':1,'segment':2,'rows':[None]*50}
a,m=P.assemble(O,b,epoch,snap)
ck(O.MAX_FRESH==191 and O.MAX_REFERENCE_BARS==240 and O.MAX_OBSERVATION_SECONDS==12060)
ck(a['source_epoch']==epoch and a['generation']==1 and a['segment']==2)
ck(m['candidate']==str(P.C) and m['pins']=={**a['pins'],str(P.C):P.C_SHA} and m['unit']==P.UNIT and m['fixture_mode'] is None)
ck(m['runtime_s']==12090 and m['wrapper_sha256']==P.W_SHA)
ck(P.wrapper_args('d'*64)==[str(P.PY),'-B',str(P.W),'launch',str(P.RES/'manifest.json'),'d'*64])
for val in ('','A'*64,'z'*64,'0'*63):reject(lambda:P.wrapper_args(val),'MANIFEST_DIGEST')
for val in (0,-1,True,'1'):reject(lambda:P.assemble(O,b,epoch,{**snap,'segment':val}),'ACTIVE_SCOPE')
reject(lambda:P.assemble(O,b,epoch,{**snap,'rows':[None]*51}),'PREHEAT')
# Exact previously approved launch wrapper ABI and no autorestart.
w=P.W.read_text(); ck("Restart=no" in w and "RuntimeMaxSec=" in w and "os.O_EXCL" in w and "os.O_NOFOLLOW" in w and "NoNewPrivileges=true" in w)
wc=ast.parse(w); ck(any(isinstance(n,ast.FunctionDef) and n.name=='load' for n in wc.body))
with tempfile.TemporaryDirectory() as td:
 def db(name,mode='ok'):
  p=Path(td)/name
  q=sqlite3.connect(p);q.executescript('create table sessions(generation,state,connected_mono);create table segments(generation,segment,state,last_index);create table observations(generation,segment,record_index,received_mono,witness_mono)')
  cn=epoch['start_mono_ns']+1
  if mode=='stale_rx':cn=time.monotonic_ns()-150*10**9
  q.execute("insert into sessions values(1,'ACTIVE',?)",(cn,))
  q.execute("insert into segments values(1,2,'ACTIVE',50)")
  if mode=='ambiguous':q.execute("insert into segments values(1,3,'ACTIVE',0)")
  for i in range(1,51):
   rx=cn+i if mode!='future_rx' else time.monotonic_ns()+180*10**9
   q.execute('insert into observations values(1,2,?,?,?)',(i,rx,rx+1 if mode!='null' or i!=50 else None))
  q.commit();q.close();p.chmod(0o600);return p
 ck(P.ready_counts(db('ok'),epoch)==(1,2,50,50))
 ck(P.ready_counts(db('nil','null'),epoch)==(1,2,50,49))
 reject(lambda:P.ready_counts(db('amb','ambiguous'),epoch),'ACTIVE_SCOPE')
 reject(lambda:P.ready_counts(db('future','future_rx'),epoch),'STALE_RECEIVE')
 old={**epoch,'start_mono_ns':time.monotonic_ns()-200*10**9}
 reject(lambda:P.ready_counts(db('stale','stale_rx'),old),'STALE_RECEIVE')
 p=db('mode');p.chmod(0o644);reject(lambda:P.ready_counts(p,epoch),'DB_FILE')
 sy=Path(td)/'sy';sy.symlink_to(db('real'));reject(lambda:P.ready_counts(sy,epoch),'DB_FILE')
ck(all(P.safe_missing(P.C.parent/x) for x in ('authorization.json','manifest.json','native-run-private')) and P.safe_missing(P.RES))
print(json.dumps({'status':'PASS_COLD_RESIDENT_STAGING','checks':checks,'actual':actual,'authorization_created':False,'manifest_created':False,'service_started':False,'new_requests':0},sort_keys=True))

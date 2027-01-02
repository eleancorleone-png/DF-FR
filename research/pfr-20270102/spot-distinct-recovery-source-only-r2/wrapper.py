"""Candidate only: no installed service or authority."""
import os, sys, ssl, time, json, stat, hashlib, fcntl, subprocess, importlib.util, urllib.request
from pathlib import Path
from types import SimpleNamespace
import preflight as P
R=Path(__file__).resolve().parent; D=P.PROPOSED_NEW; H=Path.home()
OLD_RECOVERY_PIN='9a9dfbc93081e7c95192e5b49c0c4f391e2fb1ec10d97d0336406fa817be73f6'
CORE_PIN='c17cc193be5319d53b68d10d0879105beff8961cd07425eb24711d437a1d4e31'
PREFLIGHT_PIN='c1a2e27ab425c9f5265226cf3cd90862f40f6a46020a3939d1cdf008ab106c70'
UNIT=H/'.config/systemd/user'/P.NEW_UNIT
PY=H/'df-fr-wide-shadow-synthetic-20261229-private/readside-r1/venv/bin/python'
PYTHONPATH=H/'df-fr-binance-ws-qualification-20261229-private/venv/lib/python3.12/site-packages'
ROW_LIMIT=300; SECOND_LIMIT=18060; READY_LIMIT=60
def need(x):P.need(x)
def private(path):
 st=path.lstat();need(stat.S_ISREG(st.st_mode) and path.resolve()==path and stat.S_IMODE(st.st_mode)==0o600 and st.st_uid==os.getuid())
 return json.loads(path.read_bytes())
def bound_record(path):
 fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW)
 try:
  st=os.fstat(fd);need(stat.S_ISREG(st.st_mode) and stat.S_IMODE(st.st_mode)==0o600 and st.st_uid==os.getuid() and 0<st.st_size<=16384 and path.resolve()==path)
  raw=os.read(fd,16385);need(len(raw)==st.st_size and not os.read(fd,1))
  now=path.lstat();identity=(st.st_dev,st.st_ino,st.st_size,st.st_mtime_ns,st.st_ctime_ns)
  need(identity==(now.st_dev,now.st_ino,now.st_size,now.st_mtime_ns,now.st_ctime_ns))
  def pairs(v):
   q=dict(v);need(len(q)==len(v));return q
  return (json.loads(raw,object_pairs_hook=pairs),raw,identity,hashlib.sha256(raw).hexdigest())
 finally:os.close(fd)
def same_bound(path,prior):
 need(bound_record(path)==prior)
def standalone_review(record,now,boot,source_sha):
 q=record[0]
 need(set(q)=={'scope','boot_id','source_route_sha','reviewed_mono_ns','known_non_systemd_same_route_writers_absent','limit'})
 need(q['scope']=='INDEPENDENT_STANDALONE_WRITER_CENSUS' and q['boot_id']==boot and q['source_route_sha']==source_sha)
 need(q['known_non_systemd_same_route_writers_absent'] is True and q['limit']=='KNOWN_COOPERATIVE_WRITERS_ONLY_NOT_ARBITRARY_EXTERNAL_SCHEDULERS')
 need(type(q['reviewed_mono_ns']) is int and 0<=now-q['reviewed_mono_ns']<=300*10**9)
 return q['reviewed_mono_ns']
def write_once(root,name,value):
 fd=os.open(root/name,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
 with os.fdopen(fd,'w') as f:json.dump(value,f,sort_keys=True,allow_nan=False);f.write('\n');f.flush();os.fsync(f.fileno())
 fd=os.open(root,os.O_DIRECTORY)
 try:os.fsync(fd)
 finally:os.close(fd)
def load(n,path,pin):
 need(P.sha(path)==pin); spec=importlib.util.spec_from_file_location(n,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
def show(unit,props):
 args=['systemctl','--user','show',unit]
 for prop in props:args+=['-p',prop]
 z=subprocess.run(args,capture_output=True,text=True,timeout=5);need(z.returncode==0)
 return dict(x.split('=',1) for x in z.stdout.splitlines() if '=' in x)
def duplicate_units_clear():
 # Conservative: all other DF-FR Spot source units must be inactive or failed.
 # Reviewed preflight must also rule out standalone/non-systemd duplicate writers.
 args=['systemctl','--user','list-units','--all','--type=service','--plain','--no-legend','df-fr*spot*']
 z=subprocess.run(args,capture_output=True,text=True,timeout=5);need(z.returncode==0)
 for line in z.stdout.splitlines():
  fields=line.split()
  if fields and fields[0]!=P.NEW_UNIT:
   need(len(fields)>=4 and fields[2] in ('inactive','failed'))
 return not Path('/proc/367').exists()
def lock_old():
 fds=[]
 try:
  for root in (P.ANCESTOR,P.OLD):
   for name in ('source-service.lock','live.sqlite.writerlock'):
    path=root/name;fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW);fds.append(fd)
    st=os.fstat(fd);need(stat.S_ISREG(st.st_mode) and stat.S_IMODE(st.st_mode)==0o600 and st.st_uid==os.getuid())
    fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
  return fds
 except Exception:
  for fd in fds:os.close(fd)
  raise
def verify_old_locks(fds):
 paths=[r/n for r in (P.ANCESTOR,P.OLD) for n in ('source-service.lock','live.sqlite.writerlock')]
 need(len(fds)==len(paths)==4)
 identities=[]
 for path,fd in zip(paths,fds):
  st=os.fstat(fd);live=path.lstat();identity=(st.st_dev,st.st_ino)
  need(stat.S_ISREG(live.st_mode) and path.resolve()==path and identity==(live.st_dev,live.st_ino))
  identities.append(identity)
 need(len(set(identities))==4)
def old_state():
 db=P.OLD/'live.sqlite'; st=db.lstat();need(stat.S_ISREG(st.st_mode) and db.resolve()==db and stat.S_IMODE(st.st_mode)==0o600 and st.st_uid==os.getuid())
 need(not any(os.path.lexists(str(db)+s) for s in ('-journal','-wal','-shm')))
 marker=P.OLD/'permanent-hold.json';need(private(marker)==P.HOLD)
 need(P.unit_inactive(show(P.OLD_UNIT,['ActiveState','MainPID','ExecMainStatus'])))
 need(P.unit_inactive(show(P.ANCESTOR_UNIT,['ActiveState','MainPID','ExecMainStatus'])))
 m=P.old_metadata(db);P.validate_frozen_old(m)
 st2=db.lstat();need((st.st_dev,st.st_ino,st.st_size,st.st_mtime_ns)==(st2.st_dev,st2.st_ino,st2.st_size,st2.st_mtime_ns))
 return P.sha(marker),[st.st_dev,st.st_ino],m,[st.st_dev,st.st_ino,st.st_size,st.st_mtime_ns]
def unit_guard():
 status=show(P.NEW_UNIT,['Restart','RestartForceExitStatus','RestartPreventExitStatus','MainPID','ActiveState','FragmentPath','DropInPaths','ExecStart','NeedDaemonReload','LoadState','RuntimeMaxUSec'])
 need(status['Restart']=='no' and status['RestartForceExitStatus']=='' and status['MainPID']==str(os.getpid()) and status['ActiveState'] in ('active','activating'))
 need(status['FragmentPath']==str(UNIT) and status['DropInPaths']=='' and status['LoadState']=='loaded' and status['NeedDaemonReload']=='no')
 need(status['RuntimeMaxUSec'] in ('5h 2min 40s','18160s'))
 need(status['ExecStart'].startswith(f'{{ path={PY} ; argv[]={PY} -B {D}/wrapper.py ; ignore_errors=no ; ') and status['ExecStart'].count('argv[]=')==1)
 return P.sha(UNIT)
def execute_once(root,core,G,T,connector,writer_factory,feed_factory,clock,identity_prepare,synthetic=False,pre_connect=None):
 # Exact durable single-attempt claim precedes database initialization or connection.
 need(type(synthetic) is bool and (synthetic or root==D))
 write_once(root,'one-shot-consumed.private.json',{'status':'ONE_ATTEMPT_RESERVED','scope':'SYNTHETIC_ONLY' if synthetic else P.SCOPE,'submission_if_interrupted':'UNKNOWN'})
 try:identity_prepare()
 except Exception as e:
  write_once(root,'terminal.private.json',{'scope':'SYNTHETIC_ONLY' if synthetic else 'BOUNDED_REFERENCE_ONLY','events':[core.entry('LOCAL_PREPARATION','DURABILITY_UNKNOWN',core.safe_class(T,e))],'attempt_count':0,'verified_101':False,'category':'DURABILITY_UNKNOWN','would_exit':78,'raw_market_values_output':0,'economic_values_output':0})
  return 78
 bounded=SimpleNamespace(ROTATE_SECONDS=SECOND_LIMIT,RECV_TIMEOUT=G.RECV_TIMEOUT,shutdown_message=G.shutdown_message)
 def ready(n,deadline):
  if n==READY_LIMIT:write_once(root,'first60-witnessed.private.json',{'scope':'SYNTHETIC_ONLY' if synthetic else 'BOUNDED_REFERENCE_ONLY','status':'FIRST60_WITNESSED_NOT_FINANCIAL_QUALIFICATION','count':n,'lease_end_mono_ns':deadline,'raw_market_values_output':0,'economic_values_output':0})
 result=core.run_core(G=bounded,T=T,connector=connector,writer_factory=writer_factory,feed_factory=feed_factory,advance=G.C.advance,clock=clock,max_committed=ROW_LIMIT,on_commit=ready,pre_connect=pre_connect)
 safe={k:result[k] for k in ('events','attempt_count','verified_101','category','would_exit','raw_market_values_output','economic_values_output')}
 safe['scope']='SYNTHETIC_ONLY' if synthetic else 'BOUNDED_REFERENCE_ONLY';write_once(root,'terminal.private.json',safe)
 return 78 if result['would_exit']==78 else (0 if result['category']=='NORMAL_CONNECTION_ROTATION' else 75)
def main():
 if R!=D:return 78
 os.umask(0o077);fds=[];newlock=None
 try:
  need(R.resolve()==R and stat.S_IMODE(R.stat().st_mode)==0o700 and os.getuid()==1000 and Path(sys.executable)==PY and os.environ.get('PYTHONPATH')==str(PYTHONPATH))
  need(P.sha(R/'preflight.py')==PREFLIGHT_PIN and not urllib.request.getproxies())
  core=load('bounded_stage',R/'stage_driver.py',CORE_PIN);need(core.verify_pins())
  prior=load('prior_reviewed_recovery',P.OLD/'recovery.py',OLD_RECOVERY_PIN)
  old=prior.load('fixed_old_r2',prior.OLD/'service.py',prior.OLD_SERVICE_PIN);G=old.G;T=old.T
  prior.base_preflight(G,T,core)
  auth_path=R/'one-shot-authorized.private.json';review_path=R/'standalone-review.private.json';auth=bound_record(auth_path);review=bound_record(review_path);a=auth[0];fds=lock_old();verify_old_locks(fds)
  oh,oi,m,ost=old_state();us=unit_guard();boot=Path('/proc/sys/kernel/random/boot_id').read_text().strip();source_sha=hashlib.sha256(G.SOURCE.encode()).hexdigest()
  review_mono=standalone_review(review,time.monotonic_ns(),boot,source_sha)
  observed={'old_marker_sha':oh,'old_db_identity':oi,'old_db_stat':ost,'old_metadata':m,'old_unit':P.OLD_UNIT,'new_namespace':str(D),'new_unit':P.NEW_UNIT,
   'reviewed_core_sha':CORE_PIN,'reviewed_wrapper_sha':P.sha(Path(__file__)),'reviewed_unit_sha':us,'source_route_sha':hashlib.sha256(G.SOURCE.encode()).hexdigest(),
   'boot_id':boot,'duplicate_source_writers_clear':duplicate_units_clear(),'standalone_review_sha':review[3],'standalone_review_mono_ns':review_mono}
  P.validate_reviewed_authority(a,observed,time.monotonic_ns())
  newlock=G.lock(R)
  need(not any(os.path.lexists(R/n) for n in ('live.sqlite','new-db-identity.private.json','one-shot-consumed.private.json','terminal.private.json','permanent-hold.json')))
  need(old_state()==(oh,oi,m,ost) and duplicate_units_clear() and time.monotonic_ns()<a['expires_mono_ns'])
  G.J.R=R;T.websocket.enableTrace(False);db=R/'live.sqlite'
  def prepare():
   same_bound(auth_path,auth);prior.db_gate(G,R,tuple(oi),auth[3])
  def pre_connect():
   verify_old_locks(fds);need(old_state()==(oh,oi,m,ost) and duplicate_units_clear())
   same_bound(auth_path,auth);same_bound(review_path,review)
   standalone_review(review,time.monotonic_ns(),boot,source_sha)
   need(time.monotonic_ns()<a['expires_mono_ns'])
  def connect():return T.connect(G.SOURCE,timeout=10,redirect_limit=0,sslopt={'cert_reqs':ssl.CERT_REQUIRED,'check_hostname':True})
  status=execute_once(R,core,G,T,connect,lambda cn,cw:G.J.Writer(db,cn,cw,cw),lambda ws:T.Feed(ws,R/'transport-technical.jsonl'),time,prepare,pre_connect=pre_connect)
  verify_old_locks(fds);need(old_state()==(oh,oi,m,ost));write_once(R,'predecessor-preservation.private.json',{'status':'UNCHANGED_METADATA_IDENTITY','old_active_terminal':'PRESERVED_UNCLEAN'})
  return status
 except Exception:return 78
 finally:
  if newlock is not None:os.close(newlock)
  for fd in fds:os.close(fd)
if __name__=='__main__':sys.exit(main())

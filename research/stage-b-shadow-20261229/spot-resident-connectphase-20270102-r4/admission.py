"""Independently reviewable future admission wrapper. Source-only path cannot connect.
No auto-restart outside one bounded lease; predecessor evidence immutable.
"""
import os,sys,ssl,time,json,stat,hashlib,fcntl,subprocess,importlib.util,urllib.request,sqlite3
from pathlib import Path
import resident as S
import stage_driver as core
H=Path.home();R=Path(__file__).resolve().parent
DEPLOY=H/'df-fr-spot-transport-resident-20270102-future-private-r4'
UNIT='df-fr-spot-transport-resident-20270102-r4.service'
UNIT_PATH=H/'.config/systemd/user'/UNIT
ONE=H/'df-fr-spot-distinct-recovery-20270102-future-private-r2'
R3=H/'df-fr-spot-transport-resident-20270102-future-private-r3'
R3_UNIT='df-fr-spot-transport-resident-20270102-r3.service'
R3_PINS={'admission.py':'79a651ce9e1f1bebb8fa367bd56a03989964d6b8cd0acef2593a87fa2181b030','resident.py':'bb1817f9a4cc2590e4aa38fcec3f5e59797dff007de50b58ffed5080e790ac3d','stage_driver.py':'972b1965cb88039cd3f863672fe6b178d880a0c43eb604927b0fe8b61d15c425'}
R3_UNIT_PIN='d5949e5aa2273851650b157dd6333cc2e2ed228bef38976cc53a2ab8de536c1a'
R3_LOCKS=('source-service.lock','live.sqlite.writerlock','resident.lock')
R3_MARKERS=('resident-reserved.json','resident-terminal.json','predecessors-preserved.private.json','resident-authorized.private.json','new-db-identity.private.json','attempt-001-reserved.json','attempt-001-terminal.json','attempt-002-reserved.json','attempt-002-terminal.json')
HTTP_DEP=H/'df-fr-binance-ws-qualification-20261229-private/venv/lib/python3.12/site-packages/websocket/_http.py'
WPATH=H/'df-fr-spot-distinct-recovery-20270102-source-only-r2'
PY=H/'df-fr-wide-shadow-synthetic-20261229-private/readside-r1/venv/bin/python'
PYTHONPATH=H/'df-fr-binance-ws-qualification-20261229-private/venv/lib/python3.12/site-packages'
SCOPE='NEW_RESIDENT_SPOT_REFERENCE_LEASE_NO_PREDECESSOR_MUTATION'
PINS={'wrapper.py':'f77997e9b61145c216e68145cc31e6a84b22f76eeed4aa8ceb8d9e36b04ef610','preflight.py':'c1a2e27ab425c9f5265226cf3cd90862f40f6a46020a3939d1cdf008ab106c70'}
LOCAL_PINS={'resident.py':'09e273deeacd659cf95b16cf9c060186c7f89d51b0eced9f9818b081859cb584','stage_driver.py':'5a226b76cd5f834b0e68f3e092e71438484ad1f0ea6ac5bd0fb8c1cd22fe4059'}
OLD_RECOVERY_PIN='9a9dfbc93081e7c95192e5b49c0c4f391e2fb1ec10d97d0336406fa817be73f6'
def need(x):
 if not x:raise ValueError('RESIDENT_ADMISSION_HOLD')
def sha(p):
 need(p.is_file() and p.resolve()==p);return hashlib.sha256(p.read_bytes()).hexdigest()
QUALITY_NAMES=('received','unclosed','raw_cross_clock_fail','duplicate','conflict','gap','capacity','out_of_order','invalid','witness_missing','consumer_hold')
def bounded_metadata(db):
 # Fixed aggregate projection; no freeform state/quality text leaves SQLite.
 q=sqlite3.connect(db.as_uri()+'?mode=ro',uri=True,timeout=.1,isolation_level=None)
 end=time.monotonic()+1
 try:
  q.execute('PRAGMA query_only=ON');q.set_progress_handler(lambda:int(time.monotonic()>end),1000);q.execute('BEGIN')
  def scalar(sql,args=()):
   r=q.execute(sql,args).fetchone();need(r is not None and type(r[0]) is int and r[0]>=0);return r[0]
  states={}
  for table,allowed in (('sessions',('ACTIVE','CLOSED','INTERRUPTED','HOLD')),('segments',('ACTIVE','CLOSED','GAP','INTERRUPTED','HOLD'))):
   counts={k:scalar(f'SELECT count(*) FROM {table} WHERE state=?',(k,)) for k in allowed}
   need(sum(counts.values())==scalar(f'SELECT count(*) FROM {table}'))
   states[table]={k:n for k,n in counts.items() if n}
  quality={k:scalar('SELECT n FROM quality WHERE name=?',(k,)) for k in QUALITY_NAMES}
  need(len(quality)==scalar('SELECT count(*) FROM quality'))
  integrity=q.execute('PRAGMA quick_check').fetchall()==[('ok',)]
  return {'integrity':integrity,'observations':scalar('SELECT count(*) FROM observations'),'witnessed':scalar('SELECT count(*) FROM observations WHERE witness_mono IS NOT NULL AND witness_mono>=received_mono'),'sessions':states['sessions'],'segments':states['segments'],'quality':quality,'active_observations':scalar("SELECT count(*) FROM observations JOIN segments USING(segment) WHERE segments.state='ACTIVE'")}
 finally:
  try:q.rollback()
  finally:q.close()
def prior_module():
 need(all(sha(WPATH/n)==h for n,h in PINS.items()))
 sys.path.insert(0,str(WPATH))
 try:
  spec=importlib.util.spec_from_file_location('fixed_wrapper_r2',WPATH/'wrapper.py');w=importlib.util.module_from_spec(spec);spec.loader.exec_module(w)
 finally:sys.path.pop(0)
 need(sha(Path(w.P.__file__))==PINS['preflight.py'])
 w.P.old_metadata=bounded_metadata # reviewed narrow local projection; no freeform grouping
 return w
def pure_one(consumed,terminal,preservation,m,p):
 need(consumed=={'status':'ONE_ATTEMPT_RESERVED','scope':p.SCOPE,'submission_if_interrupted':'UNKNOWN'})
 need(set(terminal)=={'scope','events','attempt_count','verified_101','category','would_exit','raw_market_values_output','economic_values_output'})
 need(terminal['scope']=='BOUNDED_REFERENCE_ONLY' and terminal['events']==[{'stage':'ESTABLISHED_RECEIVE','category':'TRANSPORT_TIMEOUT','exception_class':'WebSocketTimeoutException'}])
 need(terminal['attempt_count']==1 and terminal['verified_101'] is True and terminal['category']=='TRANSPORT_TIMEOUT' and terminal['would_exit']==75 and terminal['raw_market_values_output']==terminal['economic_values_output']==0)
 need(preservation=={'status':'UNCHANGED_METADATA_IDENTITY','old_active_terminal':'PRESERVED_UNCLEAN'})
 need(m['integrity'] is True and m['observations']==m['witnessed']==26 and m['sessions']=={'CLOSED':1} and m['segments']=={'CLOSED':1} and m['active_observations']==0)
 need(p.QUALITY<=set(m['quality']) and all(m['quality'][k]==0 for k in p.QUALITY))
def one_state(w,G):
 p=w.P;need(p.PROPOSED_NEW==ONE and p.NEW_UNIT!=UNIT)
 consumed=w.bound_record(ONE/'one-shot-consumed.private.json');terminal=w.bound_record(ONE/'terminal.private.json');preservation=w.bound_record(ONE/'predecessor-preservation.private.json')
 need(w.show(p.NEW_UNIT,['ActiveState','MainPID','ExecMainStatus'])=={'ActiveState':'failed','MainPID':'0','ExecMainStatus':'75'})
 need(not os.path.lexists(ONE/'permanent-hold.json'))
 db=ONE/'live.sqlite';st=db.lstat();need(stat.S_ISREG(st.st_mode) and db.resolve()==db and stat.S_IMODE(st.st_mode)==0o600 and st.st_uid==os.getuid())
 need(not any(os.path.lexists(str(db)+x) for x in ('-journal','-wal','-shm')))
 m=p.old_metadata(db);pure_one(consumed[0],terminal[0],preservation[0],m,p)
 ident=w.bound_record(ONE/'new-db-identity.private.json');a=w.bound_record(ONE/'one-shot-authorized.private.json')
 need(ident[0]=={'schema':'df-fr/new-source-db-identity/v1','authorization_sha256':a[3],'scope':G.SCOPE,'source':G.SOURCE,'inode':[st.st_dev,st.st_ino]})
 ident_sha=ident[3];auth_sha=a[3]
 q=sqlite3.connect(db.as_uri()+'?mode=ro',uri=True,timeout=.1)
 try:
  q.execute('PRAGMA query_only=ON');need(q.execute('SELECT scope,source,capacity FROM meta WHERE singleton=1').fetchone()==(G.SCOPE,G.SOURCE,G.CAPACITY))
 finally:q.close()
 after=db.lstat();ident=[st.st_dev,st.st_ino,st.st_size,st.st_mtime_ns];need(ident==[after.st_dev,after.st_ino,after.st_size,after.st_mtime_ns])
 return {'consumed_sha':consumed[3],'terminal_sha':terminal[3],'preservation_sha':preservation[3],'identity_sha':ident_sha,'authorization_sha':auth_sha,'db_stat':ident,'metadata':m,'unit':p.NEW_UNIT}
def pure_r3(m,records):
 need(m['integrity'] is True and m['observations']==m['witnessed']==2 and m['sessions']=={'INTERRUPTED':1} and m['segments']=={'INTERRUPTED':1} and m['active_observations']==0)
 need(all(m['quality'].get(k)==0 for k in ('conflict','invalid','out_of_order','witness_missing','consumer_hold','capacity')))
 need(set(records)==set(R3_MARKERS))
 need(records['resident-reserved.json']=={'scope':'INDEPENDENTLY_ADMITTED_REFERENCE_ONLY','attempts':24,'seconds':86400})
 need(records['resident-terminal.json']=={'reason':'PERMANENT_OR_UNKNOWN_HOLD','raw_market_values_output':0,'economic_values_output':0})
 need(records['predecessors-preserved.private.json']=={'status':'UNCHANGED_METADATA_AND_IDENTITIES','one_shot_sealed':True,'old_active_terminal':'PRESERVED_UNCLEAN'})
 for i in (1,2):need(records[f'attempt-{i:03d}-reserved.json']=={'attempt':i,'state':'RESERVED_SUBMISSION_UNKNOWN'})
 x=records['attempt-001-terminal.json'];y=records['attempt-002-terminal.json']
 need(x['attempt']==1 and x['attempt_count']==1 and x['verified_101'] is True and x['category']=='TRANSPORT_TIMEOUT' and x['events']==[{'stage':'ESTABLISHED_RECEIVE','category':'TRANSPORT_TIMEOUT','exception_class':'WebSocketTimeoutException'}] and x['durable_contiguous_progress']==2 and x['receive_detail']=='HEARTBEAT_STALE' and x['server_pings']==4 and x['server_pongs']==0)
 need(y['attempt']==2 and y['attempt_count']==1 and y['verified_101'] is False and y['category']=='UNKNOWN_TRANSPORT' and y['events']==[{'stage':'CONNECT_ESTABLISHMENT','category':'UNKNOWN_TRANSPORT','exception_class':'TimeoutError'}] and y['durable_contiguous_progress']==0)
 need(all(v['raw_market_values_output']==v['economic_values_output']==0 for v in (x,y)))
def r3_state(w,G):
 need(all(sha(R3/n)==h for n,h in R3_PINS.items()) and sha(H/'.config/systemd/user'/R3_UNIT)==R3_UNIT_PIN)
 need(w.show(R3_UNIT,['ActiveState','MainPID','ExecMainStatus'])=={'ActiveState':'failed','MainPID':'0','ExecMainStatus':'78'})
 records={n:w.bound_record(R3/n) for n in R3_MARKERS};raw={n:v[0] for n,v in records.items()}
 db=R3/'live.sqlite';before=private_db_stat(db);m=bounded_metadata(db);pure_r3(m,raw)
 a=raw['resident-authorized.private.json']
 need(a['scope']==SCOPE and a['observed']['route_sha']==hashlib.sha256(G.SOURCE.encode()).hexdigest() and a['observed']['new_namespace']==str(R3) and a['observed']['new_unit']==R3_UNIT and a['observed']['unit_sha']==R3_UNIT_PIN)
 need(raw['new-db-identity.private.json']=={'schema':'df-fr/new-source-db-identity/v1','authorization_sha256':records['resident-authorized.private.json'][3],'scope':G.SCOPE,'source':G.SOURCE,'inode':before[:2]})
 q=sqlite3.connect(db.as_uri()+'?mode=ro',uri=True,timeout=.1)
 try:
  q.execute('PRAGMA query_only=ON');need(q.execute('SELECT scope,source,capacity FROM meta WHERE singleton=1').fetchone()==(G.SCOPE,G.SOURCE,G.CAPACITY))
 finally:q.close()
 need(private_db_stat(db)==before)
 return {'db_stat':before,'metadata':m,'markers':{n:v[3] for n,v in records.items()},'unit':R3_UNIT}
def light_r3(w,r3):
 need(private_db_stat(R3/'live.sqlite')==r3['db_stat'])
 need(all(w.bound_record(R3/n)[3]==r3['markers'][n] for n in R3_MARKERS))
 return True
def acquire_locks(w):
 fds=w.lock_old()
 try:
  for n in ('source-service.lock','live.sqlite.writerlock'):
   fd=os.open(ONE/n,os.O_RDONLY|os.O_NOFOLLOW);fds.append(fd);s=os.fstat(fd);need(stat.S_ISREG(s.st_mode) and stat.S_IMODE(s.st_mode)==0o600 and s.st_uid==os.getuid());fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
  for n in R3_LOCKS:
   fd=os.open(R3/n,os.O_RDONLY|os.O_NOFOLLOW);fds.append(fd);t=os.fstat(fd);need(stat.S_ISREG(t.st_mode) and stat.S_IMODE(t.st_mode)==0o600 and t.st_uid==os.getuid());fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
  verify_locks(w,fds);return fds
 except Exception:
  for fd in fds:os.close(fd)
  raise
def verify_locks(w,fds):
 need(len(fds)==9);w.verify_old_locks(fds[:4]);identities=[]
 paths=[r/n for r in (w.P.ANCESTOR,w.P.OLD,ONE) for n in ('source-service.lock','live.sqlite.writerlock')]+[R3/n for n in R3_LOCKS]
 for p,fd in zip(paths,fds):
  s=os.fstat(fd);t=p.lstat();need(stat.S_ISREG(s.st_mode) and stat.S_ISREG(t.st_mode) and p.resolve()==p and (s.st_dev,s.st_ino)==(t.st_dev,t.st_ino));identities.append((s.st_dev,s.st_ino))
 need(len(set(identities))==9)
def other_units_clear(w):
 z=subprocess.run(['systemctl','--user','list-units','--all','--type=service','--plain','--no-legend','df-fr*spot*'],capture_output=True,text=True,timeout=5);need(z.returncode==0)
 for line in z.stdout.splitlines():
  fields=line.split()
  if fields and fields[0]!=UNIT:need(len(fields)>=4 and fields[2] in ('inactive','failed'))
 return True # independent current census + six cooperative locks; no stale PID assumption
def private_db_stat(db):
 st=db.lstat();need(stat.S_ISREG(st.st_mode) and db.resolve()==db and stat.S_IMODE(st.st_mode)==0o600 and st.st_uid==os.getuid())
 need(not any(os.path.lexists(str(db)+x) for x in ('-journal','-wal','-shm')))
 return [st.st_dev,st.st_ino,st.st_size,st.st_mtime_ns]
def lightweight_predecessor(w,old_meta,once):
 # All six cooperative locks held and inode-verified by caller. Full old
 # metadata already checked at launch, not a live dependency for each retry.
 need(private_db_stat(w.P.OLD/'live.sqlite')==old_meta[3])
 need(w.bound_record(w.P.OLD/'permanent-hold.json')[3]==old_meta[0])
 need(private_db_stat(ONE/'live.sqlite')==once['db_stat'])
 for name,k in (('one-shot-consumed.private.json','consumed_sha'),('terminal.private.json','terminal_sha'),('predecessor-preservation.private.json','preservation_sha'),('new-db-identity.private.json','identity_sha'),('one-shot-authorized.private.json','authorization_sha')):
  need(w.bound_record(ONE/name)[3]==once[k])
 return True
def unit_guard(w):
 status=w.show(UNIT,['Restart','RestartForceExitStatus','RestartPreventExitStatus','MainPID','ActiveState','FragmentPath','DropInPaths','ExecStart','NeedDaemonReload','LoadState','RuntimeMaxUSec'])
 need(status['Restart']=='no' and status['RestartForceExitStatus']=='' and status['MainPID']==str(os.getpid()) and status['ActiveState'] in ('active','activating'))
 need(status['FragmentPath']==str(UNIT_PATH) and status['DropInPaths']=='' and status['LoadState']=='loaded' and status['NeedDaemonReload']=='no')
 need(status['RuntimeMaxUSec'] in ('1d 2min','86520s'))
 need(status['ExecStart'].startswith(f'{{ path={PY} ; argv[]={PY} -B {DEPLOY}/admission.py ; ignore_errors=no ; ') and status['ExecStart'].count('argv[]=')==1 and status['ExecStart'].count('{ path=')==1)
 return sha(UNIT_PATH)
def authority(a,observed,now):
 keys={'scope','observed','reviewed_mono_ns','expires_mono_ns','max_attempts','max_streak','lease_seconds'}
 need(set(a)==keys and a['scope']==SCOPE and a['observed']==observed)
 need(type(a['reviewed_mono_ns']) is int and 0<=now-a['reviewed_mono_ns']<=300*10**9)
 need(type(a['expires_mono_ns']) is int and now<a['expires_mono_ns']<=now+86400*10**9)
 need(type(a['max_attempts']) is int and a['max_attempts']==24 and type(a['max_streak']) is int and a['max_streak']==6 and type(a['lease_seconds']) is int and a['lease_seconds']==86400)
def main():
 if R!=DEPLOY:return 78
 os.umask(0o077);fds=[];newlock=None
 try:
  need(R.resolve()==R and stat.S_IMODE(R.stat().st_mode)==0o700 and os.getuid()==1000 and Path(sys.executable)==PY and os.environ.get('PYTHONPATH')==str(PYTHONPATH))
  fs=subprocess.run(['findmnt','-n','-o','FSTYPE','-T',str(R)],capture_output=True,text=True,timeout=3);need(fs.returncode==0 and fs.stdout.strip()=='ext4')
  need(all(sha(R/n)==h for n,h in LOCAL_PINS.items()) and core.verify_pins() and sha(HTTP_DEP)==core.HTTP_PIN and not urllib.request.getproxies())
  w=prior_module();p=w.P
  prior=w.load('fixed_old_recovery',p.OLD/'recovery.py',OLD_RECOVERY_PIN)
  old=prior.load('fixed_old_r2',prior.OLD/'service.py',prior.OLD_SERVICE_PIN);G=old.G;T=old.T
  prior.base_preflight(G,T,core)
  auth_path=R/'resident-authorized.private.json';review_path=R/'standalone-review.private.json'
  auth=w.bound_record(auth_path);review=w.bound_record(review_path)
  fds=acquire_locks(w)
  old_meta=w.old_state();once=one_state(w,G);r3=r3_state(w,G);us=unit_guard(w)
  boot=Path('/proc/sys/kernel/random/boot_id').read_text().strip()
  route=hashlib.sha256(G.SOURCE.encode()).hexdigest()
  review_mono=w.standalone_review(review,time.monotonic_ns(),boot,route)
  observed={'old_marker_sha':old_meta[0],'old_db_identity':old_meta[1],'old_metadata':old_meta[2],'old_db_stat':old_meta[3],'one_shot':once,'r3_terminal':r3,'http_dependency_sha':core.HTTP_PIN,'new_namespace':str(R),'new_unit':UNIT,'unit_sha':us,'admission_sha':sha(Path(__file__)),'source_pins':LOCAL_PINS,'route_sha':route,'boot_id':boot,'duplicate_writers_clear':other_units_clear(w),'standalone_review_sha':review[3],'standalone_review_mono_ns':review_mono}
  need(observed['duplicate_writers_clear'] is True)
  authority(auth[0],observed,time.monotonic_ns())
  newlock=G.lock(R);db=R/'live.sqlite'
  need(not any(os.path.lexists(R/n) for n in ('live.sqlite','new-db-identity.private.json','resident-reserved.json','resident-terminal.json','permanent-hold.json','resident.lock')))
  need(lightweight_predecessor(w,old_meta,once) and light_r3(w,r3) and other_units_clear(w))
  G.J.R=R;T.websocket.enableTrace(False)
  prior.db_gate(G,R,tuple(once['db_stat'][:2]),auth[3]);st=db.lstat();inode=(st.st_dev,st.st_ino)
  need(inode not in (tuple(old_meta[1]),tuple(once['db_stat'][:2]),tuple(r3['db_stat'][:2])))
  def live_admission():
   w.same_bound(auth_path,auth);w.same_bound(review_path,review)
   verify_locks(w,fds);need(lightweight_predecessor(w,old_meta,once) and light_r3(w,r3) and other_units_clear(w))
   need(unit_guard(w)==us and time.monotonic_ns()<auth[0]['expires_mono_ns'] and sha(HTTP_DEP)==core.HTTP_PIN and not urllib.request.getproxies())
   t=db.lstat();need((t.st_dev,t.st_ino)==inode)
  def guard():
   prior.db_gate(G,R,tuple(once['db_stat'][:2]),auth[3]);S.metadata_gate(db,G.CAPACITY)
  def connector():return T.connect(G.SOURCE,timeout=10,redirect_limit=0,sslopt={'cert_reqs':ssl.CERT_REQUIRED,'check_hostname':True})
  result=S.run(root=R,G=G,T=T,connector=connector,writer_factory=lambda cn,cw:G.J.Writer(db,cn,cw,cw),clock=time,guard=guard,pre_connect=lambda:None,scope='INDEPENDENTLY_ADMITTED_REFERENCE_ONLY',max_attempts=24,max_seconds=86400,max_streak=6,live_admission=live_admission,lease_expiry_ns=auth[0]['expires_mono_ns'])
  verify_locks(w,fds);need(w.old_state()==old_meta and one_state(w,G)==once and r3_state(w,G)==r3)
  w.write_once(R,'predecessors-preserved.private.json',{'status':'UNCHANGED_METADATA_AND_IDENTITIES','one_shot_sealed':True,'r3_stopped_preserved':True,'old_active_terminal':'PRESERVED_UNCLEAN'})
  return 0 if result=='LEASE_EXHAUSTED' else 78
 except Exception:return 78
 finally:
  if newlock is not None:os.close(newlock)
  for fd in fds:os.close(fd)
if __name__=='__main__':sys.exit(main())

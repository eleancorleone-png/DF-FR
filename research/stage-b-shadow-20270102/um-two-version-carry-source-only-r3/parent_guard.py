"""Local owner/cancel/registry custody for one planned refresh.
No market access. Existing native parent lock + existing registry writer
lock (SH for parent native commit/terminal, EX existing append).
"""
from pathlib import Path
import os,stat,json,time,fcntl,hashlib,contextlib,signal
H=Path.home()
AST=H/'df-fr-usdm-ast-compatible-env-20261229-private/venv/bin/python'
CONTINUOUS=H/'df-fr-um-two-version-carry-20270102-future-private-r3'
PHASE2=H/'df-fr-um-two-version-phase2-atomic-20270102-future-private-r3/orchestrate.py'
def need(v,r):
 if not v:raise ValueError(r)
def file_id(p):
 st=p.stat();return [st.st_dev,st.st_ino]
def private(p):
 st=p.lstat();need(p.resolve()==p and stat.S_ISREG(st.st_mode) and st.st_uid==os.getuid() and stat.S_IMODE(st.st_mode)==0o600,'OWNER_PRIVATE_FILE');return p.read_bytes()
def sha(p):return hashlib.sha256(private(p)).hexdigest()
def proc(pid):
 need(type(pid) is int and pid>0,'OWNER_PID')
 p=Path('/proc')/str(pid);st=(p/'stat').read_text();a=st[st.rfind(')')+2:].split()
 need(a[0] not in ('Z','X','x') and len(a)>19,'OWNER_PROCESS_LIVE')
 return {'pid':pid,'ppid':int(a[1]),'start_ticks':int(a[19]),'argv':(p/'cmdline').read_bytes().split(bytes([0]))[:-1]}
def stat_identity(pid):
 # No arbitrary argv or market payload: only local process identity fields.
 need(type(pid) is int and pid>0,'SESSION_PID')
 p=Path('/proc')/str(pid);st=(p/'stat').read_text();a=st[st.rfind(')')+2:].split()
 need(len(a)>19,'SESSION_STAT')
 return {'pid':pid,'state':a[0],'ppid':int(a[1]),'pgrp':int(a[2]),'sid':int(a[3]),'start_ticks':int(a[19]),'uid':p.stat().st_uid}
def session_owner(pid):
 q=stat_identity(pid)
 need(q['ppid']==os.getpid() and q['pgrp']==q['sid']==pid and q['uid']==os.getuid(),'REFRESH_OWN_SESSION')
 return {'sid':pid,'start_ticks':q['start_ticks'],'uid':q['uid']}
def session_members(owner):
 need(type(owner)is dict and set(owner)=={'sid','start_ticks','uid'} and owner['uid']==os.getuid() and type(owner['sid']) is int and type(owner['start_ticks']) is int,'SESSION_OWNER')
 sid=owner['sid']
 try:leader=stat_identity(sid)
 except (FileNotFoundError,ProcessLookupError):leader=None
 if leader is not None:need(leader['start_ticks']==owner['start_ticks'] and leader['sid']==sid and leader['uid']==owner['uid'],'SESSION_LEADER_REUSED')
 rows=[]
 for p in Path('/proc').iterdir():
  if not p.name.isdigit():continue
  try:q=stat_identity(int(p.name))
  except (FileNotFoundError,ProcessLookupError):continue
  except PermissionError:
   # No silent loss of an owned process whose stat cannot be read.
   try:uid=p.stat().st_uid
   except (FileNotFoundError,ProcessLookupError):continue
   need(uid!=owner['uid'],'OWNED_SESSION_STAT_UNAVAILABLE');continue
  if q['sid']==sid:
   need(q['uid']==owner['uid'] and q['start_ticks']>=owner['start_ticks'],'SESSION_MEMBER_IDENTITY')
   if q['state'] not in ('Z','X','x'):rows.append(q)
 return rows
def signal_member(owner,q,sig):
 # pidfd holds exact kernel process identity, including GNU timeout child
 # in a distinct pgrp of this owned session. Never broad kill/session kill.
 need(hasattr(os,'pidfd_open') and hasattr(signal,'pidfd_send_signal'),'PIDFD_REQUIRED')
 try:fd=os.pidfd_open(q['pid'],0)
 except ProcessLookupError:return
 try:
  try:r=stat_identity(q['pid'])
  except (FileNotFoundError,ProcessLookupError):return
  need(r['start_ticks']==q['start_ticks'] and r['sid']==owner['sid'] and r['uid']==owner['uid'],'SESSION_SIGNAL_IDENTITY')
  try:signal.pidfd_send_signal(fd,sig,None,0)
  except ProcessLookupError:pass
 finally:os.close(fd)
def stop_session(owner,child,*,grace_s=5,term_s=5,kill_s=3):
 # Stop marker must already be durable and parent writer-custody held.
 # Child is the exact Popen handle; session proof captured before reaping.
 need(child.pid==owner['sid'],'SESSION_CHILD_BIND')
 def wait_until(deadline):
  while True:
   joined=child.poll() is not None
   rows=session_members(owner)
   if joined and not rows:return True
   if time.monotonic()>=deadline:return False
   time.sleep(.05)
 if wait_until(time.monotonic()+grace_s):return
 for sig,span in ((signal.SIGTERM,term_s),(signal.SIGKILL,kill_s)):
  for q in session_members(owner):signal_member(owner,q,sig)
  if wait_until(time.monotonic()+span):return
 raise ValueError('REFRESH_OWN_SESSION_NOT_STOPPED')
def own(fd,deadline,boot):
 p=proc(os.getpid());need(type(fd)is int and fd>=0 and type(deadline)is int and deadline>time.monotonic_ns(),'OWNER_LEASE')
 return {'pid':p['pid'],'start_ticks':p['start_ticks'],'lock_fd':fd,'lock_identity':list((os.fstat(fd).st_dev,os.fstat(fd).st_ino)),'lease_end_ns':deadline,'boot':boot}
def validate_live(root,phase,owner,*,allow_parent=False):
 # Actual code/identity/lock/lease and explicit cancellation guard.
 need(root.resolve()==root and root.is_dir() and not root.is_symlink(),'OWNER_ROOT')
 need(not any(os.path.lexists(root/x) for x in ('consumer-terminal.json','refresh-stop.private.json')),'OWNER_SEALED_OR_CANCELLED')
 need(type(owner)is dict and set(owner)=={'pid','start_ticks','lock_fd','lock_identity','lease_end_ns','boot'} and all(type(owner[k])is int for k in ('pid','start_ticks','lock_fd','lease_end_ns')) and owner['lock_fd']>=0 and time.monotonic_ns()<owner['lease_end_ns'] and Path('/proc/sys/kernel/random/boot_id').read_text().strip()==owner['boot'],'OWNER_LEASE_BOOT')
 pid=owner['pid'];p=proc(pid);need(p['start_ticks']==owner['start_ticks'] and p['argv']==[os.fsencode(AST),b'-B',os.fsencode(root/'host.py'),b'actual'],'OWNER_PROCESS_ID')
 lock=root/'consumer.lock';private(lock);need(file_id(lock)==owner['lock_identity']==file_id(Path('/proc')/str(pid)/'fd'/str(owner['lock_fd'])),'OWNER_LOCK_CUSTODY')
 fd=os.open(lock,os.O_RDONLY|os.O_NOFOLLOW)
 try:
  try:fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
  except BlockingIOError:pass
  else:raise ValueError('OWNER_LOCK_NOT_HELD')
 finally:os.close(fd)
 me=proc(os.getpid())
 if me['pid']==pid:need(allow_parent,'WORKER_REQUIRED')
 else:
  w=me if me['ppid']==pid else proc(me['ppid'])
  need(w['ppid']==pid and w['argv']==[os.fsencode(AST),b'-B',os.fsencode(phase),b'actual'] and os.getsid(w['pid'])==w['pid'] and os.getsid(me['pid'])==w['pid'],'WORKER_LINEAGE_SESSION')
 return True
def check(*,allow_parent=False):
 mark=json.loads(private(CONTINUOUS/'refresh-reserved.private.json'));auth=json.loads(private(CONTINUOUS/'authorized.private.json'))
 need(mark['scope']=='ONE_PLANNED_ADJACENT_REFRESH_AFTER_DURABLE_LOCK' and mark['parent_authorization_sha256']==sha(CONTINUOUS/'authorized.private.json') and auth['entry_sha256']==sha(CONTINUOUS/'host.py') and auth['refresh_entry_sha256']==sha(PHASE2) and mark['owner']['boot']==auth['source_epoch']['boot'],'PARENT_AUTH_CUSTODY')
 return validate_live(CONTINUOUS,PHASE2,mark['owner'],allow_parent=allow_parent)
@contextlib.contextmanager
def registry_shared(root,*,timeout_s=0):
 # Existing same registry lock that V.append takes EX|NB. Never acquire
 # EX registry after taking SH. No other lock order or authority store.
 need(root.resolve()==root and root.is_dir() and not root.is_symlink(),'REGISTRY_ROOT')
 p=root/'.writer.lock';private(p);fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW);end=time.monotonic()+timeout_s
 try:
  while True:
   try:fcntl.flock(fd,fcntl.LOCK_SH|fcntl.LOCK_NB);break
   except BlockingIOError:
    need(time.monotonic()<end,'REGISTRY_WRITER_BUSY');time.sleep(.05)
  yield
 finally:os.close(fd)
if __name__=='__main__':raise SystemExit(78)

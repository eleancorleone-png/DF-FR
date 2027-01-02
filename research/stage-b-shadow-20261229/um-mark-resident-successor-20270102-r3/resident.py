"""Source-only resident candidate. No network route/credentials or service activation.
The caller must supply an independently admitted route and metadata/writer guards.
"""
import os, json, stat, math, fcntl, random, time, sqlite3
from pathlib import Path
from types import SimpleNamespace
import stage_driver as core

RETRY=core.PHASE_TRANSIENT|{"TRANSPORT_TIMEOUT","TRANSPORT_RESET","ESTABLISHED_EOF_NO_CLOSE_FRAME","SOURCE_SHUTDOWN","NORMAL_CONNECTION_ROTATION"}
DETAILS={"NO_READ","HEARTBEAT_STALE","DATA_STALE","RECEIVE_TIMEOUT","TRANSPORT_RESET","ESTABLISHED_EOF_NO_CLOSE_FRAME","OTHER","NONE"}
def need(v):
 if not v: raise ValueError("RESIDENT_GATE")
def private_root(p):
 need(p.is_absolute() and p.resolve()==p and p.is_dir() and stat.S_IMODE(p.stat().st_mode)==0o700 and p.stat().st_uid==os.getuid())
def marker(p,name,obj):
 private_root(p); fd=os.open(p/name,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
 with os.fdopen(fd,'w') as f:
  json.dump(obj,f,sort_keys=True,allow_nan=False); f.write('\n'); f.flush(); os.fsync(f.fileno())
 fd=os.open(p,os.O_DIRECTORY)
 try: os.fsync(fd)
 finally: os.close(fd)
def stopped(p,reason):
 marker(p,'resident-terminal.json',{'reason':reason,'raw_market_values_output':0,'economic_values_output':0})
 return reason

class HeartbeatFeed:
 """Pinned websocket-client recv_data_frame(control_frame=True) itself replies
 to server ping. This adapter never sends an extra control frame. Monotonic
 health clock: 20s nominal server ping, 60s ceiling; text-data stale independently.
 """
 def __init__(self,ws,T,clock,started=None,heartbeat_timeout=360,data_timeout=60):
  need(isinstance(ws,T.ObservedWebSocket));self.ws=ws;self.T=T;self.clock=clock
  self.started=self.last_read=self.last_ping=self.last_data=self.clock.monotonic_ns() if started is None else started
  need(heartbeat_timeout==360 and data_timeout==60);self.hb_ns=heartbeat_timeout*10**9;self.data_ns=data_timeout*10**9
  self.detail='NONE';self.pings=0;self.pongs=0
 def fail(self,category,detail='OTHER',e=None,kind='NONE'):
  need(detail in DETAILS);self.detail=detail
  raise self.T.ReceiveOutcome(category,self.T.cls(e),kind) from None
 def recv(self,remaining):
  T=self.T;w=self.ws;A=T.ABNF
  deadline=self.clock.monotonic_ns()+int(remaining*1e9)
  while True:
   now=self.clock.monotonic_ns()
   if now<max(self.last_read,self.last_ping,self.last_data):self.fail('UNKNOWN_TRANSPORT')
   # Distinct health classifications are technical metadata only.
   if now-self.last_ping>=self.hb_ns and self.last_read>self.started:self.fail('TRANSPORT_TIMEOUT','HEARTBEAT_STALE')
   if now-self.last_data>=self.data_ns and self.pings:self.fail('TRANSPORT_TIMEOUT','DATA_STALE')
   if now>=deadline:self.fail('TRANSPORT_TIMEOUT','NO_READ' if self.last_read==self.started else 'RECEIVE_TIMEOUT')
   established=w.connected is True and w.sock is not None and not w.close_frame_observed
   if not established:self.fail('EXPLICIT_CLOSE_HOLD' if w.close_frame_observed else 'UNKNOWN_TRANSPORT')
   try:
    left=min(deadline-now,self.last_ping+self.hb_ns-now,self.last_data+self.data_ns-now)
    w.settimeout(max(.001,left/1e9))
    with w.readlock:opcode,frame=w.recv_data_frame(control_frame=True)
   except Exception as e:
    c=T.m.classify_receive(w,exc=e,established=established)
    now=self.clock.monotonic_ns()
    detail='HEARTBEAT_STALE' if c=='TRANSPORT_TIMEOUT' and now-self.last_ping>=self.hb_ns and self.pings else ('NO_READ' if c=='TRANSPORT_TIMEOUT' and self.last_read==self.started else ('DATA_STALE' if c=='TRANSPORT_TIMEOUT' and now-self.last_data>=self.data_ns else ('RECEIVE_TIMEOUT' if c=='TRANSPORT_TIMEOUT' else c if c in DETAILS else 'OTHER')))
    self.fail(c,detail,e,'ACK_FAILED_STATUS_UNKNOWN' if w.close_frame_observed else 'NONE')
   now=self.clock.monotonic_ns()
   if now<self.last_read:self.fail('UNKNOWN_TRANSPORT')
   self.last_read=now
   if opcode==A.OPCODE_CLOSE:self.fail('EXPLICIT_CLOSE_HOLD',kind=T.close_kind(frame.data))
   if opcode==A.OPCODE_PING:self.last_ping=now;self.pings+=1;continue
   if opcode==A.OPCODE_PONG:self.pongs+=1;continue
   if opcode!=A.OPCODE_TEXT:self.fail('SOURCE_UNKNOWN_CLOSE')
   try:
    data=frame.data.decode('utf-8') if type(frame.data) is bytes else frame.data
    need(type(data) is str and bool(data))
   except Exception as e:self.fail('SOURCE_UNKNOWN_CLOSE','OTHER',e)
   self.last_data=now;return data

def metadata_gate(db,max_rows=100000):
 """Read only technical aggregate metadata, with bounded read-lock lifetime.
 Never SELECT market values/state/receipts, nor hash those fields.
 """
 need(not any(os.path.lexists(str(db)+s) for s in ('-journal','-wal','-shm')))
 st=db.lstat();need(stat.S_ISREG(st.st_mode) and db.resolve()==db and stat.S_IMODE(st.st_mode)==0o600 and st.st_uid==os.getuid())
 limit=time.monotonic()+1
 q=sqlite3.connect(db.as_uri()+'?mode=ro',uri=True,timeout=.1)
 try:
  q.execute('PRAGMA query_only=ON');q.set_progress_handler(lambda:int(time.monotonic()>=limit),1000);q.execute('BEGIN')
  need(q.execute('PRAGMA application_id').fetchone()==(0x4446524a,) and q.execute('PRAGMA user_version').fetchone()==(1,))
  need(q.execute("SELECT COUNT(*) FROM sessions WHERE state IN ('ACTIVE','HOLD')").fetchone()==(0,))
  need(q.execute("SELECT COUNT(*) FROM segments WHERE state IN ('ACTIVE','HOLD')").fetchone()==(0,))
  n,w=q.execute("SELECT count(*),count(CASE WHEN witness_mono>received_mono THEN 1 END) FROM observations").fetchone()
  need(n==w and 0<=n<max_rows)
  need(q.execute("SELECT count(*) FROM observations AS o LEFT JOIN segments AS s ON o.segment=s.segment AND o.generation=s.generation WHERE s.segment IS NULL").fetchone()==(0,))
  need(q.execute('SELECT count(*) FROM segments AS s WHERE s.last_index != (SELECT count(*) FROM observations o WHERE o.segment=s.segment)').fetchone()==(0,))
  q.rollback()
 finally:q.close()
 now=db.lstat();need((st.st_dev,st.st_ino,st.st_size,st.st_mtime_ns)==(now.st_dev,now.st_ino,now.st_size,now.st_mtime_ns) and time.monotonic()<limit)
 return n

def run(*,root,G,T,connector,writer_factory,clock,guard,pre_connect,scope,max_attempts=24,max_seconds=86400,max_streak=6,rng=None,live_admission=None,lease_expiry_ns=None):
 """An explicit lease lifecycle; no retry of preupgrade unknown, TLS/HTTP,
 integrity, writer or close. Reserve attempt before connection; process crash
 leaves an incomplete lease blocked, rather than recreating uncertain state.
 """
 need(scope in ('SOURCE_ONLY_SYNTHETIC','INDEPENDENTLY_ADMITTED_REFERENCE_ONLY'))
 need(type(max_attempts)is int and 1<=max_attempts<=24 and type(max_seconds)is int and 1<=max_seconds<=86400 and type(max_streak)is int and 1<=max_streak<=6)
 private_root(root)
 if scope!='SOURCE_ONLY_SYNTHETIC':
  # Deployment wrapper (independent fixed-pin admission) is mandatory.
  need(root==Path.home()/'df-fr-um-shared-mark-funding-successor-20270102-future-private-r3' and Path(__file__).resolve().parent==root and callable(live_admission) and type(lease_expiry_ns)is int)
  live_admission()
 if rng is None:rng=random.SystemRandom()
 fd=os.open(root/'resident.lock',os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW,0o600)
 try:
  s=os.fstat(fd);need(stat.S_ISREG(s.st_mode) and stat.S_IMODE(s.st_mode)==0o600 and s.st_uid==os.getuid());fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
  marker(root,'resident-reserved.json',{'scope':scope,'attempts':max_attempts,'seconds':max_seconds})
  start=clock.monotonic_ns();end=start+max_seconds*10**9;streak=0
  if lease_expiry_ns is not None:end=min(end,lease_expiry_ns)
  for i in range(1,max_attempts+1):
   now=clock.monotonic_ns()
   if now<start:return stopped(root,'CLOCK_HOLD')
   # Ensure at least 10-second connect budget before starting.
   if end-now<=10*10**9:return stopped(root,'LEASE_EXHAUSTED')
   try: guard()
   except Exception:return stopped(root,'DURABILITY_UNKNOWN')
   if end-clock.monotonic_ns()<=10*10**9:return stopped(root,'LEASE_EXHAUSTED')
   marker(root,f'attempt-{i:03d}-reserved.json',{'attempt':i,'state':'RESERVED_SUBMISSION_UNKNOWN'})
   feed=[None];progress=[0,None,False];connected_at=[None];timing={'writer_open_ns':0,'writer_observe_ns':0,'writer_close_ns':0}
   def record_timing(k,n):
    need(k in timing and type(n)is int and n>=0);timing[k]=max(timing[k],n)
   def mkfeed(ws):
    feed[0]=HeartbeatFeed(ws,T,clock,connected_at[0]);return feed[0]
   def healthy(n,deadline,new_segment):
    # Gap or new generation always resets streak; no cross-gap contribution.
    t=clock.monotonic_ns()
    if new_segment or progress[1] is None:
     progress[:]=[1,t,False]
    else:progress[0]+=1
    if progress[0]>=60 and t-progress[1]>=300*10**9:progress[2]=True
   bounded=SimpleNamespace(ROTATE_SECONDS=min(G.ROTATE_SECONDS,max(1,(end-now)//10**9-10)),RECV_TIMEOUT=G.RECV_TIMEOUT,shutdown_message=G.shutdown_message)
   def live_check():
    if live_admission is not None:live_admission()
    pre_connect();need(end-clock.monotonic_ns()>10*10**9)
   def checked_connect():
    ws=connector();connected_at[0]=clock.monotonic_ns()
    if connected_at[0]>=end:
     ws.shutdown();raise ValueError('LEASE_EXPIRED_AFTER_CONNECT')
    return ws
   z=core.run_core(G=bounded,T=T,connector=checked_connect,writer_factory=writer_factory,feed_factory=mkfeed,advance=G.C.advance,clock=clock,on_commit=healthy,pre_connect=live_check,absolute_end=end,on_local_timing=record_timing)
   detail=feed[0].detail if feed[0] else 'NONE'
   # Only existing whitelisted event names + bounded counts; no raw fields.
   marker(root,f'attempt-{i:03d}-terminal.json',{'attempt':i,'events':z['events'],'category':z['category'],'verified_101':z['verified_101'],'attempt_count':z['attempt_count'],'receive_detail':detail,'local_timing_max_ns':timing,'durable_contiguous_progress':progress[0],'healthy_reset':progress[2],'server_pings':feed[0].pings if feed[0] else 0,'server_pongs_received':feed[0].pongs if feed[0] else 0,'auto_pong_send_completed':feed[0].pings if feed[0] else 0,'raw_market_values_output':0,'economic_values_output':0})
   phase_proved=z['category'] in core.PHASE_TRANSIENT and z['verified_101'] is False and len(z['events'])==1 and z['events'][0]['stage'] in ('CONNECT_TCP','CONNECT_TLS_HANDSHAKE','HTTP_UPGRADE_READ')
   if z['category'] not in RETRY or z['would_exit']!=75 or not (z['verified_101'] or phase_proved) or z['attempt_count']!=1:return stopped(root,'PERMANENT_OR_UNKNOWN_HOLD')
   try:guard()
   except Exception:return stopped(root,'DURABILITY_UNKNOWN')
   # Reset only sustained witnessed progress, not successful TCP/HTTP or pings.
   if progress[2]:streak=0
   streak+=1
   if streak>=max_streak:return stopped(root,'FAILURE_STREAK_EXHAUSTED')
   if i>=max_attempts:return stopped(root,'ATTEMPT_BUDGET_EXHAUSTED')
   # 30,60,120,240,480, capped at600 + bounded jitter. Minimum 30s,
   # below Binance global 300/5min even with other independently budgeted feeds.
   base=min(600,30*2**(streak-1));delay=min(600,base+base*.2*rng.random())
   if clock.monotonic_ns()+int((delay+10)*1e9)>=end:return stopped(root,'LEASE_EXHAUSTED')
   clock.sleep(delay)
  return stopped(root,'ATTEMPT_BUDGET_EXHAUSTED')
 finally: os.close(fd)

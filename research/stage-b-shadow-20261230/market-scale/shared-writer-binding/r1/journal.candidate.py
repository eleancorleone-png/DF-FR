"""Local single-host shared observation + consumer commit journal.
No network connector, external effect, formal runtime family, or real execution.
"""
import os,sys,json,stat,sqlite3,hashlib,fcntl,importlib.util,time
from pathlib import Path
from contextlib import contextmanager
R=Path('/home/northstarlab/df-fr-shared-arrival-journal-20261229-private')
OLD=Path('/home/northstarlab/df-fr-binance-arrival-reference-20261229-private/capture.py')
OLD_SHA='4bcc7e9380e7a1b3fa449b90a4d2f8d774000da24961c69e3fe678cb2455d0b3'
APP_ID=0x4446524a;VERSION=1
SOURCE='wss://data-stream.binance.vision:443/ws/solusdt@kline_1m'
SCOPES=('SYNTHETIC_CONTROL','ARRIVAL_REFERENCE_LOCAL_SOURCE_ONLY')
MAX_STATE=512*1024;MAX_RECEIPT=256*1024
QUALITY=('received','unclosed','raw_cross_clock_fail','duplicate','conflict','gap','capacity','out_of_order','invalid','witness_missing','consumer_hold')
class JournalError(ValueError):pass
def need(ok,msg):
 if not ok:raise JournalError(msg)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def enc(x):return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def dec(x):return json.loads(x)
def check_path(path,exists=True):
 p=Path(path)
 need(p.is_absolute() and p.parent.is_dir() and not p.parent.is_symlink() and stat.S_IMODE(p.parent.stat().st_mode)==0o700,'PRIVATE_ROOT')
 need(p.parent.resolve().is_relative_to(R.resolve()),'WORKSPACE_BOUNDARY')
 if exists:need(p.is_file() and not p.is_symlink() and stat.S_IMODE(p.stat().st_mode)==0o600,'PRIVATE_DB')
 return p
def validator():
 need(sha(OLD)==OLD_SHA,'PARSER_PIN')
 s=importlib.util.spec_from_file_location('pinned_arrival_source',OLD);m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
 need(m.URL==SOURCE,'SOURCE_IDENTITY');return m.validate
def raw_connect(path,mode):
 p=check_path(path)
 db=sqlite3.connect(p.resolve().as_uri()+'?mode='+mode,uri=True,isolation_level=None,timeout=5)
 db.execute('PRAGMA foreign_keys=ON')
 if mode=='rw':db.execute('PRAGMA synchronous=FULL')
 return db
@contextmanager
def opened(path,mode='rw',*,source=None):
 db=raw_connect(path,mode)
 try:
  need(db.execute('PRAGMA application_id').fetchone()[0]==APP_ID and db.execute('PRAGMA user_version').fetchone()[0]==VERSION,'DB_IDENTITY')
  m=db.execute('SELECT scope,source,capacity FROM meta WHERE singleton=1').fetchone()
  need(m and m[0] in SCOPES and m[1]==bound_source(source) and type(m[2]) is int and 1<=m[2]<=100000,'DB_META')
  yield db
 finally:db.close()
def bound_source(source=None):
 # None resolves the legacy module setting at call time, not definition time.
 s=SOURCE if source is None else source
 need(type(s) is str and 0<len(s)<=1024,'SOURCE_BINDING')
 return s
def init(path,scope,capacity,*,source=None):
 os.umask(0o077);p=check_path(path,False)
 need(scope in SCOPES and type(capacity) is int and 1<=capacity<=100000,'INIT_SCOPE_OR_CAPACITY')
 source=bound_source(source)
 fd=os.open(p,os.O_CREAT|os.O_EXCL|os.O_RDWR|os.O_NOFOLLOW,0o600);os.close(fd)
 db=raw_connect(p,'rw')
 try:
  db.execute('PRAGMA journal_mode=DELETE');db.execute('BEGIN IMMEDIATE')
  db.execute(f'PRAGMA application_id={APP_ID}');db.execute(f'PRAGMA user_version={VERSION}')
  db.execute('CREATE TABLE meta(singleton INTEGER PRIMARY KEY CHECK(singleton=1),scope TEXT NOT NULL,source TEXT NOT NULL,capacity INTEGER NOT NULL)')
  db.execute('INSERT INTO meta VALUES(1,?,?,?)',(scope,source,capacity))
  db.execute("""CREATE TABLE sessions(generation INTEGER PRIMARY KEY,state TEXT NOT NULL CHECK(state IN ('ACTIVE','CLOSED','INTERRUPTED','HOLD')),connected_mono INTEGER NOT NULL,connected_wall INTEGER NOT NULL,lock_wall INTEGER NOT NULL,last_received_mono INTEGER NOT NULL)""")
  db.execute("""CREATE TABLE segments(segment INTEGER PRIMARY KEY AUTOINCREMENT,generation INTEGER NOT NULL REFERENCES sessions(generation),state TEXT NOT NULL CHECK(state IN ('ACTIVE','CLOSED','GAP','INTERRUPTED','HOLD')),last_index INTEGER NOT NULL CHECK(last_index>=0),consumer_state BLOB)""")
  db.execute("""CREATE TABLE observations(seq INTEGER PRIMARY KEY AUTOINCREMENT,open_ms INTEGER NOT NULL UNIQUE,event_ms INTEGER NOT NULL,generation INTEGER NOT NULL REFERENCES sessions(generation),segment INTEGER NOT NULL REFERENCES segments(segment),record_index INTEGER NOT NULL CHECK(record_index>=1),received_mono INTEGER NOT NULL,bar BLOB NOT NULL,envelope BLOB NOT NULL,receipt BLOB NOT NULL,witness_mono INTEGER,UNIQUE(segment,record_index))""")
  db.execute('CREATE TABLE quality(name TEXT PRIMARY KEY,n INTEGER NOT NULL CHECK(n>=0))')
  db.executemany('INSERT INTO quality VALUES(?,0)',((q,) for q in QUALITY))
  db.commit()
 finally:db.close()
def bump(db,q):
 need(q in QUALITY,'QUALITY_KEY');db.execute('UPDATE quality SET n=n+1 WHERE name=?',(q,))
def hold(db,g,counter=None):
 if counter:bump(db,counter)
 db.execute("UPDATE sessions SET state='HOLD' WHERE generation=? AND state='ACTIVE'",(g,))
 db.execute("UPDATE segments SET state='HOLD' WHERE generation=? AND state='ACTIVE'",(g,))
 db.commit()
class Writer:
 def __init__(self,path,connected_mono,connected_wall,lock_wall,*,source=None,validator_fn=None):
  os.umask(0o077);self.path=check_path(path);self.fd=None;self.generation=None
  need((source is None)==(validator_fn is None),'SOURCE_VALIDATOR_PAIR')
  self.source=bound_source(source)
  self.valid=validator() if validator_fn is None else validator_fn
  need(callable(self.valid),'SOURCE_VALIDATOR')
  need(all(type(x) is int for x in (connected_mono,connected_wall,lock_wall)),'SESSION_CLOCK')
  self.cn=connected_mono;self.cw=connected_wall;self.lw=lock_wall
 def __enter__(self):
  p=self.path.with_suffix(self.path.suffix+'.writerlock')
  try:
   self.fd=os.open(p,os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW,0o600)
   need(stat.S_IMODE(os.fstat(self.fd).st_mode)==0o600 and stat.S_ISREG(os.fstat(self.fd).st_mode),'WRITER_LOCK_FILE')
   try:fcntl.flock(self.fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
   except BlockingIOError:raise JournalError('WRITER_BUSY') from None
   with opened(self.path,source=self.source) as db:
    db.execute('BEGIN IMMEDIATE')
    # OS ownership released by process death; fence previous generation locally.
    # No timed takeover, never read or invent a missing witness.
    db.execute("UPDATE sessions SET state='INTERRUPTED' WHERE state='ACTIVE'")
    db.execute("UPDATE segments SET state='INTERRUPTED' WHERE state='ACTIVE'")
    self.generation=db.execute('SELECT COALESCE(MAX(generation),0)+1 FROM sessions').fetchone()[0]
    db.execute("INSERT INTO sessions VALUES(?,'ACTIVE',?,?,?,?)",(self.generation,self.cn,self.cw,self.lw,self.cn))
    db.commit()
   return self
  except Exception:
   if self.fd is not None:os.close(self.fd);self.fd=None
   raise
 def __exit__(self,et,ev,tb):
  try:
   if self.fd is not None and self.generation is not None:
    with opened(self.path,source=self.source) as db:
     db.execute('BEGIN IMMEDIATE')
     # Preserve HOLD and prior interrupted segments; only active generation closes.
     status='INTERRUPTED' if et else 'CLOSED'
     db.execute("UPDATE sessions SET state=? WHERE generation=? AND state='ACTIVE'",(status,self.generation))
     db.execute("UPDATE segments SET state=? WHERE generation=? AND state='ACTIVE'",(status,self.generation))
     db.commit()
  finally:
   if self.fd is not None:fcntl.flock(self.fd,fcntl.LOCK_UN);os.close(self.fd);self.fd=None
 def _active(self,db):
  need(self.fd is not None and self.generation is not None,'WRITER_NOT_OWNED')
  r=db.execute('SELECT state,last_received_mono FROM sessions WHERE generation=?',(self.generation,)).fetchone()
  need(r and r[0]=='ACTIVE','WRITER_GENERATION_NOT_ACTIVE');return r[1]
 def observe(self,wire,rx_wall,rx_mono,advance,hook=None):
  """Consume one program-received raw frame. Pure consumer receives only state+event.
     New unique closed observation, receipt and state commit atomically;
     post-commit witness persisted before returning. No market data in return.
  """
  g=self.generation;committed=False;seq=None;segment_started=False
  try:
   with opened(self.path,source=self.source) as db:
    db.execute('BEGIN IMMEDIATE');prior_mono=self._active(db);bump(db,'received')
    if type(rx_mono) is not int or rx_mono<=prior_mono:
     hold(db,g,'out_of_order');return {'status':'HOLD_LOCAL_MONOTONIC_ORDER','consumer_called':False}
    prev=db.execute('SELECT witness_mono FROM observations WHERE generation=? ORDER BY seq DESC LIMIT 1',(g,)).fetchone()
    if prev is not None and (prev[0] is None or rx_mono<=prev[0]):
     hold(db,g,'witness_missing');return {'status':'HOLD_PRIOR_COMMIT_WITNESS','consumer_called':False}
    db.execute('UPDATE sessions SET last_received_mono=? WHERE generation=?',(rx_mono,g))
    try:row,raw=self.valid(wire,rx_wall,rx_mono,self.cw,self.cn,1,self.lw)
    except Exception:
     hold(db,g,'invalid');return {'status':'HOLD_SOURCE_CONTRACT','consumer_called':False}
    if not raw:bump(db,'raw_cross_clock_fail')
    if row is None:
     bump(db,'unclosed');db.commit();return {'status':'UNCLOSED_NOT_STORED','consumer_called':False}
    k=row['payload']['k'];bar=enc(k);label=row['open_ms'];event=row['event_ms']
    old=db.execute('SELECT bar FROM observations WHERE open_ms=?',(label,)).fetchone()
    if old is not None:
     if old[0]!=bar:
      hold(db,g,'conflict');return {'status':'HOLD_SOURCE_LABEL_CONFLICT','consumer_called':False}
     bump(db,'duplicate');db.commit();return {'status':'REPLAY_NO_RECOMPUTE','consumer_called':False}
    latest=db.execute('SELECT open_ms,event_ms,generation,segment,record_index FROM observations ORDER BY seq DESC LIMIT 1').fetchone()
    if latest is not None and (label<=latest[0] or event<=latest[1]):
     hold(db,g,'out_of_order');return {'status':'HOLD_SOURCE_ORDER','consumer_called':False}
    n=db.execute('SELECT COUNT(*) FROM observations').fetchone()[0]
    cap=db.execute('SELECT capacity FROM meta').fetchone()[0]
    if n>=cap:
     hold(db,g,'capacity');return {'status':'HOLD_CAPACITY_NO_PRUNE','consumer_called':False}
    gap=latest is not None and label!=latest[0]+60000
    if gap:bump(db,'gap')
    # Never carry reference returns, warmup, targets or monotonic assumptions
    # across reconnect/process epoch OR missing source label.
    if latest is None or latest[2]!=g or gap:
     if latest is not None and latest[2]==g:
      db.execute("UPDATE segments SET state='GAP' WHERE segment=? AND state='ACTIVE'",(latest[3],))
     cur=db.execute("INSERT INTO segments(generation,state,last_index,consumer_state) VALUES(?,'ACTIVE',0,NULL)",(g,))
     segment=cur.lastrowid;idx=1;state=None;segment_started=True
    else:
     segment=latest[3];idx=latest[4]+1
     st=db.execute('SELECT last_index,state,consumer_state FROM segments WHERE segment=? AND generation=?',(segment,g)).fetchone()
     need(st and st[0]==idx-1 and st[1]=='ACTIVE' and st[2] is not None,'SEGMENT_STATE')
     state=dec(st[2])
    row['record_index']=idx
    ev={'session_id':f'GEN-{g}-SEG-{segment}','record_index':idx,'received_mono_ns':rx_mono,'open_ms':label,'event_ms':event,'open':k['o'],'close':k['c']}
    try:
     result=advance(state,ev)
     need(type(result) is dict and set(result)=={'state','receipt'} and type(result['state']) is dict and type(result['receipt']) is dict,'CONSUMER_RESULT')
     stbytes=enc(result['state']);rbytes=enc(result['receipt'])
     need(len(stbytes)<=MAX_STATE and len(rbytes)<=MAX_RECEIPT,'CONSUMER_CAPACITY')
    except Exception:raise JournalError('CONSUMER_ADVANCE_HOLD') from None
    cur=db.execute('INSERT INTO observations(open_ms,event_ms,generation,segment,record_index,received_mono,bar,envelope,receipt,witness_mono) VALUES(?,?,?,?,?,?,?,?,?,NULL)',(label,event,g,segment,idx,rx_mono,bar,enc(row),rbytes))
    seq=cur.lastrowid
    db.execute('UPDATE segments SET last_index=?,consumer_state=? WHERE segment=?',(idx,stbytes,segment))
    if hook:hook('before_commit')
    db.commit();committed=True
   if hook:hook('after_commit')
   # Witness proves the atomic commit was complete at this local monotonic
   # time; its own durable record is required before returning to recv.
   w=time.monotonic_ns();need(type(rx_mono) is int and w>rx_mono,'WITNESS_CLOCK')
   with opened(self.path,source=self.source) as db:
    db.execute('BEGIN IMMEDIATE');self._active(db)
    need(db.execute('UPDATE observations SET witness_mono=? WHERE seq=? AND generation=? AND witness_mono IS NULL',(w,seq,g)).rowcount==1,'WITNESS_CONFLICT')
    if hook:hook('before_witness_commit')
    db.commit()
   return {'status':'COMMITTED_SHARED_OBSERVATION_AND_CONSUMER','consumer_called':True,'segment_started':segment_started,'witness_persisted':True}
  except Exception:
   # No re-execution or future-read decision fabrication. For non-abrupt
   # failure, rollback occurs on db.close; fence this generation separately.
   with opened(self.path,source=self.source) as db:
    db.execute('BEGIN IMMEDIATE')
    if db.execute("SELECT state FROM sessions WHERE generation=?",(g,)).fetchone()==('ACTIVE',):
     hold(db,g,'witness_missing' if committed else 'consumer_hold')
    else:db.commit()
   return {'status':'HOLD_COMMITTED_WITNESS_UNKNOWN' if committed else 'HOLD_UNCOMMITTED_ATOMIC_ROLLBACK','consumer_called':'UNKNOWN'}
def status(path,*,source=None):
 with opened(path,'ro',source=source) as db:
  db.execute('BEGIN')
  m=db.execute('SELECT scope,capacity FROM meta').fetchone();q=dict(db.execute('SELECT name,n FROM quality'))
  n,w=db.execute('SELECT COUNT(*),COUNT(witness_mono) FROM observations').fetchone()
  out={'status':'PRIVATE_JOURNAL_TECHNICAL_ONLY','scope':m[0],'capacity_rows':m[1],'closed_unique_records':n,'committed_consumer_receipts':n,'persisted_commit_witnesses':w,
   'segments':db.execute('SELECT COUNT(*) FROM segments').fetchone()[0],
   'interrupted_segments':db.execute("SELECT COUNT(*) FROM segments WHERE state='INTERRUPTED'").fetchone()[0],
   'gap_segments':db.execute("SELECT COUNT(*) FROM segments WHERE state='GAP'").fetchone()[0],
   'hold_segments':db.execute("SELECT COUNT(*) FROM segments WHERE state='HOLD'").fetchone()[0],
   'sessions':db.execute('SELECT COUNT(*) FROM sessions').fetchone()[0],'active_sessions':db.execute("SELECT COUNT(*) FROM sessions WHERE state='ACTIVE'").fetchone()[0],
   'quality_counts':q,'sqlite_integrity_pass':db.execute('PRAGMA quick_check').fetchall()==[('ok',)] and not db.execute('PRAGMA foreign_key_check').fetchall(),
   'absolute_cross_clock_qualification':'HOLD','source_delay_qualification':'UNKNOWN','market_requests':0,'real_orders':0,'virtual_fills':0,'raw_market_values_output':0,'economic_values_output':0,'derived_economic_hashes_output':0}
  return out

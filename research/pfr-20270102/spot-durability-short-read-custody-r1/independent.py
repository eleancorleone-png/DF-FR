from pathlib import Path
import sqlite3,time,sys,hashlib,tempfile,threading,contextlib
h=Path.home(); src=h/'df-fr-spot-short-read-custody-20270102-source-only-r1'
assert hashlib.sha256((src/'snapshot.py').read_bytes()).hexdigest()=='fe218c81fcdb98c34e05fb28b7e516c0070ff99c2643a14b3b07322fd78dbdbb'
sys.path.insert(0,str(src))
from snapshot import snapshot_rows,active_metadata
checks=0
def ck(x):
 global checks
 assert x
 checks+=1
with tempfile.TemporaryDirectory(prefix='df-fr-independent-snapshot-',dir=h) as td:
 p=Path(td)/'test.sqlite'
 with contextlib.closing(sqlite3.connect(p,timeout=5,isolation_level=None)) as w:
  ck(w.execute('pragma journal_mode=DELETE').fetchone()==('delete',))
  w.execute('pragma synchronous=FULL');ck(w.execute('pragma synchronous').fetchone()==(2,))
  w.execute('create table observations(seq integer,open_ms int,event_ms int,generation int,segment int,record_index int,received_mono int,bar blob,envelope blob,receipt blob,witness_mono int)')
  w.execute('create table sessions(generation integer,state text)');w.execute('create table segments(generation integer,segment integer,state text)')
  w.execute("insert into sessions values(4,'ACTIVE')");w.execute("insert into segments values(4,5,'ACTIVE')")
  w.executemany('insert into observations values(?,?,?,?,?,?,?,?,?,?,?)',[(i+100,i*60000,i*60000+500,4,5,i,i*1000,b'fixture-only',b'env',b'receipt',i*1000+10) for i in range(1,111)])
 ck(active_metadata(p)==((4,5),))
 s=snapshot_rows(p,4,5,1,110,110)
 ck(len(s)==110 and type(s) is tuple and all(type(x) is tuple for x in s))
 ck([x[5] for x in s]==list(range(1,111)))
 result=[]
 def writer():
  t=time.monotonic()
  try:
   with contextlib.closing(sqlite3.connect(p,timeout=5,isolation_level=None)) as q:
    q.execute('pragma synchronous=FULL');q.execute('begin immediate')
    q.execute('insert into observations values(?,?,?,?,?,?,?,?,?,?,?)',(211,6660000,6660500,4,5,111,111000,b'appended',b'env',b'proof',111010));q.commit()
   result.append(('ok',time.monotonic()-t))
  except sqlite3.Error as e:result.append((type(e).__name__,time.monotonic()-t))
 t=threading.Thread(target=writer);t.start();time.sleep(6);t.join(timeout=1)
 ck(not t.is_alive() and len(result)==1 and result[0][0]=='ok' and result[0][1]<5)
 ck(snapshot_rows(p,4,5,1,110,110)==s)
 with contextlib.closing(sqlite3.connect(p,timeout=5,isolation_level=None)) as w:
  w.execute('update observations set receipt=? where seq=?',(b'tampered',101))
  ck(snapshot_rows(p,4,5,1,110,110)!=s and s[0][9]==b'receipt')
  w.execute('BEGIN EXCLUSIVE')
  started=time.monotonic()
  try:snapshot_rows(p,4,5,1,110,110);raise AssertionError('BUSY_NOT_REFUSED')
  except sqlite3.OperationalError as e:ck(e.sqlite_errorcode==5 and time.monotonic()-started<1.5)
  finally:w.rollback()
  w.execute("update sessions set state='CLOSED'")
 ck(active_metadata(p)==())
 for a in [(4,5,1,242,242),(4,5,1,2,1),(4,99,1,1,1)]:
  try:snapshot_rows(p,*a);raise AssertionError('BAD_ACCEPT')
  except ValueError:ck(True)
 print({'checks':checks,'writer_latency_s':round(result[0][1],4),'synthetic_only':True,'snapshot_hold_during_replay':False})

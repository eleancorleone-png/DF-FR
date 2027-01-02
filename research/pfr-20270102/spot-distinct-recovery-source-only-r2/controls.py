import sqlite3,tempfile,sys,time,json
from pathlib import Path
import stage_driver as core
import preflight as p
class G:
 ROTATE_SECONDS=30;RECV_TIMEOUT=1
 @staticmethod
 def shutdown_message(w):return False
class T:
 @staticmethod
 def cls(e):return type(e).__name__
class WS:
 connected=True;sock=object();close_frame_observed=False
 def getstatus(self):return 101
 def shutdown(self):self.connected=False
class Feed:
 def recv(self,timeout):return 'synthetic'
class Writer:
 def __init__(self,db):self.db=db
 def __enter__(self):return self
 def write(self):
  c=sqlite3.connect(self.db,timeout=.15)
  try:c.execute('UPDATE sample SET n=n+1');c.commit()
  finally:c.close()
 def observe(self,*args):self.write()
 def __exit__(self,*args):self.write()
with tempfile.TemporaryDirectory() as z:
 db=Path(z)/'fixture.sqlite'
 c=sqlite3.connect(db);c.execute('PRAGMA journal_mode=DELETE');c.execute('PRAGMA synchronous=FULL');c.execute('CREATE TABLE sample(n INTEGER)');c.execute('INSERT INTO sample VALUES(1)');c.commit()
 c.execute('BEGIN');c.execute('SELECT n FROM sample').fetchone()
 out=core.run_synthetic(G=G,T=T,connector=WS,writer_factory=lambda *_:Writer(db),feed_factory=lambda _:Feed(),advance=None,clock=time,scope='SOURCE_ONLY_SYNTHETIC',max_reads=1)
 assert out['attempt_count']==1 and out['would_exit']==78 and out['category']=='DURABILITY_UNKNOWN'
 assert out['events']==[{'stage':'LOCAL_PERSISTENCE','category':'DURABILITY_UNKNOWN','exception_class':'SQLiteBusy'},{'stage':'LOCAL_WRITER_CLOSE','category':'DURABILITY_UNKNOWN','exception_class':'SQLiteBusy'}]
 assert c.execute('SELECT n FROM sample').fetchone()==(1,)
 c.rollback();c.close()
 for exc in (sqlite3.OperationalError('synthetic-secret'),PermissionError('synthetic-secret')):
  assert 'synthetic-secret' not in core.safe_class(T,exc)
 m={'integrity':True,'observations':1240,'witnessed':1240,'sessions':{'CLOSED':7,'ACTIVE':1},'segments':{'CLOSED':7,'ACTIVE':1},'active_observations':7,'quality':{k:0 for k in p.QUALITY}}
 assert p.validate_frozen_old(m)=='FAILED_PRESERVED_UNCLEAN_TERMINAL'
 for k,v in [('witnessed',1239),('sessions',{'CLOSED':8}),('integrity',False),('active_observations',6)]:
  try:p.validate_frozen_old(dict(m,**{k:v}))
  except ValueError:pass
  else:raise AssertionError(k)
print('synthetic controls PASS: busy persistence/close, single attempt, immutable original, safe class, incomplete terminal, four predecessor refusals')

import wrapper as w
from types import SimpleNamespace
class GoodWriter:
 def __enter__(self):return self
 def __exit__(self,*args):events['closed']+=1
 def observe(self,*args):
  events['observed']+=1
  return {'status':'COMMITTED_SHARED_OBSERVATION_AND_CONSUMER','witness_persisted':True}
def connect():
 events['connected']+=1;return WS()
def prepare():events['prepared']+=1
with tempfile.TemporaryDirectory() as z:
 root=Path(z);events=dict(connected=0,prepared=0,closed=0,observed=0)
 g=SimpleNamespace(RECV_TIMEOUT=1,shutdown_message=lambda x:False,C=SimpleNamespace(advance=None))
 assert w.execute_once(root,core,g,T,connect,lambda *_:GoodWriter(),lambda _:Feed(),time,prepare,synthetic=True)==0
 assert events==dict(connected=1,prepared=1,closed=1,observed=300)
 assert json.loads((root/'terminal.private.json').read_text())['scope']=='SYNTHETIC_ONLY'
 assert json.loads((root/'first60-witnessed.private.json').read_text())['count']==60
 try:w.execute_once(root,core,g,T,connect,lambda *_:GoodWriter(),lambda _:Feed(),time,prepare,synthetic=True)
 except FileExistsError:pass
 else:raise AssertionError('duplicate')
 assert events==dict(connected=1,prepared=1,closed=1,observed=300)
 assert w.main()==78
print('actual-shaped synthetic wrapper PASS: 300 witnessed rows, one preparation/connect/close, duplicate refusal, source-only launch denied')

with tempfile.TemporaryDirectory() as z:
 root=Path(z)
 def fail_prepare():raise OSError('synthetic-extra-sensitive')
 calls=events['connected']
 assert w.execute_once(root,core,g,T,connect,lambda *_:GoodWriter(),lambda _:Feed(),time,fail_prepare,synthetic=True)==78
 terminal=json.loads((root/'terminal.private.json').read_text())
 assert terminal['attempt_count']==0 and events['connected']==calls and 'synthetic-extra-sensitive' not in str(terminal)
print('preparation failure durable terminal PASS without connection')

import os
with tempfile.TemporaryDirectory() as z:
 root=Path(z);authp=root/'auth'
 w.write_once(root,'auth',{'scope':'synthetic'})
 bound=w.bound_record(authp);w.same_bound(authp,bound)
 os.chmod(authp,0o600);authp.write_text('{"scope":"changed"}')
 try:w.same_bound(authp,bound)
 except ValueError:pass
 else:raise AssertionError('changed auth accepted')
 root2=root/'lock-fixture';root2.mkdir();anc=root2/'ancestor';old=root2/'old';anc.mkdir();old.mkdir()
 A,O=p.ANCESTOR,p.OLD;p.ANCESTOR,p.OLD=anc,old
 try:
  for r in (anc,old):
   for n in ('source-service.lock','live.sqlite.writerlock'):
    fd=os.open(r/n,os.O_CREAT|os.O_RDWR,0o600);os.close(fd)
  fds=w.lock_old()
  try:
   w.verify_old_locks(fds)
   try:w.lock_old()
   except BlockingIOError:pass
   else:raise AssertionError('duplicate old lock')
   (old/'source-service.lock').rename(old/'replaced.lock')
   fd=os.open(old/'source-service.lock',os.O_CREAT|os.O_RDWR,0o600);os.close(fd)
   try:w.verify_old_locks(fds)
   except ValueError:pass
   else:raise AssertionError('replaced old lock accepted')
  finally:
   for fd in fds:os.close(fd)
 finally:p.ANCESTOR,p.OLD=A,O
with tempfile.TemporaryDirectory() as z:
 root=Path(z);calls=events['connected']
 def refuse():raise ValueError('preconnection-expired')
 assert w.execute_once(root,core,g,T,connect,lambda *_:GoodWriter(),lambda _:Feed(),time,prepare,synthetic=True,pre_connect=refuse)==78
 terminal=json.loads((root/'terminal.private.json').read_text())
 assert terminal['attempt_count']==0 and events['connected']==calls and terminal['category']=='LOCAL_PREPARATION'
print('R2 authority bytes change, four cooperative locks/duplicate/replacement, preconnect zero-attempt refusal PASS')

import tempfile,sys,json,hashlib,types
from pathlib import Path
root=Path.home()/"df-fr-spot-distinct-recovery-20270102-source-only-r2"
sys.path.insert(0,str(root))
import wrapper as w, preflight as p, stage_driver as core
checks=[]
def check(name, v):
 assert v,name
 checks.append(name)
class Cl:
 def __init__(self):self.ns=0
 def monotonic_ns(self):return self.ns
 def time_ns(self):return 1_000_000_000_000+self.ns
class T:
 @staticmethod
 def cls(e):return type(e).__name__
class WS:
 connected=True;sock=object();close_frame_observed=False
 def getstatus(self):return 101
 def shutdown(self):self.connected=False;events['shutdown']+=1
class Feed:
 def recv(self,timeout):
  events['timeouts'].append(timeout);clock.ns+=step*10**9
  return 'synthetic'
class Writer:
 def __enter__(self):events['open']+=1;return self
 def __exit__(self,*a):events['close']+=1
 def observe(self,*a):
  events['observe']+=1
  return {'status':'COMMITTED_SHARED_OBSERVATION_AND_CONSUMER','witness_persisted':True}
def connect():
 events['connect']+=1;return WS()
def prepare():events['prepare']+=1
g=types.SimpleNamespace(RECV_TIMEOUT=60,shutdown_message=lambda x:False,C=types.SimpleNamespace(advance=None))
for tag,step,count in [('row-bound',1,300),('time-bound',100,180)]:
 with tempfile.TemporaryDirectory() as t:
  z=Path(t);clock=Cl();events={x:0 for x in ('open','close','observe','connect','prepare','shutdown')};events['timeouts']=[]
  observed=w.execute_once(z,core,g,T,connect,lambda *_:Writer(),lambda _:Feed(),clock,prepare,synthetic=True)
  check(tag+'-closed',observed==0 and events['open']==events['close']==events['connect']==events['shutdown']==events['prepare']==1)
  check(tag+'-count',events['observe']==count)
  check(tag+'-receipt',json.loads((z/'terminal.private.json').read_text())['attempt_count']==1)
  before=events.copy()
  try:w.execute_once(z,core,g,T,connect,lambda *_:Writer(),lambda _:Feed(),clock,prepare,synthetic=True)
  except FileExistsError:pass
  else:raise AssertionError('duplicate accepted')
  check(tag+'-repeat-denied',events==before)
check('source-only-denied',w.main()==78)
meta={'integrity':True,'observations':1240,'witnessed':1240,'sessions':{'CLOSED':7,'ACTIVE':1},'segments':{'CLOSED':7,'ACTIVE':1},'active_observations':7,'quality':{k:0 for k in p.QUALITY}}
d={k:'a'*64 for k in ('old_marker_sha','reviewed_core_sha','reviewed_wrapper_sha','reviewed_unit_sha','source_route_sha')}
d.update(standalone_review_sha='a'*64,standalone_review_mono_ns=98,old_db_identity=[1,2],old_db_stat=[1,2,123,456],old_metadata=meta,old_unit=p.OLD_UNIT,new_namespace=str(p.PROPOSED_NEW),new_unit=p.NEW_UNIT,boot_id='synthetic',duplicate_source_writers_clear=True)
a=dict(d,scope=p.SCOPE,expires_mono_ns=100)
check('authority-valid',p.validate_reviewed_authority(a,d,99)=='FAILED_PRESERVED_UNCLEAN_TERMINAL')
for n,obs,tm in [('expired',d,100),('boot-mismatch',dict(d,boot_id='different'),99),('inode-mismatch',dict(d,old_db_identity=[1,3]),99),('writer-active',dict(d,duplicate_source_writers_clear=False),99)]:
 try:p.validate_reviewed_authority(a,obs,tm)
 except ValueError:checks.append(n+'-denied')
 else:raise AssertionError(n)
import os,fcntl
for step,expect,ready in [(1000,18,False),(60,300,True)]:
 with tempfile.TemporaryDirectory() as t:
  z=Path(t);clock=Cl();events={x:0 for x in ('open','close','observe','connect','prepare','shutdown')};events['timeouts']=[]
  class VerifiedWriter(Writer):
   def observe(self,*a):
    if events['observe']==60:
     check('first60-before61',json.loads((z/'first60-witnessed.private.json').read_text())['count']==60)
    return super().observe(*a)
  check('time-scope-'+str(step),w.execute_once(z,core,g,T,connect,lambda *_:VerifiedWriter(),lambda _:Feed(),clock,prepare,synthetic=True)==0 and events['observe']==expect and (z/'first60-witnessed.private.json').exists()==ready)
  if ready:
   rr=json.loads((z/'first60-witnessed.private.json').read_text());check('readiness-lease',rr['lease_end_mono_ns']==18060*10**9 and rr['raw_market_values_output']==0 and rr['economic_values_output']==0)
with tempfile.TemporaryDirectory() as t:
 z=Path(t);clock=Cl();events={x:0 for x in ('open','close','observe','connect','prepare','shutdown')};events['timeouts']=[]
 def deny():raise ValueError('private-synthetic')
 check('preconnect-absent',w.execute_once(z,core,g,T,connect,lambda *_:Writer(),lambda _:Feed(),clock,prepare,synthetic=True,pre_connect=deny)==78 and events['connect']==0)
 rc=json.loads((z/'terminal.private.json').read_text())
 check('preconnect-zero-attempt',rc['attempt_count']==0 and 'private-synthetic' not in str(rc))
with tempfile.TemporaryDirectory() as t:
 z=Path(t); os.chmod(z,0o700);f=z/'authority'
 w.write_once(z,'authority',{'scope':'synthetic'});ar=w.bound_record(f)
 check('exact-authority-bytes',ar[3]==hashlib.sha256(f.read_bytes()).hexdigest())
 move=z/'different';w.write_once(z,'different',{'scope':'synthetic'});os.replace(move,f)
 try:w.same_bound(f,ar)
 except ValueError:checks.append('same-bytes-inode-replacement-refused')
 else:raise AssertionError('incorrect auth identity')
 f.write_text('{"a":1,"a":2}')
 try:w.bound_record(f)
 except ValueError:checks.append('duplicate-json-rejected')
 else:raise AssertionError('duplicate keys')
 original=(p.ANCESTOR,p.OLD);p.ANCESTOR=z/'ancestor';p.OLD=z/'old'
 try:
  for r in (p.ANCESTOR,p.OLD):
   r.mkdir()
   for n in ('source-service.lock','live.sqlite.writerlock'):
    fd=os.open(r/n,os.O_CREAT|os.O_EXCL|os.O_RDWR,0o600);os.close(fd)
  fds=w.lock_old()
  try:
   w.verify_old_locks(fds);check('four-locks',len(fds)==4)
   fd=os.open(p.ANCESTOR/'source-service.lock',os.O_RDWR)
   try:
    try:fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
    except BlockingIOError:checks.append('ancestor-held')
    else:raise AssertionError('ancestor not held')
   finally:os.close(fd)
  finally:
   for fd in fds:os.close(fd)
 finally:p.ANCESTOR,p.OLD=original
q={'scope':'INDEPENDENT_STANDALONE_WRITER_CENSUS','boot_id':'synthetic','source_route_sha':'a'*64,'reviewed_mono_ns':0,'known_non_systemd_same_route_writers_absent':True,'limit':'KNOWN_COOPERATIVE_WRITERS_ONLY_NOT_ARBITRARY_EXTERNAL_SCHEDULERS'}
check('census-fresh',w.standalone_review((q,),300*10**9,'synthetic','a'*64)==0)
for name,qq,now in [('stale',q,300*10**9+1),('future',dict(q,reviewed_mono_ns=1),0),('unknown-writer',dict(q,known_non_systemd_same_route_writers_absent=False),0)]:
 try:w.standalone_review((qq,),now,'synthetic','a'*64)
 except ValueError:checks.append('census-'+name+'-refused')
 else:raise AssertionError(name)
print(json.dumps({'scope':'SYNTHETIC_ONLY_R2','checks':checks,'count':len(checks),'bound_rows':300,'bound_seconds':18060,'raw':0,'network':0},sort_keys=True))

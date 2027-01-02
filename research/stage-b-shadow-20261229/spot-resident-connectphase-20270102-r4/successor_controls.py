import os,tempfile,copy
from pathlib import Path
import admission as A
w=A.prior_module();p=w.P
assert A.main()==78 and A.sha(A.HTTP_DEP)==A.core.HTTP_PIN
def refuse(f):
 try:f()
 except (ValueError,BlockingIOError,FileExistsError):return
 raise AssertionError('false accept')
m={'integrity':True,'observations':2,'witnessed':2,'sessions':{'INTERRUPTED':1},'segments':{'INTERRUPTED':1},'active_observations':0,'quality':dict.fromkeys(A.QUALITY_NAMES,0)}
r={n:{} for n in A.R3_MARKERS}
r['resident-reserved.json']={'scope':'INDEPENDENTLY_ADMITTED_REFERENCE_ONLY','attempts':24,'seconds':86400}
r['resident-terminal.json']={'reason':'PERMANENT_OR_UNKNOWN_HOLD','raw_market_values_output':0,'economic_values_output':0}
r['predecessors-preserved.private.json']={'status':'UNCHANGED_METADATA_AND_IDENTITIES','one_shot_sealed':True,'old_active_terminal':'PRESERVED_UNCLEAN'}
for i in (1,2):r[f'attempt-{i:03d}-reserved.json']={'attempt':i,'state':'RESERVED_SUBMISSION_UNKNOWN'}
r['attempt-001-terminal.json']={'attempt':1,'attempt_count':1,'verified_101':True,'category':'TRANSPORT_TIMEOUT','events':[{'stage':'ESTABLISHED_RECEIVE','category':'TRANSPORT_TIMEOUT','exception_class':'WebSocketTimeoutException'}],'durable_contiguous_progress':2,'receive_detail':'HEARTBEAT_STALE','server_pings':4,'server_pongs':0,'raw_market_values_output':0,'economic_values_output':0}
r['attempt-002-terminal.json']={'attempt':2,'attempt_count':1,'verified_101':False,'category':'UNKNOWN_TRANSPORT','events':[{'stage':'CONNECT_ESTABLISHMENT','category':'UNKNOWN_TRANSPORT','exception_class':'TimeoutError'}],'durable_contiguous_progress':0,'raw_market_values_output':0,'economic_values_output':0}
A.pure_r3(m,r)
for k,v in [('witnessed',1),('observations',3),('segments',{'CLOSED':1}),('active_observations',1)]:
 refuse(lambda:A.pure_r3(dict(m,**{k:v}),r))
bad=copy.deepcopy(r);bad['attempt-002-terminal.json']['verified_101']=True;refuse(lambda:A.pure_r3(m,bad))
with tempfile.TemporaryDirectory() as tmp:
 root=Path(tmp);old=(p.ANCESTOR,p.OLD,A.ONE,A.R3)
 try:
  p.ANCESTOR,p.OLD,A.ONE,A.R3=(root/'anc',root/'old',root/'once',root/'r3')
  for d in (p.ANCESTOR,p.OLD,A.ONE,A.R3):
   d.mkdir()
   for n in (A.R3_LOCKS if d==A.R3 else ('source-service.lock','live.sqlite.writerlock')):
    fd=os.open(d/n,os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW,0o600);os.close(fd)
  fds=A.acquire_locks(w)
  try:
   assert len(fds)==9;A.verify_locks(w,fds);refuse(lambda:A.acquire_locks(w))
   q=A.R3/'resident.lock';q.rename(A.R3/'replaced.fixture');fd=os.open(q,os.O_CREAT|os.O_RDWR,0o600);os.close(fd)
   refuse(lambda:A.verify_locks(w,fds))
  finally:
   for fd in fds:os.close(fd)
 finally:p.ANCESTOR,p.OLD,A.ONE,A.R3=old
print("PASS stopped R3 2/2 predicate, complete old nine-lock guard, exact HTTP pin and source-only gate; actual requests=0")

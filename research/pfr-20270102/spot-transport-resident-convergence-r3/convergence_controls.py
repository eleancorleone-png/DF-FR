import os, tempfile, sqlite3
from pathlib import Path
from types import SimpleNamespace
import admission as A
w=A.prior_module()
def refuse(fn):
 try:fn()
 except (ValueError,FileExistsError,BlockingIOError):return
 raise AssertionError('refusal missing')
# Unrelated historic PID must never block; only current known unit state.
real=A.subprocess.run
try:
 A.subprocess.run=lambda *a,**k:SimpleNamespace(returncode=0,stdout='legacy-spot.service loaded failed failed\n')
 assert A.other_units_clear(w) is True
 # No source-level historic PID test exists in current guard.
 import inspect
 assert '/proc/367' not in inspect.getsource(A.other_units_clear)
 A.subprocess.run=lambda *a,**k:SimpleNamespace(returncode=0,stdout='df-fr-prior-spot.service loaded active running\n')
 refuse(lambda:A.other_units_clear(w))
 A.subprocess.run=lambda *a,**k:SimpleNamespace(returncode=0,stdout=A.UNIT+' loaded active running\n')
 assert A.other_units_clear(w)
finally:A.subprocess.run=real
with tempfile.TemporaryDirectory() as tmp:
 root=Path(tmp);old=(w.P.OLD,A.ONE);w.P.OLD=root/'old';A.ONE=root/'one'
 try:
  for d in (w.P.OLD,A.ONE):
   d.mkdir(mode=0o700)
   p=d/'live.sqlite';p.write_bytes(b'SYNTHETIC_ONLY');p.chmod(0o600)
  w.write_once(w.P.OLD,'permanent-hold.json',{'scope':'synthetic'})
  meta=[w.bound_record(w.P.OLD/'permanent-hold.json')[3],None,None,A.private_db_stat(w.P.OLD/'live.sqlite')]
  once={'db_stat':A.private_db_stat(A.ONE/'live.sqlite')}
  for name,k in (('one-shot-consumed.private.json','consumed_sha'),('terminal.private.json','terminal_sha'),('predecessor-preservation.private.json','preservation_sha'),('new-db-identity.private.json','identity_sha'),('one-shot-authorized.private.json','authorization_sha')):
   w.write_once(A.ONE,name,{'scope':'synthetic'});once[k]=w.bound_record(A.ONE/name)[3]
  assert A.lightweight_predecessor(w,meta,once)
  f=A.ONE/'live.sqlite';f.write_bytes(b'CHANGED');refuse(lambda:A.lightweight_predecessor(w,meta,once))
 finally:w.P.OLD,A.ONE=old
# Narrow metadata queries cannot return freeform names; wrong extra names refuse.
with tempfile.TemporaryDirectory() as tmp:
 db=Path(tmp)/'fixture.sqlite';q=sqlite3.connect(db)
 q.executescript("CREATE TABLE sessions(state);CREATE TABLE segments(segment,state);CREATE TABLE observations(segment,witness_mono,received_mono);CREATE TABLE quality(name,n);INSERT INTO sessions VALUES('CLOSED');INSERT INTO segments VALUES(1,'CLOSED');INSERT INTO observations VALUES(1,3,2);")
 q.executemany('INSERT INTO quality VALUES(?,0)',((k,) for k in A.QUALITY_NAMES));q.commit()
 assert A.bounded_metadata(db)['witnessed']==1
 q.execute('INSERT INTO quality VALUES(?,0)',('UNEXPECTED',));q.commit();refuse(lambda:A.bounded_metadata(db));q.close()
print("PASS current-unit/stale PID, immutable stat/marker gate and narrow metadata projection; actual network=0")

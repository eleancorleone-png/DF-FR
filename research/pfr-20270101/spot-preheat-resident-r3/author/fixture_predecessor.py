"""Synthetic test predecessor, never used by production. No actual source reads."""
from pathlib import Path
import os,shutil,json,sqlite3,fcntl,stat,hashlib
ROOT=Path(__file__).resolve().parent
def bind_synthetic_predecessor(c):
 source=c.LONG_CODE.parent/'resident-load'
 d=ROOT/'synthetic-predecessor-proof'
 prior=d/'prior'
 os.umask(0o077)
 if not d.exists():
  d.mkdir(mode=0o700);prior.mkdir(mode=0o700)
  assert source.name=='resident-load' and source.is_dir()
  for f in ('run-technical.json','batch-prelock.private.json','run-authorized.json','run-attempt.json'):
   shutil.copy2(source/f,prior/f)
  z=c.private(prior/'run-technical.json')
  count=0;checks=0
  def released(path):
   fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW)
   try:fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB);fcntl.flock(fd,fcntl.LOCK_UN)
   finally:os.close(fd)
  for i in range(30):
   p=source/('lane-%03d'%i)/'live.sqlite'
   with sqlite3.connect(p.as_uri()+'?mode=ro',uri=True) as q:
    n,w=q.execute('SELECT count(*),count(witness_mono) FROM observations').fetchone()
    assert n==w==30 and q.execute("SELECT count(*) FROM sessions WHERE state='ACTIVE'").fetchone()==(0,)
    assert q.execute('PRAGMA quick_check').fetchall()==[('ok',)]
    count+=w;checks+=3
   released(p.with_suffix('.sqlite.writerlock'));checks+=1
  fences=list((source/'source-fences').glob('*.lock'));assert len(fences)==30
  for f in fences:released(f);checks+=1
  assert z['closed_unique']==z['durable_witnesses']==count==900
  cold={'schema':'PFR_PREDECESSOR_COLD_READBACK_V1','status':'PASS_INDEPENDENT_PREDECESSOR_READBACK','predecessor_code_sha256':c.LONG_CODE_PIN,'terminal_sha256':c.sha(prior/'run-technical.json'),'selected':30,'actual_lanes':30,'closed_unique':count,'durable_witnesses':count,'active_sessions':0,'released_writer_locks':30,'released_source_fences':30,'independent_checks':checks,'real_orders':0,'economic_values_output':0}
  c.save(d/'previous-cold-readback.safe.json',cold)
  approval={'schema':'PFR_PREDECESSOR_ROOT_APPROVAL_V1','scope':c.RUN_SCOPE,'predecessor_code_sha256':c.LONG_CODE_PIN,'predecessor_terminal_sha256':c.sha(prior/'run-technical.json'),'predecessor_prelock_private_sha256':c.sha(prior/'batch-prelock.private.json'),'predecessor_auth_private_sha256':c.sha(prior/'run-authorized.json'),'independent_receipt_path':str(d/'previous-cold-readback.safe.json'),'independent_receipt_sha256':c.sha(d/'previous-cold-readback.safe.json'),'selected':30,'durable_witnesses':count,'independent_status':'PASS_INDEPENDENT_PREDECESSOR_READBACK'}
  c.save(d/'previous-cold-approved.private.json',approval)
 c.LONG_PRIOR=prior;c.PREVIOUS_APPROVAL=d/'previous-cold-approved.private.json';c.PREVIOUS_COLD=d/'previous-cold-readback.safe.json'
 c.long_predecessor()

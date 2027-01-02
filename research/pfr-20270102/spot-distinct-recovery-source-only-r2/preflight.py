"""Source-only preflight proposal. This file cannot connect, activate or authorize."""
from pathlib import Path
import os,sqlite3,stat,time,hashlib,json
H=Path.home()
OLD=H/'df-fr-spot-recovery-stage-20270101-future-private'
PROPOSED_NEW=H/'df-fr-spot-distinct-recovery-20270102-future-private-r2'
OLD_UNIT='df-fr-spot-recovery-stage-20270101.service'
NEW_UNIT='df-fr-spot-distinct-recovery-20270102-r2.service'
ANCESTOR=H/'df-fr-shared-arrival-journal-20261229-private/spot-service-r2'
ANCESTOR_UNIT='df-fr-spot-research.service'
HOLD={'status':'PERMANENT_HOLD_NO_AUTOMATIC_START','reason':'DURABILITY_UNKNOWN','market_values_output':0,'economic_values_output':0}
SCOPE='DISTINCT_SPOT_SOURCE_SINGLE_ATTEMPT_NO_PREDECESSOR_MUTATION'
QUALITY={'conflict','invalid','out_of_order','witness_missing','consumer_hold','capacity'}
def need(x):
 if not x:raise ValueError('DISTINCT_RECOVERY_HOLD')
def sha(p):
 st=p.lstat();need(stat.S_ISREG(st.st_mode) and p.resolve()==p)
 return hashlib.sha256(p.read_bytes()).hexdigest()
def old_metadata(db):
 # Synthetic control exercises this function. Actual execution requires separate reviewed authority.
 uri=db.as_uri()+'?mode=ro'
 c=sqlite3.connect(uri,uri=True,timeout=.1,isolation_level=None)
 try:
  end=time.monotonic()+1
  c.set_progress_handler(lambda:int(time.monotonic()>end),1000)
  c.execute('PRAGMA query_only=ON');c.execute('BEGIN')
  scalar=lambda sql:c.execute(sql).fetchone()[0]
  return {'integrity':scalar('PRAGMA quick_check')=='ok',
   'observations':scalar('SELECT count(*) FROM observations'),
   'witnessed':scalar('SELECT count(*) FROM observations WHERE witness_mono IS NOT NULL AND witness_mono>=received_mono'),
   'sessions':dict(c.execute('SELECT state,count(*) FROM sessions GROUP BY state')),
   'segments':dict(c.execute('SELECT state,count(*) FROM segments GROUP BY state')),
   'quality':dict(c.execute('SELECT name,n FROM quality')),
   'active_observations':scalar("SELECT count(*) FROM observations JOIN segments USING(segment) WHERE segments.state='ACTIVE'")}
 finally:
  try:c.rollback()
  finally:c.close()
def validate_frozen_old(m,expected_count=1240):
 need(m['integrity'] is True and m['observations']==m['witnessed']==expected_count)
 need(m['sessions']=={'CLOSED':7,'ACTIVE':1} and m['segments']=={'CLOSED':7,'ACTIVE':1})
 need(m['active_observations']==7)
 need(QUALITY<=set(m['quality']) and all(m['quality'][k]==0 for k in QUALITY))
 # ACTIVE denotes incomplete closure, not live and not closed. Never write to seal old DB.
 return 'FAILED_PRESERVED_UNCLEAN_TERMINAL'
def unit_inactive(status):
 return status=={'ActiveState':'failed','MainPID':'0','ExecMainStatus':'78'}
def validate_reviewed_authority(a,observed,now_mono):
 # Pure policy contract; no authority record generated or read by this source-only module.
 keys={'scope','old_marker_sha','old_db_identity','old_db_stat','old_metadata','old_unit','new_namespace','new_unit','reviewed_core_sha','reviewed_wrapper_sha','reviewed_unit_sha','source_route_sha','boot_id','expires_mono_ns','duplicate_source_writers_clear','standalone_review_sha','standalone_review_mono_ns'}
 need(set(a)==keys and a['scope']==SCOPE)
 need(set(observed)==keys-{'expires_mono_ns','scope'})
 for k in observed:need(a[k]==observed[k])
 need(a['old_unit']==OLD_UNIT and a['new_namespace']==str(PROPOSED_NEW) and a['new_unit']==NEW_UNIT)
 need(a['duplicate_source_writers_clear'] is True and type(a['expires_mono_ns']) is int and now_mono<a['expires_mono_ns'])
 need(all(type(a[k]) is str and len(a[k])==64 and all(ch in '0123456789abcdef' for ch in a[k]) for k in ('old_marker_sha','reviewed_core_sha','reviewed_wrapper_sha','reviewed_unit_sha','source_route_sha','standalone_review_sha')))
 need(type(a['standalone_review_mono_ns']) is int and 0<=now_mono-a['standalone_review_mono_ns']<=300*10**9)
 return validate_frozen_old(a['old_metadata'])
if __name__=='__main__':raise SystemExit(78)

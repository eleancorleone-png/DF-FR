"""Technical-only readiness gate for existing mature-reference independent audit.
No market rows read by gate. The existing audit owns once-per-segment reservation.
"""
import os,sys,stat,json,sqlite3,hashlib,subprocess,importlib.util
from pathlib import Path
R=Path(__file__).resolve().parent
AUDIT=R.parent/'mature-reference-audit-r3/mature-reference.py'
PIN='f4f9499e6f2c7cd7ee148b33fee213cb88471356fae0de401e73507bcd394a32'
ROLES={'sol':'df-fr-spot-research.service','lane01':'df-fr-spot-reference@lane-01.service'}
def unit_live(unit):
 try:
  p=subprocess.run(['systemctl','--user','show',unit,'-p','ActiveState','-p','MainPID'],capture_output=True,text=True,check=True,timeout=3)
  q=dict(x.split('=',1) for x in p.stdout.splitlines() if '=' in x)
  return q.get('ActiveState')=='active' and int(q.get('MainPID',0))>0
 except Exception:return False
def ready(role,db,source,scope,results,audit_root,unit_is_active):
 # ActiveState check prevents persisted ACTIVE from a manager shutdown from
 # acting as live evidence. Distinct source roles, identities, and segments.
 try:
  if role not in ROLES or not unit_is_active or not db.is_file() or db.is_symlink() or stat.S_IMODE(db.stat().st_mode)!=0o600:return 'NOT_READY'
  if (db.parent/'permanent-hold.json').exists() or (db.parent/'permanent-hold.json').is_symlink():return 'HOLD'
  with sqlite3.connect(db.resolve().as_uri()+'?mode=ro',uri=True,timeout=2) as d:
   d.execute('PRAGMA query_only=ON');d.execute('BEGIN')
   if d.execute('PRAGMA application_id').fetchone()!=(0x4446524a,):return 'UNKNOWN'
   if d.execute('SELECT scope,source FROM meta WHERE singleton=1').fetchone()!=(scope,source):return 'UNKNOWN'
   last=d.execute('SELECT generation,segment,state,last_index FROM segments ORDER BY segment DESC LIMIT 1').fetchone()
   if not last:return 'NOT_READY'
   g,s,state,n=last
   if d.execute('SELECT state FROM sessions WHERE generation=?',(g,)).fetchone()!=('ACTIVE',) or state!='ACTIVE':return 'HOLD_OR_NOT_ACTIVE'
   if type(n) is not int or n<60:return 'NOT_READY'
   if d.execute('SELECT count(*),count(witness_mono) FROM observations WHERE generation=? AND segment=? AND record_index<=60',(g,s)).fetchone()!=(60,60):return 'WAIT_WITNESS'
   if any(p.exists() or p.is_symlink() for p in (results/(role+'-segment-'+str(s)+'-reservation.json'),results/(role+'-segment-'+str(s)+'-private-scorecard.json'),audit_root/(role+'-segment-'+str(s)+'-technical.json'))):return 'ALREADY_RESERVED_OR_COMPLETE'
  return 'READY'
 except Exception:return 'UNKNOWN'
def dispatch(role,db,source,scope,results,audit_root,unit_is_active,runner):
 status=ready(role,db,source,scope,results,audit_root,unit_is_active)
 if status=='READY':runner(role)
 return status
def run():
 if not AUDIT.is_file() or AUDIT.is_symlink() or hashlib.sha256(AUDIT.read_bytes()).hexdigest()!=PIN:return
 spec=importlib.util.spec_from_file_location('pinned_mature_reference',AUDIT);a=importlib.util.module_from_spec(spec);spec.loader.exec_module(a)
 results=AUDIT.parent/'private-results'
 if results.exists() and (not results.is_dir() or results.is_symlink() or stat.S_IMODE(results.stat().st_mode)!=0o700):return
 def runner(role):
  # Existing script creates the exclusive reservation before reading any rows.
  # Failure leaves reservation intact; never remove or repeat it.
  try:subprocess.run([sys.executable,'-B',str(AUDIT),'actual',role],cwd=AUDIT.parent,stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=75,check=False)
  except Exception:pass
 for role,unit in ROLES.items():
  try:
   db,source,scope=a.source_for(role)
   dispatch(role,db,source,scope,results,AUDIT.parent,unit_live(unit),runner)
  except Exception:continue
if __name__=='__main__':
 os.umask(0o077)
 # Silence all immature / already reserved / unknown gates.
 try:run()
 except Exception:pass

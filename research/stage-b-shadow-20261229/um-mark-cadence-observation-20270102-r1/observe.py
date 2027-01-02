"""One bounded local Mark cadence observation, metadata only. No market IO."""
from pathlib import Path
import os,sys,stat,hashlib,json,sqlite3,time,subprocess
H=Path.home(); ROOT=Path(__file__).resolve().parent
MARK=H/'df-fr-um-shared-mark-funding-successor-20270102-future-private-r3'
UNIT='df-fr-um-shared-mark-funding-successor-20270102-r3.service'
DB=MARK/'lane-000/events.sqlite'
NS=10**9; TARGET=120; BOUND=480*NS
def need(x):
 if not x:raise ValueError('HOLD')
def boot():return Path('/proc/sys/kernel/random/boot_id').read_text().strip()
def pwd_private(p):
 st=p.lstat();need(p.resolve()==p and stat.S_ISREG(st.st_mode) and st.st_uid==os.getuid() and stat.S_IMODE(st.st_mode)==0o600)
 return p.read_bytes()
def dig(p):return hashlib.sha256(pwd_private(p)).hexdigest()
def custody():
 t=DB.lstat();need(DB.resolve()==DB and stat.S_ISREG(t.st_mode) and t.st_uid==os.getuid())
 return {'boot':boot(),'db':[t.st_dev,t.st_ino],'identity':dig(MARK/'mark-identity.private.json'),'authorization':dig(MARK/'mark-authorized.private.json')}
def epoch():
 p=subprocess.run(['systemctl','--user','show',UNIT,'-p','ActiveState','-p','SubState','-p','MainPID','-p','InvocationID'],capture_output=True,text=True,timeout=3)
 need(p.returncode==0)
 q=dict(x.split('=',1) for x in p.stdout.splitlines() if '=' in x)
 return q
def active(q):return q.get('ActiveState')=='active' and q.get('SubState')=='running' and q.get('MainPID','').isdigit() and int(q['MainPID'])>0 and len(q.get('InvocationID',''))==32
def conn():
 c=sqlite3.connect(DB.as_uri()+'?mode=ro',uri=True,timeout=.1)
 c.execute('pragma query_only=ON');start=time.monotonic()
 c.set_progress_handler(lambda:int(time.monotonic()-start>1),1000)
 c.execute('BEGIN')
 need(c.execute('PRAGMA application_id').fetchone()==(0x44464D4B,) and c.execute('PRAGMA user_version').fetchone()==(1,))
 return c
COL='seq,event_ms,g,segment,received_mono,witness_mono,next_funding_ms,schedule_pre_event'
def marker(p,x):
 fd=os.open(p,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
 with os.fdopen(fd,'w') as f:json.dump(x,f,sort_keys=True);f.flush();os.fsync(f.fileno())
 fd=os.open(ROOT,os.O_DIRECTORY|os.O_NOFOLLOW)
 try:os.fsync(fd)
 finally:os.close(fd)
def shape(row):
 return type(row) in (tuple,list) and len(row)==8 and all(type(x)is int for x in row) and 0<row[4]<row[5] and row[1]>0
def stage():
 c0=custody();ep=epoch();need(active(ep) and not (MARK/'resident-terminal.json').exists())
 cut=time.monotonic_ns();a=json.loads(pwd_private(MARK/'mark-authorized.private.json'));need(type(a['expires_mono_ns'])is int and cut+BOUND<a['expires_mono_ns'])
 c=conn()
 try:
  gs=c.execute("SELECT g FROM sessions WHERE state='ACTIVE'").fetchall();need(len(gs)==1)
  anchor=c.execute('SELECT '+COL+' FROM observations WHERE g=? AND witness_mono<=? ORDER BY seq DESC LIMIT 1',(gs[0][0],cut)).fetchone()
  need(shape(anchor) and 0<=cut-anchor[5]<=9*NS and anchor[2]==gs[0][0] and anchor[7]==1 and anchor[6]>anchor[1])
 finally:c.close()
 need(custody()==c0 and epoch()==ep and not (MARK/'resident-terminal.json').exists())
 marker(ROOT/'anchor.private.json',{'schema':'ONE_MARK_CADENCE_METADATA_ONLY','custody':c0,'epoch':ep,'cut':cut,'deadline':cut+BOUND,'anchor':anchor,'target':TARGET})
 print('PASS_CUTOFF_PREREGISTERED_TARGET120_BOUND480S')
def finish():
 p=ROOT/'anchor.private.json';z=json.loads(pwd_private(p));need(z['schema']=='ONE_MARK_CADENCE_METADATA_ONLY' and z['target']==TARGET and z['deadline']==z['cut']+BOUND and custody()==z['custody'])
 need(not os.path.lexists(ROOT/'terminal.json'))
 now=time.monotonic_ns();a=z['anchor'];need(shape(a))
 ep0=epoch()
 c=conn()
 try:
  gs=c.execute("SELECT g FROM sessions WHERE state='ACTIVE'").fetchall()
  current=c.execute('SELECT g,segment FROM observations WHERE witness_mono IS NOT NULL ORDER BY seq DESC LIMIT 1').fetchone()
  rows=c.execute('SELECT '+COL+' FROM observations WHERE g=? AND segment=? AND seq>? AND witness_mono>? AND witness_mono<=? ORDER BY seq LIMIT ?',(a[2],a[3],a[0],z['cut'],min(now,z['deadline']),TARGET)).fetchall()
 finally:c.close()
 ep1=epoch();need(custody()==z['custody'])
 changed=(not active(ep0) or ep0!=z['epoch'] or ep1!=z['epoch'] or gs!=[(a[2],)] or current!=(a[2],a[3]) or (MARK/'resident-terminal.json').exists())
 if len(rows)<TARGET and now<z['deadline'] and not changed:
  print('WAIT_BOUNDED_OBSERVATION');return
 need(all(shape(r) and r[2:4]==tuple(a[2:4]) and z['cut']<r[5]<=min(now,z['deadline']) for r in rows))
 b=[0,0,0,0];strict=True;sequence=True;witness=True;schedule=(a[7]==1 and a[6]>a[1]);prior=a
 for r in rows:
  g=r[1]-prior[1];strict &= g>0
  if g<=3000:b[0]+=1
  elif g<6000:b[1]+=1
  elif g<=9000:b[2]+=1
  else:b[3]+=1
  sequence &= r[0]==prior[0]+1
  witness &= prior[4]<prior[5]<r[4]<r[5]
  schedule &= r[6]==a[6] and r[7]==1 and r[6]>r[1]
  prior=r
 out={'status':'COMPLETE_METADATA_OBSERVATION' if len(rows)==TARGET and not changed and strict and witness and sequence else 'PARTIAL_OR_HOLD_NO_SPLICE','target_pairs':TARGET,'observed_pairs':len(rows),'le3s':b[0],'gt3_lt6s':b[1],'ge6_le9s':b[2],'gt9s':b[3],'event_order':bool(strict),'local_sequence_contiguous':bool(sequence),'receive_witness_order':bool(witness),'schedule_constant_future_only':bool(schedule),'same_active_segment':not changed,'raw_output':0,'requests':0}
 marker(ROOT/'terminal.json',out);print(json.dumps(out,sort_keys=True))
if __name__=='__main__':
 try:
  need(ROOT.name=='df-fr-mark-cadence-observation-20270102-private-r1' and ROOT.resolve()==ROOT and stat.S_IMODE(ROOT.stat().st_mode)==0o700 and ROOT.stat().st_uid==os.getuid())
  if sys.argv[1:]==['stage']:stage()
  elif sys.argv[1:]==['finish']:finish()
  else:raise ValueError('HOLD')
 except Exception:print('HOLD_CADENCE_METADATA_ONLY');raise SystemExit(78)

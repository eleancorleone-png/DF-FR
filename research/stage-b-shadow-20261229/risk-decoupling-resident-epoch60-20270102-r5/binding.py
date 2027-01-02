"""Source-only distinct recovery 60-window binding. No network. No actual data read at import."""
import contextlib,hashlib,json,os,sqlite3,stat,subprocess,time,re
from pathlib import Path
H=Path.home()
SOURCE_REVISION='r4'
if SOURCE_REVISION not in ('r3','r4'):raise ValueError('SOURCE_VERSION')
NEW=H/f'df-fr-spot-transport-resident-20270102-future-private-{SOURCE_REVISION}'
OLD=H/'df-fr-spot-recovery-stage-20270101-future-private'
SERVICE=f'df-fr-spot-transport-resident-20270102-{SOURCE_REVISION}.service'
UNIT=H/'.config/systemd/user'/SERVICE
SOURCE='wss://data-stream.binance.vision:443/ws/solusdt@kline_1m'
SCOPE='ARRIVAL_REFERENCE_LOCAL_SOURCE_ONLY'
AUTH_SCOPE='NEW_RESIDENT_SPOT_REFERENCE_LEASE_NO_PREDECESSOR_MUTATION'
NEW_CAP=100000;SOURCE_LEASE=23*3600;RUNWAY=3960;FUTURE_ROWS=61;NS=10**9
SOURCE_PINS={'admission.py':'81d1f14d50de3b9b2c8688de7f230692b0775367911aff31ddb1d528302aabfe','resident.py':'09e273deeacd659cf95b16cf9c060186c7f89d51b0eced9f9818b081859cb584','stage_driver.py':'5a226b76cd5f834b0e68f3e092e71438484ad1f0ea6ac5bd0fb8c1cd22fe4059'}
UNIT_PIN='61e21e8ed7ed6c1923c5175ea491dc1db480f1f8580d65f66ba27f9ee8fbe94c'
def need(x,m):
 if not x:raise ValueError(m)
def inode(p):
 st=p.lstat();need(p.resolve()==p and stat.S_ISREG(st.st_mode) and stat.S_IMODE(st.st_mode)==0o600 and st.st_uid==os.getuid(),'PRIVATE_INODE')
 return [st.st_dev,st.st_ino]
def sha(p):
 need(p.resolve()==p and p.is_file(),'PIN_FILE');return hashlib.sha256(p.read_bytes()).hexdigest()
def private(p):
 inode(p);return json.loads(p.read_bytes())
@contextlib.contextmanager
def short_read(path):
 # Only bounded reads. All CPU/JSON parsing of source payload after close.
 inode(path);c=sqlite3.connect(path.as_uri()+'?mode=ro',uri=True,timeout=.1,isolation_level=None)
 try:
  end=time.monotonic()+1
  c.set_progress_handler(lambda:int(time.monotonic()>end),1000)
  c.execute('PRAGMA trusted_schema=OFF');c.execute('PRAGMA query_only=ON');c.execute('BEGIN');yield c
 finally:
  try:c.rollback()
  finally:c.close()
def active(c,b,epoch,cut):
 need(c.execute('PRAGMA application_id').fetchone()==(0x4446524a,) and c.execute('PRAGMA user_version').fetchone()==(1,),'SOURCE_SCHEMA')
 need(c.execute('SELECT count(*) FROM meta WHERE singleton=1 AND scope=? AND source=? AND capacity=?',(b['scope'],b['source'],NEW_CAP)).fetchone()==(1,),'SOURCE_META')
 need(c.execute("SELECT count(*) FROM sessions WHERE state NOT IN ('ACTIVE','CLOSED','INTERRUPTED')").fetchone()==(0,) and c.execute("SELECT count(*) FROM segments WHERE state NOT IN ('ACTIVE','CLOSED','GAP','INTERRUPTED')").fetchone()==(0,),'SOURCE_UNKNOWN_STATE')
 ss=c.execute("SELECT generation,connected_mono FROM sessions WHERE state='ACTIVE'").fetchall()
 sg=c.execute("SELECT generation,segment,last_index FROM segments WHERE state='ACTIVE'").fetchall()
 need(len(ss)==len(sg)==1 and ss[0][0]==sg[0][0],'SOURCE_ONE_ACTIVE_SEGMENT')
 g,seg,n=sg[0];cn=ss[0][1];need(epoch['start_mono_ns']<=cn<cut and type(n)is int and 1<=n<=NEW_CAP,'ACTIVE_CLOCK')
 need(c.execute('SELECT count(*),min(record_index),max(record_index) FROM observations WHERE generation=? AND segment=?',(g,seg)).fetchone()==(n,1,n),'ACTIVE_SEGMENT_INCOMPLETE')
 return g,seg,n,cn
def used_rows(c):
 n=c.execute('SELECT count(*) FROM observations').fetchone()[0];need(type(n)is int and 0<=n<=NEW_CAP,'SOURCE_CAPACITY');return n
def lease_bound(l,cn):
 # Conservative lower bound on the configured rotation/lease ceiling; not a promise of network connectivity.
 need(type(l['lease_expiry_ns']) is int and type(cn)is int,'LEASE_FIELDS')
 return min(cn+SOURCE_LEASE*NS,l['lease_expiry_ns']-11*NS)
def snapshot(path,b,epoch,start,cut,required_after,check_row,pending_ticket,ready_floor=None):
 with short_read(path) as c:
  g,seg,n,cn=active(c,b,epoch,cut)
  bad=tuple(c.execute('SELECT seq,open_ms,event_ms,generation,segment,record_index,received_mono,witness_mono FROM observations WHERE generation=? AND segment=? AND (witness_mono IS NULL OR witness_mono<=received_mono OR witness_mono>?) ORDER BY seq LIMIT 2',(g,seg,cut)))
  if start is None:
   need(not bad and n>=50,'FRESH50_WITNESSES');lo=n-49;hi=n;offset=lo-1
  else:
   need((g,seg)==(start['generation'],start['segment']),'SOURCE_SESSION_CHANGED')
   lo=start['next_source_index'];hi=lo;offset=start['offset']
   need(n>=lo-1,'SOURCE_CURSOR_REWOUND')
   if n==lo-1:
    need(not bad,'ACTIVE_GENERATION_WITNESS_HOLD');return None
   need(n==lo,'SOURCE_ADVANCED_BEYOND_NEXT')
   if bad:
    rows=None
   else:rows=tuple(c.execute('SELECT seq,open_ms,event_ms,generation,segment,record_index,received_mono,bar,envelope,receipt,witness_mono FROM observations WHERE generation=? AND segment=? AND record_index BETWEEN ? AND ? ORDER BY record_index',(g,seg,lo,hi)))
  if start is None:
   need(ready_floor is not None and (g,seg)==(ready_floor['generation'],ready_floor['segment']),'INDEPENDENT_READY_NAMESPACE')
   count=c.execute('SELECT count(*) FROM observations WHERE generation=? AND segment=? AND record_index BETWEEN ? AND ? AND record_index>? AND seq>? AND open_ms>? AND received_mono>?',(g,seg,lo,hi,60,ready_floor['first60_seq'],ready_floor['first60_open_ms'],ready_floor['readiness_cut_ns'])).fetchone()[0]
   need(count==50 and NEW_CAP-used_rows(c)>=FUTURE_ROWS and ready_floor['lease_end_ns']-cut>=RUNWAY*NS,'POST_READY_METADATA_BEFORE_PAYLOAD')
   rows=tuple(c.execute('SELECT seq,open_ms,event_ms,generation,segment,record_index,received_mono,bar,envelope,receipt,witness_mono FROM observations WHERE generation=? AND segment=? AND record_index BETWEEN ? AND ? ORDER BY record_index',(g,seg,lo,hi)))
 if bad:return pending_ticket(list(bad),g,seg,n,lo,start,required_after,cut)
 need(len(rows)==hi-lo+1 and all(type(r[6])is int and cn<r[6] and type(r[-1])is int and r[-1]<=cut for r in rows),'SOURCE_ROW_CLOCK')
 out=[check_row(r,b,g,seg,r[5]-offset) for r in rows]
 need(all(x['source_index']==lo+i for i,x in enumerate(out)),'SOURCE_INDEX')
 for x,y in zip(out,out[1:]):need(y['event']['open_ms']==x['event']['open_ms']+60000 and y['event']['received_mono_ns']>x['witness'] and y['seq']==x['seq']+1,'SOURCE_GAP_OR_REORDER')
 return {'generation':g,'segment':seg,'offset':offset,'rows':out,'next_source_index':hi+1}
def service_metadata():
 names=('ActiveState','SubState','MainPID','InvocationID','ExecMainStartTimestampMonotonic','FragmentPath','DropInPaths','NeedDaemonReload','LoadState','ExecStart','Restart','RestartForceExitStatus','NRestarts','RuntimeMaxUSec')
 argv=['systemctl','--user','show',SERVICE]
 for k in names:argv+=['-p',k]
 z=subprocess.run(argv,capture_output=True,text=True,timeout=3);need(z.returncode==0,'SOURCE_SERVICE')
 q=dict(line.split('=',1) for line in z.stdout.splitlines() if '=' in line)
 pid=int(q['MainPID']);start=int(q['ExecMainStartTimestampMonotonic'])*1000;boot=Path('/proc/sys/kernel/random/boot_id').read_text().strip()
 need(q['ActiveState']=='active' and q['SubState']=='running' and pid>0 and start>0 and Path('/proc',str(pid)).exists(),'SOURCE_NOT_ACTIVE')
 py=H/'df-fr-wide-shadow-synthetic-20261229-private/readside-r1/venv/bin/python'
 need(q['FragmentPath']==str(UNIT) and q['DropInPaths']=='' and q['NeedDaemonReload']=='no' and q['LoadState']=='loaded' and q['ExecStart'].startswith(f'{{ path={py} ; argv[]={py} -B {NEW}/admission.py ; ignore_errors=no ; ') and q['ExecStart'].count('argv[]=')==1 and q['Restart']=='no' and q['RestartForceExitStatus']=='' and q['NRestarts']=='0' and q['RuntimeMaxUSec'] in ('1d 2min','86520s'),'RESIDENT_SERVICE_SCOPE')
 need(re.fullmatch('[0-9a-f]{32}',q['InvocationID']) and q['InvocationID']!='0'*32,'SOURCE_INVOCATION')
 return {'boot':boot,'pid':pid,'invocation':q['InvocationID'],'start_mono_ns':start,'fragment':str(UNIT)}
def binding_files(c):
 need(NEW.resolve()==NEW and stat.S_IMODE(NEW.stat().st_mode)==0o700,'SOURCE_ROOT')
 need(all(sha(NEW/k)==v for k,v in SOURCE_PINS.items()) and sha(UNIT)==UNIT_PIN,'SOURCE_CODE')
 a=private(NEW/'resident-authorized.private.json');auth_sha=sha(NEW/'resident-authorized.private.json');old_inode=inode(OLD/'live.sqlite');new_inode=inode(NEW/'live.sqlite')
 need(set(a)=={'scope','observed','reviewed_mono_ns','expires_mono_ns','max_attempts','max_streak','lease_seconds'} and a['scope']==AUTH_SCOPE and a['max_attempts']==24 and a['max_streak']==6 and a['lease_seconds']==86400 and type(a['expires_mono_ns']) is int and a['expires_mono_ns']>time.monotonic_ns(),'RESIDENT_AUTH')
 x=a['observed'];need(x['old_db_identity']==old_inode==c['source_db_identity'] and x['new_namespace']==str(NEW) and x['new_unit']==SERVICE and x['admission_sha']==SOURCE_PINS['admission.py'] and x['source_pins']=={k:SOURCE_PINS[k] for k in ('resident.py','stage_driver.py')} and x['unit_sha']==UNIT_PIN and x['route_sha']==hashlib.sha256(SOURCE.encode()).hexdigest() and x['boot_id']==c['boot'] and x['duplicate_writers_clear'] is True and old_inode!=new_inode,'DISTINCT_SOURCE_AUTH')
 ost=(OLD/'live.sqlite').lstat();need(x['old_db_stat']==[ost.st_dev,ost.st_ino,ost.st_size,ost.st_mtime_ns] and x['standalone_review_sha']==sha(NEW/'standalone-review.private.json'),'OLD_DB_FIXED')
 need(x['old_marker_sha']==sha(OLD/'permanent-hold.json') and private(OLD/'permanent-hold.json')=={'status':'PERMANENT_HOLD_NO_AUTOMATIC_START','reason':'DURABILITY_UNKNOWN','market_values_output':0,'economic_values_output':0},'OLD_HOLD')
 need(private(NEW/'new-db-identity.private.json')=={'schema':'df-fr/new-source-db-identity/v1','authorization_sha256':auth_sha,'scope':SCOPE,'source':SOURCE,'inode':new_inode},'SOURCE_DB_BIND')
 need(private(NEW/'resident-reserved.json')=={'scope':'INDEPENDENTLY_ADMITTED_REFERENCE_ONLY','attempts':24,'seconds':86400},'SOURCE_RESERVATION')
 need(not any(os.path.lexists(NEW/n) for n in ('resident-terminal.json','permanent-hold.json')),'SOURCE_TERMINAL')
 return {'scope':SCOPE,'source':SOURCE,'identity':{'symbol':'SOLUSDT'}},{'old_db_identity':old_inode,'new_db_identity':new_inode,'namespace':auth_sha,'boot':x['boot_id'],'source':SOURCE,'lease_expiry_ns':a['expires_mono_ns']}
def session(l,g,seg):return f"RECOVERY-{l['namespace']}-GEN-{g}-SEG-{seg}"
def validate_ready(r,ready,epoch,l,c):
 need(set(r)=={'status','source_epoch','namespace','db_identity','generation','segment','first60_source_index','first60_seq','first60_open_ms','first60_receive_ns','first60_witness_ns','readiness_cut_ns','lease_end_ns','source_readiness_sha','old_history_excluded','source_payload_reads','new_requests'},'READINESS_SCHEMA')
 need(r['status']=='GO_FIRST60_SOURCE_ONLY_INDEPENDENT' and r['source_epoch']==epoch and r['namespace']==l['namespace'] and r['db_identity']==l['new_db_identity'] and r['old_history_excluded'] is True and r['source_payload_reads']==r['new_requests']==0,'INDEPENDENT_READINESS')
 need(ready=={'scope':'INDEPENDENTLY_ADMITTED_REFERENCE_ONLY','attempts':24,'seconds':86400},'SOURCE_FIRST60')
 need(r['first60_source_index']==60 and all(type(r[k]) is int and r[k]>0 for k in ('first60_seq','first60_open_ms','first60_receive_ns','first60_witness_ns','readiness_cut_ns','lease_end_ns','generation','segment')),'READINESS_FIELDS')
 need(c['cold_complete_mono_ns']<epoch['start_mono_ns']<r['first60_receive_ns']<r['first60_witness_ns']<r['readiness_cut_ns']<r['lease_end_ns'],'READINESS_CAUSAL')
def geometry(c,epoch,b,snap,cut,l,r,connected,total,used):
 need(l['old_db_identity']==c['source_db_identity'] and l['new_db_identity']!=l['old_db_identity'] and l['namespace']!=c['namespace'] and epoch['boot']==c['boot']==l['boot'] and b['source']==l['source']==SOURCE,'DISTINCT_HISTORY')
 need((snap['generation'],snap['segment'])==(r['generation'],r['segment']) and r['readiness_cut_ns']<cut and len(snap['rows'])==50 and snap['rows'][-1]['source_index']==total==snap['next_source_index']-1,'FRESH50')
 need(r['lease_end_ns']==lease_bound(l,connected) and r['lease_end_ns']-cut>=RUNWAY*NS and total<=used<=NEW_CAP and NEW_CAP-used>=FUTURE_ROWS,'EXACT_60_RUNWAY_CAPACITY')
 sid=session(l,snap['generation'],snap['segment'])
 for x in snap['rows']:
  e=x['event'];need(e['source']==SOURCE and e['session_id']==sid and x['source_index']>60 and x['seq']>r['first60_seq'] and e['open_ms']>max(r['first60_open_ms'],c['last_exposure']['open_ms']) and r['readiness_cut_ns']<e['received_mono_ns']<x['witness']<=cut,'POST_READINESS_FRESH')
 for x,y in zip(snap['rows'],snap['rows'][1:]):need(y['source_index']==x['source_index']+1 and y['seq']==x['seq']+1 and y['event']['open_ms']==x['event']['open_ms']+60000 and x['witness']<y['event']['received_mono_ns'],'CONTIGUOUS')
 return r['lease_end_ns']
def adapt(o,c,ready_receipt):
 b,l=binding_files(c);epoch=service_metadata();r=private(ready_receipt);ready=private(NEW/'resident-reserved.json')
 validate_ready(r,ready,epoch,l,c);need(r['source_readiness_sha']==sha(NEW/'resident-reserved.json'),'READY_PIN')
 rsha=sha(ready_receipt);src=o.source_module();old_check=src.check_row
 def check(row,bind,g,seg,i):
  y=old_check(row,bind,g,seg,i);y['event']['session_id']=session(l,g,seg);return y
 def guard(ep,deadline):
  need(time.monotonic_ns()<deadline and deadline+30*NS<=r['lease_end_ns'],'SOURCE_DEADLINE')
  need(binding_files(c)==(b,l) and service_metadata()==ep==epoch and sha(ready_receipt)==rsha and sha(NEW/'resident-reserved.json')==r['source_readiness_sha'],'SOURCE_CHANGED')
  with short_read(NEW/'live.sqlite') as db:
   g,seg,_,_=active(db,b,epoch,time.monotonic_ns())
  need((g,seg)==(r['generation'],r['segment']),'SOURCE_SEGMENT_CHANGED')
  need(time.monotonic_ns()<deadline,'SOURCE_DEADLINE')
 def snaps(path,bind,ep,start=None,cut=None,required_after=None):
  need(path==NEW/'live.sqlite' and ep==epoch and bind==b and inode(path)==l['new_db_identity'],'SOURCE_IDENTITY')
  return snapshot(path,b,ep,start,time.monotonic_ns() if cut is None else cut,required_after,check,o.pending_ticket,r)
 def active_matches(path,snap):
  with short_read(path) as db:
   g,seg,_,_=active(db,b,epoch,time.monotonic_ns())
  need((g,seg)==(snap['generation'],snap['segment']),'FINAL_SEGMENT_CHANGED')
 src.LANE=NEW;src.guard=guard;src.service_witness=service_metadata;src.snapshots=snaps;src.active_segment_matches=active_matches
 return src,b,l,r
def admission_geometry(c,ep,b,snap,cut,l,r):
 with short_read(NEW/'live.sqlite') as db:
  g,seg,n,cn=active(db,b,ep,cut);used=used_rows(db)
 need((g,seg)==(snap['generation'],snap['segment']),'SOURCE_SESSION_CHANGED')
 return geometry(c,ep,b,snap,cut,l,r,cn,n,used)
def readiness_candidate(c):
 # To be invoked only by a separately authorized independent reviewer after source first60.
 # No raw payload: first sixty exact metadata, one source session, no old database observations.
 b,l=binding_files(c);ep=service_metadata();rp=NEW/'resident-reserved.json';ready=private(rp);rsha=sha(rp);cut=time.monotonic_ns()
 with short_read(NEW/'live.sqlite') as db:
  g,seg,n,cn=active(db,b,ep,cut)
  need(n>=60,'WAIT_FIRST60')
  rows=tuple(db.execute('SELECT seq,record_index,open_ms,received_mono,witness_mono FROM observations WHERE generation=? AND segment=? AND record_index BETWEEN 1 AND 60 ORDER BY record_index',(g,seg)))
 need(len(rows)==60,'FIRST60')
 for i,x in enumerate(rows,1):
  need(x[1]==i and x[2]>c['last_exposure']['open_ms'] and cn<x[3]<x[4]<=cut,'FIRST60_WITNESS')
 for x,y in zip(rows,rows[1:]):
  need(y[0]==x[0]+1 and y[2]==x[2]+60000 and x[4]<y[3],'FIRST60_CONTINUITY')
 need(binding_files(c)==(b,l) and service_metadata()==ep and sha(rp)==rsha,'SOURCE_CHANGED')
 # The cut is AFTER the independent metadata proof, not the exchange receipt.
 last=rows[-1];r={'status':'GO_FIRST60_SOURCE_ONLY_INDEPENDENT','source_epoch':ep,'namespace':l['namespace'],'db_identity':l['new_db_identity'],'generation':g,'segment':seg,'first60_source_index':last[1],'first60_seq':last[0],'first60_open_ms':last[2],'first60_receive_ns':last[3],'first60_witness_ns':last[4],'readiness_cut_ns':time.monotonic_ns(),'lease_end_ns':lease_bound(l,cn),'source_readiness_sha':rsha,'old_history_excluded':True,'source_payload_reads':0,'new_requests':0}
 validate_ready(r,ready,ep,l,c);return r
def metadata_admission(c,r):
 b,l=binding_files(c);ep=service_metadata();ready=private(NEW/'resident-reserved.json')
 validate_ready(r,ready,ep,l,c);need(r['source_readiness_sha']==sha(NEW/'resident-reserved.json'),'READY_PIN')
 cut=time.monotonic_ns()
 with short_read(NEW/'live.sqlite') as db:
  g,seg,n,cn=active(db,b,ep,cut)
  used=used_rows(db);bad=db.execute('SELECT count(*) FROM observations WHERE generation=? AND segment=? AND (witness_mono IS NULL OR witness_mono<=received_mono OR witness_mono>?)',(g,seg,cut)).fetchone()[0]
  rr=tuple(db.execute('SELECT record_index,seq,open_ms,received_mono,witness_mono FROM observations WHERE generation=? AND segment=? ORDER BY record_index DESC LIMIT 50',(g,seg)))
 need(not bad and len(rr)==50,'FRESH50')
 sid=session(l,g,seg);rows=[{'source_index':i,'seq':s,'witness':w,'event':{'source':SOURCE,'session_id':sid,'open_ms':op,'received_mono_ns':rx}} for i,s,op,rx,w in reversed(rr)]
 snap={'generation':g,'segment':seg,'next_source_index':n+1,'offset':n-50,'rows':rows}
 end=geometry(c,ep,b,snap,cut,l,r,cn,n,used)
 need(binding_files(c)==(b,l) and service_metadata()==ep and end-time.monotonic_ns()>=RUNWAY*NS,'SOURCE_CHANGED')
 return {'status':'GO_METADATA_ONLY','scope':'DISTINCT_RISK60_POST_INDEPENDENT_FIRST60','namespace':l['namespace'],'db_identity':l['new_db_identity'],'source_epoch':ep,'generation':g,'segment':seg,'fresh50':50,'last_index':n,'used_rows':used,'remaining_rows':NEW_CAP-used,'lease_end_ns':end,'checked_ns':time.monotonic_ns(),'source_payload_reads':0,'new_requests':0}
def validate_admission(prior,current,r):
 need(set(prior)==set(current) and prior['status']==current['status']=='GO_METADATA_ONLY' and prior['scope']==current['scope']=='DISTINCT_RISK60_POST_INDEPENDENT_FIRST60','METADATA_ADMISSION')
 for k in ('namespace','db_identity','source_epoch','generation','segment','lease_end_ns'):need(prior[k]==current[k],'ADMISSION_IDENTITY')
 need(prior['fresh50']==current['fresh50']==50 and prior['source_payload_reads']==prior['new_requests']==current['source_payload_reads']==current['new_requests']==0,'ADMISSION_SCOPE')
 need(r['readiness_cut_ns']<prior['checked_ns']<=current['checked_ns'] and prior['last_index']<=current['last_index'] and prior['last_index']<=prior['used_rows']<=current['used_rows'] and current['last_index']<=current['used_rows'] and prior['remaining_rows']==NEW_CAP-prior['used_rows'] and current['remaining_rows']==NEW_CAP-current['used_rows']>=FUTURE_ROWS and current['lease_end_ns']-current['checked_ns']>=RUNWAY*NS,'ADMISSION_RUNWAY')
if __name__=='__main__':raise SystemExit(78)

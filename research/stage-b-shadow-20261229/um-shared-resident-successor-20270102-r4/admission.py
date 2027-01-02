"""Controlled same-product successor to a sealed UM R3 source.
No new directory GET, no predecessor mutation, no reuse of old economic state.
Source-only copy cannot execute actual.
"""
from pathlib import Path
import os,sys,time,json,ssl,stat,hashlib,urllib.request,subprocess,re,fcntl,sqlite3,contextlib
import shared_um as U
import resident as S
import stage_driver as C
H=Path.home();R=Path(__file__).resolve().parent;DEPLOY=U.DEPLOY
OLD=H/'df-fr-um-shared-resident-20270102-future-private-r3'
OLD_UNIT='df-fr-um-shared-resident-20270102-r3.service'
OLD_UNIT_PATH=H/'.config/systemd/user'/OLD_UNIT
OLD_PINS={'admission.py':'96c8b1f46f5afa72ebb2d00d604c3b290e08f513cd929e251302c7a7647f097b','shared_um.py':'0fad5f7846b5416def7d754a676b62040e63cc88491e61acd55e46e327118df9','resident.py':'5e9b16a73758ded559f869fad1156d02a2c4ce91db2ca5952c0ca81ad95cdbd2','stage_driver.py':'5a226b76cd5f834b0e68f3e092e71438484ad1f0ea6ac5bd0fb8c1cd22fe4059'}
OLD_UNIT_PIN='8db29d867ae77c005665da01b933813d49bc29bf1945d14351bc76e75eebc627'
DIR=H/'df-fr-market-scale-um-shared-resident-directory-20270102-private-r3'
RESERVATIONS=H/'df-fr-um-source-successor-reservations'
UNIT='df-fr-um-shared-resident-successor-20270102-r4.service';UNIT_PATH=H/'.config/systemd/user'/UNIT
PY=H/'df-fr-wide-shadow-synthetic-20261229-private/readside-r1/venv/bin/python';PYTHONPATH=H/'df-fr-binance-ws-qualification-20261229-private/venv/lib/python3.12/site-packages'
AUTH_SCOPE='ONE_CONTROLLED_SAME_ROUTE_UM_SUCCESSOR_NO_OLD_MUTATION'
OLD_MARKERS=('source-authorized.private.json','standalone-review.private.json','source-identity.private.json','resident-reserved.json','resident-terminal.json','attempt-001-reserved.json','attempt-001-terminal.json','attempt-002-reserved.json','attempt-002-terminal.json')
def need(v):U.need(v,'SUCCESSOR_ADMISSION')
def private(p,cap=131072):
 U.inode(p);need(0<p.stat().st_size<=cap);r=p.read_bytes();need(0<len(r)<=cap);return r
def parse(r):
 def pairs(xs):
  d=dict(xs);need(len(d)==len(xs));return d
 return json.loads(r,object_pairs_hook=pairs)
def stat_db(p):
 need(not any(os.path.lexists(str(p)+x) for x in ('-journal','-wal','-shm')))
 s=p.lstat();need(U.inode(p)==[s.st_dev,s.st_ino]);return [s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns]
def old_metadata(path,d):
 with U.short_read(path) as q:
  need(q.execute('PRAGMA application_id').fetchone()==(0x4446524a,) and q.execute('PRAGMA user_version').fetchone()==(1,))
  need(q.execute('SELECT scope,source,capacity FROM meta WHERE singleton=1').fetchone()==(d['scope'],d['source'],d['capacity']))
  n,w=q.execute('SELECT count(*),count(CASE WHEN witness_mono>received_mono THEN 1 END) FROM observations').fetchone()
  need(n==w==25)
  need(q.execute('SELECT count(*) FROM sessions').fetchone()==(1,) and q.execute("SELECT count(*) FROM sessions WHERE state='INTERRUPTED'").fetchone()==(1,))
  need(q.execute('SELECT count(*) FROM segments').fetchone()==(1,) and q.execute("SELECT count(*) FROM segments WHERE state='INTERRUPTED' AND last_index=25").fetchone()==(1,))
  for k in ('conflict','invalid','out_of_order','witness_missing','consumer_hold','capacity'):
   need(q.execute('SELECT n FROM quality WHERE name=?',(k,)).fetchone()==(0,))
 return {'closed_unique':25,'durable_witnesses':25,'interrupted_sessions':1,'interrupted_segments':1,'active_sessions':0}
def pure_terminal(r):
 need(set(r)==set(OLD_MARKERS))
 need(r['resident-reserved.json']=={'scope':'INDEPENDENTLY_ADMITTED_REFERENCE_ONLY','attempts':24,'seconds':86400})
 need(r['resident-terminal.json']=={'reason':'PERMANENT_OR_UNKNOWN_HOLD','raw_market_values_output':0,'economic_values_output':0})
 for i in (1,2):need(r[f'attempt-{i:03d}-reserved.json']=={'attempt':i,'state':'RESERVED_SUBMISSION_UNKNOWN'})
 x,y=r['attempt-001-terminal.json'],r['attempt-002-terminal.json']
 need(x['attempt']==1 and x['attempt_count']==1 and x['verified_101'] is True and x['category']=='TRANSPORT_TIMEOUT' and x['receive_detail']=='DATA_STALE' and x['durable_contiguous_progress']==25 and x['events']==[{'stage':'ESTABLISHED_RECEIVE','category':'TRANSPORT_TIMEOUT','exception_class':'WebSocketTimeoutException'}])
 need(y['attempt']==2 and y['attempt_count']==1 and y['verified_101'] is False and y['category']=='UNKNOWN_TRANSPORT' and y['durable_contiguous_progress']==0 and y['events']==[{'stage':'CONNECT_ESTABLISHMENT','category':'UNKNOWN_TRANSPORT','exception_class':'TimeoutError'}])
 need(all(z['raw_market_values_output']==z['economic_values_output']==0 for z in (x,y)))
def unit_meta(name):
 args=['systemctl','--user','show',name]
 for n in ('ActiveState','SubState','MainPID','ExecMainStatus','FragmentPath','DropInPaths','NeedDaemonReload','LoadState','ExecStart','Restart','RestartForceExitStatus','RuntimeMaxUSec'):args+=['-p',n]
 z=subprocess.run(args,capture_output=True,text=True,timeout=3);need(z.returncode==0)
 return dict(x.split('=',1) for x in z.stdout.splitlines() if '=' in x)
def old_unit():
 q=unit_meta(OLD_UNIT)
 need(q['ActiveState']=='failed' and q['MainPID']=='0' and q['ExecMainStatus']=='78' and q['FragmentPath']==str(OLD_UNIT_PATH) and Msha(OLD_UNIT_PATH)==OLD_UNIT_PIN and q['Restart']=='no' and q['NeedDaemonReload']=='no')
 return True
def Msha(p):return U.sha(p)
def unit_guard():
 q=unit_meta(UNIT);need(q['ActiveState'] in ('active','activating') and q['MainPID']==str(os.getpid()) and q['FragmentPath']==str(UNIT_PATH) and q['LoadState']=='loaded' and q['DropInPaths']=='' and q['NeedDaemonReload']=='no')
 need(q['ExecStart'].startswith(f'{{ path={PY} ; argv[]={PY} -B {DEPLOY}/admission.py ; ignore_errors=no ; ') and q['ExecStart'].count('argv[]=')==1 and q['Restart']=='no' and q['RestartForceExitStatus']=='' and q['RuntimeMaxUSec'] in ('1d 2min','86520s'))
 return U.sha(UNIT_PATH)
def historical_route(old_auth):
 # Original typed public directory receipt/prelock proven under initial
 # authorization. No current directory request or registry/rule dependency.
 need(R==DEPLOY)
 orig=U.pinload(DIR/'bounded.py',U.DIRECTORY_PIN,'successor_original_directory')
 b,mark,q,u,p,s,CS,sp,c,P,snap=orig.tools();b.private_root(DIR)
 ob=old_auth['observed'];names=('directory-authorized.json','directory-attempt.json','UM-raw.private.json','UM-receipt.private.json','batch-prelock.private.json','technical.json')
 files={n:b.private_file(DIR/n) for n in names}
 need({n:hashlib.sha256(raw).hexdigest() for n,raw in files.items()}==ob['directory_proof_pins'])
 a,res,st,lock,tech=[b.parse(files[n]) for n in ('directory-authorized.json','directory-attempt.json','UM-receipt.private.json','batch-prelock.private.json','technical.json')]
 raw=files['UM-raw.private.json'];orig.authorization(b,a,st['start_mono'])
 need(res=={'scope':orig.SCOPE,'public_directory_gets':1,'no_retry':True} and q.stamp_valid(st,'UM',b.ENDPOINT,st['epoch'],b.boot(),raw))
 cfg,total,eligible=orig.select(q,u,p,s,CS,raw,set(lock['excluded']))
 need(lock['configs']==cfg and len(cfg)==2 and lock['execution_authorized'] is False and cfg[0]['market_id']==ob['market_id'] and cfg[0]['source']==ob['source'])
 need(tech['status']=='PASS_NONFROZEN_UM_DIRECTORY_PRELOCK_ONLY' and tech['total']==total and tech['eligible']==eligible)
 sym,url=U.route_identity(cfg[0]);base=p.select_parser(s,sym)
 def parser(expected,wire,rx_wall,rx_mono,cw,cn,idx,lw):
  need(expected==sym and b.boot()==st['boot'] and rx_mono>=st['end_mono'])
  return base(s.P,wire,rx_wall,rx_mono,cw,cn,idx,lw)
 Direct=U.pinload(U.DIRECT,U.DIRECT_PIN,'successor_direct_route')
 route=Direct.DirectRoute(('UM',sym),url,sym,sym.lower()+'@kline_1m',parser,s.P.safe_json)
 j=u.load('successor_native_journal',u.N/'journal_candidate.py');t=u.load('successor_transport',u.T)
 return b,CS,P,j,t,s,route
def fence_stat(P,sym,auth_path,identity_path):
 root=P.ROOT/'source-fences';S.private_root(root);path=root/(sym+'.lock');s=path.lstat()
 need(path.resolve()==path and stat.S_ISREG(s.st_mode) and stat.S_IMODE(s.st_mode)==0o600 and s.st_uid==os.getuid() and s.st_size==0)
 # Exact known-cooperative custody evidence: initial R3 source code used
 # O_EXCL and created DB/identity afterward. No adversarial inode claim.
 before=auth_path.lstat();after=identity_path.lstat()
 need(before.st_mtime_ns<=s.st_mtime_ns<=s.st_ctime_ns<=after.st_mtime_ns)
 return path,[s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns]
def acquire_existing(path,expected):
 fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW)
 try:
  verify_existing(path,expected,fd);fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB);verify_existing(path,expected,fd);return fd
 except Exception:os.close(fd);raise
def verify_existing(path,expected,fd):
 s=os.fstat(fd);t=path.lstat()
 need(path.resolve()==path and stat.S_ISREG(t.st_mode) and stat.S_IMODE(t.st_mode)==0o600 and t.st_uid==os.getuid() and [s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns]==expected==[t.st_dev,t.st_ino,t.st_size,t.st_mtime_ns,t.st_ctime_ns])
def predecessor():
 need(R==DEPLOY and all(U.sha(OLD/n)==v for n,v in OLD_PINS.items()) and old_unit())
 records={n:private(OLD/n) for n in OLD_MARKERS};r={n:parse(x) for n,x in records.items()};pure_terminal(r)
 a=r['source-authorized.private.json'];d=r['source-identity.private.json'];review=r['standalone-review.private.json']
 authsha=hashlib.sha256(records['source-authorized.private.json']).hexdigest()
 need(a['scope']=='ONE_NONFROZEN_UM_SHARED_RESIDENT_SOURCE_LEASE_ONLY' and review['selected_fence_absent'] is True and review['known_same_route_standalone_writers_absent'] is True and review['limit']=='KNOWN_COOPERATIVE_WRITERS_ONLY')
 need(d['namespace']==authsha and d['path']==str(OLD/'live.sqlite') and d['scope']==U.SCOPE and d['source']==a['observed']['source'] and d['lease_end_ns']==a['expires_mono_ns'] and time.monotonic_ns()<d['lease_end_ns'])
 b,CS,P,j,t,s,route=historical_route(a)
 need(b.boot()==d['boot']==review['boot'] and route.source==d['source'] and route.symbol==d['symbol'] and review['route_sha']==hashlib.sha256(route.source.encode()).hexdigest())
 db=OLD/'live.sqlite';dbstat=stat_db(db);need(dbstat[:2]==d['db_identity']);meta=old_metadata(db,d);need(stat_db(db)==dbstat)
 fpath,fstat=fence_stat(P,route.symbol,OLD/'source-authorized.private.json',OLD/'source-identity.private.json')
 prior={'namespace':authsha,'db_stat':dbstat,'metadata':meta,'marker_pins':{n:hashlib.sha256(v).hexdigest() for n,v in records.items()},'fence_stat':fstat,'lease_end_ns':d['lease_end_ns'],'boot':d['boot'],'source_sha':hashlib.sha256(route.source.encode()).hexdigest(),'market_id':a['observed']['market_id']}
 return prior,d,b,CS,P,j,t,s,route,fpath
def light_prior(prior,fpath,fd):
 need(old_unit() and stat_db(OLD/'live.sqlite')==prior['db_stat'])
 need(all(hashlib.sha256(private(OLD/n)).hexdigest()==v for n,v in prior['marker_pins'].items()))
 verify_existing(fpath,prior['fence_stat'],fd)
def census(c,prior,now):
 need(set(c)=={'scope','boot','route_sha','reviewed_ns','known_same_route_standalone_writers_absent','known_predecessor_fence_stat','limit'})
 need(c['scope']=='INDEPENDENT_CURRENT_UM_SUCCESSOR_WRITER_CENSUS' and c['boot']==prior['boot'] and c['route_sha']==prior['source_sha'] and c['known_predecessor_fence_stat']==prior['fence_stat'] and type(c['reviewed_ns'])is int and 0<=now-c['reviewed_ns']<=300*10**9 and c['known_same_route_standalone_writers_absent'] is True and c['limit']=='KNOWN_COOPERATIVE_WRITERS_ONLY_NO_ADVERSARIAL_CUSTODY_CLAIM')
def authorize(a,ob,now):
 need(set(a)=={'scope','observed','created_mono_ns','expires_mono_ns','max_attempts','max_streak'})
 need(a['scope']==AUTH_SCOPE and a['observed']==ob and type(a['created_mono_ns'])is int and 0<=now-a['created_mono_ns']<=300*10**9 and type(a['expires_mono_ns'])is int and now<a['expires_mono_ns']<=ob['prior']['lease_end_ns'] and type(a['max_attempts'])is int and a['max_attempts']==24 and type(a['max_streak'])is int and a['max_streak']==6)
def actual():
 if R!=DEPLOY:return 78
 os.umask(0o077);fd=None;stage='LOCAL_SETUP'
 try:
  S.private_root(R);S.private_root(RESERVATIONS);need(os.getuid()==1000 and Path(sys.executable)==PY and os.environ.get('PYTHONPATH')==str(PYTHONPATH) and not urllib.request.getproxies())
  fs=subprocess.run(['findmnt','-n','-o','FSTYPE','-T',str(R)],capture_output=True,text=True,timeout=3);need(fs.returncode==0 and fs.stdout.strip()=='ext4')
  stage='PREDECESSOR';prior,d,b,CS,P,j,t,s,route,fpath=predecessor();need(C.phase_pins(t))
  authp=R/'source-authorized.private.json';reviewp=R/'standalone-review.private.json';ar,rr=private(authp),private(reviewp);a=parse(ar);census(parse(rr),prior,time.monotonic_ns())
  pins={n:U.sha(R/n) for n in ('admission.py','shared_um.py','resident.py','stage_driver.py')};us=unit_guard()
  ob={'namespace':str(R),'unit':UNIT,'unit_sha':us,'prior':prior,'review_sha':hashlib.sha256(rr).hexdigest(),'local_pins':pins,'phase_pins':{'http':C.HTTP_PIN,'handshake':C.HANDSHAKE_PIN,'socket':C.SOCKET_PIN,'core':C.CORE_PIN,'ssl':C.SSL_PIN}}
  stage='AUTH_CENSUS';authorize(a,ob,time.monotonic_ns())
  need(not any(os.path.lexists(R/n) for n in ('live.sqlite','source-identity.private.json','source-lineage.private.json','resident-reserved.json','resident-terminal.json','resident.lock')))
  stage='FENCE';fd=acquire_existing(fpath,prior['fence_stat']);light_prior(prior,fpath,fd)
  # New immutable successor claim, distinct from old source marker.
  S.marker(RESERVATIONS,prior['namespace']+'.successor.private.json',{'scope':AUTH_SCOPE,'predecessor_namespace':prior['namespace'],'successor_authorization_sha':hashlib.sha256(ar).hexdigest(),'fence_stat':prior['fence_stat'],'ownership':'KNOWN_COOPERATIVE_CUSTODY_ONLY'})
  stage='DB_INIT';j.R=R;db=R/'live.sqlite';need(U.sha(Path(j.__file__))==U.JOURNAL_PIN)
  j.init(db,U.SCOPE,U.CAP,source=route.source)
  authsha=hashlib.sha256(ar).hexdigest();descriptor={'scope':U.SCOPE,'namespace':authsha,'path':str(db),'db_identity':U.inode(db),'source':route.source,'symbol':route.symbol,'boot':prior['boot'],'lease_end_ns':a['expires_mono_ns'],'capacity':U.CAP}
  need(descriptor['db_identity']!=d['db_identity'])
  lineage={'scope':'SAME_PRODUCT_NEW_INDEPENDENT_SOURCE_EPOCH','predecessor_namespace':prior['namespace'],'predecessor_db_identity':d['db_identity'],'successor_namespace':authsha,'successor_db_identity':descriptor['db_identity'],'fence_stat':prior['fence_stat'],'original_lease_end_ns':prior['lease_end_ns'],'old_ledger_reused':False,'cross_gap_economics':False}
  S.marker(R,'source-identity.private.json',descriptor);S.marker(R,'source-lineage.private.json',lineage)
  class Limited(t.ObservedWebSocket):
   def __init__(self,*args,**kw):super().__init__(*args,**kw);self.budget=CS.ControlWindow(('UM','MARKET'))
   def send_frame(self,frame):
    from websocket import ABNF
    kind='PONG' if frame.opcode==ABNF.OPCODE_PONG else 'PING' if frame.opcode==ABNF.OPCODE_PING else 'CONTROL'
    need(self.budget.allow(time.monotonic_ns(),kind));return super().send_frame(frame)
  t.ObservedWebSocket=Limited;s.websocket.enableTrace(False)
  def admission():
   light_prior(prior,fpath,fd);need(private(authp)==ar and private(reviewp)==rr and unit_guard()==us and parse(private(R/'source-identity.private.json'))==descriptor and parse(private(R/'source-lineage.private.json'))==lineage)
   need(U.inode(db)==descriptor['db_identity'] and b.boot()==prior['boot'] and time.monotonic_ns()<descriptor['lease_end_ns'] and C.phase_pins(t) and not urllib.request.getproxies())
  def connector():return t.connect(route.source,timeout=10,redirect_limit=0,sslopt={'cert_reqs':ssl.CERT_REQUIRED,'check_hostname':True})
  stage='RUN';result=S.run(root=R,G=U.driver_G(),T=t,connector=connector,writer_factory=lambda cn,cw:route.writer(j,db,cn,cw,cw),clock=time,guard=lambda:S.metadata_gate(db,U.CAP),pre_connect=lambda:None,scope='INDEPENDENTLY_ADMITTED_REFERENCE_ONLY',max_attempts=24,max_seconds=86400,max_streak=6,live_admission=admission,lease_expiry_ns=a['expires_mono_ns'])
  light_prior(prior,fpath,fd);return 0 if result=='LEASE_EXHAUSTED' else 78
 except Exception:print('UM_SUCCESSOR_HOLD_'+stage,file=sys.stderr);return 78
 finally:
  if fd is not None:os.close(fd)
if __name__=='__main__':raise SystemExit(actual())

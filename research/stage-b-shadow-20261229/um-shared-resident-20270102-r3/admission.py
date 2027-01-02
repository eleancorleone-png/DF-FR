"""Future UM resident admission. Source-only directory cannot execute.
No account access, no economic registry renewal coupling to public source.
"""
from pathlib import Path
import os,sys,time,json,ssl,stat,hashlib,urllib.request,subprocess,re,fcntl
import shared_um as U
import resident as S
import stage_driver as C
H=Path.home();R=Path(__file__).resolve().parent;DEPLOY=U.DEPLOY
UNIT='df-fr-um-shared-resident-20270102-r3.service'
UNIT_PATH=H/'.config/systemd/user'/UNIT
PY=H/'df-fr-wide-shadow-synthetic-20261229-private/readside-r1/venv/bin/python'
PYTHONPATH=H/'df-fr-binance-ws-qualification-20261229-private/venv/lib/python3.12/site-packages'
HTTP=PYTHONPATH/'websocket/_http.py'
AUTH_SCOPE='ONE_NONFROZEN_UM_SHARED_RESIDENT_SOURCE_LEASE_ONLY'
def need(v):U.need(v,'UM_RESIDENT_ADMISSION')
def private(p):
 U.inode(p);r=p.read_bytes();need(0<len(r)<=131072);return r
def unit_guard():
 names=('ActiveState','MainPID','FragmentPath','DropInPaths','NeedDaemonReload','LoadState','ExecStart','Restart','RestartForceExitStatus','RuntimeMaxUSec')
 cmd=['systemctl','--user','show',UNIT]
 for n in names:cmd+=['-p',n]
 z=subprocess.run(cmd,capture_output=True,text=True,timeout=3);need(z.returncode==0)
 q=dict(x.split('=',1) for x in z.stdout.splitlines() if '=' in x)
 need(q['ActiveState'] in ('active','activating') and q['MainPID']==str(os.getpid()) and q['FragmentPath']==str(UNIT_PATH) and q['DropInPaths']=='' and q['NeedDaemonReload']=='no' and q['LoadState']=='loaded')
 need(q['ExecStart'].startswith(f'{{ path={PY} ; argv[]={PY} -B {DEPLOY}/admission.py ; ignore_errors=no ; ') and q['ExecStart'].count('argv[]=')==1 and q['Restart']=='no' and q['RestartForceExitStatus']=='' and q['RuntimeMaxUSec'] in ('1d 2min','86520s'))
 return U.sha(UNIT_PATH)
def authorize(a,ob,now):
 need(set(a)=={'scope','observed','expires_mono_ns','created_mono_ns','lease_seconds','max_attempts','max_streak'})
 need(a['scope']==AUTH_SCOPE and a['observed']==ob and type(a['created_mono_ns']) is int and type(a['expires_mono_ns']) is int and 0<=now-a['created_mono_ns']<=300*10**9 and now<a['expires_mono_ns']<=now+86400*10**9)
 need(type(a['lease_seconds']) is int and a['lease_seconds']==86400 and type(a['max_attempts']) is int and a['max_attempts']==24 and type(a['max_streak']) is int and a['max_streak']==6)
def census(c,boot,route_sha,now):
 need(set(c)=={'scope','boot','route_sha','reviewed_ns','known_same_route_standalone_writers_absent','selected_fence_absent','limit'} and c['scope']=='INDEPENDENT_CURRENT_UM_WRITER_CENSUS' and c['boot']==boot and c['route_sha']==route_sha and type(c['reviewed_ns'])is int and 0<=now-c['reviewed_ns']<=300*10**9 and c['known_same_route_standalone_writers_absent'] is True and c['selected_fence_absent'] is True and c['limit']=='KNOWN_COOPERATIVE_WRITERS_ONLY')
DIRECTORY_NAMES=('directory-authorized.json','directory-attempt.json','UM-raw.private.json','UM-receipt.private.json','batch-prelock.private.json','technical.json')
def directory_proof():
 # No registry call or economic qualification dependency. Exact fixed original
 # public directory capture and typed two-product prelock, current census.
 need(R==DEPLOY)
 orig=U.pinload(U.DIRECTORY_ROOT/'bounded.py',U.DIRECTORY_PIN,'fixed_raw_um_directory')
 b,mark,q,u,p,s,CS,sp,c,P,snap=orig.tools();b.private_root(U.DIRECTORY_ROOT)
 files={n:b.private_file(U.DIRECTORY_ROOT/n) for n in DIRECTORY_NAMES}
 proof={n:hashlib.sha256(v).hexdigest() for n,v in files.items()}
 a,res,st,lock,tech=[b.parse(files[n]) for n in ('directory-authorized.json','directory-attempt.json','UM-receipt.private.json','batch-prelock.private.json','technical.json')]
 raw=files['UM-raw.private.json'];orig.authorization(b,a,st['start_mono'])
 need(res=={'scope':orig.SCOPE,'public_directory_gets':1,'no_retry':True})
 need(q.stamp_valid(st,'UM',b.ENDPOINT,st['epoch'],b.boot(),raw))
 mt=[(U.DIRECTORY_ROOT/n).stat().st_mtime_ns for n in DIRECTORY_NAMES]
 need(mt[0]<=mt[1]<=st['start_wall']<=st['end_wall']<=mt[2]<=mt[3]<=mt[4]<=mt[5]<=time.time_ns())
 need(st['boot']==b.boot() and 0<=time.monotonic_ns()-st['end_mono']<=95*10**9 and 0<=time.time_ns()-st['end_wall']<=95*10**9)
 need(lock['scope']==orig.SCOPE and lock['boot']==b.boot() and lock['execution_authorized'] is False and lock['raw_sha256']==proof['UM-raw.private.json'] and lock['receipt_sha256']==proof['UM-receipt.private.json'])
 pins,excluded=orig.census(b,sp,c,P,U.DIRECTORY_ROOT/'batch-prelock.private.json')
 need(pins==lock['census_pins'] and sorted(excluded)==lock['excluded'])
 cfg,total,eligible=orig.select(q,u,p,s,CS,raw,excluded)
 need(lock['configs']==cfg and lock['symbols']==[x['identity']['symbol'] for x in cfg] and len(cfg)==2)
 need(tech=={'scope':orig.SCOPE,'status':'PASS_NONFROZEN_UM_DIRECTORY_PRELOCK_ONLY','requested':1,'selected':2,'total':total,'eligible':eligible,'ws_connections':0,'account_requests':0,'real_orders':0,'raw_values_output':0,'data_hashes_output':0})
 need(all(hashlib.sha256(b.private_file(U.DIRECTORY_ROOT/n)).hexdigest()==v for n,v in proof.items()))
 us=q.full_symbols(u,CS,u.full_raw(raw),'UM')
 j=u.load('shared_um_existing_writer',u.N/'journal_candidate.py');t=u.load('shared_um_existing_transport',u.T)
 return b,u,p,s,CS,P,j,t,cfg,st,us,proof
def fresh_initial(st,b):
 return st['boot']==b.boot() and 0<=time.monotonic_ns()-st['end_mono']<=95*10**9 and 0<=time.time_ns()-st['end_wall']<=95*10**9
def fence_path(P,sym):
 need(type(sym)is str and re.fullmatch('[A-Z0-9]{1,30}USDT',sym) is not None and sym not in ('BTCUSDT','ETHUSDT','SOLUSDT'))
 root=P.ROOT/'source-fences';st=root.lstat()
 need(root.resolve()==root and stat.S_ISDIR(st.st_mode) and stat.S_IMODE(st.st_mode)==0o700 and st.st_uid==os.getuid())
 return root/(sym+'.lock')
def sole_fence(P,sym):
 # Same existing cooperative fence namespace; only actual admitted owner
 # first-creates it after final valid directory proof. O_EXCL rejects races.
 path=fence_path(P,sym);fd=os.open(path,os.O_CREAT|os.O_EXCL|os.O_RDWR|os.O_NOFOLLOW,0o600)
 try:
  s=os.fstat(fd);t=path.lstat()
  need(stat.S_ISREG(s.st_mode) and stat.S_IMODE(s.st_mode)==0o600 and s.st_uid==os.getuid() and (s.st_dev,s.st_ino)==(t.st_dev,t.st_ino) and path.resolve()==path)
  fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB);os.fsync(fd)
  dfd=os.open(path.parent,os.O_DIRECTORY)
  try:os.fsync(dfd)
  finally:os.close(dfd)
  return fd
 except Exception:os.close(fd);raise
def verify_fence(P,sym,fd):
 path=fence_path(P,sym);s=os.fstat(fd);t=path.lstat()
 need(path.resolve()==path and stat.S_ISREG(t.st_mode) and stat.S_IMODE(t.st_mode)==0o600 and t.st_uid==os.getuid() and (s.st_dev,s.st_ino)==(t.st_dev,t.st_ino))
def actual():
 if R!=DEPLOY:return 78
 os.umask(0o077);fence=None;stage='LOCAL_SETUP'
 try:
  need(R.resolve()==R and stat.S_IMODE(R.stat().st_mode)==0o700 and R.stat().st_uid==os.getuid() and os.getuid()==1000 and Path(sys.executable)==PY and os.environ.get('PYTHONPATH')==str(PYTHONPATH))
  fs=subprocess.run(['findmnt','-n','-o','FSTYPE','-T',str(R)],capture_output=True,text=True,timeout=3);need(fs.returncode==0 and fs.stdout.strip()=='ext4')
  need(U.verified_source_pins() and U.sha(HTTP)==C.HTTP_PIN and not urllib.request.getproxies())
  stage='DIRECTORY_PROOF';b,u,p,s,CS,P,j,t,cfg,st,us,pins=directory_proof()
  need(fresh_initial(st,b))
  route=U.acquisition_route(cfg[0],p,s,us,b,st,time.monotonic_ns(),time.time_ns())
  boot=b.boot();route_sha=hashlib.sha256(route.source.encode()).hexdigest()
  stage='AUTH_CENSUS';auth_path=R/'source-authorized.private.json';census_path=R/'standalone-review.private.json'
  raw=private(auth_path);review=private(census_path);a=json.loads(raw);rv=json.loads(review);census(rv,boot,route_sha,time.monotonic_ns())
  unit_sha=unit_guard();auth_sha=hashlib.sha256(raw).hexdigest()
  local_pins={n:U.sha(R/n) for n in ('admission.py','resident.py','stage_driver.py','shared_um.py')}
  ob={'namespace':str(R),'unit':UNIT,'unit_sha':unit_sha,'boot':boot,'source':route.source,'market_id':cfg[0]['market_id'],'directory_proof_pins':pins,'review_sha':hashlib.sha256(review).hexdigest(),'local_pins':local_pins,'http_dependency_sha':C.HTTP_PIN,'directory_capture_sha':U.DIRECTORY_PIN,'direct_route_sha':U.DIRECT_PIN}
  authorize(a,ob,time.monotonic_ns())
  need(not any(os.path.lexists(R/n) for n in ('live.sqlite','source-identity.private.json','resident-reserved.json','resident-terminal.json','resident.lock')))
  stage='FENCE';need(not os.path.lexists(fence_path(P,route.symbol)));fence=sole_fence(P,route.symbol)
  need(fresh_initial(st,b))
  # Same reviewed transport and venue control-message budget; no extra pings.
  class Limited(t.ObservedWebSocket):
   def __init__(self,*args,**kw):super().__init__(*args,**kw);self.budget=CS.ControlWindow(('UM','MARKET'))
   def send_frame(self,frame):
    from websocket import ABNF
    kind='PONG' if frame.opcode==ABNF.OPCODE_PONG else 'PING' if frame.opcode==ABNF.OPCODE_PING else 'CONTROL'
    need(self.budget.allow(time.monotonic_ns(),kind));return super().send_frame(frame)
  t.ObservedWebSocket=Limited;s.websocket.enableTrace(False);j.R=R;db=R/'live.sqlite'
  need(U.sha(Path(j.__file__))==U.JOURNAL_PIN)
  stage='DB_INIT';j.init(db,U.SCOPE,U.CAP,source=route.source)
  descriptor={'scope':U.SCOPE,'namespace':auth_sha,'path':str(db),'db_identity':U.inode(db),'source':route.source,'symbol':route.symbol,'boot':boot,'lease_end_ns':a['expires_mono_ns'],'capacity':U.CAP}
  S.marker(R,'source-identity.private.json',descriptor)
  def live_admission():
   verify_fence(P,route.symbol,fence)
   need(private(auth_path)==raw and private(census_path)==review and private(R/'source-identity.private.json') and json.loads(private(R/'source-identity.private.json'))==descriptor and unit_guard()==unit_sha)
   need(U.inode(db)==descriptor['db_identity'] and b.boot()==boot and time.monotonic_ns()<descriptor['lease_end_ns'] and U.sha(HTTP)==C.HTTP_PIN and not urllib.request.getproxies())
   need(all(U.sha(R/n)==v for n,v in local_pins.items()))
   # Source proof is immutable initial identity, not a requirement to renew
   # economic tier registry on each reconnect. Same route/fence/boot only.
  def guard():S.metadata_gate(db,U.CAP)
  first=[True]
  def connector():
   if first[0]:need(fresh_initial(st,b));first[0]=False
   return t.connect(route.source,timeout=10,redirect_limit=0,sslopt={'cert_reqs':ssl.CERT_REQUIRED,'check_hostname':True})
  stage='RUN';result=S.run(root=R,G=U.driver_G(),T=t,connector=connector,writer_factory=lambda cn,cw:route.writer(j,db,cn,cw,cw),clock=time,guard=guard,pre_connect=lambda:None,scope='INDEPENDENTLY_ADMITTED_REFERENCE_ONLY',max_attempts=24,max_seconds=86400,max_streak=6,live_admission=live_admission,lease_expiry_ns=a['expires_mono_ns'])
  return 0 if result=='LEASE_EXHAUSTED' else 78
 except Exception:
  print('UM_RESIDENT_HOLD_'+stage,file=sys.stderr);return 78
 finally:
  if fence is not None:os.close(fence)
if __name__=='__main__':raise SystemExit(actual())

"""Root-only arming command. No network or service start.
Invocations without exact flag refuse. Run only with new review approval;
a stale or partial arm is a HOLD, never overwrite/retry."""
import os,sys,hashlib,time,json,subprocess
from pathlib import Path
import census as C
def put(path,raw):
 fd=os.open(path,os.O_CREAT|os.O_EXCL|os.O_WRONLY|os.O_NOFOLLOW,0o600)
 with os.fdopen(fd,'wb') as f:f.write(raw);f.flush();os.fsync(f.fileno())
 fd=os.open(path.parent,os.O_DIRECTORY);os.fsync(fd);os.close(fd)
def wire(x):return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()+b'\n'
def arm():
 if sys.argv[1:]!=['--root-approved-distinct-mark-successor-arm-only']:return 78
 os.umask(0o077);fd=None;stage='CENSUS'
 try:
  C.need(C.check()==0)
  sys.path.insert(0,str(C.DEPLOY));import admission as A
  stage='PREPARE';C.need(all(C.sha(C.DEPLOY/n)==v for n,v in C.PINS.items()))
  cfg,prior,records=A.source_proof();allowed=C.units(A);C.proc_census(cfg['source'],allowed)
  fd=A.existing_fence(cfg['symbol'],prior);A.light_prior(cfg,prior,records,fd)
  C.need(not any(os.path.lexists(p) for p in (A.UNIT_PATH,C.DEPLOY/'mark-authorized.private.json',C.DEPLOY/'standalone-review.private.json')))
  stage='UNIT_FILES';put(A.UNIT_PATH,(C.DEPLOY/'unit.service.candidate').read_bytes());C.need(C.sha(A.UNIT_PATH)==C.PINS['unit.service.candidate'])
  z=subprocess.run(['systemctl','--user','daemon-reload'],capture_output=True,timeout=10);C.need(z.returncode==0)
  q=A.unit_meta(A.UNIT);C.need(q['ActiveState']=='inactive' and q['MainPID']=='0' and q['FragmentPath']==str(A.UNIT_PATH) and q['DropInPaths']=='' and q['NeedDaemonReload']=='no' and q['LoadState']=='loaded' and q['Restart']=='no' and q['ExecStart'].startswith(f'{{ path={A.PY} ; argv[]={A.PY} -B {C.DEPLOY}/admission.py ; ignore_errors=no ; ') and q['ExecStart'].count('argv[]=')==1)
  stage='REVIEW';C.need(C.units(A)==allowed);A.light_prior(cfg,prior,records,fd)
  tick=time.monotonic_ns();review={'scope':'INDEPENDENT_CURRENT_MARK_SUCCESSOR_WRITER_CENSUS','boot':prior['boot'],'route_sha':prior['route_sha'],'reviewed_ns':tick,'known_same_mark_route_writers_absent':True,'known_predecessor_fence_stat':prior['fence_stat'],'limit':'KNOWN_COOPERATIVE_WRITERS_ONLY'}
  A.census(review,prior,tick);rev=wire(review);put(C.DEPLOY/'standalone-review.private.json',rev)
  pins={n:C.PINS[n] for n in ('admission.py','mark_shared.py','resident.py','stage_driver.py')}
  ob={'namespace':str(C.DEPLOY),'unit':A.UNIT,'unit_sha':C.PINS['unit.service.candidate'],'prior':prior,'local_pins':pins,'review_sha':hashlib.sha256(rev).hexdigest(),'base_pin':A.M.BASE_PIN,'window_pin':A.M.WINDOW_PIN,'phase_pins':{'http':A.C.HTTP_PIN,'handshake':A.C.HANDSHAKE_PIN,'socket':A.C.SOCKET_PIN,'core':A.C.CORE_PIN,'ssl':A.C.SSL_PIN}}
  stage='AUTH';a={'scope':A.AUTH_SCOPE,'observed':ob,'created_mono_ns':tick,'expires_mono_ns':prior['lease_end_ns'],'max_attempts':21,'max_streak':6}
  A.authorize(a,ob,time.monotonic_ns());put(C.DEPLOY/'mark-authorized.private.json',wire(a))
  print('ARMED_ONLY_NO_NETWORK_NO_START');return 0
 except Exception:
  print('HOLD_ARM_NO_RETRY_'+stage);return 78
 finally:
  if fd is not None:os.close(fd)
if __name__=='__main__':raise SystemExit(arm())

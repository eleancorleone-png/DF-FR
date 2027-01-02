'''Exact UM R2 source-only local admission census; no network, service start or account data.'''
import os,sys,json,stat,time,hashlib,shutil,subprocess,importlib
from pathlib import Path
H=Path.home();R=Path(__file__).resolve().parent
C=H/'df-fr-um-shared-resident-20270102-source-only-r3'
NEW=H/'df-fr-um-shared-resident-20270102-future-private-r3'
UNIT='df-fr-um-shared-resident-20270102-r3.service'
UNIT_PATH=H/'.config/systemd/user'/UNIT
DIR=H/'df-fr-market-scale-um-shared-resident-directory-20270102-private-r3'
PY=H/'df-fr-wide-shadow-synthetic-20261229-private/readside-r1/venv/bin/python'
PYTHONPATH=H/'df-fr-binance-ws-qualification-20261229-private/venv/lib/python3.12/site-packages'
PINS={'admission.py':'96c8b1f46f5afa72ebb2d00d604c3b290e08f513cd929e251302c7a7647f097b','shared_um.py':'0fad5f7846b5416def7d754a676b62040e63cc88491e61acd55e46e327118df9','resident.py':'5e9b16a73758ded559f869fad1156d02a2c4ce91db2ca5952c0ca81ad95cdbd2','stage_driver.py':'5a226b76cd5f834b0e68f3e092e71438484ad1f0ea6ac5bd0fb8c1cd22fe4059','unit.service.candidate':'8db29d867ae77c005665da01b933813d49bc29bf1945d14351bc76e75eebc627'}
PROBE_PIN='06818acdd361c522efd6cac95a406d333d46f0bcedfc0cad2b5664b0c95361ab'
OLD_SOL='df-fr-usdm-source.service'
OLD_PY=PYTHONPATH.parents[2]/'bin/python'
OLD_SCRIPT=H/'df-fr-usdm-transport-recovery-r2-20261229-private/recover-service.py'
def need(v):
 if not v:raise ValueError('HOLD')
def sha(p):
 need(p.resolve()==p and stat.S_ISREG(p.lstat().st_mode));return hashlib.sha256(p.read_bytes()).hexdigest()
def private_root(p):
 need(p.resolve()==p and stat.S_ISDIR(p.lstat().st_mode) and stat.S_IMODE(p.stat().st_mode)==0o700 and p.stat().st_uid==os.getuid())
def candidate(path):
 need(sha(R/'noncreating_probe.py')==PROBE_PIN)
 for n,d in PINS.items():
  if path==NEW and n=='unit.service.candidate':continue
  need(sha(path/n)==d)
 sys.path.insert(0,str(path));A=importlib.import_module('admission');need(A.R==path and A.DEPLOY==NEW and A.UNIT==UNIT and A.U.DIRECTORY_ROOT==DIR and A.U.verified_source_pins() and A.U.sha(A.HTTP)==A.C.HTTP_PIN)
 return A
def unit_metadata(unit):
 z=subprocess.run(['systemctl','--user','show',unit,'-p','ActiveState','-p','MainPID','-p','ExecStart','-p','FragmentPath','-p','DropInPaths','-p','NeedDaemonReload','-p','LoadState','-p','Restart'],capture_output=True,text=True,timeout=4)
 need(z.returncode==0);return dict(x.split('=',1) for x in z.stdout.splitlines() if '=' in x)
def known_sol(q):
 # The only allowed active legacy UM unit; exact configured argv run sol.
 expected=f'{{ path={OLD_PY} ; argv[]={OLD_PY} -B {OLD_SCRIPT} run sol ; ignore_errors=no ; '
 return q['ActiveState']=='active' and q['MainPID'].isdigit() and int(q['MainPID'])>0 and q['ExecStart'].startswith(expected) and q['ExecStart'].count('argv[]=')==1 and q['FragmentPath']==str(H/'.config/systemd/user'/OLD_SOL)
def current_units():
 new=unit_metadata(UNIT);need(new['ActiveState'] in ('inactive','failed') and new['MainPID']=='0' and new['LoadState']=='loaded' and new['NeedDaemonReload']=='no' and new['DropInPaths']=='' and new['Restart']=='no' and new['FragmentPath']==str(UNIT_PATH) and sha(UNIT_PATH)==PINS['unit.service.candidate'])
 expected=f'{{ path={PY} ; argv[]={PY} -B {NEW}/admission.py ; ignore_errors=no ; '
 need(new['ExecStart'].startswith(expected) and new['ExecStart'].count('argv[]=')==1)
 z=subprocess.run(['systemctl','--user','list-units','--all','--type=service','--plain','--no-legend','df-fr*'],capture_output=True,text=True,timeout=5);need(z.returncode==0)
 active=0
 for line in z.stdout.splitlines():
  f=line.split()
  if not f:continue
  need(len(f)>=4)
  if not ('um' in f[0] or 'usdm' in f[0] or 'futures' in f[0]):continue
  if f[2] in ('inactive','failed'):continue
  need(f[0]==OLD_SOL and known_sol(unit_metadata(OLD_SOL)));active+=1
 need(active<=1);return active
def is_known_sol_proc(args):
 s=os.fsencode(str(OLD_SCRIPT));return s in args and args[-2:]==[b'run',b'sol']
def proc_census(route,sym):
 route=os.fsencode(route); sym=os.fsencode(sym.lower());checked=0
 for p in Path('/proc').iterdir():
  if not p.name.isdecimal() or int(p.name)==os.getpid():continue
  try:
   if p.stat().st_uid!=os.getuid():continue
   with (p/'cmdline').open('rb') as f:raw=f.read(65537)
   need(len(raw)<=65536)
  except (FileNotFoundError,ProcessLookupError):continue
  checked+=1;args=[a for a in raw.split(b'\0') if a]
  if is_known_sol_proc(args):continue
  need(route not in raw)
  for a in args:
   aa=a.lower()
   related=b'df-fr' in aa and (b'-um-' in aa or b'-usdm-' in aa or b'coinm' in aa or b'futures' in aa)
   if related and aa.endswith((b'/admission.py',b'/bounded.py',b'/recover-service.py',b'/service.py',b'/persistent.py',b'/collector.py',b'/resident.py')):raise ValueError('UNKNOWN_STANDALONE_SOURCE')
  del raw,args
 need(checked>0);return checked
def write_once(p,obj):
 fd=os.open(p,os.O_CREAT|os.O_EXCL|os.O_WRONLY|os.O_NOFOLLOW,0o600)
 with os.fdopen(fd,'w') as f:json.dump(obj,f,sort_keys=True,allow_nan=False);f.write('\n');f.flush();os.fsync(f.fileno())
 fd=os.open(p.parent,os.O_DIRECTORY)
 try:os.fsync(fd)
 finally:os.close(fd)
def actual():
 os.umask(0o077);stage='PINS'
 try:
  private_root(R);private_root(NEW);need(os.getuid()==1000 and Path(sys.executable)==PY and os.environ.get('PYTHONPATH')==str(PYTHONPATH));A=candidate(NEW)
  stage='TARGET';need(not any(os.path.lexists(NEW/n) for n in ('live.sqlite','source-identity.private.json','resident-reserved.json','resident-terminal.json','resident.lock','source-authorized.private.json','standalone-review.private.json')))
  need(not os.path.lexists(R/'admission-metadata.private.json'))
  fs=subprocess.run(['findmnt','-n','-o','FSTYPE','-T',str(NEW)],capture_output=True,text=True,timeout=3);need(fs.returncode==0 and fs.stdout.strip()=='ext4')
  need(min(shutil.disk_usage(NEW).free,shutil.disk_usage('/mnt/d').free)>=1024**3)
  stage='DIRECTORY_PROOF';b,u,p,s,CS,P,j,t,cfg,st,us,pins=A.directory_proof();need(A.fresh_initial(st,b));sym,route=A.U.route_identity(cfg[0]);need(sym in us)
  stage='CURRENT_CENSUS';active=current_units();checked=proc_census(route,sym)
  stage='FENCE_ABSENT_NONCREATING';import noncreating_probe as probe
  selected_fence=probe.absent(P.ROOT,sym);need(selected_fence==A.fence_path(P,sym))
  # Do not create/acquire fence here. Actual owner atomically O_EXCL creates after fresh directory reproof.
  stage='FRESH_FINAL';need(A.fresh_initial(st,b));need(current_units()==active);need(not any(os.path.lexists(NEW/n) for n in ('live.sqlite','source-identity.private.json','source-authorized.private.json','standalone-review.private.json')))
  need(probe.absent(P.ROOT,sym)==selected_fence)
  boot=b.boot();route_sha=hashlib.sha256(route.encode()).hexdigest();tick=time.monotonic_ns()
  review={'scope':'INDEPENDENT_CURRENT_UM_WRITER_CENSUS','boot':boot,'route_sha':route_sha,'reviewed_ns':tick,'known_same_route_standalone_writers_absent':True,'selected_fence_absent':True,'limit':'KNOWN_COOPERATIVE_WRITERS_ONLY'}
  A.census(review,boot,route_sha,tick)
  write_once(NEW/'standalone-review.private.json',review)
  ob={'namespace':str(NEW),'unit':UNIT,'unit_sha':PINS['unit.service.candidate'],'boot':boot,'source':route,'market_id':cfg[0]['market_id'],'directory_proof_pins':pins,'review_sha':sha(NEW/'standalone-review.private.json'),'local_pins':{n:PINS[n] for n in ('admission.py','resident.py','stage_driver.py','shared_um.py')},'http_dependency_sha':A.C.HTTP_PIN,'directory_capture_sha':A.U.DIRECTORY_PIN,'direct_route_sha':A.U.DIRECT_PIN}
  write_once(R/'admission-metadata.private.json',ob)
  print(json.dumps({'status':'GO_METADATA_ONLY','selected_nonfrozen':True,'known_process_metadata_checked':checked,'known_other_sol_unit_count':active,'selected_fence_absent':True,'source_db_absent':True,'ext4_D_capacity_ok':True,'private_local_receipts':2,'network':0,'raw_output':0,'economic_output':0}))
  return 0
 except Exception:
  print(json.dumps({'status':'HOLD_METADATA_ONLY','stage':stage,'network':0,'raw_output':0,'economic_output':0}));return 78
def cold():
 private_root(R);A=candidate(C);need(A.actual()==78 and A.U.DIRECTORY_ROOT==DIR)
 # Exact SOL allowlist path/arguments, no arbitrary process exception.
 need(is_known_sol_proc([b'p',os.fsencode(str(OLD_SCRIPT)),b'run',b'sol']) and not is_known_sol_proc([b'p',os.fsencode(str(OLD_SCRIPT)),b'run',b'other']))
 import noncreating_probe as probe
 need(callable(probe.absent))
 print('PASS_SOURCE_ONLY_PINS_SOL_SCOPE_AND_NONCREATING_FENCE');return 0
if __name__=='__main__':
 if sys.argv[1:]==['--actual-metadata-only']:raise SystemExit(actual())
 if sys.argv[1:]==['--source-only']:raise SystemExit(cold())
 raise SystemExit(78)

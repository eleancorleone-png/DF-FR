"""Exact sealed Mark successor local metadata and cooperative writer census.
No network or launch; output only constant state/bounded positive counts."""
import os,sys,time,hashlib,subprocess,shutil,json
from pathlib import Path
H=Path.home();R=Path(__file__).resolve().parent
DEPLOY=H/'df-fr-um-shared-mark-funding-successor-20270102-future-private-r3'
PINS={'admission.py':'28d27228f4c3b7f1acc1fa184c300c429fb8e8be64e102f35a7f0cba462d83a0','controls.py':'d1b76b732a91ad674ee8ce8886075af4bff7ec971e2be195a42558346b2d072e','mark_shared.py':'7606ecec5bb92f21d0e751b880d1ffd3ca2dac28901b4e5d930adac14db5c2c3','resident.py':'b43147b819a29d0e93df375f8777b32377fc6bb7b0ac894444483e56e0cba878','stage_driver.py':'3e3eb4e313ff6db002745b45d926dfe2c21147e87641a55874d83aa36bd2644c','unit.service.candidate':'60b848ee408d2cff3de1e25a792e7d4496839f3c8ea8c894590410180d03a102'}
KUNIT='df-fr-um-shared-resident-successor-20270102-r4.service';OLD_SOL='df-fr-usdm-source.service'
OLD_SCRIPT=H/'df-fr-usdm-transport-recovery-r2-20261229-private/recover-service.py'
KPIN='8a22f6734998804be57beb9d506e710bd38ed7372ab6347ca5933f22b09e37fe'
def need(x):
 if not x:raise ValueError('HOLD')
def sha(p):
 need(p.resolve()==p and p.is_file());return hashlib.sha256(p.read_bytes()).hexdigest()
def units(A):
 q=A.unit_meta(A.UNIT);need(q['ActiveState'] in ('inactive','failed') and q['MainPID']=='0')
 z=subprocess.run(['systemctl','--user','list-units','--all','--type=service','--plain','--no-legend','df-fr*'],capture_output=True,text=True,timeout=5);need(z.returncode==0)
 allowed={}
 for line in z.stdout.splitlines():
  f=line.split()
  if not f:continue
  need(len(f)>=4)
  if not any(x in f[0] for x in ('um','usdm','futures','mark','funding')) or f[2] in ('inactive','failed'):continue
  q=A.unit_meta(f[0]);need(q['ActiveState']=='active' and q['MainPID'].isdigit() and int(q['MainPID'])>0)
  if f[0]==KUNIT:
   path=H/'.config/systemd/user'/KUNIT
   need(sha(path)==KPIN and q['FragmentPath']==str(path) and q['DropInPaths']=='' and q['NeedDaemonReload']=='no' and q['Restart']=='no' and q['NRestarts']=='0' and q['ExecStart'].startswith(f'{{ path={A.PY} ; argv[]={A.PY} -B {A.SUCCESSOR}/admission.py ; ignore_errors=no ; ') and q['ExecStart'].count('argv[]=')==1)
   allowed[int(q['MainPID'])]=os.fsencode(str(A.SUCCESSOR/'admission.py'))
  elif f[0]==OLD_SOL:
   py=A.PYTHONPATH.parents[2]/'bin/python'
   need(q['FragmentPath']==str(H/'.config/systemd/user'/OLD_SOL) and q['ExecStart'].startswith(f'{{ path={py} ; argv[]={py} -B {OLD_SCRIPT} run sol ; ignore_errors=no ; ') and q['ExecStart'].count('argv[]=')==1)
   allowed[int(q['MainPID'])]=os.fsencode(str(OLD_SCRIPT))
  else:raise ValueError('UNKNOWN_ACTIVE_WRITER')
 return allowed
def proc_census(route,allowed):
 route=os.fsencode(route);checked=0
 for p in Path('/proc').iterdir():
  if not p.name.isdecimal() or int(p.name)==os.getpid():continue
  try:
   if p.stat().st_uid!=os.getuid():continue
   with (p/'cmdline').open('rb') as f:raw=f.read(65537)
   need(len(raw)<=65536)
  except (FileNotFoundError,ProcessLookupError):continue
  checked+=1;args=[a for a in raw.split(b'\0') if a]
  if int(p.name) in allowed and allowed[int(p.name)] in args:continue
  need(route not in raw)
  for a in args:
   aa=a.lower()
   if b'df-fr' in aa and any(x in aa for x in (b'-um-',b'-usdm-',b'coinm',b'futures',b'mark',b'funding')) and aa.endswith((b'/admission.py',b'/bounded.py',b'/recover-service.py',b'/service.py',b'/persistent.py',b'/collector.py',b'/resident.py',b'/source.py')):raise ValueError('UNKNOWN_STANDALONE_SOURCE')
 need(checked>0);return checked
def check():
 os.umask(0o077);stage='PINS';fd=None
 try:
  need(all(sha(DEPLOY/n)==v for n,v in PINS.items()))
  sys.path.insert(0,str(DEPLOY));import admission as A
  need(A.R==DEPLOY and A.DEPLOY==DEPLOY and A.M.DEPLOY==DEPLOY and Path(sys.executable)==A.PY and os.environ.get('PYTHONPATH')==str(A.PYTHONPATH))
  A.M.root_private(DEPLOY);A.M.root_private(R)
  stage='ABSENT_NEW';need(not any(os.path.lexists(DEPLOY/n) for n in ('mark-authorized.private.json','standalone-review.private.json','lane-000','mark-lineage.private.json','mark-identity.private.json','resident-reserved.json','resident-terminal.json','resident.lock','successor-reserved.private.json')))
  fs=subprocess.run(['findmnt','-n','-o','FSTYPE','-T',str(DEPLOY)],capture_output=True,text=True,timeout=3);need(fs.returncode==0 and fs.stdout.strip()=='ext4' and min(shutil.disk_usage(DEPLOY).free,shutil.disk_usage('/mnt/d').free)>=1024**3)
  stage='SEALED_PROOF';cfg,prior,records=A.source_proof()
  stage='CENSUS';allowed=units(A);checked=proc_census(cfg['source'],allowed)
  stage='FENCE';fd=A.existing_fence(cfg['symbol'],prior);A.light_prior(cfg,prior,records,fd)
  stage='FINAL';need(units(A)==allowed and time.monotonic_ns()<prior['lease_end_ns'])
  tick=time.monotonic_ns();review={'scope':'INDEPENDENT_CURRENT_MARK_SUCCESSOR_WRITER_CENSUS','boot':prior['boot'],'route_sha':prior['route_sha'],'reviewed_ns':tick,'known_same_mark_route_writers_absent':True,'known_predecessor_fence_stat':prior['fence_stat'],'limit':'KNOWN_COOPERATIVE_WRITERS_ONLY'}
  A.census(review,prior,tick)
  # Deliberately only a read-only check; root re-runs immediately before its one authorization.
  print(json.dumps({'status':'GO_METADATA_ONLY','eligible':True,'sealed_witnesses':915,'remaining_attempts':21,'lease_headroom_s':(prior['lease_end_ns']-time.monotonic_ns())//10**9,'known_processes_checked':checked,'known_nonmark_units':len(allowed),'old_fence_lock_available':True,'new_source_absent':True,'network':0}))
  return 0
 except Exception:
  print(json.dumps({'status':'HOLD_METADATA_ONLY','stage':stage,'eligible':False,'network':0}));return 78
 finally:
  if fd is not None:os.close(fd)
if __name__=='__main__':raise SystemExit(check() if sys.argv[1:]==['--actual-metadata-only'] else 78)

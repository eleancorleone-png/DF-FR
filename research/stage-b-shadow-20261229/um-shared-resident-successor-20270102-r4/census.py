'''Exact UM R2 source-only local admission census; no network, service start or account data.'''
import os,sys,json,stat,time,hashlib,shutil,subprocess,importlib
from pathlib import Path
H=Path.home();R=Path(__file__).resolve().parent
C=H/'df-fr-um-shared-resident-successor-20270102-source-only-r4'
NEW=H/'df-fr-um-shared-resident-successor-20270102-future-private-r4'
UNIT='df-fr-um-shared-resident-successor-20270102-r4.service'
UNIT_PATH=H/'.config/systemd/user'/UNIT
DIR=H/'df-fr-market-scale-um-shared-resident-directory-20270102-private-r3'
PY=H/'df-fr-wide-shadow-synthetic-20261229-private/readside-r1/venv/bin/python'
PYTHONPATH=H/'df-fr-binance-ws-qualification-20261229-private/venv/lib/python3.12/site-packages'
PINS={'admission.py':'fdd71ec03abb1fcff88c6f3b9b8ee62bc271767890df89bada7c7e08278f327f','shared_um.py':'a4c428e24489a50d213b4323509555e0a1f01593f534b87b98d586e761c92acb','resident.py':'e7f0fbf1f6424795799c9de0b87d7121103ebfbc57159c35a0e665f0698d0623','stage_driver.py':'3e3eb4e313ff6db002745b45d926dfe2c21147e87641a55874d83aa36bd2644c','unit.service.candidate':'8a22f6734998804be57beb9d506e710bd38ed7372ab6347ca5933f22b09e37fe'}
PROBE_PIN='06818acdd361c522efd6cac95a406d333d46f0bcedfc0cad2b5664b0c95361ab'
OLD_SOL='df-fr-usdm-source.service'
OLD_PY=PYTHONPATH.parents[2]/'bin/python'
OLD_SCRIPT=H/'df-fr-usdm-transport-recovery-r2-20261229-private/recover-service.py'
MARK_UNIT='df-fr-um-shared-mark-funding-20270102-r2.service'
MARK=H/'df-fr-um-shared-mark-funding-20270102-future-private-r2'
MARK_UNIT_PATH=H/'.config/systemd/user'/MARK_UNIT
MARK_UNIT_PIN='71c8a696fbeddc6354e2cabd0470a89f8d5a29bee19a78cf21ef4e8ea5add9a8'
MARK_PINS={'admission.py':'ab3b0ce38ee5cfb6dcb2224da4b88046ad536ff6d9c175413dbac163aea4e917','mark_shared.py':'6e7817237d285c9018fbeb798d75677ad62bef8c77bba91b7a6ef8c013837668','resident.py':'fbe5375115a87908c2382b9eb32af783f5d71258211e9d3b59a472761ab9a979','stage_driver.py':'5a226b76cd5f834b0e68f3e092e71438484ad1f0ea6ac5bd0fb8c1cd22fe4059'}
def need(v):
 if not v:raise ValueError('HOLD')
def sha(p):
 need(p.resolve()==p and stat.S_ISREG(p.lstat().st_mode));return hashlib.sha256(p.read_bytes()).hexdigest()
def private_root(p):
 need(p.resolve()==p and stat.S_ISDIR(p.lstat().st_mode) and stat.S_IMODE(p.stat().st_mode)==0o700 and p.stat().st_uid==os.getuid())
def candidate(path):
 for n,d in PINS.items():
  if path==NEW and n=='unit.service.candidate':continue
  need(sha(path/n)==d)
 sys.path.insert(0,str(path));A=importlib.import_module('admission');need(A.R==path and A.DEPLOY==NEW and A.UNIT==UNIT and A.DIR==DIR and A.U.verified_source_pins())
 return A
def unit_metadata(unit):
 z=subprocess.run(['systemctl','--user','show',unit,'-p','ActiveState','-p','MainPID','-p','ExecStart','-p','FragmentPath','-p','DropInPaths','-p','NeedDaemonReload','-p','LoadState','-p','Restart'],capture_output=True,text=True,timeout=4)
 need(z.returncode==0);return dict(x.split('=',1) for x in z.stdout.splitlines() if '=' in x)
def known_sol(q):
 # The only allowed active legacy UM unit; exact configured argv run sol.
 expected=f'{{ path={OLD_PY} ; argv[]={OLD_PY} -B {OLD_SCRIPT} run sol ; ignore_errors=no ; '
 return q['ActiveState']=='active' and q['MainPID'].isdigit() and int(q['MainPID'])>0 and q['ExecStart'].startswith(expected) and q['ExecStart'].count('argv[]=')==1 and q['FragmentPath']==str(H/'.config/systemd/user'/OLD_SOL)
def known_mark(q,prior,d,A):
 expected=f'{{ path={PY} ; argv[]={PY} -B {MARK}/admission.py ; ignore_errors=no ; '
 need(q['ActiveState']=='active' and q['MainPID'].isdigit() and int(q['MainPID'])>0 and q['ExecStart'].startswith(expected) and q['ExecStart'].count('argv[]=')==1 and q['FragmentPath']==str(MARK_UNIT_PATH) and q['DropInPaths']=='' and q['NeedDaemonReload']=='no' and q['LoadState']=='loaded' and q['Restart']=='no' and sha(MARK_UNIT_PATH)==MARK_UNIT_PIN)
 private_root(MARK);need(all(sha(MARK/n)==v for n,v in MARK_PINS.items()))
 ar=A.private(MARK/'mark-authorized.private.json');a=A.parse(ar);i=A.parse(A.private(MARK/'mark-identity.private.json'));c=i['cfg'];ob=a['observed'];sym=d['symbol']
 need(a['scope']=='ONE_SHARED_NONFROZEN_UM_MARK_ONLY_RESIDENT_LEASE_R2' and ob['namespace']==str(MARK) and ob['unit']==MARK_UNIT and ob['unit_sha']==MARK_UNIT_PIN and ob['local_pins']==MARK_PINS)
 need(i['scope']=='UM_SHARED_MARK_SOURCE_REFERENCE_ONLY' and i['mark_namespace']==hashlib.sha256(ar).hexdigest() and c['kline_namespace']==d['namespace'] and c['kline_db_identity']==d['db_identity'] and c['boot']==d['boot']==ob['boot'] and c['lease_end_ns']==d['lease_end_ns']==ob['kline_lease_end_ns'] and c['symbol']==sym)
 need(ob['kline_identity_sha']==prior['marker_pins']['source-identity.private.json'] and ob['kline_auth_sha']==prior['marker_pins']['source-authorized.private.json'] and ob['mark_route_sha']==hashlib.sha256(c['source'].encode()).hexdigest() and c['contract_id']==prior['market_id'])
 need(c['stream']==sym.lower()+'@markPrice' and c['source']=='wss://fstream.binance.com/market/stream?streams='+c['stream'] and c['source']!=d['source'] and d['source']=='wss://fstream.binance.com/market/ws/'+sym.lower()+'@kline_1m')
 need(i['mark_db_identity']==A.U.inode(MARK/'lane-000/events.sqlite'))
 return int(q['MainPID'])
def current_units(prior,d,A):
 new=unit_metadata(UNIT);need(new['ActiveState'] in ('inactive','failed') and new['MainPID']=='0' and new['LoadState']=='loaded' and new['NeedDaemonReload']=='no' and new['DropInPaths']=='' and new['Restart']=='no' and new['FragmentPath']==str(UNIT_PATH) and sha(UNIT_PATH)==PINS['unit.service.candidate'])
 expected=f'{{ path={PY} ; argv[]={PY} -B {NEW}/admission.py ; ignore_errors=no ; '
 need(new['ExecStart'].startswith(expected) and new['ExecStart'].count('argv[]=')==1)
 z=subprocess.run(['systemctl','--user','list-units','--all','--type=service','--plain','--no-legend','df-fr*'],capture_output=True,text=True,timeout=5);need(z.returncode==0)
 active=0;mark_pid=None
 for line in z.stdout.splitlines():
  f=line.split()
  if not f:continue
  need(len(f)>=4)
  if not ('um' in f[0] or 'usdm' in f[0] or 'futures' in f[0]):continue
  if f[2] in ('inactive','failed'):continue
  if f[0]==OLD_SOL:need(known_sol(unit_metadata(OLD_SOL)));active+=1
  elif f[0]==MARK_UNIT:need(mark_pid is None);mark_pid=known_mark(unit_metadata(MARK_UNIT),prior,d,A)
  else:raise ValueError('UNKNOWN_UM_UNIT')
 need(active<=1);return (active,mark_pid)
def is_known_sol_proc(args):
 s=os.fsencode(str(OLD_SCRIPT));return s in args and args[-2:]==[b'run',b'sol']
def is_known_mark_proc(pid,args,known_pid):
 return known_pid is not None and pid==known_pid and args==[os.fsencode(str(PY)),b'-B',os.fsencode(str(MARK/'admission.py'))]
def proc_census(route,sym,known_mark_pid):
 route=os.fsencode(route); sym=os.fsencode(sym.lower());checked=0
 for p in Path('/proc').iterdir():
  if not p.name.isdecimal() or int(p.name)==os.getpid():continue
  try:
   if p.stat().st_uid!=os.getuid():continue
   with (p/'cmdline').open('rb') as f:raw=f.read(65537)
   need(len(raw)<=65536)
  except (FileNotFoundError,ProcessLookupError):continue
  checked+=1;args=[a for a in raw.split(b'\0') if a]
  if is_known_sol_proc(args) or is_known_mark_proc(int(p.name),args,known_mark_pid):continue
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
 os.umask(0o077);stage='PINS';fd=None
 try:
  private_root(R);private_root(NEW);need(os.getuid()==1000 and Path(sys.executable)==PY and os.environ.get('PYTHONPATH')==str(PYTHONPATH));A=candidate(NEW)
  stage='TARGET';private_root(A.RESERVATIONS)
  absent=('live.sqlite','source-identity.private.json','source-lineage.private.json','resident-reserved.json','resident-terminal.json','resident.lock','source-authorized.private.json','standalone-review.private.json')
  need(not any(os.path.lexists(NEW/n) for n in absent));need(not os.path.lexists(R/'admission-metadata.private.json'))
  fs=subprocess.run(['findmnt','-n','-o','FSTYPE','-T',str(NEW)],capture_output=True,text=True,timeout=3);need(fs.returncode==0 and fs.stdout.strip()=='ext4')
  need(min(shutil.disk_usage(NEW).free,shutil.disk_usage('/mnt/d').free)>=1024**3)
  stage='PREDECESSOR';prior,d,b,CS,P,j,t,s,route,fpath=A.predecessor();need(A.C.phase_pins(t));need(prior['lease_end_ns']-time.monotonic_ns()>300*10**9)
  claim=A.RESERVATIONS/(prior['namespace']+'.successor.private.json');need(not os.path.lexists(claim))
  stage='CURRENT_CENSUS';active=current_units(prior,d,A);checked=proc_census(route.source,route.symbol,active[1])
  stage='READONLY_FENCE_PROOF';fd=A.acquire_existing(fpath,prior['fence_stat']);A.light_prior(prior,fpath,fd)
  need(current_units(prior,d,A)==active);need(not any(os.path.lexists(NEW/n) for n in absent));need(not os.path.lexists(claim));A.verify_existing(fpath,prior['fence_stat'],fd)
  tick=time.monotonic_ns();review={'scope':'INDEPENDENT_CURRENT_UM_SUCCESSOR_WRITER_CENSUS','boot':prior['boot'],'route_sha':prior['source_sha'],'reviewed_ns':tick,'known_same_route_standalone_writers_absent':True,'known_predecessor_fence_stat':prior['fence_stat'],'limit':'KNOWN_COOPERATIVE_WRITERS_ONLY_NO_ADVERSARIAL_CUSTODY_CLAIM'}
  A.census(review,prior,tick);write_once(NEW/'standalone-review.private.json',review)
  ob={'namespace':str(NEW),'unit':UNIT,'unit_sha':PINS['unit.service.candidate'],'prior':prior,'review_sha':sha(NEW/'standalone-review.private.json'),'local_pins':{n:PINS[n] for n in ('admission.py','resident.py','stage_driver.py','shared_um.py')},'phase_pins':{'http':A.C.HTTP_PIN,'handshake':A.C.HANDSHAKE_PIN,'socket':A.C.SOCKET_PIN,'core':A.C.CORE_PIN,'ssl':A.C.SSL_PIN}}
  A.light_prior(prior,fpath,fd);write_once(R/'admission-metadata.private.json',ob)
  print(json.dumps({'status':'GO_METADATA_ONLY','predecessor_closed_unique':25,'predecessor_durable_witnesses':25,'known_process_metadata_checked':checked,'known_other_sol_unit_count':active[0],'known_distinct_mark_companion_count':int(active[1] is not None),'same_route':True,'old_fence_preserved':True,'new_source_db_absent':True,'ext4_D_capacity_ok':True,'private_local_receipts':2,'network':0,'raw_output':0,'economic_output':0}));return 0
 except Exception:
  print(json.dumps({'status':'HOLD_METADATA_ONLY','stage':stage,'network':0,'raw_output':0,'economic_output':0}));return 78
 finally:
  if fd is not None:os.close(fd)
def cold():
 private_root(R);A=candidate(C);need(A.actual()==78 and A.DIR==DIR)
 need(is_known_sol_proc([b'p',os.fsencode(str(OLD_SCRIPT)),b'run',b'sol']) and not is_known_sol_proc([b'p',os.fsencode(str(OLD_SCRIPT)),b'run',b'other']))
 argv=[os.fsencode(str(PY)),b'-B',os.fsencode(str(MARK/'admission.py'))];need(is_known_mark_proc(42,argv,42) and not is_known_mark_proc(43,argv,42) and not is_known_mark_proc(42,argv+[b'extra'],42) and not is_known_mark_proc(42,argv,None))
 print('PASS_SOURCE_ONLY_PINS_SOL_MARK_COMPANION_EXACT_PID_ARGV');return 0
if __name__=='__main__':
 if sys.argv[1:]==['--actual-metadata-only']:raise SystemExit(actual())
 if sys.argv[1:]==['--source-only']:raise SystemExit(cold())
 raise SystemExit(78)

"""Unarmed independent R5 readiness/admission; no payload, request, auth/deployment."""
import os,sys,stat,time,json,hashlib,subprocess
from pathlib import Path
H=Path.home();R=Path(__file__).resolve().parent
HOST=H/'df-fr-risk-decoupling-resident-epoch60-host-20270102-source-only-r5'
PINS={'binding.py':'ddb5423ef5c1c70500326c18f907283b9cc3463e696a9033384dc4ad6e2d9565','observer.py':'0be37392d0c6a2da74d70767ca58cf42a88fd1766e3d88643745fabac0ac9d25','resident-wrapper.py':'cba0711424f235ba53dbe12eb10b799b1bd79d0cb413739efaae6551327da827','controls.py':'3cc0c02a3581b5ca0033cf6fc269655eb73eacd1ef4792dc7c6bb4133906d05a'}
def need(x):
 if not x:raise ValueError('INDEPENDENT_METADATA_HOLD')
def sha(p):
 p=Path(p);need(p.resolve()==p and stat.S_ISREG(p.lstat().st_mode));return hashlib.sha256(p.read_bytes()).hexdigest()
def private(p):
 st=p.lstat();need(stat.S_ISREG(st.st_mode) and p.resolve()==p and st.st_uid==os.getuid() and stat.S_IMODE(st.st_mode)==0o600)
 need(0<st.st_size<=65536)
 def unique(pairs):
  z=dict(pairs);need(len(z)==len(pairs));return z
 return json.loads(p.read_bytes(),object_pairs_hook=unique)
def out_once(p,obj):
 if not os.path.lexists(p.parent):p.parent.mkdir(mode=0o700)
 st=p.parent.lstat();need(stat.S_ISDIR(st.st_mode) and p.parent.resolve()==p.parent and st.st_uid==os.getuid() and stat.S_IMODE(st.st_mode)==0o700)
 fd=os.open(p,os.O_CREAT|os.O_EXCL|os.O_WRONLY|os.O_NOFOLLOW,0o600)
 with os.fdopen(fd,'w') as f:json.dump(obj,f,sort_keys=True,allow_nan=False);f.write('\n');f.flush();os.fsync(f.fileno())
 fd=os.open(p.parent,os.O_DIRECTORY)
 try:os.fsync(fd)
 finally:os.close(fd)
def observers_clear():
 # Known local resident and standalone observer programs, not arbitrary external schedulers.
 z=subprocess.run(['systemctl','--user','list-units','--type=service','--state=active,activating','--no-legend','--no-pager'],capture_output=True,text=True,timeout=4)
 need(z.returncode==0 and not any('df-fr-resident-observer-' in l for l in z.stdout.splitlines()))
 hit=0
 for p in Path('/proc').iterdir():
  if not p.name.isdecimal() or int(p.name)==os.getpid():continue
  try:
   if p.stat().st_uid!=os.getuid():continue
   with (p/'cmdline').open('rb') as f:raw=f.read(65537)
   need(len(raw)<=65536)
   for a in raw.split(b'\0'):
    q=a.lower()
    if b'df-fr' in q and any(q.endswith(s) for s in (b'/observer.py',b'/resident-wrapper.py')) and b'private' in q:hit+=1
    elif q in (b'observer.py',b'./observer.py',b'resident-wrapper.py',b'./resident-wrapper.py') and 'df-fr' in os.readlink(p/'cwd'):hit+=1
   del raw
  except (FileNotFoundError,ProcessLookupError):continue
 need(hit==0)
 return True
def validate_source_meta(B,c):
 b,l=B.binding_files(c);ep=B.service_metadata()
 a=private(B.NEW/'resident-authorized.private.json');x=a['observed']
 keys={'old_marker_sha','old_db_identity','old_metadata','old_db_stat','one_shot','r3_terminal','http_dependency_sha','new_namespace','new_unit','unit_sha','admission_sha','source_pins','route_sha','boot_id','duplicate_writers_clear','standalone_review_sha','standalone_review_mono_ns'}
 need(set(x)==keys and x['duplicate_writers_clear'] is True and ep['boot']==x['boot_id'] and ep['start_mono_ns']<a['expires_mono_ns'])
 old=x['old_metadata'];need(old['integrity'] is True and old['observations']==old['witnessed']==1240 and old['sessions']==old['segments']=={'CLOSED':7,'ACTIVE':1} and old['active_observations']==7)
 one=x['one_shot']['metadata'];need(one['integrity'] is True and one['observations']==one['witnessed']==26 and one['sessions']==one['segments']=={'CLOSED':1} and one['active_observations']==0)
 census=private(B.NEW/'standalone-review.private.json')
 need(set(census)=={'scope','boot_id','source_route_sha','reviewed_mono_ns','known_non_systemd_same_route_writers_absent','limit'} and census['scope']=='INDEPENDENT_STANDALONE_WRITER_CENSUS' and census['boot_id']==x['boot_id'] and census['source_route_sha']==x['route_sha'] and census['reviewed_mono_ns']==x['standalone_review_mono_ns'] and census['known_non_systemd_same_route_writers_absent'] is True and census['limit']=='KNOWN_COOPERATIVE_WRITERS_ONLY_NOT_ARBITRARY_EXTERNAL_SCHEDULERS')
 need(0<=ep['start_mono_ns']-census['reviewed_mono_ns']<=300*10**9)
 return b,l,ep

def main():
 # Explicit root delegation after actual milestone, no default actual behavior.
 argv=sys.argv[1:]
 if len(argv)!=2 or argv[0] not in ('--approved-first60-metadata-only','--approved-postproof50-metadata-only'):return 78
 if argv[1]!='07d4cdb13745367923bb90dda60a036ce862b92a0b30ff91f5c3b0772600a04d':return 78
 stage='EXACT_PINS'
 try:
  os.umask(0o077);need(os.getuid()==1000 and R.resolve()==R and stat.S_IMODE(R.stat().st_mode)==0o700)
  need(all(sha(HOST/n)==h for n,h in PINS.items()))
  sys.path.insert(0,str(HOST));import observer as o
  B=o.B;need(B.NEW_CAP==100000 and B.SOURCE_LEASE==23*3600 and B.SOURCE_REVISION=='r4' and B.RUNWAY==3960 and B.FUTURE_ROWS==61)
  stage='OLD_COLD_EXPOSURE'
  need(sha(o.COLD.parent/'cold.py')==argv[1]);cold_sha=sha(o.COLD);c=private(o.COLD);o.exposure_records(c)
  o.lifecycle_cold_contract(private(o.COLDTECH),c,private(o.OP/'native-run-private/technical.json'),private(o.OP/'native-run-private/final-witness.json'))
  need(sha(o.COLD)==cold_sha)
  stage='NO_OVERLAP'
  observers_clear();need(not os.path.lexists(o.DEPLOY) and not os.path.lexists(o.RESIDENT))
  stage='SOURCE_AUTHORITY'
  meta=validate_source_meta(B,c)
  if argv[0]=='--approved-first60-metadata-only':
   stage='FIRST60_SHORT_METADATA'
   seal_path=o.READINESS.parent/'ready-seal.private.json'
   need(not os.path.lexists(o.READINESS) and not os.path.lexists(seal_path) and not os.path.lexists(o.ADMISSION))
   r=B.readiness_candidate(c)
   need(r['source_epoch']==meta[2] and r['namespace']==meta[1]['namespace'] and r['db_identity']==meta[1]['new_db_identity'])
   stage='FINAL_FIRST60_RECHECK'
   need(validate_source_meta(B,c)==meta and sha(o.COLD)==cold_sha and observers_clear())
   need(r['readiness_cut_ns']<time.monotonic_ns()<r['lease_end_ns'])
   out_once(o.READINESS,r)
   out_once(seal_path,{'scope':'LOCAL_PRIVATE_READINESS_SEAL_ONLY','cold_sha256':cold_sha,'ready_sha256':sha(o.READINESS)})
   print(json.dumps({'status':'GO_FIRST60_SOURCE_ONLY_INDEPENDENT','scope':'METADATA_ONLY','first60':60,'payload_reads':0,'new_requests':0}))
  else:
   stage='READY_PIN'
   seal_path=o.READINESS.parent/'ready-seal.private.json';seal_sha=sha(seal_path);seal=private(seal_path)
   ready_sha=sha(o.READINESS);r=private(o.READINESS)
   need(seal=={'scope':'LOCAL_PRIVATE_READINESS_SEAL_ONLY','cold_sha256':cold_sha,'ready_sha256':ready_sha})
   stage='POSTPROOF50_SHORT_METADATA'
   need(not os.path.lexists(o.ADMISSION));m=B.metadata_admission(c,r)
   need(m['source_epoch']==meta[2] and m['namespace']==meta[1]['namespace'] and m['db_identity']==meta[1]['new_db_identity'])
   stage='FINAL_ADMISSION_RECHECK'
   need(validate_source_meta(B,c)==meta and sha(o.COLD)==cold_sha and sha(o.READINESS)==ready_sha and sha(seal_path)==seal_sha and observers_clear())
   need(m['lease_end_ns']-time.monotonic_ns()>=B.RUNWAY*B.NS and m['remaining_rows']>=B.FUTURE_ROWS)
   out_once(o.ADMISSION,m)
   print(json.dumps({'status':'GO_METADATA_ONLY','scope':'DISTINCT_RISK60_POST_INDEPENDENT_FIRST60','fresh50':50,'payload_reads':0,'new_requests':0}))
  return 0
 except Exception:
  print(json.dumps({'status':'HOLD_METADATA_ONLY','failed_stage':stage,'payload_reads':0,'new_requests':0}))
  return 78
if __name__=='__main__':sys.exit(main())

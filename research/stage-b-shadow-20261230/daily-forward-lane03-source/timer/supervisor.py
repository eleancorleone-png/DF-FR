"""Two one-time source-stage supervisors. No import I/O, no independent market access.
Only exact linked systemd invocation + independently issued schedule authority can permit child.
"""
import os,sys,json,fcntl,stat,hashlib,time,subprocess,re
from pathlib import Path
R=Path(__file__).resolve().parent;BASE=R.parent;ROOT=BASE/'cohort-private'
PY=Path.home()/'df-fr-binance-ws-qualification-20261229-private/venv/bin/python'
SOURCE=BASE/'source_adapter_r4r1.py';CODE='e5ba7fa3fe5051dcd871d719ffd66f2978e378d6e7a6eb81fb0cf4ecee27896e'
CLOCK=BASE/'clock_authority_r2.py';CLOCK_CODE='f4f5ebe8c26f2102b19102a05d3bb2dfceb29c12113b5b70be0ec6a8d72b32c0'
STAGES={'history-pair':('df-fr-lane03-daily-preheat.service','df-fr-lane03-daily-preheat.timer'),'live-first':('df-fr-lane03-daily-first.service','df-fr-lane03-daily-first.timer')}
def need(v,e):
 if not v:raise ValueError(e)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def source_module():
 need(sha(SOURCE)==CODE and sha(CLOCK)==CLOCK_CODE,'SOURCE_PIN')
 need(Path(sys.executable)==PY,'WS_INTERPRETER')
 sys.path.insert(0,str(BASE));import source_adapter_r4r1 as s
 return s
def window(s,mode,q,deadline=None):
 t=s.wall();need(s.boot()==q['boot_id'],'BOOT_CHANGED')
 ok=(s.FIRST+120000<=t<s.FIRST+300000) if mode=='history-pair' else (s.LIVE_CLOSE-120000<=t<s.LIVE_CLOSE+300000)
 need(ok and (deadline is None or time.monotonic_ns()<deadline),'FIXED_SLOT_MISSED')
def service_scope(mode):
 service,timer=STAGES[mode]
 v=os.environ.get('INVOCATION_ID','')
 need(re.fullmatch('[0-9a-f]{32}',v) is not None and v!='0'*32,'SYSTEMD_INVOCATION')
 a=subprocess.check_output(['systemctl','--user','show',service,'-p','FragmentPath','-p','InvocationID'],text=True,timeout=3)
 vals=dict(x.split('=',1) for x in a.splitlines());need(vals['InvocationID']==v and Path(vals['FragmentPath']).resolve()==(R/service).resolve(),'SERVICE_FRAGMENT')
 b=subprocess.check_output(['systemctl','--user','show',timer,'-p','FragmentPath'],text=True,timeout=3)
 vals=dict(x.split('=',1) for x in b.splitlines());need(Path(vals['FragmentPath']).resolve()==(R/timer).resolve(),'TIMER_FRAGMENT')
def expected_schedule(s):
 return {'scope':'ONE_FIXED_NEW_LANE03_DAILY_COHORT_TWO_TIMERS_ONLY','cohort_lock_sha256':sha(ROOT/'cohort-lock.private.json'),'supervisor_sha256':sha(Path(__file__)),'source_code_sha256':CODE,'clock_code_sha256':CLOCK_CODE,'units':{n:sha(R/n) for pair in STAGES.values() for n in pair},'request_budgets':{'clock':1,'history':1,'live_first_ws':1}}
def clear_stage(stage):
 need(not any((ROOT/x).exists() or (ROOT/x).is_symlink() for x in (stage+'-authorization.json',stage+'-reservation.json',stage+'-technical.json')),'STAGE_ALREADY_RESERVED')
def grant(s,q,stage):
 clear_stage(stage)
 s.save(ROOT/(stage+'-authorization.json'),{'scope':'ONE_NEW_DAILY_SOURCE_STAGE_ONLY','stage':stage,'cohort_lock_sha256':sha(ROOT/'cohort-lock.private.json'),'source_code_sha256':q['source_code_sha256']})
def child(s,mode,q,stage,deadline,max_seconds):
 window(s,mode,q,deadline)
 remain=(deadline-time.monotonic_ns())/1e9
 need(remain>1,'STAGE_DEADLINE')
 r=subprocess.run([str(PY),'-B',str(SOURCE),stage],capture_output=True,timeout=min(max_seconds,remain),cwd=BASE)
 # Child stdout/stderr never relayed; only closed technical records independently verified below.
 need(r.returncode==0,'CHILD_FAILED')
 window(s,mode,q,deadline);need(not (ROOT/'terminal-hold.json').exists(),'CHILD_TERMINAL_HOLD')
def validate_history(s,q):
 c=s.load(s.CLOCK_CODE,'supervisor_past_clock');h=s.read(ROOT/'history.private.json');b=s.read(ROOT/'binding.private.json')
 s.verify_history(ROOT,q,h,b)
 ch=s.read(ROOT/'clock-technical.json');hh=s.read(ROOT/'history-technical.json')
 need(ch=={'status':'PASS_REPORTED_VENUE_TIME_LOWER_BOUND_HISTORY_ONLY','requests':1,'boot_unchanged':True,'no_explicit_cache_stale_indication':True,'absolute_clock':'HOLD','market_values_output':0,'real_orders':0},'CLOCK_TECH')
 need(hh=={'status':'PASS_EXPOSED_PREHEAT_ONLY','rows':60,'batch_requests':1,'live_rows':0,'market_values_output':0,'real_orders':0},'HISTORY_TECH')
 return h,b
def validate_live(s,q):
 h,b=validate_history(s,q)
 r=s.read(ROOT/'receipt.private.json');a=s.read(ROOT/'live-first-authority.private.json')
 need(r['schema']==s.SCHEMA and r['binding']==b and r['history']==h and len(r['live'])==1,'LIVE_PREFIX')
 rw=r['live'][0];rawp=ROOT/'live-first-source.private.bin'
 need(rawp.is_file() and not rawp.is_symlink() and stat.S_IMODE(rawp.stat().st_mode)==0o600,'LIVE_RAW')
 raw=rawp.read_bytes();parser=s.load(s.PARSER,'supervisor_pinned_live_parse')
 row=s.parse_live(parser.safe_json(raw.decode()),b['instrument'],s.FIRST,60)
 sc=s.scope(q['identity'],q['boot_id'],q['source_epoch'])
 need(row is not None and rw==s.make_live(sc,row,h,(rw['received_wall_ms'],rw['received_mono_ns']),(rw['commit_wall_ms'],rw['commit_mono_ns'])),'LIVE_RAW_REPARSE')
 need(a=={'closed_flag_verified':True,'source_event_private_sha256':s.digest(raw),'connection_wall_ms':a['connection_wall_ms'],'connection_mono_ns':a['connection_mono_ns'],'absolute_clock':s.CLOCK} and s.LIVE_CLOSE-120000<=a['connection_wall_ms']<s.LIVE_CLOSE and a['connection_mono_ns']<rw['received_mono_ns'] and rw['received_wall_ms']<s.LIVE_CLOSE+300000 and rw['commit_wall_ms']<s.LIVE_CLOSE+300000,'LIVE_CONNECTION_ORDER')
 need(s.read(ROOT/'live-first-final-witness.private.json')=={'status':'FINAL_LIVE_SOURCE_COMMIT','receipt_sha256':sha(ROOT/'receipt.private.json'),'authority_sha256':sha(ROOT/'live-first-authority.private.json')},'LIVE_FINAL_WITNESS')
 need(s.read(ROOT/'live-first-technical.json')=={'status':'PASS_FIRST_ARRIVAL_REFERENCE_SOURCE_ONLY','history_rows':60,'live_rows':1,'closed_flag_verified':True,'ws_connections':1,'absolute_clock':'HOLD','market_values_output':0,'real_orders':0},'LIVE_TECH')
def preflight(s,mode,q):
 window(s,mode,q)
 need(s.read(ROOT/'schedule-authorized.private.json')==expected_schedule(s),'SCHEDULE_AUTH')
 need(not (ROOT/'terminal-hold.json').exists(),'SOURCE_TERMINAL')
 if mode=='history-pair':
  clear_stage('clock');clear_stage('history')
 else:
  need(s.wall()<s.LIVE_CLOSE-30000,'LIVE_CONNECT_WINDOW')
  clear_stage('live-first');need(not (ROOT/'supervisor-history-pair-hold.json').exists(),'HISTORY_SUPERVISOR_HOLD');validate_history(s,q)
  need(s.read(ROOT/'supervisor-history-pair-technical.json')=={'status':'PASS_HISTORY_PAIR_ONLY','clock_gets':1,'historical_gets':1,'historical_rows':60,'live_rows':0,'source_values_output':0,'real_orders':0},'SUPERVISOR_HISTORY')
def execute(s,mode,q,deadline):
 if mode=='history-pair':
  grant(s,q,'clock');child(s,mode,q,'clock',deadline,20)
  # Independently recheck the actual clock receipt and final witness while authority is current.
  s.load(s.CLOCK_CODE,'supervisor_clock_current').verify(ROOT,q,s.FIRST,s)
  window(s,mode,q,deadline);grant(s,q,'history');child(s,mode,q,'history',deadline,40)
  validate_history(s,q)
  out={'status':'PASS_HISTORY_PAIR_ONLY','clock_gets':1,'historical_gets':1,'historical_rows':60,'live_rows':0,'source_values_output':0,'real_orders':0}
 else:
  need(s.wall()<s.LIVE_CLOSE-30000,'LIVE_CONNECT_WINDOW')
  grant(s,q,'live-first');child(s,mode,q,'live-first',deadline,435)
  validate_live(s,q)
  out={'status':'PASS_FIRST_DAILY_SOURCE_ONLY','ws_connections':1,'historical_rows':60,'live_rows':1,'closed_flag_verified':True,'absolute_clock':'HOLD','source_values_output':0,'real_orders':0}
 window(s,mode,q,deadline);return out
def main():
 os.umask(0o077)
 need(len(sys.argv)==2 and sys.argv[1] in STAGES,'MODE')
 mode=sys.argv[1];s=source_module()
 need(ROOT.is_dir() and not ROOT.is_symlink() and stat.S_IMODE(ROOT.stat().st_mode)==0o700,'PRIVATE_ROOT')
 fd=os.open(R/'oneshot-supervisor.lock',os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW,0o600)
 locked=False;owned=False
 attempt=ROOT/('supervisor-'+mode+'-attempt.json');technical=ROOT/('supervisor-'+mode+'-technical.json')
 # Separate from child source flock; never write child terminal state. Own supervisor hold marker overrides any PASS.
 failed=ROOT/('supervisor-'+mode+'-hold.json')
 try:
  fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB);locked=True
  need(not any(x.exists() or x.is_symlink() for x in (attempt,technical,failed)),'SUPERVISOR_ALREADY_ATTEMPTED')
  service_scope(mode);q=s.checked_plan(ROOT);preflight(s,mode,q)
  end=s.FIRST+300000 if mode=='history-pair' else s.LIVE_CLOSE+300000
  deadline=time.monotonic_ns()+(end-s.wall())*10**6
  window(s,mode,q,deadline)
  def own():
   nonlocal owned
   owned=True
  s.save(attempt,{'scope':'ONE_FIXED_SUPERVISOR_ATTEMPT_ONLY','mode':mode},own)
  out=execute(s,mode,q,deadline)
  window(s,mode,q,deadline);s.save(technical,out);window(s,mode,q,deadline)
  print(json.dumps(out,sort_keys=True))
 except Exception:
  if locked and owned and not failed.exists():s.save(failed,{'status':'HOLD_SUPERVISOR_NO_RETRY','mode':mode,'source_values_output':0,'real_orders':0})
  print(json.dumps({'status':'HOLD_SUPERVISOR_NO_RETRY','mode':mode,'source_values_output':0,'real_orders':0},sort_keys=True));raise SystemExit(1) from None
 finally:os.close(fd)
if __name__=='__main__':main()

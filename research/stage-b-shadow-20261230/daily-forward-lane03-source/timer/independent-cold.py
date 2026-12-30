import os,sys,json,hashlib,fcntl,contextlib,io,types,time,subprocess
from pathlib import Path
A=Path('/home/northstarlab/df-fr-lane03-daily-source-candidate-20261230-private/timer-candidate-r1');R=Path(__file__).resolve().parent
sys.path.insert(0,str(A));import supervisor as x
pins={'supervisor.py':'d4c710f99151337dd64ace1b678eab203e8fb654e8dd02fa25947f994b130dd7','df-fr-lane03-daily-preheat.service':'2c1c5f7b541516cf100941a17fe6b03e1955962aa132871a2890038129b4ed66','df-fr-lane03-daily-preheat.timer':'af80b3afee6c6effca0cd1baf7391f8cb0c3ac57591482f5d5ab039d02c97c28','df-fr-lane03-daily-first.service':'0a93f5491c4c0418cda684353f2ec80968647697df751d98f86a60d2bb10cd09','df-fr-lane03-daily-first.timer':'f23386c2a18c52e3297d30be3b4071fcae8b090b6aff85b300486ecc09442133','dry-controls.py':'50d2a1755e0f4e595cc01abeccf85efbdb6cb5d612be0dc5688f7b3390640331','README.md':'84cde5b430f19064344486f4d070d5e0d90a03844eb22b54c7d3bd12300c9d0e','technical.json':'9a8ec8b7bcb5e7aa90387568c8f78f5cc68505bce58f5a5c516b9ffd1412c169'}
checks=[]
def ck(y,n):assert y,n;checks.append(n)
def bad(f,n):
 try:f()
 except (ValueError,subprocess.TimeoutExpired):checks.append(n);return
 raise AssertionError(n)
for fn,v in pins.items():ck(hashlib.sha256((A/fn).read_bytes()).hexdigest()==v,'pin:'+fn)
s=x.source_module();q=s.checked_plan(x.ROOT)
ck(q['boot_id']==s.boot() and s.wall()<s.FIRST,'actual_local_prelock_same_boot_before_slot')
ck(set(p.name for p in x.ROOT.iterdir())=={'cohort-lock.private.json'},'actual_prelock_only_no_authority')
sched=x.expected_schedule(s)
ck(sched['request_budgets']=={'clock':1,'history':1,'live_first_ws':1} and sched['units']=={n:pins[n] for pair in x.STAGES.values() for n in pair},'actual_bound_units_budget_anonymous')
del q,sched
# Actual unit syntax and calendars; verify only, no service action.
paths=[str(A/n) for pair in x.STAGES.values() for n in pair]
p=subprocess.run(['systemd-analyze','--user','verify',*paths],capture_output=True)
ck(p.returncode==0,'actual_systemd_verify')
cal=['2026-12-31 00:02:00 UTC','2026-12-31 23:58:00 UTC']
for t in cal:
 p=subprocess.run(['systemd-analyze','calendar',t],capture_output=True,text=True)
 ck(p.returncode==0 and t in p.stdout,'calendar:'+t)
# Synthetic fake root only, never writes actual cohort.
fake=R/'fake';fake.mkdir(mode=0o700);root=fake/'cohort-private';root.mkdir(mode=0o700)
x.R=fake;x.ROOT=root
with (root/'cohort-lock.private.json').open('x') as f:json.dump({'synthetic':True},f)
# Existing attempt owned by other process plus real flock conflict.
s.save(root/'supervisor-history-pair-attempt.json',{'scope':'SYNTHETIC_PREEXISTING'})
fd=os.open(fake/'oneshot-supervisor.lock',os.O_CREAT|os.O_RDWR,0o600);fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
x.source_module=lambda:s
sys.argv=['synthetic','history-pair']
def runbad():
 with contextlib.redirect_stdout(io.StringIO()):
  try:x.main()
  except SystemExit as e:assert e.code==1
  else:raise AssertionError('main did not fail')
runbad();ck(not (root/'supervisor-history-pair-hold.json').exists(),'competing_nonowner_no_hold');os.close(fd)
runbad();ck(not (root/'supervisor-history-pair-hold.json').exists(),'existing_attempt_no_hold_overwrite')
# Exact service scope: fixture systemctl outputs, not actual linked units.
x.R=A
original=subprocess.check_output
inv='1'*32
os.environ['INVOCATION_ID']=inv
service,timer=x.STAGES['history-pair']
def mocked(args,**kwargs):
 n=args[3]
 return 'FragmentPath='+str(A/n)+'\n'+('InvocationID='+inv+'\n' if n==service else '')
subprocess.check_output=mocked
x.service_scope('history-pair');ck(True,'matching_invocation_and_fragments')
os.environ['INVOCATION_ID']='2'*32;bad(lambda:x.service_scope('history-pair'),'wrong_invocation_refused')
os.environ['INVOCATION_ID']=inv
subprocess.check_output=lambda args,**kwargs:mocked(args,**kwargs).replace(str(A/timer),str(A/'wrong.timer'))
bad(lambda:x.service_scope('history-pair'),'wrong_timer_fragment_refused');subprocess.check_output=original
# Child failure cannot be successful on later verification. No child actually run.
fake_s=types.SimpleNamespace(FIRST=100000,LIVE_CLOSE=2000000,wall=lambda:220001,boot=lambda:'B')
q={'boot_id':'B'};d=time.monotonic_ns()+10**10
subprocess.run=lambda *a,**k:types.SimpleNamespace(returncode=1)
bad(lambda:x.child(fake_s,'history-pair',q,'clock',d,1),'child_nonzero_refused')
def timeout(*a,**k):raise subprocess.TimeoutExpired('fixture',1)
subprocess.run=timeout
bad(lambda:x.child(fake_s,'history-pair',q,'clock',d,1),'child_timeout_refused')
fake_s.wall=lambda:400000
bad(lambda:x.child(fake_s,'history-pair',q,'clock',d,1),'late_slot_refused')
out={'status':'GO_FIXED_TWO_TIMER_INSTALL_ONLY','checks':checks,'count':len(checks),'prelock_verified_anonymous':True,'actual_timers_started':0,'actual_authority_written':0,'actual_network_requests':0,'real_orders':0,'requires_service_exit_success_and_independent_normal_exit_receipt_before_native_seal':True}
with (R/'cold-receipt.json').open('x') as f:json.dump(out,f,sort_keys=True);f.flush();os.fsync(f.fileno())
print(json.dumps(out,sort_keys=True))

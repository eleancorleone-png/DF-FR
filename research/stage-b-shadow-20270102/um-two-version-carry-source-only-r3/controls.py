import runpy,time,os,tempfile,subprocess,fcntl,json
from pathlib import Path
D=Path(__file__).resolve().parent;G=runpy.run_path(str(D/'parent_guard.py'));P=Path.home()/'df-fr-usdm-ast-compatible-env-20261229-private/venv/bin/python'
# Real child provenance test in isolated synthetic directories, no model,
# source feed, production registry or actual worker.
with tempfile.TemporaryDirectory(prefix='owner-controls-',dir=D) as tmp:
 r=Path(tmp);gp=str(D/'parent_guard.py')
 child=r/'worker.py'
 child.write_text("import runpy,json;from pathlib import Path;G=runpy.run_path("+repr(gp)+");r=Path(__file__).parent;G['validate_live'](r,Path(__file__),json.loads((r/'fixture-owner.json').read_text()));print('CHILD_PASS')")
 parent=r/'host.py'
 parent.write_text('''import runpy,json,fcntl,os,time,subprocess
from pathlib import Path
G=runpy.run_path('''+repr(gp)+''');r=Path(__file__).parent
p=r/'consumer.lock';fd=os.open(p,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600);fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
owner=G['own'](fd,time.monotonic_ns()+60*10**9,Path('/proc/sys/kernel/random/boot_id').read_text().strip());(r/'fixture-owner.json').write_text(json.dumps(owner))
assert G['validate_live'](r,r/'worker.py',owner,allow_parent=True)
z=subprocess.run([str(G['AST']),'-B',str(r/'worker.py'),'actual'],capture_output=True,text=True,start_new_session=True);assert z.returncode==0 and z.stdout.strip()=='CHILD_PASS'
for k in ('refresh-stop.private.json','consumer-terminal.json'):
 f=r/k;f.touch()
 z=subprocess.run([str(G['AST']),'-B',str(r/'worker.py'),'actual'],capture_output=True,text=True,start_new_session=True);assert z.returncode!=0
 f.unlink()
try:G['validate_live'](r,r/'worker.py',dict(owner,start_ticks=owner['start_ticks']+1),allow_parent=True)
except ValueError:pass
else:raise AssertionError('PID_REUSE')
os.close(fd)
try:G['validate_live'](r,r/'worker.py',owner,allow_parent=True)
except (ValueError,OSError):pass
else:raise AssertionError('LOCK_RELEASE')
print('OWNER_CHILD_PASS')''')
 z=subprocess.run([str(P),'-B',str(parent),'actual'],capture_output=True,text=True);assert z.returncode==0,(z.stdout,z.stderr);assert z.stdout.strip()=='OWNER_CHILD_PASS'
# Deterministic mutual exclusion through every native persistence guard.
V=runpy.run_path(str(Path.home()/'df-fr-um-reference-rollover-seam-20270102-source-only-r1/versions.py'));O=V['O']
with tempfile.TemporaryDirectory(prefix='registry-lock-controls-',dir=D) as tmp:
 r=Path(tmp);reg=r/'registry';reg.mkdir(mode=0o700);V['initialize'](reg);db=r/'native.sqlite';O.init_db(db)
 lp=reg/'.writer.lock';fd=os.open(lp,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600);os.close(fd)
 attempts=[]
 def derive(prior):
  return {'status':'REFERENCE_VERSION_ONLY','boot':'fixture','registered_cut_ns':time.monotonic_ns(),'summary_counts':{}}
 def guard():
  try:V['append'](reg,derive)
  except BlockingIOError:attempts.append('blocked')
  else:raise AssertionError('append during native commit')
 rx=time.monotonic_ns();wit=time.monotonic_ns()
 while wit<=rx:wit=time.monotonic_ns()
 item={'event':{'record_index':1,'received_mono_ns':rx},'source_index':1,'seq':1,'witness':wit}
 with G['registry_shared'](reg):
  done=O.persist(db,item,{'fixture':'old-state'},{'fixture':'old-receipt'},check=guard)
  assert O.previous(db)[-1]==done and len(attempts)>=2 and V['chain'](reg)==[]
 z=V['append'](reg,derive);assert z['sequence']==1 and O.obj(O.previous(db)[5])=={'fixture':'old-state'}
 # If append EX is held, parent cannot enter state commit/terminal SH.
 fd=os.open(lp,os.O_RDONLY);fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
 try:
  try:
   with G['registry_shared'](reg):raise AssertionError('SH entered during append')
  except ValueError:pass
 finally:os.close(fd)
 with G['registry_shared'](reg):assert V['chain'](reg)[0]['sequence']==1
# Exact GNU timeout behavior: its default child pgrp is not the worker's
# pgrp, but session identity remains the worker's. Stop by pidfd, not group.
with tempfile.TemporaryDirectory(prefix='session-timeout-controls-',dir=D) as tmp:
 r=Path(tmp);leaf=r/'leaf.py';leaf.write_text('import time;time.sleep(60)')
 worker=r/'worker.py'
 worker.write_text('import subprocess;from pathlib import Path;subprocess.run(["/usr/bin/timeout","--signal=KILL","45s",'+repr(str(P))+',"-B",str(Path(__file__).parent/"leaf.py")])')
 child=subprocess.Popen([str(P),'-B',str(worker)],start_new_session=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
 owner=G['session_owner'](child.pid)
 try:
  end=time.monotonic()+3
  while time.monotonic()<end:
   members=G['session_members'](owner)
   if len(members)>=3 and len({x['pgrp'] for x in members})>=2:break
   time.sleep(.03)
  else:raise AssertionError('WATCHDOG_SEPARATE_GROUP_NOT_OBSERVED')
  assert all(x['sid']==owner['sid'] for x in members)
  G['stop_session'](owner,child,grace_s=.1,term_s=3,kill_s=2)
  assert child.poll() is not None and G['session_members'](owner)==[]
 finally:
  if child.poll() is None:G['stop_session'](owner,child,grace_s=0,term_s=2,kill_s=2)
# Cancellation linearization: an existing writer EX prevents parent stop
# marker under SH; after append lock release, stop becomes durable while SH
# protects it. No subsequent EX-guarded append can enter.
with tempfile.TemporaryDirectory(prefix='cancel-linear-controls-',dir=D) as tmp:
 r=Path(tmp);reg=r/'registry';reg.mkdir(mode=0o700);V['initialize'](reg)
 p=reg/'.writer.lock';fd=os.open(p,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600);os.close(fd)
 fd=os.open(p,os.O_RDONLY);fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
 stop=r/'refresh-stop.private.json'
 try:
  try:
   with G['registry_shared'](reg,timeout_s=0):stop.touch()
  except ValueError:pass
  else:raise AssertionError('STOP_DURING_APPEND')
  assert not stop.exists()
 finally:os.close(fd)
 with G['registry_shared'](reg):stop.touch();assert stop.exists()
 try:G['validate_live'](r,r/'worker.py',{},allow_parent=True)
 except ValueError as e:assert str(e)=='OWNER_SEALED_OR_CANCELLED'
 else:raise AssertionError('APPEND_AFTER_STOP')
print('PASS owner/terminal/cancel, native registry lock and owned GNU timeout session pidfd controls')

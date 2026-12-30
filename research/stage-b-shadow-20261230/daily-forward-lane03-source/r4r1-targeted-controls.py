import tempfile,pathlib,os,sys,fcntl,io,contextlib
import source_adapter_r4r1 as s
import clock_authority_r2 as c
n=0
def ck(v):
 global n
 assert v;n+=1
def fails(f):
 try:f()
 except (ValueError,SystemExit):return True
 return False
os.umask(0o077)
with tempfile.TemporaryDirectory() as t:
 p=pathlib.Path(t);root=p/'cohort-private';root.mkdir(mode=0o700)
 s.R=p;s.OWNED_STAGE=None;sys.argv=['fixture','history']
 s.save(root/'history-reservation.json',{'scope':'history','max_requests':1})
 fd=os.open(p/'daily-cohort-process.lock',os.O_CREAT|os.O_RDWR,0o600);fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
 with contextlib.redirect_stdout(io.StringIO()):ck(fails(s.main))
 ck(not(root/'terminal-hold.json').exists() and s.OWNED_STAGE is None)
 os.close(fd)
 # Prior reservation rejection under acquired lock also must not create terminal.
 def existing(stage_root):s.write(stage_root/'history-reservation.json',b'x',lambda:s.own('history'))
 s.history=existing
 with contextlib.redirect_stdout(io.StringIO()):
  try:s.main()
  except SystemExit:pass
 ck(not(root/'terminal-hold.json').exists() and s.OWNED_STAGE is None)
 # Actual reservation open callback from this process permits terminal on failure.
 (root/'history-reservation.json').unlink()
 def owned(stage_root):s.write(stage_root/'history-reservation.json',b'x',lambda:s.own('history'));raise ValueError('SYNTH_POST_RESERVATION')
 s.history=owned
 with contextlib.redirect_stdout(io.StringIO()):ck(fails(s.main))
 ck((root/'terminal-hold.json').exists() and s.OWNED_STAGE=='history')
old_wall=s.wall;old_boot=s.boot;old_mono=s.time.monotonic_ns
try:
 s.wall=lambda:9;s.boot=lambda:'test';s.time.monotonic_ns=lambda:9
 s.window({'boot_id':'test'},0,10,10);ck(True)
 s.wall=lambda:10;ck(fails(lambda:s.window({'boot_id':'test'},0,10,10)))
 s.wall=lambda:9;s.time.monotonic_ns=lambda:10;ck(fails(lambda:s.window({'boot_id':'test'},0,10,10)))
 s.time.monotonic_ns=lambda:9;s.boot=lambda:'changed';ck(fails(lambda:s.window({'boot_id':'test'},0,10,10)))
finally:s.wall=old_wall;s.boot=old_boot;s.time.monotonic_ns=old_mono
print('PASS_TARGETED_R4R1_CONTROLS',n,'NETWORK0')

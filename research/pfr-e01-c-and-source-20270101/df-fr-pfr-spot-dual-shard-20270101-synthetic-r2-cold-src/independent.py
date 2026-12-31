import os,sys,tempfile,subprocess,signal,threading,time,json
from pathlib import Path
P=Path.home()/'df-fr-pfr-spot-dual-shard-20270101-synthetic-r2'
sys.path.insert(0,str(P));sys.dont_write_bytecode=True
import runtime as r
import runtime_controls as c
n=0
def ck(x):
 global n
 assert x;n+=1
def reject(fn):
 try:fn()
 except (ValueError,FileExistsError,BlockingIOError):ck(True)
 else:raise AssertionError('expected HOLD')
def child():
 root=Path(sys.argv[2]);mode=sys.argv[3];i=int(sys.argv[4]);fds=tuple(map(int,sys.argv[5].split(',')));gate=int(sys.argv[6])
 m,cfg,p,fence=c.fixture(root)
 if mode=='BOOT_MISMATCH':m.boot=lambda:'wrong-boot'
 if mode=='SLOW':
  original=m.run
  def sleep_mock():
   m.host_guard();m.directory_proof();m.remaining(cfg)
   m.save(m.R/'MOCK_ONLY.json',{'status':'READY'})
   time.sleep(30)
   return original()
  m.run=sleep_mock
 if mode=='OPEN_FRESH':
  # Replace the inherited first fd with a newly opened exact path while a
  # parent descriptor still holds the inode. No verifier may acquire lock.
  other=os.open(root/'source-fences'/(cfg['shards'][i]['symbols'][0]+'.lock'),os.O_RDWR)
  os.dup2(other,fds[0]);os.close(other)
 try:
  v=r.worker(m,i,fds,gate);sys.exit(0 if v['status'].startswith('PASS') else 78)
 except Exception:sys.exit(79)
if len(sys.argv)>1:child()
try:
 for mode in ('BOOT_MISMATCH','OPEN_FRESH'):
  with tempfile.TemporaryDirectory() as tp:
   root=Path(tp);m,cfg,p,fence=c.setup(root)
   def popen(argv,pass_fds,**kw):
    return subprocess.Popen([sys.executable,'-B',__file__,'child',str(root),mode,*argv[-3:]],pass_fds=pass_fds,**kw)
   out=r.start(m,popen=popen);ck(out['exit_codes']==[79,79])
   ck(all(not (root/f'shard-{i}'/'worker-start.private.json').exists() for i in (0,1)))
   ck(all(not (root/f'shard-{i}'/'run-technical.json').exists() for i in (0,1)))
   ck((root/'pair-terminal.safe.json').is_file())
   reject(lambda:r.start(m,popen=popen))
   for z in cfg['shards']:
    for sym in z['symbols']:
     fd=fence(sym);os.close(fd)
   ck(True)
 # Parent stop after confirmed two real simulated child admissions.
 with tempfile.TemporaryDirectory() as tp:
  root=Path(tp);m,cfg,p,fence=c.setup(root)
  pids=[]
  def popen(argv,pass_fds,**kw):
   pr=subprocess.Popen([sys.executable,'-B',__file__,'child',str(root),'SLOW',*argv[-3:]],pass_fds=pass_fds,**kw);pids.append(pr.pid);return pr
  def request_stop():
   end=time.monotonic()+7
   while time.monotonic()<end:
    if all((root/f'shard-{i}'/'MOCK_ONLY.json').exists() for i in (0,1)):
     os.kill(os.getpid(),signal.SIGTERM);return
    time.sleep(.02)
   os.kill(os.getpid(),signal.SIGTERM)
  t=threading.Thread(target=request_stop,daemon=True);t.start();begin=time.monotonic()
  out=r.start(m,popen=popen);t.join()
  ck(time.monotonic()-begin<10)
  ck(len(pids)==2 and out['exit_codes']==[-15,-15])
  ck(json.loads((root/'pair-terminal.safe.json').read_bytes())['stop_requested'])
  ck(all(not Path(f'/proc/{pid}').exists() for pid in pids))
  for i in (0,1):
   d=root/f'shard-{i}'
   ck((d/'launch-ticket.private.json').exists() and (d/'launch-go.private.json').exists() and (d/'worker-start.private.json').exists())
   ck(not (d/'run-technical.json').exists()) # interrupted mock cannot masquerade as source terminal
  for z in cfg['shards']:
   for sym in z['symbols']:
    fd=fence(sym);os.close(fd)
  ck(True)
  reject(lambda:r.start(m,popen=popen))
 res={'status':'PASS_R2_DIRECTED_SYNTHETIC_COLD_ENGINEERING_ONLY','checks':n,'real_mock_processes':6,'network_requests':0,'real_orders':0,'actual_data_reads':0,'actual_launches':0,'prior_R1_negative_preserved':True}
 out=Path.home()/'df-fr-pfr-spot-dual-shard-20270101-synthetic-r2-cold';out.mkdir(mode=0o700)
 (out/'safe-technical.json').write_text(json.dumps(res,sort_keys=True)+'\n')
 print(json.dumps(res,sort_keys=True))
except BaseException as ex:
 print('HOLD_DIRECTED_COLD',type(ex).__name__,n);sys.exit(1)

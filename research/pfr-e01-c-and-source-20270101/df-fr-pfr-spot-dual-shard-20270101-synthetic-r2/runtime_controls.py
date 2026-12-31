"""Real process and flock custody over mocked market runtime; no network."""
import runtime as r
import tempfile, types, os, json, fcntl, subprocess, sys
from pathlib import Path
from planner import make_plan
checks=0
def ok(x):
 global checks
 assert x;checks+=1
def rejected(f):
 try:f()
 except (ValueError,FileExistsError,BlockingIOError):ok(True)
 else:raise AssertionError("expected rejection")
def fixture(root):
 r.R=root
 rows=tuple(f'T{i:03}USDT' for i in range(80))
 cfg={'shards':r.records(make_plan(rows,frozenset(),prior_closed=True,available_bytes=75*1024**3,projected_bytes=100)),'excluded':[],'schema':'PFR_DUAL30_SHARED_PRELOCK_V1'}
 fences=root/'source-fences'
 fences.mkdir(mode=0o700,exist_ok=True)
 def shared_fence(q):
  fd=os.open(fences/(q+'.lock'),os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW,0o600)
  try:fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
  except Exception:os.close(fd);raise
  return fd
 p=types.SimpleNamespace(ROOT=root,shared_fence=shared_fence)
 m=types.SimpleNamespace(R=root,RUN_SCOPE='OLD',safe_dir=lambda d:None,host_guard=lambda:None,auth=lambda k:{'prior':k},boot=lambda:'synthetic-boot',remaining=lambda c:7200*10**9)
 m.modules=lambda:(p,None,None,None,None,None)
 m.private=lambda f:json.loads(f.read_bytes())
 def save(f,obj):
  fd=os.open(f,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
  with os.fdopen(fd,'wb') as out:out.write(json.dumps(obj).encode());out.flush();os.fsync(out.fileno())
  d=os.open(f.parent,os.O_DIRECTORY);os.fsync(d);os.close(d)
 m.save=save;m.private_bytes=lambda f:f.read_bytes()
 def mock_run():
  m.host_guard();mods,cfg2=m.config();m.directory_proof(cfg2);m.remaining(cfg2)
  sh=m.private(m.R/'binding.private.json')['shard']['shard'];p2=mods[0]
  ok(set(cfg2['symbols'])==set(cfg['shards'][sh]['symbols']))
  rejected(lambda:p2.shared_fence(cfg['shards'][1-sh]['symbols'][0]))
  for q in cfg2['symbols']:
   fd=p2.shared_fence(q);os.close(fd)
  ok(m.auth(m.RUN_SCOPE)['scope']==r.RUN_SCOPE)
  result={'status':'PASS_PFR_FRESH_BOUNDED_SPOT_SOURCE_ONLY' if sh==0 else 'HOLD_TRANSPORT','real_orders':0}
  m.save(m.R/'run-technical.json',result)
  return result
 m.run=mock_run
 r.auth=lambda m,s:{'scope':s,'test':True};r.code_pins=lambda:{'synthetic':'pin'}
 def proof(m,before_reservation):
  ok(m.RUN_SCOPE=='OLD' and m.auth('OLD')=={'prior':'OLD'})
  return cfg
 r.validate_shared=proof
 return m,cfg,p,shared_fence
def setup(root):
 m,cfg,p,fence=fixture(root)
 m.save(root/'shared-prelock.private.json',cfg)
 m.save(root/'pair-run-authorized.private.json',r.root_run_auth(m,cfg))
 return m,cfg,p,fence
def child():
 root=Path(sys.argv[2]);i=int(sys.argv[3]);fds=tuple(map(int,sys.argv[4].split(',')));gate=int(sys.argv[5])
 m,cfg,p,fence=fixture(root)
 try:
  res=r.worker(m,i,fds,gate)
  sys.exit(0 if res['status'].startswith('PASS') else 78)
 except Exception:sys.exit(79)
if __name__=='__main__' and len(sys.argv)>1:child()
if __name__=='__main__':
 with tempfile.TemporaryDirectory() as tp:
  root=Path(tp);m,cfg,p,fence=setup(root)
  def popen(argv,pass_fds,**kw):
   ok(len(pass_fds)==31 and len(set(pass_fds))==31)
   return subprocess.Popen([sys.executable,'-B',__file__,'child',str(root),*argv[-3:]],pass_fds=pass_fds,**kw)
  result=r.start(m,popen=popen)
  ok(result['exit_codes']==[0,78])
  ok(m.private(root/'shard-0'/'run-technical.json')['status'].startswith('PASS'))
  ok(m.private(root/'shard-1'/'run-technical.json')['status']=='HOLD_TRANSPORT')
  for i in (0,1):
   d=root/f'shard-{i}'
   ok((d/'worker-start.private.json').is_file() and (d/'worker-terminal.safe.json').is_file())
   ok(m.private(d/'worker-terminal.safe.json')['status']=='WORKER_RETURNED_SEE_INDEPENDENT_SOURCE_TERMINAL')
  rejected(lambda:r.start(m,popen=popen))
  for z in cfg['shards']:
   for q in z['symbols']:
    fd=fence(q);os.close(fd)
  ok(True)
  # Actual unlocked FD must never be converted into a held one by verifier.
  q=cfg['shards'][0]['symbols'][0];path=root/'source-fences'/(q+'.lock')
  naked=os.open(path,os.O_RDWR)
  rejected(lambda:r.fence_identity(p,q,naked,os.getpid()))
  # A different open description owns lock, still reject naked descriptor.
  owner=fence(q);rejected(lambda:r.fence_identity(p,q,naked,os.getpid()))
  r.fence_identity(p,q,owner,os.getpid());ok(True)
  os.close(naked);os.close(owner)
 with tempfile.TemporaryDirectory() as tp:
  root=Path(tp);m,cfg,p,fence=setup(root)
  def fail(*a,**k):raise RuntimeError("MOCK_LAUNCH_FAILURE")
  result=r.start(m,popen=fail)
  ok(result['exit_codes']==[None,None])
  ok((root/'pair-terminal.safe.json').is_file())
  ok(all((root/f'shard-{i}'/'launch-hold.safe.json').is_file() for i in (0,1)))
  # Exact R1 counterexample: direct worker launched after both failures with
  # freshly opened, unlocked exact fence FDs and forged release pipe.
  fds=tuple(os.open(root/'source-fences'/(q+'.lock'),os.O_RDWR) for q in cfg['shards'][0]['symbols'])
  rd,wr=os.pipe();os.write(wr,b'G');os.close(wr)
  c=subprocess.run([sys.executable,'-B',__file__,'child',str(root),'0',','.join(map(str,fds)),str(rd)],pass_fds=(*fds,rd),stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
  ok(c.returncode==79 and not (root/'shard-0'/'worker-start.private.json').exists() and not (root/'shard-0'/'run-technical.json').exists())
  for fd in (*fds,rd):os.close(fd)
  # Stale pair terminal cannot be removed and reused by ordinary direct start.
  rejected(lambda:r.start(m,popen=fail))
 print({'status':'PASS_R2_MOCKED_REAL_PROCESSES_CUSTODY','checks':checks,'network_requests':0,'real_orders':0})

import sys, tempfile, types, os, fcntl, pathlib, json, hashlib
sys.dont_write_bytecode=True
candidate=pathlib.Path.home()/'df-fr-pfr-spot-dual-shard-20270101-synthetic-r1'
assert hashlib.sha256((candidate/'runtime.py').read_bytes()).hexdigest()=='b41929daa1a63ebf2a2cb70650e5355f563f7dd7bbc74a5bc9a146d6e3f2bd8f'
sys.path.insert(0,str(candidate))
import runtime as r
from planner import make_plan

# Every on-machine interaction belongs to a new synthetic fixture. Runtime
# callbacks and any candidate real worker/provider entrypoints are replaced.
with tempfile.TemporaryDirectory() as tp:
 root=pathlib.Path(tp);r.R=root;(root/'source-fences').mkdir(mode=0o700)
 rows=tuple(f'T{i:03}USDT' for i in range(75))
 plan=make_plan(rows,frozenset(),prior_closed=True,available_bytes=75*1024**3,projected_bytes=100)
 cfg={'shards':r.records(plan),'excluded':[],'schema':'PFR_DUAL30_SHARED_PRELOCK_V1'}
 def grab(q):
  fd=os.open(root/'source-fences'/(q+'.lock'),os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW,0o600)
  try:fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
  except Exception:os.close(fd);raise
  return fd
 def save(p,obj):
  fd=os.open(p,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
  with os.fdopen(fd,'wb') as f:f.write(json.dumps(obj).encode())
 def module():
  p=types.SimpleNamespace(ROOT=root,shared_fence=grab)
  m=types.SimpleNamespace(R=root,RUN_SCOPE='OLD',safe_dir=lambda d:None,host_guard=lambda:None,auth=lambda s:{'old':s},modules=lambda:(p,None,None,None,None,None),private=lambda f:json.loads(f.read_text()),private_bytes=lambda f:f.read_bytes(),save=save)
  def run():
   m.host_guard();m.directory_proof({})
   m.save(m.R/'run-attempt.json',{'mock':True})
   return {'status':'PASS_MOCK_ONLY'}
  m.run=run
  return m
 r.auth=lambda m,s:{'scope':s,'test':True};r.code_pins=lambda:{'synthetic':'pin'};r.validate_shared=lambda m,before_reservation:cfg
 m=module();save(root/'shared-prelock.private.json',cfg);save(root/'pair-run-authorized.private.json',r.root_run_auth(m,cfg))
 def fail(*a,**k):raise OSError('synthetic failure')
 result=r.start(m,popen=fail)
 assert result['exit_codes']==[None,None]
 assert (root/'pair-terminal.safe.json').exists() and (root/'shard-0'/'launch-hold.safe.json').exists()
 assert not (root/'shard-0'/'run-attempt.json').exists()
 fds=[os.open(root/'source-fences'/(q+'.lock'),os.O_RDWR|os.O_NOFOLLOW) for q in cfg['shards'][0]['symbols']]
 result2=r.worker(module(),0,tuple(fds))
 assert result2['status']=='PASS_MOCK_ONLY'
 assert (root/'shard-0'/'run-attempt.json').exists()
 print(json.dumps({'status':'HOLD_RUNTIME_ADMISSION_FALSIFIED_SYNTHETIC','candidate_sha256':'b41929daa1a63ebf2a2cb70650e5355f563f7dd7bbc74a5bc9a146d6e3f2bd8f','direct_worker_after_terminal_launch_hold_admitted':True,'unlocked_fds_accepted':True,'network_requests':0,'real_orders':0},sort_keys=True))

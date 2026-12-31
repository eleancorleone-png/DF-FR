import ast,sys,importlib.util
from pathlib import Path
from unittest.mock import patch
R=Path(__file__).resolve().parent
old=Path.home()/'df-fr-pfr-spot-preheat-observer30-20270101-r3-private/observer.py'
def load(path,name):
 s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def fn(path,name):return ast.dump(next(n for n in ast.parse(path.read_text()).body if isinstance(n,ast.FunctionDef) and n.name==name),include_attributes=False)
sys.addaudithook(lambda e,a: (_ for _ in ()).throw(RuntimeError('NETWORK_FORBIDDEN')) if e.startswith('socket.') else None)
checks=0;seen=[]
for i in range(3):
 p=R/('observer-%03d'%i)/'observer.py';o=load(p,'observer_'+str(i));a=o.load_adapter()
 assert a.LANE_INDEX==i and a.LANE.name=='lane-%03d'%i and o.source_module().LANE==a.LANE;checks+=3
 for name in ['build_consumer','wait_next','persist','warmup','advance_next','fresh_bootstrap','prepare_preheat','durable_preheat']:
  assert fn(p,name)==fn(old,name);checks+=1
 epoch={'boot':'fixture','pid':42};b={'scope':'fixture','source':'fixture://lane%d'%i,'lane_index':i}
 auth=o.authorization_value(epoch,b,1,1,'fixture_hash',{})
 assert auth['lane_index']==i and auth['scope'].endswith('30_FRESH_REFERENCE_ONLY');checks+=2
 seen.append(auth['scope'])
 for j in range(3):
  if j==i:continue
  try:o.authorization_value(epoch,{**b,'lane_index':j},1,1,'fixture_hash',{})
  except ValueError:checks+=1
  else:raise AssertionError('foreign lane accepted')
 assert o.MAX_REFERENCE_BARS==79 and o.MAX_FRESH==30 and o.MAX_POPULATION==16;checks+=1
assert len(set(seen))==3;checks+=1
# No actual authorization file is supplied. The new source guard must stop
# before its first source-specific step if explicit future authority absent.
m=load(R/'source/combined.py','fresh_source')
try:m.fresh_manifest()
except (FileNotFoundError,ValueError):checks+=1
else:raise AssertionError('actual authority present')

# Synthetic private proof projection; no actual old prelock/terminal bytes
import json,hashlib
fakeboot='fixtureboot';clock=1000
def enc(x):return json.dumps(x,sort_keys=True).encode()
def d(x):return hashlib.sha256(enc(x)).hexdigest()
prior={'schema':'PFR_DUAL30_SHARED_PRELOCK_V1','boot':fakeboot,'shards':[{'shard':i,'symbols':['SYN%d%02dUSDT'%(i,j) for j in range(30)]} for i in range(2)]}
terminal={'status':'PAIR_CHILDREN_TERMINAL_SEE_INDEPENDENT_SHARD_RECEIPTS','exit_codes':[0,0],'stop_requested':False,'real_orders':0,'raw_market_values_output':0,'economic_values_output':0}
pair={'schema':'PFR_DUAL30_PAIR_ATTEMPT_V2','boot':fakeboot,'shared_prelock_sha':d(prior),'started_mono_ns':100}
proof={'schema':'PFR_DUAL60_INDEPENDENT_TERMINAL_WITNESS_V1','boot':fakeboot,'terminal_witness_mono_ns':200,'observed_after_mono_ns':300,'service':'df-fr-pfr-spot-dual30-r2-20270101.service','invocation_verified':True,'cold_sha':m.DUAL_COLD_PIN,'prelock_sha':d(prior),'pair_terminal_sha':d(terminal),'pair_attempt_sha':d(pair)}
manifest={'scope':m.NEW_SCOPE,'boot':fakeboot,'cut_mono_ns':400,'selected_lanes':[0,1,2],'prior_dual_terminal_independent':m.DUAL_COLD_PIN,'source_root':str(m.R),'prior_terminal_proof_sha':d(proof)}
data={m.DUAL_PROOF:proof,m.FRESH_MANIFEST:manifest,m.DUAL_ROOT/'shared-prelock.private.json':prior,m.DUAL_ROOT/'pair-terminal.safe.json':terminal,m.DUAL_ROOT/'pair-attempt.json':pair}
def fake_sha(p):
 return m.DUAL_COLD_PIN if p==m.DUAL_COLD else d(data[p])
def run():
 with patch.object(m,'private',lambda p:data[p]),patch.object(m,'private_bytes',lambda p:enc(data[p])),patch.object(m,'sha',fake_sha),patch.object(m,'boot',lambda:fakeboot),patch.object(m.time,'monotonic_ns',lambda:clock):
  return m.fresh_manifest()
assert run()==manifest;checks+=1
def denied():
 global checks
 try:run()
 except ValueError:checks+=1
 else:raise AssertionError('bad proof accepted')
for bad in [200,299,300,1000]:
 manifest['cut_mono_ns']=bad;denied()
manifest['cut_mono_ns']=400
for bad in [200,199,False,1000]:
 proof['observed_after_mono_ns']=bad;manifest['prior_terminal_proof_sha']=d(proof);denied()
proof['observed_after_mono_ns']=300;manifest['prior_terminal_proof_sha']=d(proof)
proof['boot']='other';manifest['prior_terminal_proof_sha']=d(proof);denied();proof['boot']=fakeboot;manifest['prior_terminal_proof_sha']=d(proof)
sym=prior['shards'][1]['symbols'][0];prior['shards'][1]['symbols'][0]=prior['shards'][0]['symbols'][0]
proof['prelock_sha']=d(prior);pair['shared_prelock_sha']=d(prior);proof['pair_attempt_sha']=d(pair);manifest['prior_terminal_proof_sha']=d(proof);denied()
prior['shards'][1]['symbols'][0]=sym
assert '_,dual_syms=dual_prior();out.update(x[:-4] for x in dual_syms)' in (R/'source/combined.py').read_text();checks+=1
print('PASS',checks,'STATIC_TYPED_SYNTHETIC_ONLY')


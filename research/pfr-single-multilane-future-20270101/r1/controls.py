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
print('PASS',checks,'STATIC_TYPED_SYNTHETIC_ONLY')

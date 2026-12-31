import ast,copy,json
from pathlib import Path
import adapter as a
checks=0
def check(v):
 global checks
 assert v;checks+=1
def reject(fn):
 try:fn()
 except ValueError:check(True)
 else:raise AssertionError("expected HOLD")
# Synthetic exact old inline admission expressions; execute unchanged AST
# with fake pin paths/hash only, no real private files.
old=a.HERE.with_name(a.HERE.name.removesuffix('-r2'))/'adapter.py'
tree=ast.parse(old.read_text())
fn=next(x for x in tree.body if isinstance(x,ast.FunctionDef) and x.name=='actual')
lines=old.read_text().splitlines()
oldgate=[x for x in fn.body if isinstance(x,ast.Expr) and isinstance(x.value,ast.Call) and isinstance(x.value.func,ast.Name) and x.value.func.id=='need' and any(s in lines[x.lineno-1] for s in ("man['candidate']","man['wrapper_sha256']","man['pins'].get","returned['returncode']"))]
check(len(oldgate)==4)
oldmod=compile(ast.Module(body=oldgate,type_ignores=[]),'<old-inline-gate>','exec')
class FakePath:
 def __init__(self,x):self.x=str(x)
 @classmethod
 def home(cls):return cls('/synthetic')
 def __truediv__(self,y):return FakePath(self.x+'/'+y)
 def __str__(self):return self.x
 def is_file(self):return True
 def is_symlink(self):return False
code=FakePath('/synthetic/observer.py')
pins={'/synthetic/other.py':'1'*64,'/synthetic/other2.py':'2'*64}
man=dict(kind='ACTUAL_FUTURE',unit='df-fr-resident-observer-base-spot-r1r2-20261231',candidate=str(code),pins={**pins,str(code):a.OBS_SHA},runtime_s=12090,fixture_mode=None,wrapper_sha256=a.WRAP_SHA)
submit={'status':'SUBMITTED_ONCE','mono_ns':100}
start={'status':'STARTED_ONCE','mono_ns':101}
returned={'status':'SYSTEMD_RUN_RETURN','returncode':0}
def old_run(m,s,t,r):
 def fake_sha(p):return a.WRAP_SHA if str(p).endswith('wrapper.py') else m['pins'][str(p)]
 exec(oldmod,dict(need=a.need,Path=FakePath,code=code,OBS_SHA=a.OBS_SHA,WRAP_SHA=a.WRAP_SHA,sha=fake_sha,man=m,submitted=s,started=t,returned=r))
def new_run(m,s,t,r):
 a.phase_gate(m,s,t,r,code,pins)
old_run(man,submit,start,returned);new_run(man,submit,start,returned);check(True)
# Original combined counterexample passes exact old expressions.
bad=dict(man,kind='ARBITRARY',pins={str(code):a.OBS_SHA})
bad_s=dict(submit,status='WRONG')
bad_t=dict(start,status='WRONG')
bad_r={'status':'WRONG','returncode':False}
old_run(bad,bad_s,bad_t,bad_r);check(True)
reject(lambda:new_run(bad,bad_s,bad_t,bad_r))
for field,value in [('kind','ARBITRARY'),('pins',{str(code):a.OBS_SHA}),('pins',{**man['pins'],'/synthetic/extra.py':'a'*64}),('runtime_s',12090.0),('fixture_mode','ok'),('unexpected',1)]:
 reject(lambda:new_run(dict(man,**{field:value}),submit,start,returned))
for x in (dict(submit,status='WRONG'),dict(submit,mono_ns=True),dict(submit,mono_ns=0),dict(submit,extra=1),dict(submit,mono_ns=101)):
 reject(lambda:new_run(man,x,start,returned))
for x in (dict(start,status='WRONG'),dict(start,mono_ns=True),dict(start,mono_ns=99),dict(start,extra=1),dict(start,mono_ns=101.0)):
 reject(lambda:new_run(man,submit,x,returned))
for x in (dict(returned,status='WRONG'),dict(returned,returncode=False),dict(returned,returncode=0.0),dict(returned,extra=1),dict(returned,returncode=1)):
 reject(lambda:new_run(man,submit,start,x))
print(json.dumps({'status':'R2_PHASE_DELTA_PASS','checks':checks,'old_combined_counterexample':'ACCEPTED','r2_combined_counterexample':'REJECTED','actual_reads':0,'actual_run':False,'raw_values_output':0,'private_hashes_output':0,'real_orders':0},sort_keys=True))

import ast,copy,contextlib,json,math,sys,subprocess,tempfile,hashlib
from pathlib import Path
import adapter as a
import candidate_summary as C
import inspect,types,os
from df_fr_shadow_evidence import test_analysis as fixture_module
raw=inspect.getsource(fixture_module.patched_advance)
old="s['book'][cid],q=step(s['book'][cid],t,movement);results[cid]=q"
assert raw.count(old)==2
i=raw.rfind(old)
raw=raw[:i]+old.replace(";results[cid]=q",";s['book'][cid]['complete']=True;results[cid]=q")+raw[i+len(old):]
ctx={}
exec(compile(raw,"<corrected-synthetic-fixture>","exec"),fixture_module.__dict__,ctx)
fixture_module.patched_advance=ctx["patched_advance"]
from df_fr_shadow_evidence.test_analysis import Fixture,connect,FEE,step
D=Path(__file__).parent;A=Path.home()/'df-fr-candidate-descriptive-20270101-r2';OLD=Path.home()/'df-fr-closed-window-econ-adapter-20270101-r2'
n=0
def ck(v):
 global n
 assert v;n+=1
def reject(f):
 try:f()
 except (ValueError,KeyError,TypeError):ck(True)
 else:raise AssertionError('expected HOLD')
ck((D/'candidate_summary.py').read_bytes()==(A/'candidate_summary.py').read_bytes())
ck((D/'adapter.py').read_bytes()==(A/'adapter.py').read_bytes())
a.pins()
F=lambda p:{x.name:ast.dump(x,include_attributes=False) for x in ast.parse(p.read_text()).body if isinstance(x,ast.FunctionDef)}
old,new=F(OLD/'adapter.py'),F(A/'adapter.py')
for k in old.keys()-{'actual','evaluate'}:ck(old[k]==new[k])
ck(a.sha(A/'adapter.py')=='e034d7ef582713843667f2c399897317cc5f62976fd190941c3d52697aa41faf')
ck(a.sha(A/'candidate_summary.py')=='b2351ef20f565302ab5905edcdb8f9b1621a88b58a4c30a1cf1a6de4325a0274')
r1=F(Path.home()/'df-fr-candidate-descriptive-20270101'/'adapter.py')
for k in r1.keys()-{'actual','evaluate'}:ck(r1[k]==new[k])
ck(a.candidate_module().summarize is not C.summarize)
# Directed lifecycle: parent has older returns; child inherits different beginning book,
# only existing fee-adjusted net values used and matched same origin intersection.
state={'schema':'MINUTE_AUTO_V1','rows':[{}]*240,'population':{'parent':{'origin':50,'parent':None,'accepted':True,'refusal':None},'child':{'origin':237,'parent':'parent','accepted':True,'refusal':None},'new':{'origin':240,'parent':'child','accepted':True,'refusal':None}},'book':{},'pending':{'239':{'candidates':{'parent':False,'child':True}},'240':{'candidates':{'parent':False,'child':True,'new':True}}},'feedback':[]}
r={'paired_intervals':189,'pending_unscored':2,'uncertainty':{'prospective_replication':'UNKNOWN'},'lineage':{'accepted_candidates_at_window_end':3,'parent_derived_at_window_end':2}}
for cid,birth,vals in [('parent',50,[.01]*187+[.02,-.03]),('child',237,[.04,-.02]),('new',240,[])]:
 state['feedback'] += [{'candidate_id':cid,'origin':birth+i,'net':v,'target':True,'movement':0.0} for i,v in enumerate(vals)]
 state['book'][cid]={'complete':True,'wealth':math.prod(1+v for v in vals)}
out=C.summarize(state,r);paths=out['candidate_paths'];pairs=out['parent_child_pairs']
ck(len(paths)==3 and len(pairs)==2 and out['formal_qualification']=='NOT_EVALUATED' and out['nurture_qualification']=='UNKNOWN')
ck(paths[0]['mature_feedback_count']==189 and paths[1]['mature_feedback_count']==2 and paths[2]['mature_feedback_count']==0)
ck(paths[2]['path_status']=='NO_MATURE_FEEDBACK' and paths[2]['as_run_lifetime_net_compounded'] is None and paths[2]['pending_unscored_count']==1)
ck(pairs[0]['matched_mature_origins']==2 and pairs[0]['first_matched_origin']==237 and pairs[0]['last_matched_origin']==238)
ck(math.isclose(pairs[0]['child_as_run_overlap_net_compounded'],1.04*.98-1) and math.isclose(pairs[0]['parent_as_run_overlap_net_compounded'],1.02*.97-1))
ck(pairs[0]['independent_improvement']=='UNKNOWN' and pairs[1]['child_minus_parent_overlap_net'] is None)
ck(out['known_positive_complete_mature_paths']==2)
# Retained prefix is not counted as complete or positive complete.
tr=copy.deepcopy(state);tr['feedback']=[x for x in tr['feedback'] if not (x['candidate_id']=='child' and x['origin']==238)]
tr['book']['child']={'complete':False,'wealth':1.04}
z=C.summarize(tr,r);ck(z['candidate_paths'][1]['path_status']=='TRUNCATED_PREFIX' and z['known_positive_complete_mature_paths']==1 and z['parent_child_pairs'][0]['matched_mature_origins']==1)
for mutation in (lambda x:x['population']['child'].update(parent='child'),lambda x:x['population']['parent'].update(parent='new'),lambda x:x['feedback'].append(x['feedback'][0]),lambda x:x['feedback'][0].update(net=-1),lambda x:x['feedback'][0].update(origin=51),lambda x:x['book']['parent'].update(wealth=1.2),lambda x:x['pending'].pop('240')):
 bad=copy.deepcopy(state);mutation(bad);reject(lambda:C.summarize(bad,r))
# Same exact production evaluate() on synthetic 191-row fixture with shadow module.
# The shadow never touches data, and proves by-name import can bypass pinned candidate implementation.
with tempfile.TemporaryDirectory(dir=D) as td:
 d=Path(td);fx=Fixture(d,191);before=fx.path.read_bytes()
 shadow=d/'shadow';shadow.mkdir();(shadow/'candidate_summary.py').write_text("def summarize(state,report): return {'synthetic_shadow_marker': True}")
 sys.modules.pop('candidate_summary',None);sys.path.insert(0,str(shadow))
 try:
  with contextlib.closing(connect(fx.path,'ro')) as q:
   q.execute('BEGIN');res=a.evaluate(q,fx.source,fx.scope,fx.epoch,fx.marker,fx.arm,FEE,step)
  ck('synthetic_shadow_marker' not in res['candidate_descriptive'] and res['paired_intervals']==189 and res['pending_unscored']==2)
  ck(res['candidate_descriptive']['formal_qualification']=='NOT_EVALUATED')
  sys.modules['candidate_summary']=types.ModuleType('candidate_summary')
  sys.modules['candidate_summary'].summarize=lambda *args: {'cached_shadow':True}
  ck(a.candidate_module().summarize is not sys.modules['candidate_summary'].summarize)
 finally:sys.path.remove(str(shadow));sys.modules.pop('candidate_summary',None)
 ck(before==fx.path.read_bytes())
# Reject isolated altered, symlink, and oversized candidates; no author writes.
with tempfile.TemporaryDirectory(dir=D) as td:
 p=Path(td);canonical=p/'candidate_summary.py';old=a.HERE
 try:
  a.HERE=p
  canonical.write_bytes((A/'candidate_summary.py').read_bytes())
  ck(a.candidate_module().summarize is not C.summarize)
  canonical.write_text("raise AssertionError('tampered bytes executed')")
  reject(a.candidate_module)
  canonical.unlink()
  canonical.symlink_to(A/'candidate_summary.py')
  reject(a.candidate_module)
  canonical.unlink()
  canonical.write_bytes(b'x'*65537)
  reject(a.candidate_module)
 finally:a.HERE=old
# Prior R2 output boundary unchanged; actual never invoked.
r=subprocess.run([sys.executable,'-B',str(D/'controls.py')],cwd=D,capture_output=True,text=True,check=True)
v=json.loads(r.stdout);ck(v['checks']==116 and v['actual_reads']==0 and not v['actual_run'])
print(json.dumps({'status':'GO_SYNTHETIC_CANDIDATE_R2_LOCAL_ONLY','independent_checks':n,'author_controls_replayed':116,'candidate_arithmetic_and_lifecycle':'PASS_SYNTHETIC','counterexample':'PATH_AND_CACHE_SHADOW_IGNORED_TAMPER_SYMLINK_REJECTED','actual_reads':0,'actual_run':False,'new_requests':0,'real_orders':0,'private_values_output':0},sort_keys=True))

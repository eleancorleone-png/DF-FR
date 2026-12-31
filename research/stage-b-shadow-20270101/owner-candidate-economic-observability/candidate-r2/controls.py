import copy,json,tempfile,pathlib,sqlite3,contextlib,math,sys
import adapter as a
from candidate_summary import summarize
from df_fr_shadow_evidence.test_analysis import Fixture,connect,FEE,step
# Existing synthetic fixture omitted explicit complete=True on normal settlement.
# Match the fixed actual observer correction only in this authored fixture.
import inspect
from df_fr_shadow_evidence import test_analysis as fixture_module
raw=inspect.getsource(fixture_module.patched_advance)
old="s['book'][cid],q=step(s['book'][cid],t,movement);results[cid]=q"
assert raw.count(old)==2
i=raw.rfind(old)
raw=raw[:i]+old.replace(";results[cid]=q",";s['book'][cid]['complete']=True;results[cid]=q")+raw[i+len(old):]
ctx={}
exec(compile(raw,"<actual-complete-flag-synthetic-fixture>","exec"),fixture_module.__dict__,ctx)
fixture_module.patched_advance=ctx["patched_advance"]
checks=0
def ck(x):
 global checks
 assert x;checks+=1
def reject(fn):
 try:fn()
 except ValueError:ck(True)
 else:raise AssertionError("expected HOLD")
a.pins()
with tempfile.TemporaryDirectory(dir=a.HERE) as td:
 f=Fixture(pathlib.Path(td),191)
 before=f.path.read_bytes()
 shadow=pathlib.Path(td)/'candidate_summary.py'
 shadow.write_text("def summarize(*args):return {'bad':'shadow'}")
 sys.path.insert(0,td)
 ck(a.candidate_module().summarize is not summarize)
 ck(a.candidate_module().__name__=='_df_fr_fixed_candidate_summary')
 with contextlib.closing(connect(f.path,'ro')) as q:
  q.execute('BEGIN');r=a.evaluate(q,f.source,f.scope,f.epoch,f.marker,f.arm,FEE,step);state=json.loads(q.execute('SELECT state FROM commits WHERE i=240').fetchone()[0]);q.rollback()
 ck(f.path.read_bytes()==before)
 sys.path.remove(td)
 ck('bad' not in r['candidate_descriptive'])
 # Bind bytes and canonical static path separately, no original file modifications.
 old=a.HERE;a.HERE=pathlib.Path(td)
 reject(lambda:a.candidate_module())
 a.HERE=old
 report=r['candidate_descriptive'];pop=state['population'];fb=state['feedback']
 ids=sorted(pop,key=lambda x:(pop[x]['origin'],x))
 ck(len(ids)==len(report['candidate_paths']))
 ck(report['formal_qualification']=='NOT_EVALUATED' and report['nurture_qualification']=='UNKNOWN')
 for row,cid in zip(report['candidate_paths'],ids):
  hits=[x for x in fb if x['candidate_id']==cid]
  ck(row['mature_feedback_count']==len(hits))
  ck(math.isclose(row['as_run_lifetime_net_compounded'],math.prod(1+x['net'] for x in hits)-1,abs_tol=1e-10) if hits else row['as_run_lifetime_net_compounded'] is None)
  ck(row['cultivation_qualification']=='UNKNOWN' and cid not in json.dumps(row))
 for v in report['parent_child_pairs']:
  c=ids[int(v['child_alias'][1:])-1];p=ids[int(v['parent_alias'][1:])-1]
  ck(pop[c]['parent']==p)
  x={z['origin']:z['net'] for z in fb if z['candidate_id']==c};y={z['origin']:z['net'] for z in fb if z['candidate_id']==p};common=set(x)&set(y)
  ck(v['matched_mature_origins']==len(common))
  ck(math.isclose(v['child_minus_parent_overlap_net'],math.prod(1+x[i] for i in sorted(common))-math.prod(1+y[i] for i in sorted(common)),abs_tol=1e-12) if common else v['child_minus_parent_overlap_net'] is None)
  ck(v['independent_improvement']=='UNKNOWN' and v['nurture_qualification']=='UNKNOWN')
 bad=copy.deepcopy(state);bad['feedback'].append(bad['feedback'][0]);reject(lambda:summarize(bad,r))
 bad=copy.deepcopy(state);bad['book'][ids[0]]['wealth']*=2;reject(lambda:summarize(bad,r))
 bad=copy.deepcopy(state);bad['feedback'].pop(1);reject(lambda:summarize(bad,r))
 # Directed truncated prefix fixture derived from synthetic state (not asserted actual or R1 replay).
 # remove final two candidate feedback rows, alter verified checkpoint book consistently,
 # ensure report does not fill or assert full path; independent adapter R1 still validates upstream.
 tr=copy.deepcopy(state);cid=ids[0];hits=[x for x in tr['feedback'] if x['candidate_id']==cid];drop={x['origin'] for x in hits[-2:]}
 tr['feedback']=[x for x in tr['feedback'] if x['candidate_id']!=cid or x['origin'] not in drop]
 tr['book'][cid]['complete']=False;tr['book'][cid]['wealth']=math.prod(1+x['net'] for x in tr['feedback'] if x['candidate_id']==cid)
 out=summarize(tr,r);v=out['candidate_paths'][0]
 ck(v['path_status']=='TRUNCATED_PREFIX' and v['mature_feedback_count']==len(hits)-2)
 # Verify no actual report, fixture only.
 ck(report['prospective_inference']=='UNKNOWN')
print(json.dumps({'status':'PASS_SYNTHETIC_CANDIDATE_SUMMARY','checks':checks,'actual_reads':0,'actual_run':False,'economic_values_output':0,'raw_values_output':0,'private_hashes_output':0,'real_orders':0,'qualification':'NOT_EVALUATED'},sort_keys=True))

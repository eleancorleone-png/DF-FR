"""Projection controls on existing independent synthetic fixture only."""
import pathlib,tempfile,copy,json,os,stat,sys,contextlib,inspect
import projection as P
sys.path.insert(0,str(P.HERE))
import adapter as a
from df_fr_shadow_evidence.test_analysis import Fixture,connect,FEE,step
from df_fr_shadow_evidence import test_analysis as fixture_module
raw=inspect.getsource(fixture_module.patched_advance)
old="s['book'][cid],q=step(s['book'][cid],t,movement);results[cid]=q"
assert raw.count(old)==2
i=raw.rfind(old);raw=raw[:i]+old.replace(";results[cid]=q",";s['book'][cid]['complete']=True;results[cid]=q")+raw[i+len(old):]
ctx={};exec(compile(raw,"<synthetic-fixture>","exec"),fixture_module.__dict__,ctx);fixture_module.patched_advance=ctx["patched_advance"]
n=0
def ck(v):
 global n
 assert v;n+=1
def reject(f):
 try:f()
 except (ValueError,KeyError,FileExistsError,OSError):ck(True)
 else:raise AssertionError('EXPECTED_HOLD')
R=P.validator()
with tempfile.TemporaryDirectory(dir=P.HERE) as name:
 d=pathlib.Path(name);fx=Fixture(d,191)
 # Fixture native receipts retain relative i; actual original source labels
 # use absolute source_index. Only the already-verified source event identity
 # is retargeted, not the simulated native commit/bar/decision state.
 for e in fx.source:e['event']['record_index']=e['source_index']
 with contextlib.closing(connect(fx.path,'ro')) as q:
  q.execute('BEGIN');r=a.evaluate(q,fx.source,fx.scope,fx.epoch,fx.marker,fx.arm,FEE,step);q.rollback()
 doc={'scope':'DESCRIPTIVE_REFERENCE_ONLY_NO_FINANCIAL_QUALIFICATION','terminal_local_check':'NORMAL_SERVICE_AND_CHILD','prospective_inference':'UNKNOWN','report':r}
 out=P.project(doc,'SYNTHETIC_ONLY',R)
 c=r['candidate_descriptive']
 ck(out['candidate_counts']['all_accepted']==len(c['candidate_paths']))
 ck(out['candidate_counts']['complete_mature_positive']==c['known_positive_complete_mature_paths'])
 ck(out['candidate_counts']['complete_mature_denominator']==c['observed_complete_mature_paths'])
 ck(sum(out['candidate_counts'][k] for k in ('complete_mature_positive','complete_mature_negative','complete_mature_tie'))==out['candidate_counts']['complete_mature_denominator'])
 # Relative/absolute mismatch must not be silently accepted.
 badsrc=copy.deepcopy(fx.source);badsrc[0]['event']['record_index']-=1
 with contextlib.closing(connect(fx.path,'ro')) as q:
  q.execute('BEGIN');reject(lambda:a.evaluate(q,badsrc,fx.scope,fx.epoch,fx.marker,fx.arm,FEE,step));q.rollback()
 ck(len(out['anonymous_long_lifetimes'])==out['candidate_counts']['disclosed_long_complete_count'])
 ck(all(set(x)=={'mature_count_band','net_compounded_pct'} for x in out['anonymous_long_lifetimes']))
 ck(all(x['mature_count_band'] in ('24-47','48-95','96-189') for x in out['anonymous_long_lifetimes']))
 for a in P.ARMS:
  ck(out['five_arms'][a]['net_compounded_pct']==P.rnd(r['arms'][a]['net_compounded'],100))
 ck('gross' not in json.dumps(out).lower() and 'candidate_alias' not in json.dumps(out) and 'SYNTHETIC-SOURCE' not in json.dumps(out))
 ck(out['prospective_inference']=='UNKNOWN')
 # Directed counterexamples: one short complete path and two long ones,
 # total signs all same or mixed. No individual rows survive even extremes.
 def row(alias,parent,birth,n,net):
  return dict(candidate_alias=alias,parent_alias=parent,accepted_origin=birth,first_mature_origin=birth,last_mature_origin=238,mature_feedback_count=n,pending_unscored_count=2,active_target_count=0,as_run_lifetime_net_compounded=net,path_status='COMPLETE_MATURE_LIFETIME',cultivation_qualification='UNKNOWN')
 for nets in ((.1,.2,.01),(-.1,-.2,0.),(.1,-.2,.01),(0.,0.,0.)):
  z=copy.deepcopy(doc);z['report']['candidate_descriptive'].update(candidate_paths=[row('C01',None,50,189,nets[0]),row('C02',None,100,139,nets[1]),row('C03',None,238,1,nets[2])],parent_child_pairs=[],observed_complete_mature_paths=3,known_positive_complete_mature_paths=sum(x>0 for x in nets),observed_positive_reference_candidate='YES_SCOPED_LIFETIME_ONLY' if any(x>0 for x in nets) else 'UNKNOWN_NO_OBSERVED_POSITIVE_COMPLETE_PATH')
  z['report']['lineage'].update(accepted_candidates_at_window_end=3,parent_derived_at_window_end=0)
  v=P.project(z,'SYNTHETIC_ONLY',R);ck(v['anonymous_long_lifetimes']==[] and v['candidate_counts']['complete_mature_positive']==sum(x>0 for x in nets) and v['candidate_counts']['disclosed_long_complete_count']==0)
  ck(v['candidate_counts']['individual_lifetime_status']=='WITHHELD_ALL_INDIVIDUAL_PATHS')
 # No short contributor: anonymous long table remains available, no individual
 # exact counts, timing, identity, or parent links.
 z['report']['candidate_descriptive'].update(candidate_paths=[row('C01',None,50,189,.1),row('C02',None,100,139,0.)],observed_complete_mature_paths=2,known_positive_complete_mature_paths=1,observed_positive_reference_candidate='YES_SCOPED_LIFETIME_ONLY')
 z['report']['lineage'].update(accepted_candidates_at_window_end=2,parent_derived_at_window_end=0)
 v=P.project(z,'SYNTHETIC_ONLY',R);ck(len(v['anonymous_long_lifetimes'])==0 and v['candidate_counts']['complete_mature_positive']==1)
 ck(v['candidate_counts']['individual_lifetime_status']=='WITHHELD_ALL_INDIVIDUAL_PATHS')

 bad=copy.deepcopy(doc);bad['report']['candidate_descriptive']['known_positive_complete_mature_paths']=999;reject(lambda:P.project(bad,'SYNTHETIC_ONLY',R))
 bad=copy.deepcopy(doc);bad['report']['arms']['adaptive']['net_compounded']=float('nan');reject(lambda:P.project(bad,'SYNTHETIC_ONLY',R))
 reject(lambda:P.project(doc,'REFERENCE_ONLY',R))
 bad=copy.deepcopy(doc);bad['report']['private_extra']='SYNTHETIC_PRIVATE_ID';ck('SYNTHETIC_PRIVATE_ID' not in json.dumps(P.project(bad,'SYNTHETIC_ONLY',R)))
 path=d/'aggregate.private.json';R.save(path,json.dumps(out));ck(stat.S_IMODE(path.stat().st_mode)==0o600 and R.private_input(path)==out);reject(lambda:R.save(path,'{}'))
print(json.dumps({'status':'PASS_SYNTHETIC_AGGREGATE_CONTROLS','checks':n,'actual_reads':0,'economic_values_output':0,'private_hashes_output':0,'new_requests':0,'real_orders':0}))

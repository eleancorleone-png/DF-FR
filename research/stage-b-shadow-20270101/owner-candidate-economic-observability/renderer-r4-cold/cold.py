from pathlib import Path
import sys,copy,json,tempfile,os,subprocess,html.parser
P=Path.home()/'df-fr-owner-local-economic-report-20270101-r4'
sys.path.insert(0,str(P))
import renderer as R
assert R.INPUT==Path.home()/'df-fr-candidate-descriptive-20270101-r2'/'actual-economic.private.json'
d={'scope':'DESCRIPTIVE_REFERENCE_ONLY_NO_FINANCIAL_QUALIFICATION','terminal_local_check':'NORMAL_SERVICE_AND_CHILD','prospective_inference':'UNKNOWN','report':{'status':'DESCRIPTIVE_COMMON_PREFIX','evidence':'SYNTHETIC_ONLY','terminal':'UNKNOWN','witnessed_decisions':191,'mature_intervals':189,'paired_intervals':189,'pending_unscored':2,'unwitnessed_tail':0,'unpaired_mature_tail':0,'uncertainty':{'status':'UNKNOWN','prospective_replication':'UNKNOWN'},'diagnosis':{'identifiable_root_cause':'UNKNOWN','matching':{'market_context_causal_effect':'UNKNOWN'}},'lineage':{'accepted_candidates_at_window_end':2,'parent_derived_at_window_end':1},'candidate_descriptive':{'scope':'PRIVATE_DESCRIPTIVE_SINGLE_COHORT_ONLY','prospective_inference':'UNKNOWN','formal_qualification':'NOT_EVALUATED','nurture_qualification':'UNKNOWN','candidate_paths':[],'parent_child_pairs':[],'observed_complete_mature_paths':2,'known_positive_complete_mature_paths':0,'observed_positive_reference_candidate':'UNKNOWN_NO_OBSERVED_POSITIVE_COMPLETE_PATH'}}}
def candidate(alias,birth,parent=None):
 return {'candidate_alias':alias,'parent_alias':parent,'accepted_origin':birth,'first_mature_origin':birth,'last_mature_origin':238,'mature_feedback_count':239-birth,'pending_unscored_count':2,'active_target_count':0,'as_run_lifetime_net_compounded':0.0,'path_status':'COMPLETE_MATURE_LIFETIME','cultivation_qualification':'UNKNOWN'}
def pair(start):
 return {'child_alias':'C02','parent_alias':'C01','matched_mature_origins':239-start,'first_matched_origin':start,'last_matched_origin':238,'child_as_run_overlap_net_compounded':0.0,'parent_as_run_overlap_net_compounded':0.0,'child_minus_parent_overlap_net':0.0,'comparison_scope':'DESCRIPTIVE_AS_RUN_SAME_ORIGINS_DIFFERENT_INHERITED_BOOKS','independent_improvement':'UNKNOWN','nurture_qualification':'UNKNOWN'}
c=d['report']['candidate_descriptive'];c['candidate_paths']=[candidate('C01',50),candidate('C02',51,'C01')];c['parent_child_pairs']=[pair(51)]
passes=[];defects=[]
def test(name,doc,expected):
 try:R.render(doc,evidence='SYNTHETIC_ONLY');got=True
 except Exception:got=False
 (passes if got==expected else defects).append(name)
test('valid',d,True)
for key,val in [('witnessed_decisions',True),('paired_intervals',188),('pending_unscored',3),('terminal','VERIFIED')]:
 x=copy.deepcopy(d);x['report'][key]=val;test('strict_'+key,x,False)
x=copy.deepcopy(d);x['report']['lineage']['accepted_candidates_at_window_end']=2.0;test('lineage_float_count',x,False)
x=copy.deepcopy(d);x['report']['lineage']['parent_derived_at_window_end']=True;test('lineage_bool_count',x,False)
x=copy.deepcopy(d);x['report']['uncertainty']['status']='PROVEN';test('overall_uncertainty_mismatch',x,False)
x=copy.deepcopy(d);x['report']['candidate_descriptive']['candidate_paths'][1]=candidate('C02',50,'C01');x['report']['candidate_descriptive']['parent_child_pairs']=[pair(50)];test('parent_same_origin',x,False)
x=copy.deepcopy(d);a=x['report']['candidate_descriptive'];a['candidate_paths'][1].update(accepted_origin=240,first_mature_origin=None,last_mature_origin=None,mature_feedback_count=0,pending_unscored_count=2,active_target_count=0,as_run_lifetime_net_compounded=None,path_status='NO_MATURE_FEEDBACK');a['observed_complete_mature_paths']=1;a['parent_child_pairs']=[dict(pair(239),first_matched_origin=None,last_matched_origin=None,child_as_run_overlap_net_compounded=None,parent_as_run_overlap_net_compounded=None,child_minus_parent_overlap_net=None,comparison_scope='UNKNOWN_NO_MATCHED_MATURE_ORIGINS')];test('impossible_pending_count_birth240',x,False)
x=copy.deepcopy(d);x['report']['candidate_descriptive']['formal_qualification']='PASS';test('qualification',x,False)
x=copy.deepcopy(d);x['report']['candidate_descriptive']['parent_child_pairs'][0]['child_minus_parent_overlap_net']=.1;test('pair_arithmetic',x,False)
x=copy.deepcopy(d);x['report']['candidate_descriptive']['candidate_paths'][0]['mature_feedback_count']=True;test('mature_bool',x,False)
class Safe(html.parser.HTMLParser):
 def handle_starttag(self,tag,attrs):
  assert tag in {'html','head','meta','title','body','h1','h2','p','table','thead','tbody','tr','th','td'}
  assert not any(k.startswith('on') or k in {'href','src','srcset','action','style'} for k,v in attrs)
h=R.render(d,evidence='SYNTHETIC_ONLY');Safe().feed(h);assert 'http://' not in h and 'https://' not in h;passes.append('static_markup')
with tempfile.TemporaryDirectory() as tmp:
 p=Path(tmp);p.chmod(0o700);inp=p/'syn.json';inp.write_text(json.dumps(d));inp.chmod(0o600);assert R.private_input(inp)==d;passes.append('private_input')
 def rejected(name,fn):
  try:fn()
  except Exception:passes.append(name)
  else:defects.append(name)
 sy=p/'sy.json';sy.symlink_to(inp);rejected('symlink_input',lambda:R.private_input(sy))
 inp.chmod(0o644);rejected('public_input',lambda:R.private_input(inp));inp.chmod(0o600)
 inp.write_text('{"a":1,"a":2}');rejected('duplicate_json',lambda:R.private_input(inp))
 fifo=p/'fifo';os.mkfifo(fifo,0o600);rejected('fifo_input',lambda:R.private_input(fifo))
 p.chmod(0o755);rejected('public_directory',lambda:R.private_input(inp));p.chmod(0o700)
 out=p/'syn.html';R.save(out,h);assert out.stat().st_mode&0o777==0o600;passes.append('exclusive_private_save')
 rejected('overwrite',lambda:R.save(out,h));rejected('output_symlink',lambda:R.save(sy,h))
run=subprocess.run([sys.executable,'-B',str(P/'renderer.py')],capture_output=True,text=True)
assert run.returncode==1 and not run.stderr and json.loads(run.stdout)['economic_values_output']==0;passes.append('failure_stdout_fixed')
print(json.dumps({'status':'HOLD_VALIDATION_DEFECTS' if defects else 'GO','passed':passes,'defects':defects,'actual_reads':0,'actual_run':False},sort_keys=True))

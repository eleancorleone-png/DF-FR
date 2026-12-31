import pathlib,tempfile,copy,json,html.parser,os,stat,sys,subprocess,contextlib
import renderer as R
sys.path.insert(0,str(R.HERE.parent/'df-fr-candidate-descriptive-20270101-r2'))
import adapter as a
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
def reject(f):
 try:f()
 except (ValueError,FileExistsError,OSError):ck(True)
 else:raise AssertionError('expected HOLD')
class Static(html.parser.HTMLParser):
 def __init__(self):super().__init__();self.tags=[]
 def handle_starttag(self,tag,attrs):
  self.tags.append(tag);ck(tag not in {'script','link','iframe','img','a','form','object','embed','audio','video','style'})
  ck(not any(k in {'href','src','srcset','action','style'} or k.startswith('on') for k,v in attrs))
with tempfile.TemporaryDirectory(dir=R.HERE) as td:
 d=pathlib.Path(td);fx=Fixture(d,191)
 with contextlib.closing(connect(fx.path,'ro')) as q:
  q.execute('BEGIN');r=a.evaluate(q,fx.source,fx.scope,fx.epoch,fx.marker,fx.arm,FEE,step);q.rollback()
 doc={'scope':'DESCRIPTIVE_REFERENCE_ONLY_NO_FINANCIAL_QUALIFICATION','terminal_local_check':'NORMAL_SERVICE_AND_CHILD','prospective_inference':'UNKNOWN','report':r}
 body=R.render(doc,evidence='SYNTHETIC_ONLY');parser=Static();parser.feed(body)
 ck(parser.tags.count('h2')==6 and parser.tags.count('table')==5)
 ck('父子继承账户不同' in body and '完整已成熟生命周期' in body and 'C01' in body)
 ck('189' in body and 'NOT_EVALUATED' in body and 'UNKNOWN' in body)
 ck('SYNTHETIC-SOURCE-ONE' not in body and 'GEN-1-SEG-1' not in body)
 ck('http://' not in body and 'https://' not in body)
 ck(R.esc('<script>&"')=='&lt;script&gt;&amp;&quot;')
 a=copy.deepcopy(doc);a['report']['arms']['fixed']['net_compounded']=.02
 ck('观察为正净值' in R.render(a,evidence='SYNTHETIC_ONLY') and '2.0000%' in R.render(a,evidence='SYNTHETIC_ONLY'))
 a['report']['arms']['fixed']['net_compounded']=-.03
 ck('非正净值' in R.render(a,evidence='SYNTHETIC_ONLY') and '-3.0000%' in R.render(a,evidence='SYNTHETIC_ONLY'))
 a['report']['arms']['fixed']['net_compounded']='<script src="https://evil.invalid"></script>';a['report']['contrasts']['fixed']['cost_effect']='<img src=x>';a['report']['private_identity']='do-not-export'
 bad=R.render(a,evidence='SYNTHETIC_ONLY');ck('UNKNOWN' in bad and 'evil.invalid' not in bad and '<script' not in bad and 'do-not-export' not in bad and '<img' not in bad)
 reject(lambda:R.render(doc,evidence='REFERENCE_ONLY'))
 a=copy.deepcopy(doc);a['report']['paired_intervals']=188;reject(lambda:R.render(a,evidence='SYNTHETIC_ONLY'))
 a=copy.deepcopy(doc);a['report']['uncertainty']['prospective_replication']='PROVEN';reject(lambda:R.render(a,evidence='SYNTHETIC_ONLY'))
 for field,value in [('candidate_alias','<script>'),('mature_feedback_count',True),('as_run_lifetime_net_compounded',float('nan'))]:
  bad=copy.deepcopy(doc);bad['report']['candidate_descriptive']['candidate_paths'][0][field]=value;reject(lambda:R.render(bad,evidence='SYNTHETIC_ONLY'))
 bad=copy.deepcopy(doc);bad['report']['candidate_descriptive']['parent_child_pairs'][0]['independent_improvement']='YES';reject(lambda:R.render(bad,evidence='SYNTHETIC_ONLY'))
 bad=copy.deepcopy(doc);bad['report']['candidate_descriptive']['known_positive_complete_mature_paths']=99;reject(lambda:R.render(bad,evidence='SYNTHETIC_ONLY'))
 bad=copy.deepcopy(doc);bad['report']['lineage']['accepted_candidates_at_window_end']=float(bad['report']['lineage']['accepted_candidates_at_window_end']);reject(lambda:R.render(bad,evidence='SYNTHETIC_ONLY'))
 bad=copy.deepcopy(doc);bad['report']['lineage']['parent_derived_at_window_end']=True;reject(lambda:R.render(bad,evidence='SYNTHETIC_ONLY'))
 bad=copy.deepcopy(doc);bad['report']['uncertainty']['status']='PROVEN';reject(lambda:R.render(bad,evidence='SYNTHETIC_ONLY'))
 # Directed, internally consistent mini candidate rows isolate parent and newborn pending gates.
 b=copy.deepcopy(doc);cc=b['report']['candidate_descriptive'];paths=cc['candidate_paths'];pairs=cc['parent_child_pairs']
 def row(alias,parent,birth,n,pending):
  return dict(candidate_alias=alias,parent_alias=parent,accepted_origin=birth,first_mature_origin=birth if n else None,last_mature_origin=238 if n else None,mature_feedback_count=n,pending_unscored_count=pending,active_target_count=0,as_run_lifetime_net_compounded=0.0 if n else None,path_status='COMPLETE_MATURE_LIFETIME' if n else 'NO_MATURE_FEEDBACK',cultivation_qualification='UNKNOWN')
 def pair(n,start,end):
  return dict(child_alias='C02',parent_alias='C01',matched_mature_origins=n,first_matched_origin=start,last_matched_origin=end,child_as_run_overlap_net_compounded=0.0 if n else None,parent_as_run_overlap_net_compounded=0.0 if n else None,child_minus_parent_overlap_net=0.0 if n else None,comparison_scope='DESCRIPTIVE_AS_RUN_SAME_ORIGINS_DIFFERENT_INHERITED_BOOKS' if n else 'UNKNOWN_NO_MATCHED_MATURE_ORIGINS',independent_improvement='UNKNOWN',nurture_qualification='UNKNOWN')
 cc.update(candidate_paths=[row('C01',None,50,189,2),row('C02','C01',51,188,2)],parent_child_pairs=[pair(188,51,238)],observed_complete_mature_paths=2,known_positive_complete_mature_paths=0,observed_positive_reference_candidate='UNKNOWN_NO_OBSERVED_POSITIVE_COMPLETE_PATH')
 b['report']['lineage'].update(accepted_candidates_at_window_end=2,parent_derived_at_window_end=1)
 ck('C02' in R.render(b,evidence='SYNTHETIC_ONLY'))
 bad=copy.deepcopy(b);dsc=bad['report']['candidate_descriptive'];dsc['candidate_paths'][1]=row('C02','C01',50,189,2);dsc['parent_child_pairs']=[pair(189,50,238)];reject(lambda:R.render(bad,evidence='SYNTHETIC_ONLY'))
 b['report']['candidate_descriptive'].update(candidate_paths=[row('C01',None,50,189,2),row('C02','C01',240,0,1)],parent_child_pairs=[pair(0,None,None)],observed_complete_mature_paths=1)
 ck('无成熟反馈' in R.render(b,evidence='SYNTHETIC_ONLY'))
 b['report']['candidate_descriptive']['candidate_paths'][1]['pending_unscored_count']=2;reject(lambda:R.render(b,evidence='SYNTHETIC_ONLY'))
 path=d/'synthetic-report.json';path.write_text(json.dumps(doc));path.chmod(0o600)
 ck(R.private_input(path)==doc)
 p=d/'owner.html';R.save(p,body);ck(stat.S_IMODE(p.stat().st_mode)==0o600 and p.read_text()==body);reject(lambda:R.save(p,body))
 ck(not R.INPUT==path)
run=subprocess.run([sys.executable,'-B',str(R.HERE/'renderer.py')],capture_output=True,text=True)
ck(run.returncode==1 and not run.stderr and json.loads(run.stdout)['status']=='HOLD_LOCAL_OWNER_RENDER')
ck(set(json.loads(run.stdout))=={'status','economic_values_output','raw_values_output','private_hashes_output','new_requests','real_orders','qualification'})
print(json.dumps({'status':'PASS_SYNTHETIC_LOCAL_RENDERER','checks':checks,'items':6,'actual_reads':0,'actual_run':False,'economic_values_output':0,'raw_values_output':0,'private_hashes_output':0,'real_orders':0,'qualification':'NOT_EVALUATED'},sort_keys=True))

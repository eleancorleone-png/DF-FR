import pathlib,tempfile,sys,copy,json,html.parser,re,os,stat,subprocess
import renderer as R
# Reuse exact published R1 synthetic fixture; never actual report path.
sys.path.insert(0,str(R.HERE.parent/'df-fr-closed-window-econ-adapter-20270101-r2'))
from df_fr_shadow_evidence.test_analysis import Fixture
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
 r=fx.analyze(terminal='NORMAL_VERIFIED')
 doc={'scope':'DESCRIPTIVE_REFERENCE_ONLY_NO_FINANCIAL_QUALIFICATION','terminal_local_check':'NORMAL_SERVICE_AND_CHILD','prospective_inference':'UNKNOWN','report':r}
 body=R.render(doc,evidence='SYNTHETIC_ONLY');parser=Static();parser.feed(body)
 ck(parser.tags.count('h2')==6 and parser.tags.count('table')==3)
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
 path=d/'synthetic-report.json';path.write_text(json.dumps(doc));path.chmod(0o600)
 ck(R.private_input(path)==doc)
 p=d/'owner.html';R.save(p,body);ck(stat.S_IMODE(p.stat().st_mode)==0o600 and p.read_text()==body);reject(lambda:R.save(p,body))
 ck(not R.INPUT==path)
run=subprocess.run([sys.executable,'-B',str(R.HERE/'renderer.py')],capture_output=True,text=True)
ck(run.returncode==1 and not run.stderr and json.loads(run.stdout)['status']=='HOLD_LOCAL_OWNER_RENDER')
ck(set(json.loads(run.stdout))=={'status','economic_values_output','raw_values_output','private_hashes_output','new_requests','real_orders','qualification'})
print(json.dumps({'status':'PASS_SYNTHETIC_LOCAL_RENDERER','checks':checks,'items':6,'actual_reads':0,'actual_run':False,'economic_values_output':0,'raw_values_output':0,'private_hashes_output':0,'real_orders':0,'qualification':'NOT_EVALUATED'},sort_keys=True))

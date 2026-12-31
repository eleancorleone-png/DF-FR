import pathlib,tempfile,sys,copy,importlib.util,json
import renderer as R
sys.path.insert(0,str(R.HERE.parent/'df-fr-closed-window-econ-adapter-20270101-r2'))
from df_fr_shadow_evidence.test_analysis import Fixture
old=R.HERE.with_name('df-fr-owner-local-economic-report-20270101')/'renderer.py'
spec=importlib.util.spec_from_file_location('old_renderer',old);oldR=importlib.util.module_from_spec(spec);spec.loader.exec_module(oldR)
n=0
def ck(x):
 global n
 assert x;n+=1
with tempfile.TemporaryDirectory(dir=R.HERE) as td:
 f=Fixture(pathlib.Path(td),191);r=f.analyze(terminal='NORMAL_VERIFIED')
 doc={'scope':'DESCRIPTIVE_REFERENCE_ONLY_NO_FINANCIAL_QUALIFICATION','terminal_local_check':'NORMAL_SERVICE_AND_CHILD','prospective_inference':'UNKNOWN','report':r}
 def first(body): return body.split('<h2>1. 有无正向净值候选？</h2>')[1].split('<h2>2.')[0]
 for v in (.02,-.03):
  d=copy.deepcopy(doc);a=d['report']['arms']['fixed'];a.update(intervals=189.0,net_compounded=v)
  oldbody=oldR.render(d,evidence='SYNTHETIC_ONLY')
  ck(('观察为正净值' if v>0 else '非正净值') in first(oldbody))
  newbody=R.render(d,evidence='SYNTHETIC_ONLY')
  ck('观察为正净值' not in first(newbody) and '非正净值' not in first(newbody) and 'UNKNOWN' in first(newbody))
  for bad in (True,188,'189',None):
   a['intervals']=bad;ck('UNKNOWN' in first(R.render(d,evidence='SYNTHETIC_ONLY')))
  a['intervals']=189;ck(('观察为正净值' if v>0 else '非正净值') in first(R.render(d,evidence='SYNTHETIC_ONLY')))
 d=copy.deepcopy(doc);d['report']['diagnosis']['matching']['context_not_valid']=3
 h=R.render(d,evidence='SYNTHETIC_ONLY');ck('市场上下文状态非 VALID 次数</td><td>3' in h);ck('市场上下文不可验证次数' not in h)
print(json.dumps({'status':'PASS_R2_RENDERER_DELTA','checks':n,'old_float_count_mismatch':'REPRODUCED','new_float_count_mismatch':'REJECTED','actual_reads':0,'actual_run':False,'economic_values_output':0,'raw_values_output':0,'private_hashes_output':0,'real_orders':0},sort_keys=True))

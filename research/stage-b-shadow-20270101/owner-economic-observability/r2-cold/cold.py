import copy,json,sys,tempfile,os,stat,subprocess,hashlib
from pathlib import Path
from html.parser import HTMLParser
import renderer as R
D=Path(__file__).parent;A=Path.home()/'df-fr-owner-local-economic-report-20270101-r2'
sys.path.insert(0,str(A.parent/'df-fr-closed-window-econ-adapter-20270101-r2'))
from df_fr_shadow_evidence.test_analysis import Fixture
n=0;defects=[]
def ck(v):
 global n
 assert v;n+=1
def fail(fn):
 try:fn()
 except (ValueError,KeyError,TypeError,FileExistsError,OSError):ck(True)
 else:raise AssertionError('expected rejection')
ck(hashlib.sha256((A/'renderer.py').read_bytes()).hexdigest()=='789e51cb83194dccb7b478d910b02c3c3ead9210375f983f68681308b863c6c7')
ck((D/'renderer.py').read_bytes()==(A/'renderer.py').read_bytes())
old=(A.with_name('df-fr-owner-local-economic-report-20270101')/'renderer.py').read_text()
ck(old.replace("if fixed.get('intervals')==189 else None","if type(fixed.get('intervals'))is int and fixed['intervals']==189 else None").replace('市场上下文不可验证次数','市场上下文状态非 VALID 次数').replace("HERE==Path.home()/'df-fr-owner-local-economic-report-20270101'","HERE==Path.home()/'df-fr-owner-local-economic-report-20270101-r2'")== (A/'renderer.py').read_text())
class Inspector(HTMLParser):
 def __init__(self):super().__init__();self.tags=set();self.attrs=[]
 def handle_starttag(self,t,a):self.tags.add(t);self.attrs+=a
with tempfile.TemporaryDirectory(dir=D) as td:
 d=Path(td);fx=Fixture(d,191);r=fx.analyze(terminal='NORMAL_VERIFIED')
 doc={'scope':'DESCRIPTIVE_REFERENCE_ONLY_NO_FINANCIAL_QUALIFICATION','terminal_local_check':'NORMAL_SERVICE_AND_CHILD','prospective_inference':'UNKNOWN','report':r}
 pristine=copy.deepcopy(doc)
 body=R.render(doc,evidence='SYNTHETIC_ONLY');ck(doc==pristine)
 parser=Inspector();parser.feed(body);ck(parser.tags<={'html','head','meta','title','body','h1','h2','p','table','thead','tbody','th','tr','td'})
 ck(all(k not in {'src','srcset','href','formaction','action','style','background'} and not k.startswith('on') for k,v in parser.attrs))
 ck("default-src 'none'" in body and 'http://' not in body and 'https://' not in body)
 ck('全体个体候选是否有正净值：UNKNOWN' in body and '改进判定：UNKNOWN' in body and 'NOT_EVALUATED' in body and '前瞻推断 UNKNOWN' in body)
 x=copy.deepcopy(doc);x['report']['arms']['fixed']['net_compounded']=.013
 b=R.render(x,evidence='SYNTHETIC_ONLY');ck('观察为正净值' in b and '1.3000%' in b and '全体个体候选是否有正净值：UNKNOWN' in b)
 x['report']['arms']['fixed']['net_compounded']=0;ck('非正净值' in R.render(x,evidence='SYNTHETIC_ONLY'))
 x['report']['arms']['fixed'].pop('net_compounded');ck('观察为正净值' not in R.render(x,evidence='SYNTHETIC_ONLY'))
 x=copy.deepcopy(doc);x['report']['arms']['fixed']['intervals']=189.0;x['report']['arms']['fixed']['net_compounded']=.013
 b=R.render(x,evidence='SYNTHETIC_ONLY')
 # Narrative accepts integral float count while the table blanks entire arm, contradictory.
 ck('观察为正净值' not in b and '1.3000%' not in b)
 for invalid in (188,190,True,False,'189',None,float('nan'),float('inf')):
  x['report']['arms']['fixed']['intervals']=invalid;b=R.render(x,evidence='SYNTHETIC_ONLY');ck('观察为正净值' not in b and '1.3000%' not in b)
 x=copy.deepcopy(doc);mark='<svg onload=alert(1)><a href=https://example.invalid>SECRET_SENTINEL</a>'
 x['report']['arms']['adaptive']['net_compounded']=mark;x['report']['contrasts']['fixed']['cost_effect']=mark;x['report']['diagnosis']['supply']['observed_risky_plan']=mark;x['report']['private_id']=mark
 b=R.render(x,evidence='SYNTHETIC_ONLY');ck('SECRET_SENTINEL' not in b and '<svg' not in b and 'example.invalid' not in b)
 for k,v in [('paired_intervals',True),('witnessed_decisions',191.0),('terminal','NORMAL_VERIFIED'),('unwitnessed_tail',1)]:
  x=copy.deepcopy(doc);x['report'][k]=v;fail(lambda:R.render(x,evidence='SYNTHETIC_ONLY'))
 x=copy.deepcopy(doc);x['report']['diagnosis']['matching']['market_context_causal_effect']='PROVEN';fail(lambda:R.render(x,evidence='SYNTHETIC_ONLY'))
 # R1 has known non-VALID statuses, not necessarily unverifiable snapshots.
 ck('市场上下文不可验证次数' not in body and '市场上下文状态非 VALID 次数' in body)
 # file path controls, synthetic fixture only
 p=d/'in.json';p.write_text(json.dumps(doc));p.chmod(0o600);ck(R.private_input(p)==doc)
 s=d/'link';s.symlink_to(p);fail(lambda:R.private_input(s))
 p.chmod(0o644);fail(lambda:R.private_input(p));p.chmod(0o600)
 dup=d/'dup';dup.write_text('{"a":1,"a":2}');dup.chmod(0o600);fail(lambda:R.private_input(dup))
 out=d/'out.html';R.save(out,body);ck(stat.S_IMODE(out.stat().st_mode)==0o600 and out.read_text()==body);fail(lambda:R.save(out,'mutated'));ck(out.read_text()==body)
 malicious=d/'outlink';malicious.symlink_to(out);fail(lambda:R.save(malicious,'bad'))
 wrong=d/'wrong';wrong.mkdir(mode=0o755);fail(lambda:R.save(wrong/'x','bad'))
 # no real --actual invocation: child stub replaced before calling CLI, deliberate safe-output trap
for mode in ('success','failure'):
 lines=["import renderer as a,sys,os","sys.argv=['stub','--actual']","def fake():"," print('PRIVATE_SENTINEL_STDOUT',flush=True)"," os.write(1,b'PRIVATE_SENTINEL_FD1')"," os.write(2,b'PRIVATE_SENTINEL_FD2')"]
 if mode=='failure':lines.append(" raise RuntimeError('PRIVATE_SENTINEL_EXCEPTION')")
 lines.extend(["a.actual=fake","raise SystemExit(a.main())"])
 p=subprocess.run([sys.executable,'-B','-c',chr(10).join(lines)],cwd=D,capture_output=True)
 ck(b'PRIVATE_SENTINEL' not in p.stdout+p.stderr and not p.stderr)
 rr=json.loads(p.stdout);ck(rr['status']==('PASS_OWNER_LOCAL_STATIC_REPORT_ONLY' if mode=='success' else 'HOLD_LOCAL_OWNER_RENDER'))
 ck(rr['economic_values_output']==rr['raw_values_output']==rr['private_hashes_output']==0)
# Author exact synthetic normal suite replay in isolated dir.
p=subprocess.run([sys.executable,'-B',str(D/'controls.py')],capture_output=True,text=True,check=True);v=json.loads(p.stdout);ck(v['status']=='PASS_SYNTHETIC_LOCAL_RENDERER' and v['actual_reads']==0 and not v['actual_run'])
print(json.dumps({'status':'GO_OWNER_LOCAL_RENDERER_R2_SYNTHETIC_ONLY','checks':n,'author_controls_replayed':v['checks'],'defects':defects,'actual_reads':0,'actual_run':False,'private_values_output':0,'real_orders':0,'new_requests':0},sort_keys=True))

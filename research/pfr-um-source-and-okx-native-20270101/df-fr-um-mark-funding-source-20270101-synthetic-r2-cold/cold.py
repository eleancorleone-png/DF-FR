import sys,tempfile,json,hashlib
from pathlib import Path
base=Path('/home/northstarlab/df-fr-um-mark-funding-source-20270101-synthetic-r2')
for n,h in [('source.py','563e2ff2131461207618c24a10343580cb8916b6b3677d1651591a190487995d'),('controls.py','18cda8f7cc7c163ee7220f0702eafa9a472319e23fa142fa8d6dedf6d2f989e2')]:
 assert hashlib.sha256((base/n).read_bytes()).hexdigest()==h
sys.path.insert(0,str(base))
import controls as C
A=C.A;n=0
def ck(x):
 global n
 assert x;n+=1
def reject(fn):
 try:fn()
 except (ValueError,TypeError,KeyError,AssertionError,FileExistsError,RuntimeError):ck(True)
 else:raise AssertionError('expected reject')
def rehash(p,**kw):
 p={**p,**kw};p['plan_id']=A.digest({k:v for k,v in p.items() if k!='plan_id'});return p
calls=[]
def run(s,p,fail=False):
 b=p['earliest_local_request_ns'];ticks=iter((b+1,b+2,b+3))
 def fetch(url):
  calls.append(url)
  if fail:raise RuntimeError('SYNTHETIC_TRANSPORT')
  return C.raw,200,url,True
 return A.capture_history(s,p['stream'],p,fetch,mono=lambda:next(ticks))
with tempfile.TemporaryDirectory(prefix='synthetic-mark-') as td:
 s=C.shard(td,C.Clock());C.populate(s);hp=C.exact_plan(s);alt=C.exact_plan(s,C.t-6000)
 c=s.authority.admission.product_from_pair(C.U,C.S,C.p,C.symbols[0],cut_mono=100,cut_wall=100,boot='boot',clock='clock')
 ck(hp['contract_id']==c['contract_id']);ck(hp['plan_id']!=alt['plan_id'] and hp['url']==alt['url'])
 for kw in ({'contract_id':'WRONG'},{'lane_claim_id':'FORGED'},{'source_scope_id':'FORGED'},{'schedule_fact_id':'FORGED'}):
  reject(lambda kw=kw:run(s,rehash(hp,**kw)))
 ck(not calls and not list(s.authority.history_root.iterdir()))
 with tempfile.TemporaryDirectory(prefix='synthetic-mark-') as td2:
  other=C.shard(td2,C.Clock());C.populate(other);other_plan=C.exact_plan(other)
  ck(other_plan['source_scope_id']!=hp['source_scope_id'])
  reject(lambda:run(other,hp));reject(lambda:run(Path(td2),hp));ck(not calls)
 # Alternate valid plan first, fail; no retry via original or alternate.
 reject(lambda:run(s,alt,True));ck(len(calls)==1)
 reject(lambda:run(s,hp));reject(lambda:run(s,alt));ck(len(calls)==1)
 d=s.authority.history_root
 ck(len(list(d.glob('*.attempt.json')))==len(list(d.glob('*.terminal.safe.json')))==1)
 a=json.loads(next(d.glob('*.attempt.json')).read_bytes());term=json.loads(next(d.glob('*.terminal.safe.json')).read_bytes())
 ck(a['plan_id']==alt['plan_id'] and a['contract_id']==c['contract_id'] and a['boundary_ms']==C.t)
 ck(term['status']=='HOLD_SYNTHETIC_FINAL_HISTORY_ATTEMPT')
 s.finish()
report={'status':'GO_SYNTHETIC_ONLY_SCOPE_CUSTODY','author_checks':220,'independent_checks':n,'prior_counterexamples_fixed':2,'actual_source_authority':'HOLD','actual_requests':0,'actual_reads':0,'real_orders':0,'economic_values_output':0}
print(json.dumps(report,sort_keys=True));(Path(__file__).parent/'cold-technical.json').write_text(json.dumps(report,sort_keys=True)+'\n')

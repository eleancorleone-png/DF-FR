"""F03 single new ex-US market transfer; exact reuse of F02 economic and finite slate functions."""
import argparse,hashlib,importlib.util,json,math,random,statistics as st
from fractions import Fraction as F
from pathlib import Path
PIN='de396e3966f799941c288b8d3865306a9bbe57cc6a6cd96b41d369e97fe43887'
USLOCK='807d4938d62c029daf0627c1f2143d1db80edbcaea14ddcf37db0b5cfd23e791'
F02_SHA='3bb881e9d2b3c7fd73f07496ead3c23d523f3c9562e09abf7c0a6ed5edcb88b3'
RF='fc9e41cc3b66c62fa8f565a01fb4c8c0d7962c777303c46b8ab7102190b98ea2'
KP='8a08aee2f557e99db9123348bc79145bcfab5c2c6002e38c5757c64ebdab1697'
HEADER=['','SMALL LoBM LoOP','ME1 BM1 OP2','ME1 BM1 OP3','ME1 BM1 HiOP','ME1 BM2 LoOP','ME1 BM2 OP2','ME1 BM2 OP3','ME1 BM2 HiOP','ME1 BM3 LoOP','ME1 BM3 OP2','ME1 BM3 OP3','ME1 BM3 HiOP','ME1 BM4 LoOP','ME1 BM4 OP2','ME1 BM4 OP3','SMALL HiBM HiOP','BIG LoBM LoOP','ME2 BM1 OP2','ME2 BM1 OP3','ME2 BM1 HiOP','ME2 BM2 LoOP','ME2 BM2 OP2','ME2 BM2 OP3','ME2 BM2 HiOP','ME2 BM3 LoOP','ME2 BM3 OP2','ME2 BM3 OP3','ME2 BM3 HiOP','ME2 BM4 LoOP','ME2 BM4 OP2','ME2 BM4 OP3','BIG HiBM HiOP']
def sha(b):return hashlib.sha256(b).hexdigest()
def canonical(x):return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def pin(p,h):
 if not p.is_file() or p.is_symlink():raise ValueError('regular source required')
 b=p.read_bytes()
 if sha(b)!=h:raise ValueError('pin mismatch')
 return b
def load(p,h,n):
 pin(p,h);s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def save(p,x):
 with p.open('x',encoding='utf8') as f:json.dump(x,f,indent=2,allow_nan=False);f.write('\n')
def cid(b,o):
 recipe={'source_sha256':PIN,'market':'developed_ex_us','bm_quartile':b,'op_quartile':o if o else 'RF','size_weighting':'big/small equal' if o else 'RF100%','source_size_definition':'regional top90/bottom10 cap, region OP/BM quartiles','train':'1991-07..2013-06','eval':'2014-07..2024-06','availability':'June formation; later archival as-filed UNKNOWN, gap12mo','cash_source_sha256':RF,'cost_train_bp':25,'cadence':'July target, monthly drift','method_sha256':F02_SHA}
 return sha(canonical(recipe))
def decorate(z,m):
 out={}
 for b in m.DOM:
  a=z[str(b)];e=a['slates'];seen=set()
  if len(e)!=6:raise ValueError('six slates')
  out[str(b)]=[]
  for row in e:
   i,j=row['slate'];w=row['winner'];t=tuple((i,j))
   if t not in m.SLOTS or t in seen or w not in (0,i,j):raise ValueError('context/slate/selection')
   seen.add(t);ids=[cid(b,i),cid(b,j)]
   if ids[0]==ids[1] or any(F(row['prob'][n])!=m.prob(v,i,j) for n,v in m.MODE.items()):raise ValueError('duplicate offer/probability')
   out[str(b)].append({'slate':row['slate'],'offer_identity':ids,'winner':w,'winner_identity':cid(b,w),'prob':row['prob']})
 return out
def interval(v):
 n=len(v);rng=random.Random(20261228);draws=[[rng.randrange(n) for _ in range(n//12)] for _ in range(2000)]
 blocks=[sum(v[(j+k)%n] for k in range(12)) for j in range(n)]
 boot=sorted(12*sum(blocks[j] for j in d)/n for d in draws)
 def qt(q):k=(len(boot)-1)*q;i=int(k);return boot[i]+(boot[min(i+1,len(boot)-1)]-boot[i])*(k-i)
 return {'annual_delta':12*st.mean(v),'ci':[qt(.025),qt(.975)]}
def main():
 a=argparse.ArgumentParser()
 for k in ('new','rf','kernel','f02','us_aggregate','out'):a.add_argument(k,type=Path)
 a=a.parse_args();a.out.mkdir(mode=0o700,exist_ok=False)
 m=load(a.f02,F02_SHA,'f02_fixed');k=load(a.kernel,KP,'fixed_kernel')
 m.preflight(k.step) # existing synthetic tests before new source values
 assert len({cid(b,o) for b in m.DOM for o in range(5)})==10
 m.PIN=PIN;m.HEADER=HEADER;m.TRAIN=m.months(199107,201306)
 assert len(m.TRAIN)==264 and len(m.EVAL)==120
 us=json.loads(pin(a.us_aggregate,USLOCK))['training_lock_summary'];us_id=decorate(us,m)
 train,nt=m.parse_joint(pin(a.new,PIN),m.TRAIN);rf=m.parse_rf(pin(a.rf,RF),m.TRAIN)
 local=m.lock(train,rf,k.step);local_id=decorate(local,m)
 save(a.out/'selection-lock-private.json',{'scope':'fixed local and US rank transfer, identities bound to exUS context','local':local,'US_transfer':us,'local_identity':local_id,'US_transfer_identity':us_id})
 # Only now parse new market evaluation values.
 ev,ne=m.parse_joint(pin(a.new,PIN),m.EVAL);erf=m.parse_rf(pin(a.rf,RF),m.EVAL)
 rawpath=m.path;cache={}
 def cached(rows,r,b,o,c,step):
  if rows is not ev or r is not erf:raise ValueError('cache scope')
  key=(b,o,c)
  if key not in cache:cache[key]=rawpath(rows,r,b,o,c,step)
  return cache[key]
 m.path=cached
 loc=m.assess(ev,erf,local,k.step);assert len(cache)==48
 tr=m.assess(ev,erf,us,k.step);assert len(cache)==48
 assert loc['candidate_cost_metrics']==tr['candidate_cost_metrics'] and loc['conditional_gross_spreads']==tr['conditional_gross_spreads']
 def expected(z,b,mode):
  l=[0.]*len(ev)
  for s in z[str(b)]['slates']:
   p=float(F(s['prob'][mode]));path=cache[(b,s['winner'],.0025)][0]
   for i,x in enumerate(path):l[i]+=p*x
  return l
 transfer={}
 for n in m.MODE:
  v={b:[x-y for x,y in zip(expected(us,b,n),expected(local,b,n))] for b in m.DOM}
  for b in m.DOM:transfer[f'{b}:{n}:US_TRANSFER-LOCAL:0.0025']=interval(v[b])
  transfer[f'EQUAL_DOMAIN:{n}:US_TRANSFER-LOCAL:0.0025']=interval([sum(x)/2 for x in zip(v[1],v[4])])
 result={'local':loc,'transferred_US_selector':{'budget_opportunity_diagnostics':tr['budget_opportunity_diagnostics'],'knowledge_contrasts':tr['knowledge_contrasts'],'primary_status_diagnostic':tr['primary_status']},'transfer_minus_local':transfer,
 'train_months':len(train),'eval_months':len(ev),'held_cells':len(m.CELLS),'unused_missing_train':nt,'unused_missing_eval':ne,'actual_eval_economic_paths':len(cache),'source_sha256':PIN,'old_rf_sha256':RF,'f02_study_sha256':F02_SHA,'prior_us_aggregate_sha256':USLOCK,'kernel_sha256':KP,'locked_sha256':sha((a.out/'selection-lock-private.json').read_bytes()),'identity_recipe_count':10,'scope':'later archival exUS; separate market not independent time experiment, expected log not NAV; no qualification'}
 save(a.out/'aggregate.json',result);print(json.dumps(result))
if __name__=='__main__':main()

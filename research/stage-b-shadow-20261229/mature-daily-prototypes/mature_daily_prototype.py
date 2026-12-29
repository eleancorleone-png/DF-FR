"""One fixed synthetic daily prototype family, existing historical signal logic only."""
from pathlib import Path
from hashlib import sha256
from dataclasses import dataclass
from fractions import Fraction as F
import json,math
from .contract import canonical,digest
from .research_experiment import ExperimentSpec,ResearchExperimentError
from .daily_signal import signal
from .faber_kernel import step
SCHEMA='df-fr/fixed-mature-daily-prototype/v0.1'
SCOPE='SYNTHETIC_DAILY_MATURE_PROTOTYPE_ENGINEERING_ONLY'
EXPERIMENT='MATURE_DAILY_PROTOTYPE_V1';RUN_ID='daily-prototype-001';ADAPTER='fixed_mature_daily_prototype_v1'
SEED=0;SEED_VERSION='NO_RANDOMNESS_V1';BUDGET_VERSION='DAILY_PROTOTYPE_2X64_V1'
BUDGET={'scenes':2,'bars':64,'candidates':6,'fee_bp':[0,25],'first_reference_open_index':23,'intervals_per_path':40}
MANIFEST_SHA='c9f7d1884229d503b93e28558e3d8976dc98590e124fa4b0be56987340c25337'
PINS={'prototype-manifest.json':MANIFEST_SHA,'daily_signal.py':'fe7007afb2009bbe8f23dbb622d764544b55b229647ee7aab8403854458c1783','faber_kernel.py':'8a08aee2f557e99db9123348bc79145bcfab5c2c6002e38c5757c64ebdab1697'}
PROTOCOL_SHA=digest({'scope':SCOPE,'manifest_sha256':MANIFEST_SHA,'budget':BUDGET,'source_policy':'NO_MARKET_INPUT_SYNTHETIC_ONLY'})
def need(x,m):
 if not x:raise ResearchExperimentError(m)
def module_sha():return sha256(Path(__file__).read_bytes()).hexdigest()
def pin():
 for n,h in PINS.items():
  p=Path(__file__).with_name(n);need(p.is_file() and not p.is_symlink() and sha256(p.read_bytes()).hexdigest()==h,'DAILY_PROTOTYPE_PIN')
def obj():
 pin();return {'schema':SCHEMA,'experiment_id':EXPERIMENT,'run_id':RUN_ID,'branch':'B','scope':SCOPE,'adapter':ADAPTER,'protocol_sha256':PROTOCOL_SHA,'implementation_sha256':module_sha(),'seed':SEED,'seed_version':SEED_VERSION,'budget_version':BUDGET_VERSION,'budget_sha256':digest(BUDGET)}
@dataclass(frozen=True)
class DailyPrototypeSpec(ExperimentSpec):
 @property
 def market_id(self):return 'SYNTHETIC.DAILY.PROTOTYPES'
 def plan(self):return {**super().plan(),'schema':'df-fr/fixed-mature-daily-prototype-plan/v0.1','scope':SCOPE,'adapter':ADAPTER,'decision_eligible':False,'formal_acceptance':'NOT_ESTABLISHED'}
def parse_obj(o):
 need(type(o) is dict and canonical(o)==canonical(obj()),'DAILY_PROTOTYPE_SPEC')
 return DailyPrototypeSpec(EXPERIMENT,RUN_ID,'B',PROTOCOL_SHA,module_sha(),SEED,SEED_VERSION,BUDGET_VERSION,digest(BUDGET),digest(o))
def capture(protocol,implementation,seed,seed_version,budget_version,budget_sha):
 need((protocol,implementation,seed,seed_version,budget_version,budget_sha)==(PROTOCOL_SHA,module_sha(),SEED,SEED_VERSION,BUDGET_VERSION,digest(BUDGET)),'DAILY_PROTOTYPE_CAPTURE_PIN')
 return canonical(obj())
def candidates():
 pin()
 def one(mech,risk,role,parent=None):
  p={'manifest_sha256':MANIFEST_SHA,'mechanism':mech,'target_risk_fraction':risk,'role':role,'parent_id':parent,'timeframe_seconds':86400,'scope':'RESEARCH_ONLY_RETAINED','qualification':'NOT_EVALUATED'}
  return {**p,'candidate_id':digest(p)}
 out=[one('CASH','0','CONTROL'),one('RISK_QUARTER_LONG','1/4','CONTROL')]
 for mech in ('TV_ST10_3','DONCHIAN20'):
  p=one(mech,'1/4','PARENT_RETAINED');out.append(p);out.append(one(mech,'1/8','CHILD_FIXED_RISK_VARIATION',p['candidate_id']))
 return out
def scenes():
 ss={}
 for name in ('trend_reversal','range_choppy'):
  rows=[];prev=100
  for i in range(64):
   if name=='trend_reversal':c=100+3*i if i<35 else 202-4*(i-34)
   else:c=100+((i*13)%17)-8+(15 if 26<=i<38 else 0)
   o=prev+((i%3)-1);h=max(o,c)+1+(i%4);l=min(o,c)-1-(i%3);need(l>0,'SCENE')
   rows.append([o,h,l,c]);prev=c
  ss[name]=rows
 return ss
def signals(rows):
 r=list(map(lambda x:tuple(map(F,x)),rows));return signal(r)
def signal_index(c):return {'TV_ST10_3':0,'DONCHIAN20':2,'RISK_QUARTER_LONG':3,'CASH':4}[c['mechanism']]
def exact_path(c,rows,ss,bp,primary=False):
 prev=[F(0),F(1)];wealth=F(1);out=[];checks=0;idx=signal_index(c);size=F(c['target_risk_fraction'])
 for j in range(23,63):
  z=ss[j-2][idx];need(z in (0,1),'PROTOTYPE_WARMUP')
  risk=size*z;w=[risk,1-risk];ret=F(rows[j+1][0],rows[j][0])-1;rr=[ret,F(0)]
  gross=sum(a*b for a,b in zip(w,rr));turn=sum(abs(a-b) for a,b in zip(w,prev));net=(1-F(bp,10000)*turn)*(1+gross)-1;dr=[a*(1+b)/(1+gross) for a,b in zip(w,rr)]
  if primary:
   a,b,d=step(list(map(float,w)),list(map(float,prev)),list(map(float,rr)),bp/10000)
   for x,y in [(a,net),(b,turn),*zip(d,dr)]:
    need(math.isfinite(x) and math.isclose(x,float(y),abs_tol=1e-12,rel_tol=1e-11),'PROTOTYPE_KERNEL_PARITY');checks+=1
  wealth*=1+net
  need(0<=risk<=F(1,4) and min(dr)>=0 and sum(dr)==1 and wealth>0 and 0<=turn<=2,'PROTOTYPE_RISK')
  out.append({'signal_index':j-2,'start_mark_index':j,'end_mark_index':j+1,'target':str(risk),'reference_net':str(net),'gross_l1':str(turn),'reference_wealth':str(wealth),'next_weights':list(map(str,dr))});prev=dr
 return out,checks
def expected(primary=False):
 cs=candidates();paths=[];checked=0;prefix_checks=0;scene_receipts=[]
 for n,rows in scenes().items():
  ss=signals(rows)
  # Prefix equivalence proves no future-bar use for these synthetic paths.
  for k in range(1,len(rows)+1):
   need(signals(rows[:k])==ss[:k],'PROTOTYPE_CAUSAL_PREFIX');prefix_checks+=1
  scene_receipts.append({'scene':n,'rows':rows,'signals':ss})
  for c in cs:
   for bp in BUDGET['fee_bp']:
    z,q=exact_path(c,rows,ss,bp,primary);checked+=q
    paths.append({'scene':n,'candidate_id':c['candidate_id'],'hypothetical_fee_bp':bp,'steps':z})
 return {'status':'COMPLETED_SYNTHETIC_DAILY_PROTOTYPE_ONLY','manifest_sha256':MANIFEST_SHA,'candidates':cs,'scenes':scene_receipts,'paths':paths,'prefix_checks':prefix_checks,'economic_kernel_checks':checked if primary else len(paths)*40*4,'formal_qualification':'NOT_EVALUATED','scientific_result':False,'independent_financial_evidence':'NOT_ESTABLISHED','real_orders':0,'new_market_requests':0,'frozen_reads':0,'decision_eligible':False}
def wrap(s,r):return {'status':'COMPLETED_FIXED_MATURE_DAILY_PROTOTYPE',**s.plan(),'result':r,'result_sha256':digest(r)}
def run(s):
 need(type(s) is DailyPrototypeSpec and s==parse_obj(obj()),'DAILY_PROTOTYPE_SPEC')
 return wrap(s,expected(True))
def verified_receipt(s,r):
 # Original pinned signal and rational ledger verifier, does not rerun Faber primary.
 try:return type(s) is DailyPrototypeSpec and s==parse_obj(obj()) and canonical(r)==canonical(wrap(s,expected(False)))
 except (ValueError,OSError,TypeError,KeyError,IndexError,ArithmeticError):return False

# Four source-only independent numeric-genotype pools. Exact generated continuous R1.
import ast,copy,hashlib,math,statistics,types
from pathlib import Path
H=Path.home();P=H/'df-fr-spot-generated-continuous-reference-20270101-source-only-r1/consumer.py'
PIN='c0403c83bcf658cef8c21afa30cb668762958358e296332149b9ff86f6bbc8ee'
SCOPE='SPOT_GENERATION_SIDE_RISK_PRESSURE_REFERENCE_V1'
ARMS=('A_broad','B_light','C_original_continuous','D_adaptive_cap')
NOMINAL='nominal_fee_model_10bp'
def need(v,m):
 if not v:raise ValueError(m)
need(P.resolve()==P and hashlib.sha256(P.read_bytes()).hexdigest()==PIN,'BASE_PIN')
RAW=P.read_text()
def load(label):
 m=types.ModuleType('risk_supply_'+label);m.__file__=str(P);exec(compile(RAW,str(P),'exec'),m.__dict__)
 # Compare exact nominal continuous slice. No boolean comparator or other
 # cost experiments claim; those are different grammar/cost treatments.
 need(m.FEES[NOMINAL]==.001 and m.ARMS==('continuous','boolean'),'BASE_CONTRACT')
 m.FEES={NOMINAL:m.FEES[NOMINAL]};m.ARMS=('continuous',)
 return m
def history(feedback,cid,i):
 need(all(type(x['available_index']) is int and x['available_index']<i for x in feedback),'PRIOR_FEEDBACK')
 return [x['net'] for x in feedback if x['id']==cid]
def score_policy(arm,feedback,cid,i):
 q=history(feedback,cid,i);minimum=1 if arm=='A_broad' else 2
 if len(q)<minimum:return None
 mean=statistics.mean(q);se=statistics.stdev(q)/math.sqrt(len(q)) if len(q)>1 else 0.
 return {'support':len(q),'mean':mean,'score':mean-(0. if arm=='A_broad' else .25)*se}
def adaptive_cap(parent,net):
 # One deterministic bounded mutation direction from matured parent evidence.
 # Fixed economic formula, no extra search evaluation, no retrospective edits
 # to parent. Real risk-control discovery beyond these genes remains untested.
 if not net:return parent['cap']
 cap=parent['cap'];wealth=peak=1.;dd=0.
 for x in net:
  need(math.isfinite(x) and x>-1,'FEEDBACK_DOMAIN');wealth*=1+x;peak=max(peak,wealth);dd=max(dd,1-wealth/peak)
 caps=(.25,.5,1.);idx=caps.index(cap)
 return caps[max(0,idx-1)] if dd>.02 or wealth<1 else caps[min(2,idx+1)] if wealth>1 else cap
def module(arm):
 x=load(arm);base=x.propose
 if arm in ('A_broad','B_light'):
  def propose(m,a,i,slot,parent=None):
   p=base(m,a,i,slot,parent)
   # A retains all the original cap genes including feasible maximum 1;
   # unlike B it imposes no extra cap or fixed-cap restriction.
   if arm=='B_light':p['cap']=.5
   x.validate_spec(m,p);return p
  x.propose=propose;x.score=lambda f,c,i:score_policy(arm,f,c,i)
 elif arm=='D_adaptive_cap':
  def prop(m,a,i,slot,parent,hist,par):
   p=base(m,a,i,slot,parent)
   if parent is not None:need(par is not None,'PARENT');p['cap']=adaptive_cap(parent,history(hist,par,i))
   x.validate_spec(m,p);return p
  x.propose_risk=prop
  # Only proposal call is replaced; compute, admission, scoring, settlement,
  # candidate identity and immutable target contracts remain native.
  tree=ast.parse(RAW);cls=[q for q in tree.body if isinstance(q,ast.ClassDef) and q.name=='Continuous'];need(len(cls)==1,'CLASS')
  fn=[q for q in cls[0].body if isinstance(q,ast.FunctionDef) and q.name=='advance'];need(len(fn)==1,'ADVANCE')
  raw=ast.get_source_segment(RAW,fn[0]);a="propose(m,arm,i,slot,pop[par]['spec'] if par else None)";b="propose_risk(m,arm,i,slot,pop[par]['spec'] if par else None,hist,par)";need(raw.count(a)==1,'PROPOSAL_ANCHOR')
  # ast.get_source_segment starts first line at col_offset 1, remaining lines
  # retain original class indent; remove one leading space after first line.
  raw=raw.replace(a,b);lines=raw.splitlines();raw='\n'.join([lines[0]]+[z[1:] if z.startswith(' ') else z for z in lines[1:]])
  exec(compile(raw,'pinned-adaptive-proposal-only','exec'),x.__dict__);x.Continuous.advance=x.advance
 else:need(arm=='C_original_continuous','ARM')
 return x
class Consumer:
 def __init__(self):
  self.modules={a:module(a) for a in ARMS};self.models={a:x.Continuous() for a,x in self.modules.items()};self.o=self.models[ARMS[0]].o
  need(len({id(x.m) for x in self.models.values()})==4,'ISOLATION')
 def advance(self,prior,event):
  i=event['record_index'];s=copy.deepcopy(prior) if prior is not None else {'scope':SCOPE,'arms':{a:None for a in ARMS}}
  need(s['scope']==SCOPE and set(s['arms'])==set(ARMS),'SCOPE')
  rec={}
  for a,m in self.models.items():
   out=m.advance(s['arms'][a],copy.deepcopy(event));s['arms'][a]=out['state'];rec[a]=out['receipt']
   need(rec[a]['real_orders']==rec[a]['actual_fills']==0,'EXTERNAL_EFFECT')
   if i>=50:
    q=rec[a]['decision']['plans'][NOMINAL]['continuous'];need(len(q['proposal_attempts'])==(2 if (i-50)%5==0 else 0),'FIXED_ATTEMPTS')
    # Treatment differences are explicitly in risk genes/rank, not feature
    # availability or candidate expression type. Equal attempt budget does
    # not mean equal accepted/effective behavior or overlap lifetime.
    cap=1. if a=='A_broad' else .5 if a=='B_light' else 1.
    need(all(v is None or 0<=v<=cap for v in q['candidates'].values()) and 0<=q['route_target']<=cap,'TARGET_DOMAIN')
  if i==50:
   p=[rec[a]['decision']['plans'][NOMINAL]['continuous']['proposal_attempts'] for a in ARMS]
   for j in (0,1):
    need(all({k:v for k,v in p[jj][j]['spec'].items() if k!='cap'}=={k:v for k,v in p[0][j]['spec'].items() if k!='cap'} for jj in range(4)),'COMMON_INITIAL_SIGNAL_GENES')
    need(p[0][j]['spec']==p[2][j]['spec']==p[3][j]['spec'],'COMMON_INITIAL_A_C_D_FULL_GENES')
  r={'scope':SCOPE,'record_index':i,'arms':rec,'decision':None if i<50 else {a:rec[a]['decision'] for a in ARMS},'settlement':None if i<52 else {a:rec[a]['settlement'] for a in ARMS},'real_orders':0,'actual_fills':0,'formal_qualification':'NOT_EVALUATED'}
  return {'state':s,'receipt':r}
if __name__=='__main__':raise SystemExit('HOLD_SOURCE_ONLY_NO_ACTUAL_ENTRY')

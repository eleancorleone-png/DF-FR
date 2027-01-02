import copy,hashlib,math,statistics,sys,types
from pathlib import Path
H=Path.home(); P=H/'df-fr-base-spot-observer-long-r1r2-cohort02-20270101-private/observer.py'
PIN='515787b03b31d7ce3186843e9f9fadacb21ad28f7050d8d4966488771ca7e1e5'
def need(c,m):
 if not c:raise ValueError(m)
need(P.resolve()==P and hashlib.sha256(P.read_bytes()).hexdigest()==PIN,'PIN')
O=types.ModuleType('native_risk_base');O.__file__=str(P);exec(compile(P.read_bytes(),str(P),'exec'),O.__dict__)
STORE='SPOT_RISK_ROUTE_DECOUPLING_REFERENCE_V1'
COST=.0005
CAPS=(0.,.25,.5,.75,1.)
ARMS=('A_economic','B_light','C_native','D_evolved')
def book():return {'wealth':1.,'weights':[0.,1.],'peak':1.,'max_drawdown':0.,'turnover':0.,'modeled_fee':0.,'risk_intervals':0,'count':0}
def rank(prior,candidates,origin,weights):
 # No confidence, minimum sample, volatility, or drawdown filter.
 # Cash if no prior mature evidence of positive net. No compulsory entry.
 hist=[] if prior is None else prior['feedback'];scores={}
 for cid,t in candidates.items():
  if t is not True:continue
  if prior is not None and cid in prior['book'] and not prior['book'][cid].get('complete',True):continue
  past=[x['movement'] for x in hist if x['candidate_id']==cid and x['target'] is True]
  need(all(x['origin']<=origin-3 for x in hist),'PRIOR_ONLY')
  if past:
   need(len(weights)==2 and 0<=weights[0]<=1 and abs(sum(weights)-1)<1e-10 and all(math.isfinite(v) and v>-1 for v in past),'RANK_DOMAIN')
   # Same predecessor: model one-way transition to fully invested vs cash.
   risk=(1-COST*2*abs(1-weights[0]))*(1+statistics.mean(past))-1
   cash=-COST*2*weights[0]
   scores[cid]=risk-cash
 chosen=max((cid for cid,v in scores.items() if v>0),key=lambda cid:(scores[cid],cid),default=None)
 return chosen,scores
def settle(m,b,t,move):
 need(type(t) in (float,int) and 0<=t<=1 and math.isfinite(move) and move>-1,'SPOT_DOMAIN')
 net,turn,w=m.env['economic']['step']([t,1-t],b['weights'],[move,0.],COST,first=False)
 need(math.isclose(turn,2*abs(t-b['weights'][0]),rel_tol=1e-10,abs_tol=1e-12) and math.isclose(net,(1-COST*turn)*(1+t*move)-1,rel_tol=1e-10,abs_tol=1e-12),'FEE_PARITY')
 z=copy.deepcopy(b);z['wealth']*=1+net;need(z['wealth']>0 and math.isfinite(z['wealth']),'SPOT_INSOLVENCY_HOLD')
 z['weights']=w;z['peak']=max(z['peak'],z['wealth']);z['max_drawdown']=max(z['max_drawdown'],1-z['wealth']/z['peak'])
 z['turnover']+=turn;z['modeled_fee']+=COST*turn*b['wealth'];z['risk_intervals']+=int(t>0);z['count']+=1
 return z,{'target':t,'net':net,'gross':t*move,'turn_l1':turn,'fee_fraction':COST*turn}
def policy_choice(policies):
 # Fixed policy grid searched identically as diagnostic for every arm. Only D
 # uses mature chained policy-book performance; no current-event settlement.
 return max(CAPS,key=lambda c:(policies[str(c)]['wealth'],-c)) if policies['0.0']['count'] else 0.
class Consumer:
 def __init__(self):
  self.m=O.build_consumer(False);self.m.COST=self.m.strategy.COST=COST;self.m.MAX_BARS=240;self.m.MAX_POP=16
 def advance(self,prior,event):
  i=event['record_index'];s=copy.deepcopy(prior) if prior is not None else {'scope':STORE,'native':None,'books':{a:book() for a in ARMS},'policies':{str(c):book() for c in CAPS},'pending':{},'policy_history':[]}
  need(s['scope']==STORE,'SCOPE');old=s['native'];o=self.m.advance(old,copy.deepcopy(event));s['native']=o['state'];n=o['receipt']
  need(n['actual_fills']==n['real_orders']==0,'ZERO_EXTERNAL_EFFECT')
  r={'scope':STORE,'record_index':i,'native':n,'decision':None,'settlement':None,'real_orders':0,'actual_fills':0,'formal_qualification':'NOT_EVALUATED'}
  if i>=50:
   l=n['decision']['lock'];chosen,scores=rank(old,l['candidates'],i,s['books']['A_economic']['weights']);v=float(chosen is not None);cap=policy_choice(s['policies'])
   # Constrain only treatment B. D updates from prior feedback, policy search
   # is a prespecified bounded cap adaptation, not general risk GP.
   d={'origin':i,'native_lock_id':l['id'],'candidate_supply':copy.deepcopy(l['candidates']),'proposal_attempts':copy.deepcopy(n['decision']['proposal_attempts']),'rank':scores,'selected':chosen,'D_cap':cap,'targets':dict(zip(ARMS,(v,.5*v,float(l['target']),cap*v))),'policy_targets':{str(c):c*v for c in CAPS},'shared_policy_budget':len(CAPS)}
   d['id']=hashlib.sha256(O.canon(d)).hexdigest();s['pending'][str(i)]=copy.deepcopy(d);r['decision']=d
  if i>=52:
   d=s['pending'].pop(str(i-2));z=n['settlement'];need(d['id']==hashlib.sha256(O.canon({k:v for k,v in d.items() if k!='id'})).hexdigest(),'TREATMENT_LOCK_DIGEST');need(d['native_lock_id']==z['lock_id'] and (z['origin'],z['reference_start'],z['reference_end'])==(i-2,i-1,i),'LOCK_BIND')
   move=z['movement'];results={}
   for a,t in d['targets'].items():s['books'][a],results[a]=settle(self.m,s['books'][a],t,move)
   native=s['native']['route'];need(math.isclose(s['books']['C_native']['wealth'],native['wealth'],rel_tol=1e-10,abs_tol=1e-12) and all(math.isclose(x,y,rel_tol=1e-10,abs_tol=1e-12) for x,y in zip(s['books']['C_native']['weights'],native['weights'])),'C_NATIVE_PARITY')
   for c,t in d['policy_targets'].items():s['policies'][c],_=settle(self.m,s['policies'][c],t,move)
   s['policy_history'].append({'origin':i-2,'cap':d['D_cap']})
   r['settlement']={'origin':i-2,'lock_id':d['id'],'results':results}
  else:need(n['settlement'] is None,'IMMATURE')
  return {'state':s,'receipt':r}
if __name__=='__main__':raise SystemExit('HOLD_SOURCE_ONLY_NO_ACTUAL_ENTRY')

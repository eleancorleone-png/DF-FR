"""Artificial support-scarcity ablation; no input market data, files, accounts."""
from pathlib import Path
import json,math,statistics as st
import numpy as np
P=json.loads((Path(__file__).with_name('protocol.json')).read_text())
assert P['scope']=='SYNTHETIC_ONLY_NO_FORMAL_GATE_CHANGE'
FEE=P['cost_risky_leg'];RAD=P['radius'];H=P['kernel_bandwidth'];MIN=P['min_support'];B=P['block_size']
ARMS=P['arms'];MAX=max(P['horizons'])
def support(w,origins):
 w=np.asarray(w,dtype=float);o=np.asarray(origins)
 assert len(w)==len(o) and np.all(w>=0) and np.all(np.isfinite(w))
 if not len(w) or w.sum()<=0:return 0.,0.
 g=np.bincount(o//B,weights=w)
 return float(w.sum()**2/(w@w)),float(w.sum()**2/(g@g))
def weighted(y,w,o):
 y=np.asarray(y,dtype=float);w=np.asarray(w,dtype=float);o=np.asarray(o)
 assert len(y)==len(w)==len(o) and np.all(np.isfinite(y))
 if len(y)==0 or w.sum()==0:return None
 ess,blocks=support(w,o);m=float(w@y/w.sum())
 # Artificial DGP common time block: cluster ESS conservative proxy; not
 # estimated true market autocorrelation, and not a calibrated CI.
 var=float(w@((y-m)**2)/w.sum())
 se=max(P['se_floor'],math.sqrt(var/max(blocks,1.)))
 return m,se,ess,blocks
def native_hard(y):
 if len(y)<MIN:return None
 return float(np.mean(y)),float(np.std(y,ddof=1)/math.sqrt(len(y))),float(len(y)),float(len(y))
def gate(est,local_required=True):
 return est is not None and est[3]>=MIN
def shrink(local,peer):
 if not gate(local) or not gate(peer) or local[0]*peer[0]<=0:return None
 alpha=min(P['peer_weight_cap'],P['prior_pseudo_cap']/(local[3]+P['prior_pseudo_cap']))
 m=(1-alpha)*local[0]+alpha*peer[0]
 # No precision bonus from cross-domain data. Add explicit disagreement
 # penalty; heuristic, not a posterior credible interval.
 se=max(local[1],peer[1])+alpha*abs(local[0]-peer[0])
 return m,se,local[2],local[3]
def world(seed,name):
 rng=np.random.default_rng(seed)
 x=rng.uniform(-2,2,MAX);block=rng.normal(0,P['noise_scale'],(MAX+B-1)//B)
 idio=rng.normal(0,P['noise_scale'],(MAX,4))
 common=(block[np.arange(MAX)//B,None] if name=='correlated' else idio[:,0:1]*.30)
 # Synthetic instruments share context, not exchange data. Target instrument
 # is first; 3 peers are fixed, not selected by performance.
 mu=.011*np.tanh(x)
 truth=np.repeat(mu[:,None],4,axis=1)
 if name in ('negative_transfer','late_birth_negative_transfer'):truth[:,0]=-mu;truth[:,1:]=mu[:,None]
 if name=='null':truth[:]=0.
 if name=='drift':truth[MAX//2:,0]=-mu[MAX//2:]
 noise=.65*idio+common
 return x,truth,truth+noise
def histories(t,x,y,recipe,birth,*,radius=RAD):
 # Current lock does not consume current settlement t-2.
 o=np.arange(max(0,t-2));risk=x[o]>=-.4
 local=(o>=birth)&risk
 dis=np.abs(x[o]-x[t]);hard=local&(recipe[o]==recipe[t])&(dis<=radius)
 canonical=local&(dis<=radius)
 k=np.exp(-.5*(dis/H)**2);k[k<P['min_kernel_weight']]=0.
 wlocal=k*local
 # Peers drawn only from origins not used by target weighted estimator,
 # retaining dependence in the remaining cross-instrument time clusters.
 peer=(~local)&risk
 return o,hard,canonical,wlocal,k*peer,local
def evaluate(seed,name,n):
 x,truth,y=world(seed,name)
 x=x[:n];truth=truth[:n];y=y[:n]
 birth=(n*3//4 if name in ('late_birth','late_birth_negative_transfer') else 0)
 recipe=np.arange(n)//(8 if name=='partition' else n+1)
 # Per-policy independent virtual reference account, same target instrument.
 prev={a:False for a in ARMS}; pending=[{} for _ in range(n)]
 wealth={a:1. for a in ARMS};counts={a:dict(offers=0,predictions=0,positive=0,false_positive=0,turns=0,squared_error=0.,oracle_squared_error=0.,support=0.,blocks=0.,common_error=0.,common_count=0) for a in ARMS}
 scarcity=dict(offers=0,time_lt3=0,short_life_lt3=0,hard_lt3=0,canonical_lt3=0,weighted_lt3=0,peer_available=0,transfer_disagrees=0)
 for t in range(n):
  # Candidate may not yet be born; same signal filter for every method.
  eligible=t>=birth and x[t]>=-.4
  o,hard,canonical,w,wp,local=histories(t,x,y,recipe,birth)
  nz=w>0;pnz=wp>0
  ly=y[o,0]
  lh=native_hard(ly[hard]);ch=weighted(ly[canonical],np.ones(np.sum(canonical)),o[canonical])
  ke=weighted(ly[nz],w[nz],o[nz])
  peer=weighted(y[o[pnz],1:].ravel(),np.repeat(wp[pnz],3),np.repeat(o[pnz],3))
  # Naive cross-instrument pooling deliberately ignores transfer and cluster
  # dependence. Never recommended; negative/control comparator.
  allpeer=(x[o]>=-.4)&(np.abs(x[o]-x[t])<=RAD)
  pool=native_hard(np.concatenate((ly[canonical],y[o[allpeer],1:].ravel())))
  shr=shrink(ke,peer)
  # On no admissible prior, guarded model FALLS BACK to local kernel.
  guarded=shr if shr is not None else ke
  methods={'native_hard':lh,'canonical_hard':native_hard(ly[canonical]),'canonical_hard_block':ch if gate(ch) else None,'canonical_kernel':ke if gate(ke) else None,
    'naive_peer_pool':pool,'guarded_shrink':guarded if gate(guarded) else None}
  if eligible:
   scarcity['offers']+=1;scarcity['time_lt3']+=len(o)<3
   scarcity['short_life_lt3']+=len(o)>=3 and np.sum(o>=birth)<3
   scarcity['hard_lt3']+=np.sum(hard)<3;scarcity['canonical_lt3']+=np.sum(canonical)<3
   scarcity['weighted_lt3']+=not gate(ke);scarcity['peer_available']+=gate(peer)
   scarcity['transfer_disagrees']+=gate(ke) and gate(peer) and ke[0]*peer[0]<=0
  # Decide before processing maturity; independent fixed-policy decision cost
  # uses last settled weights, not last locked target. Hold outcomes separately.
  decisions={}
  for a in ARMS:
   c=counts[a];c['offers']+=eligible and t<n-2
   e=methods.get(a);target=False
   if a=='fixed_risk':target=bool(eligible)
   elif eligible and e is not None:
    m,se,ess,blocks=e
    fee=-FEE*int(not prev[a]);score=(1+fee)*(1+m-se)-1
    target=score>0
    if t<n-2:
     c['predictions']+=1;c['squared_error']+=(m-y[t,0])**2;c['oracle_squared_error']+=(m-truth[t,0])**2;c['support']+=ess;c['blocks']+=blocks
     if all(v is not None for v in methods.values()):
      c['common_error']+=(m-y[t,0])**2;c['common_count']+=1
   if t<n-2:
    c['positive']+=target;c['false_positive']+=target and truth[t,0]<=0
   decisions[a]=target
  pending[t]=decisions
  if t>=2:
   j=t-2
   for a,b in pending[j].items():
    turn=int(b!=prev[a]);net=(1-FEE*turn)*(1+int(b)*y[j,0])-1
    assert net>-1
    wealth[a]*=1+net;prev[a]=b;counts[a]['turns']+=turn
 return scarcity,{a:{**c,'net':wealth[a]-1} for a,c in counts.items()}

def aggregate():
 results={}
 for n in P['horizons']:
  for name in P['worlds']:
   rr=[evaluate(s,name,n) for s in range(P['seed_start'],P['seed_start']+P['seeds'])]
   sc={k:int(sum(r[0][k] for r in rr)) for k in rr[0][0]}
   by={}
   for a in ARMS:
    z=[r[1][a] for r in rr];s={k:sum(q[k] for q in z) for k in z[0] if k!='net'}
    pred=s['predictions'];common=s['common_count']
    by[a]={**s,'coverage':pred/s['offers'] if s['offers'] else None,
       'forecast_rmse':math.sqrt(s['squared_error']/pred) if pred else None,
       'mean_estimation_rmse':math.sqrt(s['oracle_squared_error']/pred) if pred else None,
       'common_forecast_rmse':math.sqrt(s['common_error']/common) if common else None,
       'mean_net':st.mean(q['net'] for q in z),'positive_wealth_worlds':sum(q['net']>0 for q in z),
       'mean_matched_effective_blocks':s['blocks']/pred if pred else None,
       'net_difference_native_mean':st.mean(q['net']-r[1]['native_hard']['net'] for q,r in zip(z,rr))}
   results[f'{name}_{n}']={'scarcity':sc,'arms':by}
 return {'status':'SYNTHETIC_RESEARCH_ONLY','real_orders':0,'real_data_reads':0,'formal_qualification':'NOT_EVALUATED','seed_count':P['seeds'],'results':results}
if __name__=='__main__':
 print(json.dumps(aggregate(),sort_keys=True,allow_nan=False,default=lambda x:x.item() if isinstance(x,np.generic) else (_ for _ in ()).throw(TypeError(type(x).__name__))))

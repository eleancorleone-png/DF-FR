# MSC05 conditional evolution
Continuation: MSC01–04 read previous turn; R25 blob 51ca5c0f2c2f92fc4eda577bf4f672ce0af0fe70, FSR10 0cc4b9a54ab1197f6f33ab71605e30d1540fcc43, ER08 e6f3a250b7841978d478f08772707f1dd33cd3e8 reread. DEAP commit search returned empty; FR015 original not recovered. Literature https://arxiv.org/abs/1504.04909 and https://www.researchgate.net/publication/333678786_Exploration_and_Exploitation_in_Symbolic_Regression_using_Quality-Diversity_and_Evolutionary_Strategies_Algorithms . DEAP absent in runtime. No native GP, canonical MAP-Elites or PySR execution.
Executed Python:
```python
import numpy as np
N=24; B=240; T=360
out=[]
for seed in range(N):
 r=np.random.default_rng(505+seed)
 def data(edge,shift=False):
  z=r.integers(0,3,T); o=np.where(r.random(T)<.15,(z+1)%3,z); x=r.normal(size=(T,3)); f=np.column_stack([x,x[:,0]*x[:,1],x[:,1]*x[:,2],x[:,0]*x[:,2]])
  y=edge*np.tanh(f[np.arange(T), (z+3*int(shift))])+r.normal(0,12,T)
  return f,o,y
 def score(g,d,k=None):
  f,o,y=d; a=np.sign(f@g); a=a if k is None else a*(o==k); return np.mean(a*y-1*np.abs(a-np.r_[0,a[:-1]]))
 def search(mode,d,seedpool=None):
  q=np.random.default_rng(9000+seed); pool=[]; elites=[None]*3; es=np.full(3,-np.inf); best=None; bs=-np.inf; seen=set()
  for i in range(B):
   if i<30 or mode=='random': g=q.integers(-1,2,6)
   else:
    parents=([best] if mode=='global' else [v for v in elites if v is not None]); g=parents[q.integers(len(parents))].copy(); j=q.integers(6);g[j]=q.integers(-1,2)
   if seedpool is not None and i<len(seedpool):g=seedpool[i].copy()
   seen.add(tuple(g)); v=score(g,d)
   if v>bs:best=g.copy();bs=v
   for k in range(3):
    v=score(g,d,k)
    if v>es[k]:es[k]=v;elites[k]=g.copy()
  return best,elites,len(seen)
 def evaluate(gs,d):
  f,o,y=d;a=np.sign(np.sum(f*np.array(gs)[o],axis=1));return np.mean(a*y-np.abs(a-np.r_[0,a[:-1]])),len(set(map(tuple,gs)))
 for edge in [0,6]:
  train,test,drift,hold=[data(edge,s) for s in [False,False,True,True]]
  for mode in ['random','global','niche']:
   b,e,u=search(mode,train); gs=[b]*3 if mode=='global' else e
   _,warm,_=search('niche',drift,e);_,cold,_=search('niche',drift)
   out.append([edge,mode,evaluate(gs,train)[0],evaluate(gs,test)[0],evaluate(gs,hold)[0],evaluate(warm,hold)[0],evaluate(cold,hold)[0],u,evaluate(gs,test)[1]])
for edge in [0,6]:
 for mode in ['random','global','niche']:
  a=np.array([v[2:] for v in out if v[:2]==[edge,mode]]);print(edge,mode,np.round(a.mean(0),4).tolist())
```
Actual output:
0 random [1.7006, -1.04, -1.0837, -0.7426, -0.8113, 205.625, 3.0]
0 global [0.5285, -0.9911, -1.0357, -0.7456, -0.8113, 44.375, 1.0]
0 niche [1.5553, -0.9296, -1.1286, -0.7308, -0.8113, 73.1667, 2.9167]
6 random [2.6768, 0.4701, -1.3477, -0.3237, -0.3959, 205.625, 2.9583]
6 global [1.2632, 0.1525, -1.0475, -0.3659, -0.3959, 46.8333, 1.0]
6 niche [2.5928, 0.31, -1.1178, -0.3629, -0.3959, 75.5417, 3.0]
Columns edge, mode, train, independent test, frozen shifted holdout, warm re-search holdout, cold re-search holdout, distinct genotypes, distinct final genotypes. 24 seeds x2 edge x3 modes x3 searches x240=103680 candidate evaluations, each four scores, repeated cold searches counted; no measured runtime comparison. 729 possible ternary coefficient vectors, no tree GP or crossover, mutation only. Synthetic signed unit positions, 1bp per absolute position change, no terminal close, no real execution. Random and niche both retain conditional elites; global retains single winner but computes conditional scores for equal budget and warm start. Conditional isolated fitness differs from integrated policy turnover, so train integrated scores not optimization objective exactly. Warm start uses conditional elites even from global arm, not its deployed winner. Independent generated test and drift holdout, not real data; no uncertainty intervals or formal multiple testing. No-edge negative test, random beats niche in planted stable mean, all drift recovery negative, cash zero by definition. Genotype diversity not behavioral diversity. 
Reuse DEAP existing if available, retain random baseline, compare same unique and total evaluations plus wall time, conditional archive and full path precision replay, deduplicate behavior, preserve cash and negative results; no forced champion. No PRD change, no Dot dispatch, no new gates, no real trading.
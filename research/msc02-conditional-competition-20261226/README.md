# MSC02
Targeted read MSC01 aed2410750946b3c189e93aeadf73c0f7ea6a7af, FSR10 0cc4b9a54ab1197f6f33ab71605e30d1540fcc43, ER08 e6f3a250b7841978d478f08772707f1dd33cd3e8, R25 51ca5c0f2c2f92fc4eda577bf4f672ce0af0fe70, PL03 d159dc5c6bb9b09bbe490ca654114ecda91e12d6, TR10 10d75b40e481dd3642e76adf23fdfeb7c2807a52, fast screen a52de9738c0c2b087e0ebdf02482f192474c632c. Not exhaustive. Literature search: https://doi.org/10.1111/0022-1082.00351 conditional portfolios; https://www.nber.org/papers/w12658 conditional alpha bias; https://www.sciencedirect.com/science/article/pii/S0169207020300510 multiple testing SPA. MoE/bandits not separately verified.
Actual Python executed:
```python
import numpy as np
r=np.random.default_rng(302); n=256; K=60; T=300
for edge in [0,8]:
 z=r.integers(0,3,(n,T*2)); obs=np.where(r.random(z.shape)<.2,(z+1)%3,z)
 noise=r.normal(0,40,(n,T*2,K)); mu=np.where(z[:,:,None]==np.arange(K)%3,edge,-edge*.7)
 y=noise+mu-1
 for size in [30,300]:
  train=y[:,:size]; o=obs[:,:size]; glob=train.mean(1); g=glob.argmax(1); g=np.where(glob.max(1)>0,g,K)
  maps=[]; guarded=[]
  for k in range(3):
   mask=o==k; count=mask.sum(1); m=(train*mask[:,:,None]).sum(1)/np.maximum(count[:,None],1); a=m.argmax(1); v=m.max(1); maps.append(np.where(v>0,a,K)); guarded.append(np.where((count>=20)&(v>3.5*40/np.sqrt(np.maximum(count,1))),a,K))
  for name,mp in [('global',np.repeat(g[:,None],3,1)),('local',np.stack(maps,1)),('guard',np.stack(guarded,1)),('cash',np.full((n,3),K))]:
   out=[]
   for shift in [False,True]:
    test=noise[:,T:]+(np.roll(mu[:,T:],1,axis=2) if shift else mu[:,T:])-1
    a=np.take_along_axis(mp,obs[:,T:],1); v=np.take_along_axis(np.concatenate([test,np.zeros((n,T,1))],2),a[:,:,None],2)[:,:,0]; net=v.sum(1)-2*(a[:,1:]!=a[:,:-1]).sum(1); out.append(round(net.mean()/T,3))
   print(edge,size,name,*out,round((mp<K).mean(),3))
```
stdout:
```
0 30 global -1.283 -1.283 1.0
0 30 local -2.378 -2.378 1.0
0 30 guard 0.0 0.0 0.0
0 30 cash 0.0 0.0 0.0
0 300 global -1.2 -1.2 1.0
0 300 local -2.459 -2.459 1.0
0 300 guard -0.006 -0.006 0.001
0 300 cash 0.0 0.0 0.0
8 30 global -2.299 -2.292 1.0
8 30 local 0.471 -4.864 1.0
8 30 guard 0.0 0.0 0.0
8 30 cash 0.0 0.0 0.0
8 300 global -2.031 -2.034 1.0
8 300 local 2.766 -5.291 1.0
8 300 guard 0.358 -0.69 0.132
8 300 cash 0.0 0.0 0.0
```
Columns planted edge bp, training length, policy, independent test mean net bp/step, paired shifted payoff test, fraction active state mappings. 256 paths per edge, 60 candidates, iid states, 20% asymmetric observation errors, 1bp per active step and 2bp switch proxy, no initial switch charge. Separate random draws across edge arms; within edge shared paths, test independent of training, shifted test same noise. 32 evaluation arms x256x300=2457600 scored steps. Guard illustrative known noise threshold 3.5 sigma and minimum 20, not formal multiple testing correction, no p-values, no uncertainty intervals, no persistent position or actual market. Selection only, no strategy generation beyond planted candidate families, no MoE/bandit implementation. No real data.
Reuse fast screen per causal state and candidate, retain local hypotheses separately from qualified executable assets, sample counts and effective blocks, compare cash and fixed strong baseline, freeze mapping on development, chronological validation/test, account for all searched states and candidates using dependence-aware multiple comparison methods, precision replay entire dynamic path with incremental switching costs, monitor conditional utility drift. No PRD change, Dot dispatch, new acceptance gate or real orders.
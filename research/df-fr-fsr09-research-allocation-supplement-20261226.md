# FSR09 supplementary independent toy run
Existing FSR09 archive found (blob a43d3c5b5e6c65932d9de963f178d7fe2701855f); preserved unchanged. Current round inherits prior conversation, not full reread. Actual literature: https://doi.org/10.1073/pnas.1509757112 ; https://doi.org/10.1023/A:1013689704352 ; https://arxiv.org/abs/1707.02038 ; https://arxiv.org/abs/1507.04523 ; https://people.eecs.berkeley.edu/~jordan/courses/260-spring10/readings/chaloner-verdinelli.pdf ; https://www.math.ucla.edu/~tom/Stopping/sr1.pdf ; https://nejsds.nestat.org/journal/NEJSDS/article/62/read .
EVSI nonnegative before costs by max expectation inequality. XOR complementary tests each cost .1, alone EVSI0, joint .5 net .3. Irrelevant fair bit 1 bit zero decision value. Greedy ratio counterexample budget4 A cost3 value5 B,C cost2 value3 each; optimal B+C. 
Actual NumPy 2.3.5 run:
```python
import numpy as np
r=np.random.default_rng(20261226); N=2000; T=60; p=np.array([.1,.25,.4,.65]); u=r.random((N,4,T)); rows=np.arange(N)
for mode in ['roundrobin','greedy','ucb','thompson']:
 n=np.zeros((N,4),int); s=n.copy()
 for t in range(T):
  if mode=='roundrobin': a=np.full(N,t%4)
  elif t<4: a=np.full(N,t)
  elif mode=='greedy': a=np.argmax((s+1)/(n+2),axis=1)
  elif mode=='ucb': a=np.argmax(s/n+np.sqrt(2*np.log(t)/n),axis=1)
  else: a=np.argmax(r.beta(s+1,n-s+1),axis=1)
  y=u[rows,a,n[rows,a]]<p[a]; s[rows,a]+=y; n[rows,a]+=1
 print(mode,s.sum(1).mean(),(T*p.max()-(n*p).sum(1)).mean(),n.mean(0),np.mean(np.argmax((s+1)/(n+2),axis=1)==3))
```
reward,pseudo-regret,allocations,identification:
roundrobin 20.936 18 [15,15,15,15] .888
greedy 33.1055 6.041725 [1.851,4.3745,13.0955,40.679] .7825
ucb 27.5045 11.520725 [7.4915,9.976,13.64,28.8925] .9495
thompson 31.3045 7.783275 [4.416,6.584,10.8835,38.1165] .954
2000 paired paths, 480000 latent uniforms, stationary equal-cost Bernoulli toy, no independent rerun or intervals, no real research efficiency claim. Existing archive different five-arm experiment not rerun.
E09 NOT_RUN: reuse R17/R33/I3/P3A, freeze task pools and dependencies, compare FIFO, fixed priority, bandit, dependency-aware EVSI; equal CPU and token ceilings separately, randomized matched isolated pools, blinded review of reproducible decision-changing results incl negatives, duplicate work, false rejection, time to first useful result, overhead and coverage. Predeclare effect and sample size after pilot, fresh confirmatory pools, paired pool-level intervals, no lockbox leakage. Stop on budget or sufficient evidence or low marginal value; defer not permanently reject. Sequential error control predeclared. No PRD changes, paid resources or real orders.
# FSR09 Research allocation
2026-12-26. Inherits FSR01–08 conversation and prior verified archives, not newly reread. Actual web literature: Howard DOI 10.1109/TSSC.1966.300074; Chaloner Verdinelli DOI 10.1214/ss/1177009939; Auer et al https://abbeel.berkeley.edu/cs287-fa09/readings/Auer%2Bal-UCB.pdf; adversarial bandit DOI 10.1137/S0097539701398375; Golovin Krause https://arxiv.org/abs/1003.3967; Frazier Powell https://people.orie.cornell.edu/pfrazier/pub/WSC.pdf; Brezzi Lai DOI 10.1016/S0165-1889(01)00028-8. Abstracts/excerpts.
EVSI=E_Z max_a E[U(a,theta)|Z]-max_a E[U(a,theta)] >=0 by max expectation inequality, optional information under correct model, before cost. Bellman V(b,h)=max(stop utility, max feasible e [-c_e+E V(b-c_e,h+Z)]), budget and utility cost in consistent units. Myopic EVSI-cost not global optimum: independent fair bits A,B, decision predict XOR reward 1 if correct, each alone EVSI0, together .5, each cost .1, joint net .3. Failure evidence can reduce repeated work only under matching scope, version, conditions and trustworthy evidence; no permanent rejection. Information gain not decision value: irrelevant fair bit yields 1 bit and zero EVSI. Bandit cumulative reward differs from terminal best-arm identification; research arms may be nonstationary, dependent, prerequisite-linked.
Actual NumPy 2.3.5 experiment:
```python
import numpy as np
r=np.random.default_rng(20261226); N=4000; T=60; p=np.array([.1,.2,.35,.55,.7]); u=r.random((N,5,T)); rows=np.arange(N)
for policy in ['round','greedy','ucb','thompson']:
 n=np.zeros((N,5),int); s=n.copy()
 for t in range(T):
  if policy=='round': a=np.full(N,t%5)
  elif policy=='greedy': a=np.argmax((s+1)/(n+2),axis=1)
  elif policy=='ucb': a=np.argmax((s+1)/(n+2)+np.sqrt(2*np.log(t+2)/(n+1)),axis=1)
  else: a=np.argmax(r.beta(s+1,n-s+1),axis=1)
  y=u[rows,a,n[rows,a]]<p[a]; n[rows,a]+=1;s[rows,a]+=y
 a=np.argmax((s+1)/(n+2),axis=1); print(policy,s.sum(1).mean(),np.mean(a==4),np.mean(.7-p[a]),n.mean(0))
```
policy, mean cumulative successes, best identification, simple regret, mean pulls:
round 22.7025 .699 .0515625 [12,12,12,12,12]
greedy 34.39675 .5675 .075725 [1.53125,2.40025,6.0495,22.4465,27.5725]
ucb 28.73575 .801 .0327125 [6.56,7.5555,9.55075,14.45725,21.8765]
thompson 33.06275 .8155 .02995 [3.62425,4.5065,6.63325,14.3075,30.9285]
4000 paired worlds, 1.2m potential uniform outcomes, 60 pulls per arm policy per world, 960k observed pulls across policies not independent; single seed, fixed probabilities, equal costs, UCB-inspired not canonical UCB1, tie first, Beta(1,1), no confidence intervals or independent rerun. No claim of real research efficiency.
E09 NOT_RUN: reuse R17/R33/R34-I3/P3 existing scheduler and RKA; freeze actual task pool and dependency graph, scope and resource ceilings, compare FIFO, greedy estimated value/cost, uncertainty-aware and uncertainty-aware plus scoped negative reuse, matched task batches randomized order, same data/model/compute budget, independent blinded assessment of decision-changing evidence incl negative results, measured wall time/CPU/token/cost separately, count invalid results and duplicate work, report utility per budget and terminal validated knowledge, preserve lockbox and all attempts, paired batch bootstrap if enough independent batches, otherwise descriptive. Include prerequisites, delayed results, changed evidence, invalidated negatives, zero-value tasks and rare high-value discovery. No new global gate, no PRD change, no real orders or paid resources.
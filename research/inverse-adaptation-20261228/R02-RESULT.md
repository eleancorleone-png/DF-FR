# R02 exploratory synthetic mechanism recovery
Inherited R01 fixed 28806647a7bb580359fac3b3fdd39b063cc1cabd read successfully. Literature: Losos https://doi.org/10.1111/j.1558-5646.2011.01289.x; Ferretti https://doi.org/10.1038/s41437-018-0110-1; Sullivan et al https://doi.org/10.1111/0022-1082.00163; Hsu et al https://doi.org/10.1016/j.jempfin.2010.01.001. Convergence can reflect shared constraints; search multiplicity matters.
Actual Python NumPy run: 100 paired seeds, 2 worlds, 16 lineages each, 24 development evaluations each (76800). IID binary features 8 main +28 interactions, signed positions. 3000 observations, 1000 each dev/confirm/test. Gaussian noise SD .01; signal adds .002*x0*x1; null same noise. Cost .0002 per unit position change, each split starts flat, no terminal liquidation. Search independent random proposals, incumbent max, not GP or mutation. Modal signed structure among 16 winners; accept if >=8 votes and confirmation net >0; reconstruct identical signed structure, not novel formula. No external prereg, no physical blind custody. Results bp/period signal/null: dev 8.28281/3.99313, initial test -1.97898/-2.04518, last random test -2.07270/-1.96975, adapted test 4.08993/-2.01898, rebuilt including cash 1.26933/-.04344. Modal true signed interaction 62/100 signal, 0/100 null; accepted 7/100 signal all correct, 1/100 null (seed0 test -4.3438022752 bp). Paired seed bootstrap 10000 resamples seed991: adapted signal-null CI [5.67421304,6.55123692] bp; rebuilt [0.45297412,2.31988058]. Exploratory intervals, not real market inference. Low recovery acceptance, no broad causal claim. No independent cold review, native worker, real market, PRD edit, frozen sample or Dot instruction. Prior SD-RCA and EBR11 concepts reused, not native code.
## Reproduction code
```python
import numpy as np
from collections import Counter
rows=[]
for seed in range(100):
 rng=np.random.default_rng(seed); X=rng.choice([-1,1],(3000,8)); noise=rng.normal(0,0.01,3000)
 Z=np.column_stack([X]+[X[:,i]*X[:,j] for i in range(8) for j in range(i+1,8)])
 for world in ['signal','null']:
  y=noise+(0.002*Z[:,8] if world=='signal' else 0)
  def score(k,s,a,b):
   p=s*Z[a:b,k]; return float(np.mean(p*y[a:b]-.0002*np.abs(np.diff(p,prepend=0))))
  r=np.random.default_rng(seed+10000); ends=[]; starts=[]; randoms=[]; trace=[]
  for l in range(16):
   k=int(r.integers(36)); s=int(r.choice([-1,1])); v=score(k,s,0,1000); starts.append(score(k,s,2000,3000)); best=(v,k,s); trials=[]
   for t in range(23):
    j=int(r.integers(36)); q=int(r.choice([-1,1])); w=score(j,q,0,1000); trials.append((j,q,w)); best=max(best,(w,j,q))
   v,k,s=best; ends.append((k,s)); trace.append([v,k,s,trials]); randoms.append(score(trials[-1][0],trials[-1][1],2000,3000))
  (k,s),n=Counter(ends).most_common(1)[0]; val=score(k,s,1000,2000); accept=n>=8 and val>0
  rows.append(dict(seed=seed,world=world,k=k,s=s,votes=n,accept=bool(accept),dev=float(np.mean([t[0] for t in trace])),initial=float(np.mean(starts)),random=float(np.mean(randoms)),adapted=float(np.mean([score(k,s,2000,3000) for k,s in ends])),rebuilt=score(k,s,2000,3000) if accept else 0,trace=trace))
```
Raw traces generated locally but not uploaded; reproduction code included. Next: alternate grammar, true mutation, hidden mechanism, weaker signals, matched null dependence, novel reconstruction and independent review.
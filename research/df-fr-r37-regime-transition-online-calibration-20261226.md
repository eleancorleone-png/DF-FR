# R37 — regime transitions, nonstationarity and online calibration
Status GO_SCOPED_SYNTHETIC_DIAGNOSTICS; not formal acceptance.
Context: reread R35 blob 8ce18491e44650ebc3fba08a0f3b024fe01c220a and critical review blob 8d130d163b62132adfa1fb3c070f218383baa471 (first 3500 characters emitted; full connector response retrieved). R36 inherited conversation design, experiments NOT_RUN, no archive verified. PRD unchanged.
Sources actually searched: Yu HSMM https://doi.org/10.1016/j.artint.2009.11.011 ; financial HMM/HSMM https://backend.orbit.dtu.dk/ws/portalfiles/portal/106894229/Stylised_facts_of_financial_time_series_and_hidden_Markov_models_in_continuous_time.pdf ; ruptures PELT https://github.com/deepcharles/ruptures/blob/master/docs/user-guide/detection/pelt.md ; River ADWIN https://github.com/online-ml/river/blob/main/river/drift/adwin.py ; community examples https://github.com/deepcharles/ruptures . No independent forum investigation, pinned dependency/license audit or package installation. HMM geometric dwell, HSMM explicit dwell, Markov switching conditional parameters; PELT offline, ADWIN online mean drift not full distribution.
Executed Python NumPy 2.3.5, code:
```python
import numpy as np
from fractions import Fraction as F
p=F(19,20); print(float(1-p**19),float(p**20),float(p**39))
T=np.array([[.95,.05],[.05,.95]])
def run(x):
 e=np.array([[.8,.2] if i==0 else [.2,.8] for i in x]); a=[]; v=np.array([.5,.5])
 for row in e:
  v=(v@T)*row; v/=v.sum(); a.append(v.copy())
 b=np.ones(2); s=[]
 for i in range(len(x)-1,-1,-1):
  v=a[i]*b; s.append(v/v.sum()); b=T@(e[i]*b); b/=b.sum()
 return np.array(a),np.array(s[::-1])
a,s=run([0]*20); b,t=run([0]*10+[1]*10)
print(a[9,1],b[9,1],s[9,1],t[9,1],np.array_equal(a[:10],b[:10]))
for kind in ['stable','step','gradual','return']:
 scores=[]
 for seed in range(100):
  rng=np.random.default_rng(seed); mu=np.zeros(600)
  if kind=='step':mu[200:]=1
  if kind=='gradual':mu[200:400]=np.linspace(0,1,200);mu[400:]=1
  if kind=='return':mu[200:400]=1
  x=mu+rng.normal(0,1,600); m=x[:100].mean(); f=m; errs=[[],[]]
  for y in x[100:]:
   errs[0].append((y-f)**2);errs[1].append((y-m)**2);m=.95*m+.05*y
  scores.append(np.mean(errs,axis=1))
 print(kind,np.mean(scores,axis=0))
```
E01 actual 0.6226463974646924,0.3584859224085422,0.13527595427905617 for D<20,D>20,D>=40; mean20; fixed20 all zero. E02 filter 0.017221377890257898 both, smoother 0.001226692543719927 vs 0.20000574156243095; exact prefix equality true. E03 100 seeds paired, 500 scored observations each, fixed vs EWMA .05 MSE stable .99930235/1.01457084; step 1.79047848/1.03477715; gradual 1.5261463/1.0182387; return 1.39832151/1.05644472. Predict then observe/update; same seeds across regimes not independent regime replicates. No tuning, confidence intervals or independent rerun. Synthetic scalar mean, not financial prediction. Adaptation can hurt stable regimes.
Transfer: frozen causal baseline plus monitored challenger; separate detection from qualification; versioned updates only after independent evidence; no locked holdout feedback, log exposure, uncertainty/abstain; distinguish observed timestamp and retrospective labels. Dwell distribution and age-dependent exit hazard, transition uncertainty, delay and false alarms, predictive proper scores, resource costs. Prefix invariance includes fixed initial state and random stream. Do not equate drift with strategy invalidity.
NOT_RUN E04: use same seeds 0..99 and 600-point fixtures above, add variance-only change (sigma 1 to 2 at 200), null and missing/gap; compare fixed rolling mean 20/100, River ADWIN on bounded predeclared features, causal HMM and explicit-duration challenger; fit on separate development seeds 100..199, freeze parameters before test; offline ruptures PELT only retrospective comparator. Score false alarms before change, missed detection, first alarm delay after change, repeated alarms, state Brier where labels defined, dwell distribution, CPU time and memory; report censoring, paired seed differences and uncertainty. Pin versions/licenses before integration. E05 NOT_RUN: qualified real chronological blocks, prequential prediction, independent locked windows, compare fixed/periodic/event-triggered calibration with equal update budgets, no future smoothing, separate drift and economic validity. Real data qualification and sufficient independent windows required. No PRD or production changes, no paid resources, no actual trading. R38 next: coevolution cycling and archive countermeasures.

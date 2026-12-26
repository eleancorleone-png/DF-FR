# R36 recovered research and supplemental experiment
Original conversation recovered via prior-chat search: R36 PARTIAL, IID resampling preserves marginal not dependence, block bootstrap local dependence, GARCH conditional volatility, Markov switching regimes, ABIDES interactive exchange not Binance. Original four-arm experiment, ABIDES run, R05/R06/R11/R20/R28 reread and archive NOT_RUN. This is a reconstruction from retrieved summary, not verbatim original. Full R05 read at https://github.com/eleancorleone-png/DistillFlow-North-Star/blob/23543f2411219ebd5dc2006c674bd099e0d5292d/research/df-fr-r05-synthetic-markets-20261225.md ; R35/R37/R46 inherited, R06/R11/R20/R28 not reread this turn. 
New web survey https://arch.readthedocs.io/en/stable/api.html (IID, stationary, circular and moving block bootstrap), https://bashtage.github.io/arch/univariate/forecasting.html (GARCH simulation and residual bootstrap), https://github.com/bashtage/arch ; ABIDES DOI10.1145/3384441.3395986 and TRADES arxiv2502.07071 inherited R05 not newly opened. No native package audit.
New actual Python NumPy 2.3.5/SciPy experiment:
```python
import numpy as np
from scipy.stats import kurtosis, wasserstein_distance
N=4000
def regime(r,n):
 s=np.zeros(n,dtype=int)
 for t in range(1,n): s[t]=1-s[t-1] if r.random()<.025 else s[t-1]
 return r.normal(size=n)*np.where(s,2.,.5)
def ac(x): return np.corrcoef(abs(x[:-1]),abs(x[1:]))[0,1]
rows=[]
for seed in range(100):
 r=np.random.default_rng(seed); train=regime(r,N); test=regime(r,N); v=train.var(); z=r.normal(size=N); g=np.empty(N); h=v
 for t in range(N):
  g[t]=np.sqrt(h)*z[t]; h=.05*v+.10*g[t]**2+.85*h
 b=train[(r.integers(N,size=N//40)[:,None]+np.arange(40))%N].ravel()
 arms=[r.choice(train,N),b,g,regime(r,N)]
 rows.append([[wasserstein_distance(x,test),abs(ac(x)-ac(test)),abs(kurtosis(x)-kurtosis(test))] for x in arms])
print(np.__version__); print(np.mean(rows,axis=0))
```
Actual stdout:
2.3.5
[[0.08991677 0.30289915 0.60881612]
 [0.09580602 0.03408238 0.60706564]
 [0.24087335 0.15906772 1.68145675]
 [0.08134158 0.0271569 0.52345958]]
Columns mean Wasserstein, absolute lag1 abs-return autocorrelation error, absolute excess kurtosis error. 100 seeds x 4000 x4 =1.6M generated candidate values plus .8M train/test. Equal output length only, not equal CPU or information: regime arm has oracle true parameters, GARCH fixed coefficients not fitted, normal innovations, bootstrap block40 fixed, test same synthetic DGP independent draws not OOD. No financial inference, no order book or strategy evaluation. IID marginal good but dependence poor; block reduces ACF error; GARCH here worse on marginal/tail, not general inferiority. No independent rerun or CIs. 
NOT_RUN: fit all candidates using same train-only data, choose block length and GARCH-t/EGARCH and HMM/HSMM on development seeds, frozen independent test seeds, multiple DGPs including GARCH, jumps, AR, recurring/shifted regimes; report marginal, temporal, joint, duration, tails, paired uncertainty, CPU/memory and output budget. R35 real-real calibration on qualified data only; Hawkes and ABIDES interactive intervention separate, native versions/licenses and exact matching/clock tests; strategy transfer and cash baseline independent. No real orders, PRD/production changes, or paid resources. R46 EXP-D remains pending full validation. This archive fills R36 report gap, not formal engineering gate.
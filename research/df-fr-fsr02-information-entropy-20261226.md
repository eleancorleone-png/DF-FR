# FSR02 — Information entropy and predictability bounds
2026-12-26. Parent FSR01 fixed commit 1f7700cc79f76cfefb08178e6c6c13beb663098a actually read. No real market experiment, PRD changes, costs or real orders.
## Literature actually retrieved (abstracts/excerpts)
Cover & Thomas ch2 Fano https://samfinlayson.com/files/notes/Cover_and_Thomas_ch2_entropy.pdf ; Paninski 2003 https://doi.org/10.1162/089976603321780272 finite sample bias and uncertainty; Shternshis et al 2022 https://doi.org/10.1016/j.chaos.2022.112403 staleness, heteroskedasticity and microstructure confounds; Sensoy 2019 https://doi.org/10.1016/j.frl.2018.04.002 time-varying BTC permutation entropy; Sigaki et al https://arxiv.org/abs/1901.04967 cross-crypto heterogeneity; Pele et al https://doi.org/10.3390/e21020102 entropy and daily VaR. None proves current Binance alpha.
## Derivations (standard identities, independent application)
All discrete entropy in bits. I(Y;X|B)=H(Y|B)-H(Y|X,B). Fano: H(Y|X)<=h2(Pe)+Pe log2(K-1); binary Bayes error >= inverse lower branch h2(H(Y|X)); accuracy upper bound, not estimate or guarantee. Only true entropy or justified lower bound supports rigorous upper bound. Balanced binary H(Y)=1. Low marginal entropy counterexample iid Bernoulli(.9): H=.469 bits, accuracy .9 majority baseline, history MI=0. XOR counterexample independent fair bits A,B and Y=A xor B: each marginal MI=0, joint MI=1; marginal feature elimination unsound. FSR01 volatility counterexample remains relevant. Data processing: deterministic compression Z=f(X) cannot increase true MI, but can improve fitted out-of-sample score by reducing estimation error. For nested information and fitted distributions q0,q1, expected heldout log2 score gain = conditional MI + E KL2(p0||q0) - E KL2(p1||q1); not a guaranteed lower bound on conditional MI unless baseline true. Negative fitted gain does not prove zero MI.
## Actual synthetic experiment
Executed Python NumPy 2.3.5, seed 20261226, 200 replicates per 9 cells, independent uniform categorical X and fair binary Y, train and test n each. True MI zero. Plug-in empirical MI vs heldout gain against known fair baseline, Jeffreys .5 smoothing. Code:
```python
import numpy as np
rng=np.random.default_rng(20261226)
def mi(x,y,k):
 p=np.bincount(x*2+y,minlength=k*2).reshape(k,2);p=p/p.sum();q=p.sum(1)[:,None]*p.sum(0);m=p>0;return np.sum(p[m]*np.log2(p[m]/q[m]))
for n in [200,2000,20000]:
 for k in [2,16,64]:
  vals=[];gains=[]
  for _ in range(200):
   x=rng.integers(k,size=n);y=rng.integers(2,size=n);vals.append(mi(x,y,k));c=np.bincount(x*2+y,minlength=k*2).reshape(k,2)+.5;p=c/c.sum(1)[:,None];xx=rng.integers(k,size=n);yy=rng.integers(2,size=n);gains.append(np.mean(1+np.log2(p[xx,yy])))
  print(n,k,round(np.mean(vals),6),round(np.mean(gains),6))
```
n,k,mean plugin,mean heldout bits:
200,2,.002880,-.006109
200,16,.056832,-.060631
200,64,.278499,-.160086
2000,2,.000410,-.000780
2000,16,.005457,-.005719
2000,64,.023045,-.023249
20000,2,.000036,-.000083
20000,16,.000559,-.000620
20000,64,.002291,-.002308
1800 replications, single RNG stream, no independent rerun, means only, no inference about real-market magnitudes. Asymptotic null plug-in bias (k-1)/(2n ln2) for fixed k full support iid, not valid universally or sparse cells.
## Proposed real E02 NOT_RUN
Reuse FSR01 D1 qualified closed bars and 60min nonoverlap labels, freeze dates before outcome inspection; shared lockbox must not be reused adaptively after FSR01 exposure, jointly preregister or allocate fresh holdout. BTC/ETH candidates; chronological train/validation/test, purge overlaps. Define sign target including zero as separate class or predeclared binary nonpositive; report class imbalance. Compare baseline historical class frequencies (smoothed) and time/volatility-conditioned baseline B with nested candidate feature groups trailing returns, volume, volatility, joint combinations. Freeze quantile bins from train only, k=2/4/8, bounded joint groups, minimum cell counts and missingness policy. Compare plug-in and smoothed heldout log scores, report both; primary paired heldout gain vs fitted baseline, not MI lower bound. Synthetic iid null and dependent null preserving volatility clusters, planted XOR positive control; block-based inference with joint time blocks across assets, 7-day primary and 1/14 sensitivity, Holm primary families, report effective blocks and inconclusive if inadequate. No naive row shuffle significance for dependent series. Permutation entropy descriptive only, ties and stale bars explicit, no economic conclusion. Fano bounds only with justified true entropy bounds; otherwise exploratory. Proposed resource policy: prioritize replicated heldout gain per measured compute cost, preserve exploration budget and joint-feature tests; do not permanently reject features from marginal MI or failed finite models. No new model/tool dependencies required beyond existing NumPy and optional sklearn; no formal acceptance changes.
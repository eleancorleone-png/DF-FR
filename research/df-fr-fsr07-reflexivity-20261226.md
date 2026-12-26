# FSR07 Reflexivity and coevolution
2026-12-26. Inherits FSR01–06 from conversation and previously fetched reports; not newly reread in this round. Literature actually searched: Soros 2009 https://www.opensocietyfoundations.org/uploads/2b96bb8c-e2e1-4d88-9eea-badf16d0a2b8/george-soros-financial-markets-transcript.pdf ; Lucas https://doi.org/10.1016/S0167-2231(76)80003-6 ; Goodhart https://lelibellio.polytechnique.fr/uploads/volume9_num4/articles/goodharts_law.pdf ; Grossman Stiglitz https://terpconnect.umd.edu/~wermers/ftpsite/FAME/grossman_stiglitz_%281980%29.pdf ; Brock Hommes https://doi.org/10.1016/S0165-1889(98)00011-6 ; Bouchaud https://arxiv.org/abs/cond-mat/0307332 ; McLean Pontiff https://doi.org/10.1111/jofi.12365 ; Hommes et al https://www.sciencedirect.com/science/article/pii/S0165188904000843 . Abstracts/excerpts.
Derivations: net edge b-k*a, adoption da/dt=eta*a*(1-a)*(b-k*a), interior equilibrium b/k if 0<b<k, derivative -eta*k*a*(1-a). Counterexamples k=0 invariant edge; k<0 complementarity; positive feedback may amplify rather than erase signal. Observational equivalence Y=beta X+epsilon vs Y=gamma A+epsilon, A=X, gamma=beta; intervention distinguishes, historical fit does not. Goodhart internal metric optimization not proof of market feedback. Grossman Stiglitz costly information equilibrium not guarantee of attainable alpha.
Actual NumPy 2.3.5 run:
```python
import numpy as n
r=n.random.default_rng(20261226); e=r.normal(0,.1,(1000,400))
for g in [0,.5,1,1.2]:
 x=n.zeros(1000); a=n.full(1000,.1); hist=[]; aa=[]
 for t in range(400):
  x=.6*x+g*a*n.tanh(x)+e[:,t]; a=n.clip(a+.05*a*(1-a)*(.4-.8*a),0,1); hist.append(x.copy()); aa.append(a.copy())
 h=n.array(hist)[200:]; print(g,n.mean(aa[-1]),n.sqrt(n.mean(h*h)),n.mean(abs(h)>1),n.mean(h[1:]*h[:-1])/n.mean(h[:-1]**2))
```
g,final adoption,RMS,abs(x)>1 fraction,uncentered lag coefficient:
0 .48794367973190317 .12467899887366576 0 .5991356721790555
.5 .48794367973190317 .17608945147353058 0 .824087117164818
1 .48794367973190317 .6358380162230016 .05162 .9900701533841071
1.2 .48794367973190317 1.0897086175511546 .66296 .9973562658657055
400k independent innovations shared across four arms, 1000 paths, 200 last periods analyzed; adoption deterministic identical, one-way adoption-to-state coupling not full two-way coevolution. At a*=.5 local slope .6+g*.5; threshold g=.8; for g>.8 origin unstable, nonzero symmetric fixed points stable (tanh concavity gives slope between .6 and 1 at positive root). No market calibration or independent rerun.
E07 NOT_RUN: D1 qualified BTC/ETH closed bars, hourly nonoverlap, fresh lockbox, frozen predictors, compare conditional predictive score across predeclared lagged volume/volatility strata, no adoption proxy treated as actual adoption. D2/D3 qualified signed flow and depth, causal clocks, lagged flow/price response with controls for news/time/volatility, descriptive only, no causal impact identification. Optional public timestamped external rule change with pretrend/placebo and matched controls, confounding and anticipation explicit, no intervention in real market. Synthetic factorial fixed replay vs interactive state feedback vs two-way adoption responding to realized lagged utility, same seeds and budget, freeze parameters and test unseen seeds, negative controls zero feedback and invariant edge, positive controls planted threshold, report RMS, tails, persistence, calibration and strategy transfer gaps. Joint block bootstrap 7d sensitivity 1/14, Holm, effective blocks, inconclusive if inadequate. No PRD change, no real orders, no paid resources.
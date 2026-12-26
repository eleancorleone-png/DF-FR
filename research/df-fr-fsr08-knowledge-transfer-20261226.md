# FSR08 Knowledge transfer
2026-12-26. Inherits FSR01–07 from conversation and prior archives, not newly reread. Literature retrieved: Pan Yang https://doi.org/10.1109/TKDE.2009.191 ; Ben-David et al https://proceedings.mlr.press/v9/david10a.html ; Peters et al https://arxiv.org/abs/1501.01332 ; Sirignano Cont https://arxiv.org/abs/1803.06917 ; Gu Kelly Xiu https://doi.org/10.1093/rfs/hhaa009 ; Liu Tsyvinski Wu https://doi.org/10.1111/jofi.13119 . Abstracts/excerpts. No universal crypto claim.
Derivation independent unbiased slope estimators: R(lambda)=lambda²(delta²+vs)+(1-lambda)²vt; oracle lambda=vt/(delta²+vs+vt); direct transfer better iff delta²+vs<vt. For independent standard normal x and unit noise, through-origin OLS variance 1/(n-2). Oracle delta unknown. Identical X distributions with Y=X+noise vs Y=-X+noise refute unlabeled similarity guarantee. Covariate shift identity E_T loss=E_S[(pT(X)/pS(X))*loss] only conditional invariance and support overlap; high weights increase variance. Stable prediction not causal proof. Transfer of methods distinct from parameters.
Actual NumPy 2.3.5:
```python
import numpy as n
r=n.random.default_rng(20261226);N=2000
x=r.normal(size=(N,100));e=r.normal(size=x.shape)
xs=r.normal(size=(N,1000));ys=xs+r.normal(size=xs.shape)
b=(xs*ys).sum(1)/(xs*xs).sum(1)
for d in [0,.25,.5,1,2]:
 y=(1-d)*x+e
 for m in [10,50,100]:
  t=(x[:,:m]*y[:,:m]).sum(1)/(x[:,:m]**2).sum(1)
  print(d,m,*[round(float(n.mean((v-(1-d))**2)),6) for v in [b,t,.5*b+.5*t]])
```
d,m,source,target,half mixture parameter MSE:
0 10 .001052 .119404 .030060
0 50 .001052 .021117 .005588
0 100 .001052 .009798 .002727
.25 10 .063529 .119404 .044269
.25 50 .063529 .021117 .020385
.25 100 .063529 .009798 .018227
.5 10 .251006 .119404 .089727
.5 50 .251006 .021117 .066433
.5 100 .251006 .009798 .064977
1 10 1.000960 .119404 .274395
1 50 1.000960 .021117 .252279
1 100 1.000960 .009798 .252227
2 10 4.000868 .119404 1.018730
2 50 4.000868 .021117 .998970
2 100 4.000868 .009798 1.001727
2000 independent paired replicates, nested target sample sizes, 2.2m unique feature/noise pairs, 15 conditions not independent. Parameter MSE equals excess expected prediction MSE for independent unit variance target feature, no actual holdout simulated, no independent rerun. No adaptive transfer tested.
E08 NOT_RUN: D1 qualified BTC/ETH and independently qualified second venue, common UTC closed bars, harmonize units/quote/horizon/availability, freeze dates before outcomes; source training ends before target test, leave target asset/venue out, fresh lockbox. Compare target-only, source-only, pooled, fixed shrinkage and validation-selected shrinkage (including zero), equal target label and tuning budgets, report source compute separately. Target sample budgets 10/50/100 days candidate, hourly nonoverlap, chronological nested validation, no future normalization. Primary paired observable log score or MSE predeclared, joint time-block bootstrap 7d sensitivity 1/14 Holm, report uncertainty and effective blocks. H1 transfer reduces target sample requirement; H2 conditional shift causes negative transfer; H3 stable feature relationships transfer better than fixed parameters; H4 transfer improves net research utility including compute. D1 reference returns only; D2/D3 qualified microstructure and virtual execution separate. Controls identical mechanism, sign reversal, disjoint support, leakage, shared underlying cross-venue dependence. No causal claim from invariance. RKA source scope, target scope, semantic mapping, validation clock, transfer weight, uncertainty, cost, expiry, negative evidence; reuse existing registry, no new gate. No PRD changes, fees or real orders.
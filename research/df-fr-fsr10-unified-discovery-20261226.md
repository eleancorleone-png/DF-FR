# FSR10 Unified financial scientific discovery
2026-12-26. Synthesis of FSR01–09 from conversation and prior archives, not newly reread. Literature actually searched: Box Science and Statistics 1976 https://gwern.net/doc/statistics/decision/1976-box.pdf ; King 2004 https://doi.org/10.1038/nature02236 ; King 2009 https://doi.org/10.1126/science.1165620 ; Hase et al https://doi.org/10.1016/j.trechm.2019.02.007 ; Bayesian experimental design https://doi.org/10.1017/CBO9781139565608.030 ; ChemOS 2 https://www.sciencedirect.com/science/article/abs/pii/S2590238524001954 ; Canty Abolhasani https://www.nature.com/articles/s41570-026-00847-2 . Abstracts/excerpts, not exhaustive systematic review.
FSR01 prediction vs utility; 02 conditional information and estimation bias; 03 attribution; 04 lifecycle; 05 identifiability; 06 diversity and shared resources; 07 endogenous feedback; 08 transfer and negative transfer; 09 decision value and complementary tasks. UFSD candidate organizational framework, not unified market law. State S=(knowledge,data,budget,models); evidence updates K'=U(K,e,Z); Bayesian posterior conditional on candidate model set and likelihood, can concentrate on wrong model under misspecification. Objective expected terminal knowledge utility minus experimental cost, not measured scalar. Counterexample two models both predict positive slope when true slope negative: posterior relative preference cannot establish adequacy. Preserve absolute predictive checks, negative evidence, model revision and independent lockbox.
Actual NumPy 2.3.5 run:
```python
import numpy as n
r=n.random.default_rng(20261226); N=2000; T=240; x=r.choice([-1,1],(N,T)); e=r.normal(size=(N,T)); b=n.tile(n.repeat([.6,-.6,.6],80),(N,1)); y=b*x+e
for mode in ['static','expanding','rolling','adaptive']:
 pred=n.zeros_like(y)
 for t in range(20,T):
  z=x*y
  if mode=='static': q=z[:,:20].mean(1)
  elif mode=='expanding': q=z[:,:t].mean(1)
  elif mode=='rolling': q=z[:,t-20:t].mean(1)
  else:
   a=z[:,t-20:t].mean(1); c=z[:,:t].mean(1); q=n.where(abs(a-c)>.45,a,c)
  pred[:,t]=x[:,t]*q
 loss=(y[:,20:]-pred[:,20:])**2; excess=(pred[:,20:]-b[:,20:]*x[:,20:])**2
 print(mode,loss.mean(),excess.mean(),excess[:,60:80].mean(),excess[:,140:160].mean())
```
mode, MSE, excess vs true conditional mean, first 20 post-change excess, second 20 post-change excess:
static 1.5736550318508224 .5708509764740436 1.4783492389572483 .05228054076935531
expanding 1.366095397082929 .3632956258206874 1.1748304966238212 .3279440734867215
rolling 1.1474175852084627 .14417281496633536 .5678646784253047 .565064349480869
adaptive 1.179479831079342 .1762036614862468 .7222628020177271 .5038732797087343
2000 independent paired paths, 480k generated observations, 440k scored per arm, shared inputs, one seed, no independent rerun or CI. x observable at prediction, only prior labels used. Adaptive heuristic loses to rolling overall, no claim of optimality. This is bounded online prediction feedback, not full scientific discovery, no hypothesis generation, cost allocation, market interaction or real execution. Threshold .45 and window20 selected by researcher, no tuning study.
E10 NOT_RUN: reuse D1 qualified persistent closed bars BTC/ETH, freeze dates and fresh lockbox before outcomes, nonoverlap hourly target, source/target semantics and availability, chronological development/validation/test. Four arms frozen baseline, research with no feedback, one-way compile, two-way evidence update, equal resource and data budgets, cash baseline, all attempts logged. Primary paired predictive loss and independently validated decision-changing claims per measured resource (report separate metrics), secondary virtual utility only with qualified execution data, joint time-block bootstrap 7d sensitivity 1/14 Holm, report uncertainty and effective blocks. Positive controls planted regime change and transferable mechanism, negatives null, sign reversal, clones, future leakage, stale negative evidence, misspecified model set. No forced champion. RKA/R23, R31 typed IR, R34 I1/I2/I3/I4, R17/R33/P3 scheduler, FR012 storage, FR050 ledger, FR051 console are prior scoped assets, not newly verified integration. Priority persistent real data -> minimal real research loop -> qualified virtual feedback -> adaptive resource allocation -> optional interactive synthetic market. Existing formal acceptance unchanged, no new global gates, no PRD changes, no fees or real orders.
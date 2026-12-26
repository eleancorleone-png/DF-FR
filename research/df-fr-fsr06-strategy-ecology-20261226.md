# FSR06 Strategy ecology
2026-12-26. FSR01–05 full fixed reports fetched at commits 1f7700cc79f76cfefb08178e6c6c13beb663098a,e7a6b4f061018b56b216a24282d0535074b45191,4d68554be65e4f8f0e103081d28faf58c8eb3898,842c2c71f7e051c782671022a0d96a46d4b941f2,4ec997471cdae2001ef6a66f6ab9c69bc0774449. No prior reruns.
Literature retrieved: Lo AMH https://web.mit.edu/Alo/www/Papers/JPM2004_Pub.pdf ; Scholl et al 2021 https://pmc.ncbi.nlm.nih.gov/articles/PMC8256038/ density dependent strategy returns in toy model; Brock Hommes 1998 https://www.sciencedirect.com/science/article/pii/S0165188998000116 evolutionary switching can destabilize; Khandani Lo 2011 https://www.sciencedirect.com/science/article/pii/S1386418110000261 indirect evidence of common liquidation; Neuman 2023 https://doi.org/10.1111/mafi.12390 shared impact game; Markowitz retrospective https://link.springer.com/article/10.1007/s10479-024-06340-7 covariance estimation; Mouret Clune https://arxiv.org/abs/1504.04909 MAP-Elites user-defined descriptors, not financial proof. Abstracts/excerpts.
Derivations: equal weights n equal variance sigma² equicorrelation rho imply variance sigma²[rho+(1-rho)/n]; common shock adds variance that cannot diversify away. Effective correlation rank tr(C)^2/tr(C²), not independent trial count. Conditional covariance decomposition E Cov(R|S)+Cov(E[R|S]); low normal-regime correlation not tail independence. Counterexample duplicated rules and common shock. Toy shared resource cost k(sum w)^2 versus independent k sum w², fixed total capital, splitting labels cannot create liquidity. General payoff a_i=sum_s p_s mu_is - sum_j B_ij w_j, interaction derivative -B_ij, signs model dependent. Replicator dw_i/dt=w_i(a_i-w·a) for normalized weights, not actual capital accounting; zero weights absorbing without exploration. Rock-paper-scissors antisymmetric B with equal intrinsic payoffs gives conserved product of positive weights, no convergence guarantee. Niche coverage is not independent alpha; marginal library value under fixed budget U(L+i)-U(L), nonnegative only if optional addition and unchanged feasible set, search cost may reverse. 
Actual container Python NumPy 2.3.5:
```python
import numpy as np
r=np.random.default_rng(20261226)
N=200000
shock=r.random(N)<.05
z=r.normal(size=(N,8))
for rho in [0,.5,.95,1]:
 x=2+np.sqrt(rho)*z[:,:1]+np.sqrt(1-rho)*z[:,1:7]-8*shock[:,None]
 p=x.mean(1); c=np.corrcoef(x[~shock].T)
 print(rho,p.mean(),p.std(),np.mean(np.all(x<0,axis=1)),np.mean(p[shock]),np.mean(p<-5),np.trace(c)**2/np.sum(c*c))
for n in [1,2,4,8]:
 w=np.ones(n)/n
 print(n,3-2*w.sum()**2,3-2*np.sum(w*w))
```
rho, mean, sd, all-negative probability, shock conditional mean, portfolio below -5 probability, normal-regime effective rank:
0 1.60244467 1.78602628 .04971 -6.00026419 .04942 5.99977839
.5 1.60190507 1.90023753 .04989 -6.00361089 .04515 2.66293241
.95 1.60165442 1.99676908 .059815 -6.00477885 .04205 1.08829552
1 1.60160853 2.00709963 .07126 -6.00484239 .041805 1
Crowding arithmetic n=1,2,4,8 shared net 1,1,1,1 independent net 1,2,2.5,2.75. Paired scenarios same 200k iid observations, six toy strategies, no fitted models, no independent rerun, no market inference. Threshold tail probability can decrease with increasing variance in shock regime because threshold above conditional mean; no universal monotonic tail ordering.
E06 NOT_RUN: D1 qualified BTC/ETH closed bars hourly nonoverlap, frozen long/cash <=1x library, same capital and evaluation budget. Freeze dates before outcomes, fresh lockbox or joint preregistration FSR01–05. Compare top-k development score, equal-weight, behavioral deduplication, quality-diversity archive with fixed descriptors (exposure, turnover, conditional residual payoff) and same candidate evaluations; no forced fill of niches, cash baseline. Fit descriptors on development only; causal FSR05 state probabilities, FSR03 factor residuals, FSR04 lifecycle. Report joint losses, conditional expected shortfall with minimum tail sample, effective rank, signal overlap, niche coverage, turnover, incremental utility and compute. Joint time block bootstrap 7-day primary 1/14 sensitivity, Holm, effect sizes, effective blocks, inconclusive if inadequate. H1 behavioral diversity improves effective rank; H2 normal correlation underestimates joint stress; H3 QD improves heldout coverage/utility at equal budget; H4 shared liquidity reduces joint capacity vs isolated simulations. H4 only D2/D3 qualified virtual shared book, same total capital and simultaneous intents, no endogenous impact inference from historical replay; separate calibrated interactive synthetic model. External crowding not identified from internal overlap. Negative controls clones, common shock, no signal, future leakage; positive complementary payoff niches. Record all trials and lineage; no new mandatory gate, PRD change, real trades or paid resources.
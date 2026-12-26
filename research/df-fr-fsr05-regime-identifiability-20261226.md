# FSR05 — Market regime identifiability and cognition boundaries
2026-12-26. FSR01–04 fixed commits 1f7700cc79f76cfefb08178e6c6c13beb663098a, e7a6b4f061018b56b216a24282d0535074b45191, 4d68554be65e4f8f0e103081d28faf58c8eb3898, 842c2c71f7e051c782671022a0d96a46d4b941f2 actually fetched in full; prior experiments not rerun.
## Literature actually retrieved
Hamilton 1989 https://doi.org/10.2307/1912559 latent Markov shifts; Rabiner 1989 https://www.fceia.unr.edu.ar/prodivoz/Rabiner_1989.pdf forward/backward; Ang Timmermann 2012 https://www.nber.org/papers/w17182 regime-dependent financial moments and filtering; Gassiat Cleynen Robin https://arxiv.org/abs/1306.4657 finite stationary HMM identification up to permutation under full rank transition, linearly independent emissions and positive stationary weights; Gassiat et al 2020 https://jmlr.org/papers/v21/19-802.html general state space translation models under specific assumptions; Horvath Issa Muguruza 2024 https://doi.org/10.21314/JCF.2024.005 Wasserstein clustering empirical distributions. Abstracts/excerpts, not proof of discrete real market regimes.
## Derivations and counterexamples
Equal-prior single-observation Bayes error=(1-TV(P0,P1))/2; Gaussian emissions N(-d,1),N(d,1) yield accuracy Phi(d). Distinguish parameter identifiability up to permutation from finite sample estimation, filtering, forecasting and decision utility. Identical emissions and independent observation noise render latent chain unobservable even with persistent transitions; arbitrary transition matrices yield same iid observation law. Label swapping leaves likelihood invariant. Continuous volatility can be partitioned into arbitrary bins without true discrete states. Perfect volatility state recognition need not predict return direction (FSR01). Filtering p_t=P(S_t|X_1:t), smoothing uses future observations and is retrospective only. With symmetric switch q, next probability q+(1-2q)p_t; even perfect current state knowledge gives next-state accuracy at most 1-q for q<=.5. For long/cash stylized payoff +1 in next state 1 and -1 in state 0, fixed per-active-period cost .2, conditional net expectation 2p_next-1-.2; optimal risk-neutral action iff p_next>.6. This is toy decision utility, not actual execution. General finite actions choose max posterior expected utility; hard MAP labels need not optimize utility. State accuracy and economic value are distinct.
## Actual synthetic execution
Container NumPy 2.3.5, seed 20261226, 1000 independent 300-period paths, q=.05, shared states and noise across d, known true parameters (oracle), no fitting. Reproduction:
```python
import numpy as n
r=n.random.default_rng(20261226); N=1000; T=300; q=.05
s=n.zeros((N,T),int); s[:,0]=r.integers(2,size=N)
flips=r.random((N,T-1))<q
s[:,1:]=(s[:,0,None]+n.cumsum(flips,axis=1))%2
e=r.normal(size=(N,T))
for d in [0,.25,.5,1,2]:
 x=(2*s-1)*d+e; f=n.zeros_like(x); pred=n.full(N,.5)
 for t in range(T):
  pred=q+(1-2*q)*pred
  odds=n.log(pred/(1-pred))+2*d*x[:,t]
  pred=1/(1+n.exp(-odds)); f[:,t]=pred
 sm=f.copy()
 for t in range(T-2,-1,-1):
  p=q+(1-2*q)*f[:,t]
  sm[:,t]=f[:,t]*((1-q)*sm[:,t+1]/p+q*(1-sm[:,t+1])/(1-p))
 a=f>=.5; z=sm>=.5; nxt=q+(1-2*q)*f[:,:-1]
 act=nxt>.6; payoff=(2*s[:,1:]-1)*act
 print(d,n.mean(a==s),n.mean(z==s),n.mean((nxt-s[:,1:])**2),act.mean(),payoff.mean())
 if d>0:
  delays=[]
  for i,j in n.argwhere(flips):
   t=j+1; end=min(t+10,T)
   later=n.flatnonzero(flips[i,t:end-1])
   end=t+later[0]+1 if len(later) else end
   hits=n.flatnonzero(a[i,t:end]==s[i,t])
   delays.append(int(hits[0]) if len(hits) else -1)
  print(len(delays),n.mean(n.array(delays)<0),n.median(n.array(delays)[n.array(delays)>=0]))
```
Observed d,filter accuracy,smooth accuracy,next Brier,active fraction,gross toy payoff:
0,.49932,.49932,.25,0,0
.25,.70364,.75827,.20502,.36073,.16752
.5,.82697,.88506,.14816,.44312,.28745
1,.93414,.96588,.08778,.48224,.38824
2,.99173,.99666,.05281,.49742,.44154
14955 transitions shared; d=.25/.5/1/2 missed within min(10 periods,next switch,end) .19559/.11401/.04560/.00488; median first correct classification among detected 1/1/1/0 periods. This metric can count lucky guesses and does not require sustained correct detection; censored short episodes included in missed fraction. Net toy payoff gross minus .2*active fraction, approximately 0/.095374/.198826/.291792/.342056. 300k unique latent observations, five paired emission scenarios, not 1.5m independent samples. No independent rerun or real market evidence.
## E05 proposed NOT_RUN
D1 qualified BTC/ETH closed bars, hourly nonoverlap future targets, trailing return/realized volatility/volume only; freeze dates, causal feature availability, train-only scaling, chronological 60/20/20 or fresh holdout if FSR01–04 exposed. Compare no-state baseline, trailing volatility quantile rule, k-means trailing windows, Gaussian HMM K=2/3/4, continuous EWMA volatility model; optional Wasserstein clustering challenger only if justified. Freeze fitting seeds, attempts, convergence and occupancy criteria, label alignment by training emission moments (ambiguous labels UNKNOWN), never use future outcomes for alignment. Filter/predict only; smoothing separately labeled retrospective diagnostic. Prefix invariance test with frozen parameters, append future observations and verify past online outputs unchanged. Synthetic controls identical emissions, label swap, continuous volatility without discrete states, abrupt/short regimes, parameter mismatch. Real latent truth unavailable: compare heldout observable predictive log score, Brier for observable volatility event, calibration, stability across seeds/windows, state occupancy, transition alerts, decision latency and cost; no real-state accuracy claim. Compare same frozen strategy library static vs hard-state vs posterior-weighted suitability vs abstention, equal data/budget, D1 descriptive reference returns and cost sensitivity only, qualified virtual execution separately D2/D3. Primary hypotheses H1 incremental observable predictive gain vs continuous/no-state baseline; H2 online vs retrospective gap in synthetic truth; H3 posterior utility improves heldout decision metric over hard labels; H4 state conditioning explains FSR04 decay via occupancy vs within-state changes (descriptive not causal). Joint time block bootstrap 7-day primary 1/14 sensitivity, Holm, effect sizes, effective blocks, INCONCLUSIVE if inadequate. No forced state count or winner. RKA fields model version, state probability vector, forecast horizon, availability clock, entropy, training scope, transition uncertainty, applicability evidence, UNKNOWN and expiry. Reuse existing market cognition and registry, no new mandatory gate, no PRD change, paid resources or real orders.
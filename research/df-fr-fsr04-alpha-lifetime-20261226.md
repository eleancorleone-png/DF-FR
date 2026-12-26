# FSR04 — Alpha lifetime and decay
2026-12-26. FSR01–03 fixed commits 1f7700cc79f76cfefb08178e6c6c13beb663098a, e7a6b4f061018b56b216a24282d0535074b45191, 4d68554be65e4f8f0e103081d28faf58c8eb3898 read in full. Prior experiments not rerun.
Literature retrieved: Lo 2004 https://web.mit.edu/Alo/www/Papers/JPM2004_Pub.pdf ; McLean Pontiff 2016 https://doi.org/10.1111/jofi.12365 97 equity predictors, 26% OOS and 58% post-publication decline, not crypto lifetime estimates; Neely Weller Ulrich 2009 FX rule decay https://www.cambridge.org/core/journals/journal-of-financial-and-quantitative-analysis/article/abs/adaptive-markets-hypothesis-evidence-from-the-foreign-exchange-market/9D336CDCA83233819EB5CDD0F4BC0DAA ; Kim et al 2011 https://doi.org/10.1016/j.jempfin.2011.08.002 ; ADWIN https://doi.org/10.1137/1.9781611972771.42 ; structural break versus online monitoring https://www.bankofengland.co.uk/-/media/boe/files/working-paper/2009/multivariate-methods-for-monitoring-structural-change.pdf ; Kaplan Meier https://doi.org/10.1080/01621459.1958.10501452 ; Howard et al confidence sequences https://www.stevehoward.org/ . Abstracts/excerpts only.
Derivations: exponential gross alpha a exp(-lambda t), half life ln2/lambda; fixed positive cost c<a economic crossing ln(a/c)/lambda; not universal decay. Counterexamples: constant gross edge with increasing cost; two regimes with unchanged conditional edge but declining occupancy; unchanged mean with higher variance causes false alarms. Distinguish signal horizon, calendar decay, capacity, cost, structural change. For bounded or conditionally subGaussian standardized residual X with conditional mean >=0 and variance proxy 1 under null, E_t=exp(-eta sum X -t eta^2/2) nonnegative supermartingale, Ville crossing 1/delta controls anytime false alarm under assumptions; unknown baseline, serial dependence and volatility violate naive calibration. Across assets/versions allocate delta budgets with sum <= global delta; resets require new budget. CUSUM is diagnostic not automatically anytime-valid.
Actual Python run:
```python
import numpy as np
r=np.random.default_rng(20261226); N=5000; T=200
for mode in ['stable','drop','gradual','variance']:
 x=r.normal(size=(N,T))
 if mode=='drop': x[:,100:]-=.5
 if mode=='gradual': x[:,100:]-=np.linspace(0,.5,100)
 if mode=='variance': x[:,100:]*=2
 for h in [5,10,15]:
  s=np.zeros(N); first=np.full(N,T+1)
  for t in range(T):
   s=np.maximum(0,s-x[:,t]-.25); first[(first==T+1)&(s>=h)]=t+1
  eligible=first>100; detected=eligible&(first<=T)
  print(mode,h,round(np.mean(first<=100),4),round(np.mean(first<=T),4),round(detected.sum()/eligible.sum(),4),np.median(first[detected]-100) if detected.any() else None)
```
mode,h,pre100 alarm,all200 alarm,conditional post100 alarm,median delay among detected:
stable 5 .4902 .7446 .499 41
stable 10 .037 .0818 .0465 45
stable 15 .0016 .0054 .0038 32
drop 5 .5166 1 1 12
drop 10 .04 .989 .9885 29
drop 15 .0028 .9412 .941 46
gradual 5 .5048 .986 .9717 46
gradual 10 .0386 .674 .6609 77
gradual 15 .0026 .3272 .3254 87
variance 5 .5004 .999 .998 12
variance 10 .0386 .807 .7993 35
variance 15 .0022 .4258 .4245 50
20k paths, thresholds paired within mode, separate draws across modes; one RNG seed, no independent rerun, thresholds not calibrated to target, known baseline, no market evidence. Delay conditional on detection excludes missed paths, not unconditional performance. Variance-only alerts false for mean-decline target, valid for distribution-change target.
E04 proposed NOT_RUN: D1 BTC/ETH closed bars, frozen FSR01–03 predictors and matched factor baselines, nonoverlapping hourly targets, daily aggregate paired loss gain and descriptive reference residual returns separately. D2/D3 qualified costs only for economic survival. Freeze dates and untouched prospective or jointly registered holdout; no adaptive reuse. Compare fixed rolling mean, CUSUM, variance-aware detector, optional ADWIN with bounded loss and declared assumptions. Offline break estimation retrospective only. Calibration on development blocks and synthetic stable/AR/heteroskedastic/gradual/abrupt/recovery cases; freeze thresholds targeting <=5% family alarm over declared 90-day horizon, independent calibration verification, no guarantee under unknown dependence. Report false alarm, missed detection, delay with censoring, downtime, recovery and resource cost. Real changes latent: report alerts not true detection accuracy unless planted or independent adjudication; compare future frozen outcomes after alert versus matched no-alert controls, not causal proof. H1 mean detector confounded by variance; H2 variance-aware method improves matched false alarm/delay tradeoff; H3 state-conditioned edge more stable than unconditional; H4 expiry/revalidation improves prospective virtual utility versus fixed expiry and never-expire, equal budgets. Survival event defined operationally before data; right censor at observation end, interval censor between assessments, competing risks for data failure/cost/retirement, informative censoring and related strategy lineages preclude naive KM inference; no estimated market lifetime yet. Lifecycle candidate VALIDATED_SCOPED -> WATCH -> SUSPENDED -> REVALIDATION -> VALIDATED_SCOPED or RETIRED; data outage separate UNKNOWN, no evidence deletion, recovery fresh data and version, no automatic real trading. RKA fields validation window, scope, monitor version, budget, evidence timestamp, censor reason, review due, lineage. Reuse existing registry, no mandatory new gate, no PRD changes or fees.
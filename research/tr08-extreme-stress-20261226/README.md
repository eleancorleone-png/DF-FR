# TR08 extreme stress — 2026-12-26
Read TR01–06 current blobs 6896693986c02ab99882f210bfa8c71d6e520815,512028ac89318fd6f1c27b662f90a47a4348af98,53309d12f1bf0072cb380832d26fb61c2273d688,1d65ed0ef502475a8a2f1d04db36827387416bd0,80830b9f685a15923fd661ad4dc24a74e03a4ee0,342b9bbac8c9699a8003961a6dd8ebce23202519; TR07 fixed diff afb147a94477c39acf44365610c8b14e0882a226; PL05 blob b44ae2024f4f41e870a8075ff3b37bd250f44e18; PL02 fixed f7074fffe6d39ead6d33d03b56a9837f302c5ca2; Dot weekly risk d53f5ce06fe63aa83d9ccdcd79998d10e3b50360: 327936 independent ledger checks, 128 unknown equity samples, continuous risk unknown. R/FSR/ER not reread.
Sources actually searched: https://www.nber.org/papers/w12939 liquidity spirals; https://hyperliquid.gitbook.io/hyperliquid-docs/trading/auto-deleveraging venue ADL; https://nautilustrader.io/docs/latest/concepts/backtesting/fill-models/ synthetic liquidity and consumption caveats. No historical crisis replay, no pinned native runtime.
Executed Python:
```python
import numpy as np
rng=np.random.default_rng(8808); n=4096; T=80
z=rng.standard_t(5,(n,T,3))/np.sqrt(5/3); c=rng.standard_t(5,(n,T,1))/np.sqrt(5/3)
for crisis in [False,True]:
 rho=np.full(T,.2); vol=np.full(T,.012)
 if crisis: rho[30:40]=.95; vol[30:40]=.06
 r=vol[None,:,None]*(np.sqrt(rho)[None,:,None]*c+np.sqrt(1-rho)[None,:,None]*z)
 if crisis:r[:,30,:]-=.22
 for constrained in [False,True]:
  for gross in [1,3]:
   E=np.ones(n)*1000; pos=np.tile(np.array([.5,.3,.2])*gross*1000,(n,1)); peak=E.copy(); dd=np.zeros(n); hit=np.zeros(n,bool); missing=0; cost=np.zeros(n)
   for t in range(T):
    E+=(pos*r[:,t]).sum(1); pos*=1+r[:,t]; trigger=(E<=.02*abs(pos).sum(1))&(abs(pos).sum(1)>0); hit|=trigger
    exit_intent=hit | (t>=30 if crisis else False)
    cap=0 if constrained and crisis and 30<=t<35 else (.15 if constrained and crisis and t<40 and t>=35 else 1.)
    close=pos*exit_intent[:,None]*cap; fee=abs(close).sum(1)*(.005 if constrained and crisis and 30<=t<40 else .0005); E-=fee; cost+=fee; pos-=close
    if constrained and crisis and 30<=t<35:missing+=n
    peak=np.maximum(peak,E); dd=np.maximum(dd,1-E/peak)
    assert np.all(pos>=-1e-9)
   print(crisis,constrained,gross,round(np.mean(E/1000-1),5),round(dd.mean(),5),int(hit.sum()),int((E<0).sum()),round(cost.mean(),3),missing)
```
Actual stdout:
```
False False 1 -0.00073 0.08207 0 0 0.0 0
False False 3 -0.00218 0.2309 0 0 0.0 0
False True 1 -0.00073 0.08207 0 0 0.0 0
False True 3 -0.00218 0.2309 0 0 0.0 0
True False 1 -0.22021 0.24544 0 0 0.39 0
True False 3 -0.66062 0.69632 241 155 1.17 0
True True 1 -0.22392 0.31502 0 0 2.339 20480
True True 3 -0.67175 0.89299 1471 905 7.018 20480
```
Columns crisis, constrained, gross, mean return, mean max DD, accounts ever crossing 2% MM proxy, negative terminal equity, mean exit fee, tagged missing observations. Normal arms duplicated; normal terminal mark vs crisis exit, not identical exit policy. Crisis exit scheduled exogenously at t30, no prediction. Correlation and volatility jointly changed, no separate causal attribution. Fee and liquidity jointly changed. Missing counter is only a tag: simulator still sees true marks and does not simulate strategy receipt or recovery. No actual data outage experiment, ADL, endogenous cascade, exchange insolvency, tier rules, funding, or short positions. No actual historical evidence for parameters. No entry fees. No native runtime. Negative equity retained. 
Minimal reuse: existing PL pool risk, native fill model with explicitly finite depth, TR05 visibility and TR06 cost ledger; stress overlays as immutable scenario inputs, preserve true mark vs observed mark, missing remains unknown, no assumed fills during outage, reconcile orders/positions after recovery, ADL as venue-specific exogenous position event until calibrated, no duplicate engine. Historical replay and endogenous feedback separate future experiments. No PRD change, Dot interruption, new gate or real orders.

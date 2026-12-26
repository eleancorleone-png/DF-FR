# TR04 market impact — 2026-12-26
Read TR01 87fbbe1f09b9073158f0399fc70afff05def3dcd, TR02 1e195094091d88b1685c24b08b81c8b53a2b48fe, TR03 f5003576d8018bbdb841e039d1a4f77191691c7a, R25 f566e1800f53f9727aeb47937caa8c629b5132da, PL04 b29d4e00754df566f5721889d2993a4aad8f6cfe, native book 8adea3fc2ee7fa963bc2d898560ea0f475b37e6c. FSR not reread. Sources actually searched: https://studylib.net/doc/10892813/optimal-execution-of-portfolio-transactions-%E2%88%97-robert-almgren ; https://studylib.net/doc/27599915/almgren-tcost (3/5 temporary trade-rate exponent in sample, not universal square root); https://www.mit.edu/~wangj/pap/ObizhaevaWang13.pdf ; https://www.tandfonline.com/doi/full/10.1080/1350486X.2022.2161588 . 
Executed Python:
```python
import numpy as np
rng=np.random.default_rng(7404); n=2048; T=10
mid=np.cumsum(rng.normal(0,8,(n,T)),axis=1); mid[:,0]=0
vol=rng.lognormal(np.log(20000),.5,(n,T)); depth=vol*.2
for Q in [1000,10000,100000]:
 for mode in ['immediate','twap','participation']:
  rem=np.full(n,float(Q)); transient=np.zeros(n); permanent=np.zeros(n); cost=np.zeros(n); static=np.zeros(n); impact=np.zeros(n)
  for t in range(T):
   desired=rem if mode=='immediate' and t==0 else np.zeros(n) if mode=='immediate' else np.minimum(rem,Q/T) if mode=='twap' else np.minimum(rem,.15*vol[:,t])
   q=np.minimum(desired,depth[:,t]); transient*=.6
   s=2+10*q/depth[:,t]; i=transient+permanent+15*np.sqrt(q/vol[:,t]); static+=q*s; impact+=q*i; cost+=q*(mid[:,t]+s+i+5); rem-=q; transient+=10*q/vol[:,t]; permanent+=3*q/vol[:,t]
  short=(cost+rem*mid[:,-1])/Q
  assert np.all(rem>=-1e-8)
  print(Q,mode,*(round(float(x),3) for x in [1-rem.mean()/Q,static.mean()/Q,impact.mean()/Q,short.mean(),np.quantile(short,.95)]))
```
stdout (Q, policy, completion fraction, static bp, incremental impact bp, mean shortfall bp, p95 shortfall bp):
```
1000 immediate 1.0 4.867 3.479 13.34 17.904
1000 twap 1.0 2.283 1.233 8.671 33.515
1000 participation 1.0 4.827 3.465 13.281 17.718
10000 immediate 0.441 5.227 2.933 10.487 33.183
10000 twap 1.0 4.821 4.854 14.83 39.61
10000 participation 1.0 8.935 6.88 20.947 34.775
100000 immediate 0.045 0.54 0.302 1.283 41.167
100000 twap 0.447 5.303 5.177 12.912 46.525
100000 participation 0.342 3.245 3.253 8.412 43.994
```
2048 common paths x9 policies/sizes x10 steps. Q is intended quote notional proxy, not account capital. Buy only, fixed reference notional, linear bp approximation. Synthetic depth cost, incremental impact assumed separate, no empirical calibration; possible overlap in real data. Current bucket volume assumed observable capacity proxy, not causal actual future volume. Transient decay .6, permanent additive state affects later execution only, not market feedback or terminal mark; shortfall includes unfilled opportunity proxy at exogenous terminal mid, no forced fill. Low cost with low completion not superior. No strategy returns or economic capacity qualification. No native runtime or new fixed source read; reuse prior TR03 rc11 source evidence for liquidity consumption, native static book 23040 comparisons. Use native covered quantity/price and remaining, optional incremental impact scenario calibrated separately to avoid double count, track completion and shortfall including opportunity cost, retain existing ledger. Do not add second engine. No PRD change, Dot interruption, new gate or real trading.

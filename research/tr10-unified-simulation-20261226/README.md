# TR10 unified simulation, 2026-12-26
Read TR01–09 and PL01–05 README contents from default branch, blobs respectively 6896693986c02ab99882f210bfa8c71d6e520815,512028ac89318fd6f1c27b662f90a47a4348af98,53309d12f1bf0072cb380832d26fb61c2273d688,1d65ed0ef502475a8a2f1d04db36827387416bd0,80830b9f685a15923fd661ad4dc24a74e03a4ee0,342b9bbac8c9699a8003961a6dd8ebce23202519,4ce20b8bcdc019f6b9178d935c2848e5f94491c8,d45e887d1eb9641967dca771f93faad11fc9a0ca,6881b2ffb859ba66adeb8dc1968b7f50aebf86a8; c0867d844d4319037580d89e3881ee3c047530c7,645246315cdeb9dbcef4094635484adbc8bba750,d159dc5c6bb9b09bbe490ca654114ecda91e12d6,b8786a7d3fdae80f5dc3272f3a4fde1c307e1acb,b44ae2024f4f41e870a8075ff3b37bd250f44e18. Reviewed R25, FSR10, ER08 and live research index blob f513e25ee3e7d451bcfbc09ea76c87f0103972e6; index A HOLD B NOT_RUN C NOT_AUTHORIZED eligible 0. Not exhaustive R/FSR/ER or independently latest commit check. R25 64 native IOC new plus 32 prior; FSR10 rolling beats adaptive in scoped synthetic prediction; ER08 wealth-weighted interaction not self-financing ledger.
External actual web investigation: https://nautilustrader.io/docs/latest/concepts/architecture/ ; https://nautilustrader.io/docs/latest/concepts/backtesting/execution-flow/ ; https://github.com/nautechsystems/nautilus_trader/blob/develop/docs/concepts/backtesting/fill-prices-and-matching.md ; https://nautilustrader.io/docs/latest/concepts/behavioral_models/ . Current docs not rc11 runtime proof. Historical replay immutable, liquidity consumption distinct from endogenous impact. 
Actual Python run:
```python
import numpy as np
from itertools import product
r=np.random.default_rng(1010); n=4096; T=60
signal=r.choice([-1,1],(n,T,2)); demand=r.uniform(100,700,(n,T,2)); depth=r.uniform(100,900,(n,T)); shock=r.normal(0,.008,(n,T)); edge=.002*signal.mean(2); ret=shock+edge
for capital,liquidity,cost in product([0,1],repeat=3):
 E=np.full(n,1000.); peak=E.copy(); dd=np.zeros(n); filltotal=0.; excess=0; fees=0.
 for t in range(T):
  q=demand[:,t,:].copy(); budget=np.maximum(E,0)
  if capital:q*=np.minimum(1,budget/np.maximum(q.sum(1),1e-9))[:,None]
  if liquidity:q*=np.minimum(1,depth[:,t]/np.maximum(q.sum(1),1e-9))[:,None]
  excess+=int((q.sum(1)>budget+1e-8).sum()); filltotal+=q.sum()
  signed=(q*signal[:,t,:]).sum(1); fee=q.sum(1)*.001 if cost else np.zeros(n); impact=q.sum(1)*.0005 if cost else np.zeros(n)
  E+=signed*ret[:,t]-fee-impact; fees+=fee.sum(); peak=np.maximum(peak,E); dd=np.maximum(dd,1-E/peak)
  if capital:assert np.all(q.sum(1)<=budget+1e-8)
  if liquidity:assert np.all(q.sum(1)<=depth[:,t]+1e-8)
 print(capital,liquidity,cost,round(E.mean()-1000,4),round(dd.mean(),5),round(filltotal/(n*T),3),excess,round(fees/n,4))
```
stdout:
```
0 0 0 47.8616 0.02461 799.672 48640 0.0
0 0 1 -24.1088 0.05258 799.672 58193 47.9803
0 1 0 27.9003 0.01552 464.828 0 0.0
0 1 1 -13.9342 0.03178 464.828 0 27.8897
1 0 0 46.4053 0.02379 774.509 0 0.0
1 0 1 -23.0854 0.05024 767.172 0 46.0303
1 1 0 27.9003 0.01552 464.828 0 0.0
1 1 1 -13.9342 0.03178 464.828 0 27.8897
```
Columns capital cap, shared depth cap, cost, mean terminal PnL, mean sampled DD, mean gross filled notional per step, count of account steps above 1x equity, mean explicit fee. 4096 paired paths x60 x8 =1966080 account steps. Two strategies share one account. Planted edge depends on both signals; no empirical alpha. Each step independent round trip proxy, no persistent position, no real order state, no funding, margin tiers, queue, delay or crisis. Cost combines 10bp fee and 5bp impact proxy per gross round trip, no endogenous impact. Gross depth shared across sides deliberately conservative, not real book. Capital cap before depth cap; depth dominates in this sample so capital adds no effect when depth enabled; not general. No allocation learning or netting execution test. No full TR mechanism ablation.
Minimal delivery: (1) preserve existing data provenance and ledger; native engine is authoritative for verified order/fill state, one accounting writer, ledger independent replay/comparator; (2) native IOC first, extend long/short, fees, funding, margin and protection by bounded runtime parity; (3) shared capital reservation by account/pool and pending order, allocate fills to strategies, sum attribution to venue account, no double use of liquidity, netting only where semantics allow; (4) optional queue/latency/impact overlays with explicit data availability and independent calibration; (5) TCA read-only attribution, never deduct implicit costs twice, opportunity cost not cash; (6) stress and venue rules as versioned inputs, unknown historical rules remain unknown; (7) fast screen vs precision replay, preserve zero champion and out-of-sample isolation. No new engine or gates, no PRD change, no Dot interruption, no real orders. Fixed runtime and latest engineering status beyond index unverified. Prior archive claims not independently rerun.
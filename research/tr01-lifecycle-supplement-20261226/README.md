# TR01 lifecycle supplement — 2026-12-26
Actual targeted read: R25 f566e1800f53f9727aeb47937caa8c629b5132da (64 new native IOC cases, 32 reused anchors); FSR10 041008e1aed26dac27ed5700e85a75a1da9ca98f; ER08 18697a6d9e49b4c43afaae402c01bdbba3bf028c; PL01–05 fixed archives af5c366c25727571b3d7fb44fd7697dc60956613, f7074fffe6d39ead6d33d03b56a9837f302c5ca2, d53e139428092846c38ba6dcc63d78ad914752f8, b29d4e00754df566f5721889d2993a4aad8f6cfe, cd7d6333904aee057f3ab31a67c55d7fe3d0771b. Not exhaustive R/FSR/ER review.
Actual external search: https://doi.org/10.1016/j.finmar.2013.07.001 (stop loss conditional value); https://nautilustrader.io/docs/latest/concepts/backtesting/fill-prices-and-matching/ (gap vs continuous trigger, mark not executable); https://nautilustrader.io/docs/latest/concepts/orders/advanced/ ; https://github.com/nautechsystems/nautilus_trader/issues/5914 (reported rc9 partial bracket reopen; rc11 status unknown). Latest docs not pinned. Fixed rc11 source crates/model/src/orders/stop_market.rs blob 350a5fb4b361c39fa07902526064341c733160bf actually read; trigger price/type, reduce_only, trigger state fields present, not matching behavior proof.
## Actual Python code, rerun twice
```python
import numpy as np
from fractions import Fraction as F
rng=np.random.default_rng(6101); P,T=512,120
r=rng.normal(0,.025,(P,T)); s=rng.choice([-1,1],(P,T)); r+=rng.choice([0.,-.15,.15],(P,T),p=[.98,.01,.01]); quality=rng.random((P,T))<.55
for edge in [False,True]:
 d=np.where(quality,np.sign(r),-np.sign(r)) if edge else s
 # planted signal, not causal market predictor; size uses only prior returns
 a=np.where(np.column_stack([np.zeros(P),r[:,:-1]])*d>0,1.5,.5)
 # paired cross-sectional exposure normalization at each time, not deployable policy
 a/=a.mean(axis=0)
 for name,w in [('fixed',d),('dynamic',d*a)]:
  turnover=np.abs(np.diff(np.column_stack([np.zeros(P),w,np.zeros(P)]),axis=1)).sum(1)
  gross=(w*r).sum(1); cost=.0005*turnover
  print(edge,name,round(abs(w).mean(),8),round(gross.mean(),8),round(cost.mean(),8),round((gross-cost).mean(),8))
for side in [-1,1]:
 for gap in [0,5,20]:
  for fill in [F(0),F(1,4),F(1)]:
   entry=F(100); trigger=entry-side*5; execution=trigger-side*gap; q=F(10); closed=q*fill; remaining=q-closed
   realized=side*closed*(execution-entry); unrealized=side*remaining*(execution-entry)
   assert realized+unrealized==side*q*(execution-entry)
   assert remaining>=0
print('gap_partial_cases',18)
```
stdout:
```
False fixed 1.0 0.01032737 0.05979492 -0.04946755
False dynamic 1.0 0.01265934 0.07519742 -0.06253808
True fixed 1.0 0.26675467 0.06058594 0.20616873
True dynamic 1.0 0.26888364 0.07431732 0.19456632
gap_partial_cases 18
```
512 paths x120 x4. Columns edge, policy, average absolute exposure, additive gross return, turnover cost proxy, additive net return. Planted direction uses future return sign, positive control only. Cross-sectional normalization is not deployable single account sizing. Turnover in exposure weights not actual quantity trades, no funding, compounding, margin or native fills. No statistical inference. 18 Fraction cases verify accounting identity only. Example long 10 at100 stop95 gap execution75, fill25%: realized -62.5, remaining7.5 unrealized -187.5, total -250 vs naive -50. No fee in this example. Stop-limit may remain unfilled; no assumed liquidity. No actual trailing/time/volatility exit comparison in this supplement.
## Minimal implementation
Reuse existing R25 IOC native partial fill and ledger. Native stop/limit/trailing/bracket candidates after fixed runtime verification. Separate intent, trigger, fill, cancel, remaining position and risk. Track actual filled quantity, not requested size; on every parent fill reconcile protective children; test late parent fill after child closes, cancel/fill race, reduce-only, restart, gap and zero liquidity. Do not assume rc9 issue applies to rc11. Use native callbacks rather than duplicate matching. Strategy layer outputs target exposure and exit policy (fixed, trailing, volatility, time, signal invalidation); these remain research candidates, not validated superiority. No PRD changes, no Dot interruption, no new gate, no real trading.

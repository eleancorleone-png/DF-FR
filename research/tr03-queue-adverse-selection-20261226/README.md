# TR03 queue and adverse selection — 2026-12-26
Read fixed TR01 87fbbe1f09b9073158f0399fc70afff05def3dcd, TR02 1e195094091d88b1685c24b08b81c8b53a2b48fe, R25 f566e1800f53f9727aeb47937caa8c629b5132da, native book 8adea3fc2ee7fa963bc2d898560ea0f475b37e6c (23040 static comparisons, 12 partial). FSR not reread this round.
Sources: https://arxiv.org/abs/1312.0563 ; https://hftbacktest.readthedocs.io/en/latest/order_fill.html ; https://hft.readthedocs.io/en/latest/reference/queue_models.html ; https://nautilustrader.io/docs/latest/concepts/backtesting/fill-models/ . HftBacktest risk averse and probabilistic queue concepts, not exact implementation here. Latest docs not pinned. Fixed rc11 crates/backtest/src/exchange.rs blob ae38046dd707c72c596bc3c4cc3b9074629ff623 actually read, queue_position and liquidity_consumption passed to matching engine. Native runtime not tested. HftBacktest fixed dependency version not verified.
## Executed Python
```python
import numpy as np
rng=np.random.default_rng(7303); n=10000; T=20; Q=5
A=rng.integers(5,31,n); H=rng.integers(0,9,n); toxic=rng.random(n)<.35
trade=rng.poisson(np.where(toxic,2.8,.8)[:,None],(n,T)); cancel=rng.poisson(1.2,(n,T)); u=rng.random((n,T)); expiry=rng.integers(5,T+1,n)
markout=np.where(toxic,-.08,.04)+rng.normal(0,.02,n)
for mode in ['touch','front_cancel','probability','trade_only','hidden_stress']:
 a=A.copy().astype(float)+(H if mode=='hidden_stress' else 0); f=np.zeros(n)
 for t in range(T):
  active=t<expiry; c=cancel[:,t]*active; v=trade[:,t]*active
  if mode=='front_cancel': a=np.maximum(0,a-c)
  if mode=='probability': a=np.maximum(0,a-c*(u[:,t]<a/(a+20)))
  if mode=='touch': delta=np.where(v>0,Q-f,0)
  else: delta=np.minimum(Q-f,np.maximum(0,v-a))
  a=np.maximum(0,a-v); f+=delta
 assert np.all((f>=0)&(f<=Q))
 if mode!='touch': assert np.all(f<=np.sum(trade*(np.arange(T)<expiry[:,None]),axis=1))
 print(mode, 'any',round(np.mean(f>0),4),'full',round(np.mean(f==Q),4),'partial',round(np.mean((f>0)&(f<Q)),4),'qty',round(f.mean(),4),'toxic_share',round(np.sum(f*toxic)/f.sum(),4),'net_per_intent',round(np.mean(f*(markout+.02-.005)),6))
```
Actual stdout:
```
touch any 0.9981 full 0.9981 partial 0.0 qty 4.9905 toxic_share 0.3582 net_per_intent 0.059394
front_cancel any 0.766 full 0.5727 partial 0.1933 qty 3.3441 toxic_share 0.4897 net_per_intent -0.012447
probability any 0.5367 full 0.4016 partial 0.1351 qty 2.3333 toxic_share 0.6564 net_per_intent -0.055552
trade_only any 0.4361 full 0.34 partial 0.0961 qty 1.9319 toxic_share 0.7521 net_per_intent -0.068326
hidden_stress any 0.3448 full 0.2731 partial 0.0717 qty 1.5393 toxic_share 0.8499 net_per_intent -0.072358
```
50k independent hypothetical order simulations on 10k shared paths. No assertion failures. Touch intentionally violates volume conservation; other arms enforce cumulative trade bound. Cancellation is distinct from trade by construction; no real L2 delta reconciliation. Probability arm is a toy all-or-none cancellation advancement with fixed denominator component 20, not calibrated. Expiry exact, no network delay. Hidden stress is scenario, not guaranteed lower bound. Toxic regime jointly generates trade intensity and adverse markout; sign reversal is constructed mechanism not empirical finding. Terminal markout common per path, not fill-time markout. No market impact, replenishment, competing simulated orders, actual fees or actual market inference.
## Minimal implementation
Use existing native book and ledger, test rc11 queue_position and liquidity_consumption on synthetic ordered trades/deltas, compare against independent volume-conserving oracle. Do not enable on sparse snapshots as if exact FIFO. L2 cancellation ambiguity: subtract trade-associated depth changes once, test conservative and calibrated probabilistic alternatives. L3 only when actual order-level data available. Record order expiry, partial quantity, remaining quantity, queue assumption, fill-time markout and missing-data status. HftBacktest optional independent comparator after pinning and runtime verification, not second main engine. Calibrate on historical training data and assess forward markouts, never treat model scenarios as guaranteed bounds. No PRD edit, no Dot interruption, no new gate, no real orders.

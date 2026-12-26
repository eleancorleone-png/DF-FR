# TR05 latency and event timing
2026-12-26. Read fixed TR01 87fbbe1f09b9073158f0399fc70afff05def3dcd, TR02 1e195094091d88b1685c24b08b81c8b53a2b48fe, TR03 f5003576d8018bbdb841e039d1a4f77191691c7a, R25 f566e1800f53f9727aeb47937caa8c629b5132da, native book 8adea3fc2ee7fa963bc2d898560ea0f475b37e6c. TR04 commit search returned empty; FSR not reread. Sources https://nautilustrader.io/docs/latest/concepts/data/ ; https://nautechsystems.github.io/nautilus_docs/latest/concepts/backtesting/execution-flow/ ; https://github.com/nautechsystems/nautilus_trader/issues/2612 . Latest docs not pinned. Fixed rc11 exchange.rs blob ae38046dd707c72c596bc3c4cc3b9074629ff623 confirms insert/update/delete callbacks, command.ts_init plus delay and inflight queue; engine.rs e7ee3391d01905332f80c38d15f32d9e2a335c00 confirms ts_init and clock advancement. Native runtime not executed.
## Actual Python
```python
import numpy as np
rng=np.random.default_rng(8505); n=20000; T=40
s=rng.choice([-1,1],n); noise=rng.normal(0,.0005,(n,T)); jump=rng.choice([0.,-.008,.008],(n,T),p=[.99,.005,.005]); r=noise+jump+s[:,None]*.0004*np.exp(-np.arange(T)/5); p=np.column_stack([np.zeros(n),np.cumsum(r,axis=1)])
for d in [0,1,3,5,10,20]:
 gross=s*(p[:,30]-p[:,d]); slip=s*p[:,d]; net=gross-.0006
 print(d,*(round(float(x),4) for x in [gross.mean()*1e4,slip.mean()*1e4,net.mean()*1e4,np.quantile(slip,.95)*1e4]))
f=rng.integers(1,21,n); c=rng.integers(1,21,n)
for d in [0,1,3,5,10]:
 hit=f<c+d; tie=f==c+d; print('cancel',d,int(hit.sum()),int(tie.sum()))
```
stdout:
```
0 21.8317 0.0 15.8317 0.0
1 17.8555 3.9762 11.8555 12.4262
3 11.9239 9.9077 5.9239 25.3678
5 7.8896 13.9421 1.8896 34.985
10 2.8995 18.9322 -3.1005 59.8239
20 0.3003 21.5313 -5.6997 97.2373
cancel 0 9654 954
cancel 1 10608 928
cancel 3 12442 871
cancel 5 14102 758
cancel 10 17332 513
```
Columns delay, gross bp, delay loss bp, net bp, P95 loss bp. Additive returns, planted edge, fixed exit time, full fill proxy, fixed 6bp round trip, no real calibration or impact, no separate feed/compute/ack delays. Cancellation assumes independently uniform event times, strict before, ties unresolved; not real probability. 
## Minimal integration
Reuse native latency callbacks and clock. Preserve venue event time, local receipt (if observed), initialization, decision, submit, venue arrival, fill and report receipt separately; clock skew prevents naive latency subtraction. Never expose data before receipt; bar available at close. Native command delay alone cannot model stale strategy state; test separate exchange truth and strategy visibility, delayed fill report and cancel races. Do not shift exchange book to receipt time and claim venue equivalence. Use existing ledger execution IDs and reconcile authoritative events; unknown timing remains unknown. Calibrate by venue and regime when actual paired timestamps exist, otherwise scenario sensitivity. No PRD change, no Dot interruption, no new gate, no real trading.

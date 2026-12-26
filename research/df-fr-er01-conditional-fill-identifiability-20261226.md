# ER01 — Conditional fill identifiability
2026-12-26. Virtual research only; no PRD changes, no new mandatory gates.
Internal reads: R28 blob b484e9b0a22b71a0df918a9882827981ec728565; FSR07 blob 62bfd464d5c131472e645cdbaf3ee8b615ad5dca; Binance aggtrade reconciliation blob 3daf11f1663e4a5e308ba768df40e621b8267b21; R28-E03-C README read on main. R28 already surveys engines and liquidity scenarios; E03C isolates native matching-attempt-conditioned reset, not universal semantics. Binance 946860 aggregate trades reconstruct 1440 bars nine fields, not queue evidence. FSR07 observational equivalence does not imply intervention equivalence. Other R/FSR not exhaustively reread.
External sources actually searched: https://nautilustrader.io/docs/latest/concepts/backtesting/fill-prices-and-matching/ ; https://nautilustrader.io/docs/latest/concepts/backtesting/data-and-venues/ ; https://hftbacktest.readthedocs.io/en/latest/order_fill.html ; https://arxiv.org/abs/1904.12066 ; https://ideas.repec.org/p/arx/papers/1312.0563.html . Immutable replay, queue models, interactive simulation, state-dependent queue intensities respectively. No engine installed or rerun.
Own derivation: FIFO single price, A historical quantity ahead, B behind, C cancellations excluding virtual order, then T exogenous opposing trade quantity, q virtual quantity. No hidden liquidity, additions, other events or feedback. Feasible front cancellations k in [max(0,C-B),min(A,C)]. F(k)=min(q,max(0,T-A+k)). Monotonicity gives exact conditional endpoints by substitution; both attainable under assumptions. Example A=B=8,C=6,T=5,q=3 gives [0,3]. Not unconditional market bounds or confidence interval. Aggregate trades alone cannot supply A,B,C. Counterfactual insertion changes allocation of historical trade flow; do not claim unchanged observed post-trade book is jointly realized.
Actual Python exhaustive experiment:
```python
import itertools
rows=[]
for a,b,c,t,q in itertools.product(range(1,9),range(1,9),range(1,9),range(1,9),range(1,5)):
    if c>a+b: continue
    lo=max(0,c-b); hi=min(a,c)
    f=lambda k:min(q,max(0,t-a+k))
    vals=[f(k) for k in range(lo,hi+1)]
    assert min(vals)==f(lo) and max(vals)==f(hi)
    rows.append((f(lo),f(hi),q))
print(len(rows),sum(l!=h for l,h,q in rows),sum(l==0 and h==q for l,h,q in rows))
```
Actual stdout: 14592 6518 2305. Unique 8074; ambiguous 44.67%; full range 15.80%. Grid frequencies not empirical probabilities; same implementation formula used in enumeration, not independent replication.
Dot reuse: optional scenario oracle for existing replay; emit conditional fill range, assumptions, source granularity and model version. For aggregate trades use signal replay or explicitly assumed execution scenarios, not inferred queues. Compare strategy conclusions across coherent full-path scenarios, not independently selecting per-event endpoints as attainable joint outcomes. A negative lower bound on profit is not established by fill endpoints alone. For real research use fresh qualified matched depth/trade windows if available, evaluate observable book/flow prediction and scenario sensitivity; actual hypothetical fills remain unobserved. No need to wait for L2/L3 to continue L1. ABIDES optional research comparator, not prerequisite. No real orders, costs or acceptance changes. Independent rerun and real calibration NOT_RUN.

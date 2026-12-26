# R35 Market realism — scoped mathematical diagnostics
Status: two executed synthetic counterexamples; no financial calibration or formal acceptance.
Sources: https://arxiv.org/abs/1912.04941 ; https://github.com/abides-sim/abides ; https://arxiv.org/abs/2110.13287 ; https://github.com/LeonardoBerti00/DeepMarket ; https://arxiv.org/abs/2206.09772 . Public abstracts and repository documentation reviewed; no engine installation, license audit or forum replication.
Context: PRD blob fc0b18979ee2ab8b603f89c3cc4f2756efc68eff and critical review blob 8d130d163b62132adfa1fb3c070f218383baa471 read in preceding turn; strategic index read this round. R05/R06/R11/R20 full texts not retrieved this round; R28 context from earlier research summary only. Do not claim full requested reading.
Theory: distinguish observational conditional law from interventional law. Equal marginal distributions do not identify temporal or joint structure, nor causal response. Evaluate vector of marginal, temporal, joint, mechanism, regime transition, intervention errors. Hard mechanism gates noncompensatory; unknown intervention remains UNKNOWN. Compare real-real variability on disjoint qualified blocks; prefreeze tolerances and dependence-aware intervals, avoid equating failure to reject with equivalence. Separate realism, challenge utility and coverage; no adaptive reuse of locked panel.
Executed NumPy diagnostics (reproduction code):
```python
import numpy as n
r=n.repeat([1,-1,3,-3],100)
q=r.reshape(4,100).T.ravel()
assert n.array_equal(n.sort(r),n.sort(q))
print([float(n.corrcoef(abs(x[:-1]),abs(x[1:]))[0,1]) for x in (r,q)])
x=n.tile([1,1,-1,-1],100)
y=n.tile([1,1,3,3],100)
z=y[::-1]
assert n.array_equal(n.sort(y),n.sort(z))
print(n.corrcoef(x,y)[0,1],n.corrcoef(x,z)[0,1])
```
Observed E01 0.9949999999999997, 0.0025125628140703423; means both zero; sorted arrays equal. E02 -1.0,+1.0; sorted arrays equal. Artificial deterministic examples, not realistic returns, no inferential p-values. No independent rerun.
Candidate next: compare seeded independent, block resampling, regime switching generators under equal budget and frozen independent panels. ABIDES optional responsive comparator only after calibration need; no training on restricted data. No PRD or production edits, no additional paid resources, no real orders. Formal M5/M6 unchanged. R36 pending.

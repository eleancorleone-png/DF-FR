# R40 Quality diversity and knowledge accumulation
Status scoped synthetic experiment, no financial validity. Read R35 8ce18491e44650ebc3fba08a0f3b024fe01c220a, R38 8dfa82c80b103e62ab19ba7a1034d9d5b21c445f, critical review 8d130d163b62132adfa1fb3c070f218383baa471 in full. R39 attempted candidate path returned 404; no R39 evidence assumed. RKA/ESA/CLAM/R33 interfaces inherited prior context, not reread original specifications this round.
Sources actually searched: https://pyribs.org/ ; https://docs.pyribs.org/en/stable/ (v0.12.2 shown); https://docs.pyribs.org/en/stable/tutorials/ns_maze.html ; https://docs.pyribs.org/en/latest/examples/cqd_score.html ; https://proceedings.mlr.press/v119/wang20l.html ; https://scispace.com/papers/illuminating-search-spaces-by-mapping-elites-3w79bywvp0 (secondary MAP-Elites excerpt). Original POET and Novelty Search papers not separately read; no native pyribs execution or license audit.
Executed Python/NumPy code:
```python
import numpy as np
from time import perf_counter
def run(seed,arm):
 r=np.random.default_rng(seed); archive={}; best=None; seen=set(); hist=[]; start=perf_counter()
 for t in range(300):
  if t<10 or arm=='random': x,y=r.random(2)
  else:
   p=best if arm=='single' else list(archive.values())[r.integers(len(archive))]
   x,y=np.clip(np.array(p[:2])+r.normal(0,.08,2),0,1)
  k=min(9,int(x*10)); q=1-(y-.8)**2-.03*k; item=(x,y,q)
  if best is None or q>best[2]:best=item
  if k not in archive or q>archive[k][2]:archive[k]=item
  if q>=.7:seen.add(k)
  hist.append(len(seen))
 retained=archive if arm=='qd' else {min(9,int(best[0]*10)):best}
 test=[max(0,1-(v[1]-.65)**2-.03*k) if (v:=retained.get(k)) is not None else 0 for k in range(10)]
 return [len(archive),len(retained),len(seen),len(seen-set(retained)),np.mean(test),max(v[2] for v in retained.values()),sum(v[2]>=.7 for v in retained.values()),perf_counter()-start]
for arm in ['single','random','qd']:
 a=np.array([run(s,arm) for s in range(100)]);print(arm,a.mean(0))
```
Actual output means in code column order:
single 8.09,1,6.38,5.38,.0977475799,.999999643,1,.00194436213
random 10,1,10,9,.0977252479,.999440301,1,.000606462630
qd 10,10,10,0,.842433836,.999967986,10,.00220715874
90,000 candidate evaluations, equal evaluation counts not equal CPU or retention capacity. All arms track per-cell best for diagnostic purposes; only QD uses it for parent selection and final retention. Random found all qualified niches too; QD search superiority NOT established. Missing niches scored zero in constructed shifted test; this rewards archive capacity by design, not independent financial generalization. Timing includes diagnostic bookkeeping, one host, not benchmark. No independent rerun. Threshold .7 toy only; no actual RKA or ESA discovered.
Transfer: separate immutable evidence registry from mutable search archive; RKA stores provenance, negative results and scope; ESA independent qualification and revocation only; CLAM maps eligibility by capital/liquidity/regime, not QD scores; R33 scheduler reserves compute/data exposure/error budgets, selects eligible tasks, no override. Freeze descriptors and bins by version, preserve historical evidence on rebinning; UNKNOWN separate, no promotion by novelty. Complementarity requires independent joint risk and execution checks. Open-endedness not established by finite coverage.
NOT_RUN E02: repeat code with all arms retaining equal 10-cell archives; same seeds and 300 evaluations, report paired per-cell best, threshold discovery counts, first discovery evaluation, coverage, shifted test and CPU. Add deceptive narrow niches and noisy quality, repeat with seeds 100..199 held out for development; freeze descriptor bins and thresholds before final evaluation. E03 native pyribs pinned version/license and deterministic archive replay, compare same candidate stream, reject invalid/revoked evidence, no eligibility effects. E04 finance-like qualified data, frozen dev/test, equal exposure and compute, portfolio complementarity and capacity, false promotion, negative asset reuse; no real trading. E05 POET challenge transfer versus independent generation with equal budget and realism gates, no lockbox feedback. No PRD/production changes or paid resources. R41 next causal regime recognition and change detection.

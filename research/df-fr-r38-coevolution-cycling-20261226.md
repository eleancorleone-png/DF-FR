# R38 — coevolution cycling and robustness
Read full critical review 8d130d163b62132adfa1fb3c070f218383baa471, R35 8ce18491e44650ebc3fba08a0f3b024fe01c220a, R37 131650a91e41342e21e305089eccb302b973f378. No PRD changes.
External sources searched: Rosin & Belew https://pubmed.ncbi.nlm.nih.gov/10021751/ (archive/diversity); Lanctot https://mlanctot.info/files/papers/psro_poster.pdf ; PSRO survey https://ijcai.org/proceedings/2024/880 ; alpha-rank PSRO https://arxiv.org/abs/1909.12823 ; OpenSpiel https://openspiel.readthedocs.io/en/latest/algorithms.html and https://github.com/google-deepmind/open_spiel/blob/master/open_spiel/python/examples/psro_v2_example.py ; Balduzzi https://proceedings.mlr.press/v97/balduzzi19a.html ; Red Queen review https://pubmed.ncbi.nlm.nih.gov/28245930/ . No package installation, license/version audit or independent forum study.
Executed NumPy toy diagnostics:
```python
import numpy as n
A=n.array([[0,-1,1],[1,0,-1],[-1,1,0]])
x=0;y=1;hist=[];local=[]
for t in range(30):
 x=int(n.argmax(A[:,y]));local.append(A[x,y]);hist.append(x);y=int(n.argmin(A[x,:]))
print(hist,min(local),A[hist].min(axis=1).min())
for k in [1,2,3,30]:
 p=n.bincount(hist[:k],minlength=3)/k;print(k,p,p@A,(p@A).min())
B=n.column_stack([A,[-2,-2,-2]]);print(n.ones(3)/3@B)
x=y=0;H=[y];X=[]
for t in range(30):
 x=int(n.argmax(A[:,H].mean(axis=1)));X.append(x);y=int(n.argmin(A[X,:].mean(axis=0)));H.append(y)
p=n.bincount(X,minlength=3)/30;print(X,p,p@A)
```
E01 30 latest responses [2,1,0]*10, all local +1, every pure policy worst -1. E02 prefix empirical mixtures k=1,2,3,30 worst -1,-.5,0,0. E03 historical frequency best response both sides, tie lowest index, final empirical strategy weights .4,.3,.3, payoff [0,-.1,.1], worst -.1; pure last worst -1. Different initial opponent than E01; not equal computational budget or comparative superiority evidence. E04 held-out constructed column all -2: uniform mixture expected scores [0,0,0,-2]. Not an empirical independent sample; deliberately planted stress, not fed into training. All toy expected payoffs not realized tail loss or financial return. No independent rerun.
Proof: on fixed finite payoff matrix, nested policy sets P_t imply nondecreasing max_{p in simplex(P_t)} min_j p^T A[:,j], since feasible sets nested. Does not hold for changing columns, archive pruning, costs, or actual selected policy; not guarantee strict improvement. Uniform RPS mixture achieves zero and no mixture can exceed zero since uniform opponent yields zero. AlphaRank stationary ranking not minimax certificate. Market is not necessarily zero-sum opponent; separate realism gates, challenge, coverage, economic validity. Preserve cash baseline and cost-aware risk.
NOT_RUN: OpenSpiel PSRO/alpha-rank reproduction pinned versions, compare latest, uniform archive, fictitious play, restricted Nash double oracle on RPS and seeded 10/30/100 action antisymmetric matrices; 100 seeds, identical starting policy and payoff-query budget, record wall time separately, independent held-out perturbations, exploitability, archive size, regret and worst expected payoff; no adaptive holdout feedback. R39 finance-like scenario experiment: fixed, random, prioritized pressure, constrained coevolution with same strategy search space, data exposure and scenario budget; prefreeze realistic constraints, cost, independent stress and real OOS, report negative/unknown, no real execution. No new fees. Scoped synthetic diagnostics only.

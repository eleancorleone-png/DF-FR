# R42 dynamic matching and switching costs
Read R30 fcd69008f06309b5c75afca362c02c0cff64b3db, R31 4cbfbadef54091e08dd0bee4afd77e161f47737c, Dot review 8d130d163b62132adfa1fb3c070f218383baa471 in full. R10/R16/R17/R41 not retrieved; no R41 results assumed.
External search: https://proceedings.mlr.press/v75/altschuler18a.html ; https://proceedings.mlr.press/v89/rangi19a.html ; https://vowpalwabbit.org/docs/vowpal_wabbit/python/latest/tutorials/python_Contextual_bandits_and_Vowpal_Wabbit.html ; https://pubmed.ncbi.nlm.nih.gov/31141872/ ; https://arxiv.org/abs/1802.04967 . DESlib classifier selection not financial allocation; VW partial feedback and logged propensities; no native installation or license audit.
Executed Python NumPy:
```python
import numpy as np
for cost in [0,.1,.4]:
 out=[]
 for seed in range(100):
  r=np.random.default_rng(seed); s=np.repeat([1,-1,0,1,-1],100); z=s+r.normal(0,.8,500); u=np.column_stack([.3*s-.05,-.3*s-.05,np.zeros(500)])+r.normal(0,.1,(500,3))*[1,1,0]; rows=[]
  for arm in range(5):
   w=np.array([1.,0,0]); net=turn=err=0
   for t in range(500):
    score=np.array([.3*z[t]-.05,-.3*z[t]-.05,0]); j=int(np.argmax(score[:2])); v=np.eye(3)[j]
    if arm==0:v=np.eye(3)[0]
    if arm==2 and score[j]-score[np.argmax(w)]<=.2:v=w.copy()
    if arm==3:
     p=1/(1+np.exp(-2*z[t]));v=np.array([p,1-p,0])
    if arm==4:v=np.eye(3)[np.argmax(score)] if max(score)>.12 else np.eye(3)[2]
    d=np.abs(v-w).sum()/2;turn+=d;net+=v@u[t]-cost*d;err+=max(.3*abs(s[t])-.05,0)-v@np.array([.3*s[t]-.05,-.3*s[t]-.05,0]);w=v
   rows.append([net,turn,err])
  out.append(rows)
 print(cost,np.round(np.mean(out,axis=0),3))
```
Actual output rows fixed, immediate, hysteresis, weighted, cash threshold; columns net, turnover, oracle expected utility gap:
0: [-25.111,0,125];[70.158,125.58,29.834];[81.594,69.23,18.302];[47.935,116.614,51.978];[65.065,233.07,34.854]
.1: [-25.111,0,125];[57.6,125.58,29.834];[74.671,69.23,18.302];[36.274,116.614,51.978];[41.758,233.07,34.854]
.4: [-25.111,0,125];[19.926,125.58,29.834];[53.902,69.23,18.302];[1.289,116.614,51.978];[-28.163,233.07,34.854]
750000 decisions including repeated identical paths across costs; not independent. Equal decision count not CPU budget. No actual trade or financial returns. E02 is derived metrics of same run not separate replication. Initial allocation fixed A; no terminal liquidation; turnover proxy not actual orders. Weighted arm linear utility assumption, not portfolio feasibility. Cash option only fifth arm, confounds choice set and rule; no claim cash inherently bad. No independent holdout, delay metric, prefix test or timing run.
Design: eligible ESA intersect CLAM scope, clocks, evidence, risk before scoring. Candidate switch if conservative expected incremental utility over declared horizon exceeds incremental execution costs and uncertainty margin; hysteresis never overrides hard invalidation. HOLD no new intent distinct from actual cash position; risk-managed exit only, no fictitious fill. Drift triggers review not automatic retirement. Separate strategy identity switch and target position turnover; avoid cost double counting. Partial feedback cannot infer all counterfactual fills. DESlib and VW challengers only after measured benefit.
NOT_RUN E03: all five arms with same cash eligibility, fixed and cost-aware thresholds, seeds 100..199 development, 200..299 frozen test; vary dwell 5/20/100, noise .2/.8/1.6, costs 0/.1/.4, include all-negative, stable and recurring states; report first correct action delay censored, switches, turnover, net, tail and paired uncertainty, wall time, prefix invariance, no tuning on test. E04 independent exact ledger native virtual execution with partial/no fills, shared liquidity, capacity, revocation, expiry and restart; cash baseline, no forced trades. E05 VW logged feedback evaluation with support checks, no exploration in real execution. No PRD/production edits or added fees. R43 shadow acceptance and transfer error.

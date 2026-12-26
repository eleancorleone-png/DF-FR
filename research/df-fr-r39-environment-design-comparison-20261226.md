# R39 environment design comparison
Read full R35 8ce18491e44650ebc3fba08a0f3b024fe01c220a, R37 131650a91e41342e21e305089eccb302b973f378, R38 8dfa82c80b103e62ab19ba7a1034d9d5b21c445f, critical review 8d130d163b62132adfa1fb3c070f218383baa471.
Actual web sources: https://arxiv.org/abs/2012.02096 PAIRED regret vs impossible minimax tasks; https://proceedings.mlr.press/v235/garcin24a.html DRED distribution shift; https://github.com/facebookresearch/dcd DR, PLR, ACCEL, PAIRED implementation archived Aug 2025 Python3.8 setup; https://github.com/uoe-agents/dred PyTorch implementation. Robust optimization discussed conceptually, no dedicated literature search. No native package execution, license audit or forum research.
Actual executed Python:
```python
import numpy as np,time
from itertools import product
S=np.array(list(product(np.linspace(-1,1,9),np.linspace(0,1,5))))
def payoff(X):
 return 1-(S[:,0,None]-X[:,0])**2-.8*(S[:,1,None]-X[:,1])**2-.15*S[:,1,None]
def run(seed,arm):
 rng=np.random.default_rng(seed); pool=rng.uniform([-1,0],[1,1],(256,2)); test=np.random.default_rng(seed+10000).uniform([-1,0],[1,1],(512,2)); U=payoff(pool); H=payoff(test); seen=[]; failures=set(); s=22; parent=0; calls=0
 for t in range(64):
  ids=rng.choice(256,4,replace=False)
  if arm==0: ids=np.arange(4)+(t%4)*4
  if arm==3 and t%2: ids[0]=parent
  probe=22 if arm==2 else s
  vals=U[probe,ids];calls+=4
  j=int(ids[0] if arm<2 else ids[np.argmin(vals)])
  parent=j; seen.append(j); failures.update(int(i) for i,v in zip(ids,vals) if v<0)
  s=int(np.argmax(U[:,seen].mean(axis=1)));calls+=len(S)*len(seen)
 return [H[s].mean(),H[s].min(),np.quantile(H[s],.05),len(set(seen)),len(failures),calls,0]
for a in range(4):
 t=time.perf_counter();v=np.array([run(i,a) for i in range(100)]);print(a,v.mean(axis=0).tolist(),time.perf_counter()-t)
```
Actual stdout:
0 [0.4262831238873633, -0.7975402880954026, -0.46210877273543033, 4.0, 4.07, 93856.0, 0.0] 0.4055897040000218
1 [0.5166819188914046, -0.32378081442115075, -0.08876728691768011, 56.99, 20.71, 93856.0, 0.0] 0.38316189599999007
2 [0.5020623997675435, -0.4590490218898229, -0.18812930457429988, 49.41, 11.85, 93856.0, 0.0] 0.29811583100001826
3 [0.5206959353973418, -0.2781530162274885, -0.06593418727689287, 40.03, 17.83, 93856.0, 0.0] 0.27770834399996147
Columns: mean test utility, mean within-seed worst, mean within-seed 5% quantile, unique selected scenarios, unique probed negative scenario IDs, logical lookup count, constant zero placeholder. Zero invalid count is by construction of bounded uniform pool, NOT a measured rejection counter or market realism test. A fixed arm selects only four scenarios, probes 16; B random selects first of four; C pressure against fixed initial policy; D adaptive pressure against current policy with previous selected scenario reused every other round. D is not actual two-population evolution or ACCEL/PAIRED. Same lookup budget includes repeated cached accesses, not equal wall time; precomputed matrices and test generation excluded from lookup count but included in wall time. Negative counts compare different probe policies, not common failure discovery metric. Test seed distinct but same synthetic distribution, not OOD or real. No independent rerun or CIs. No real returns. 
NOT_RUN next: paired confidence intervals, common frozen probe policy failure metric, equal distinct scenario and wall budgets, actual mutation plus archive arm, stronger fixed stratified baseline, planted rare tails and shifted independent distribution, cash baseline, constrained realism with actual rejection counts, resource memory and calibration, preregister before rerun; real data only qualified independent blocks. No PRD/production edits or paid resources. R40 open-ended evolution and QD.

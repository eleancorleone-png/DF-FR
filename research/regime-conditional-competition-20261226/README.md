# Market regime and conditional strategy competition — 2026-12-26
Read current PRD blob 3731d53c93c252a5329caeb5957b39e2f02ccc20, oracle 247e07abab7525f30a3e7b0e2c133253af4a6d4b, FSR10 0cc4b9a54ab1197f6f33ab71605e30d1540fcc43, ER08 e6f3a250b7841978d478f08772707f1dd33cd3e8, R25 51ca5c0f2c2f92fc4eda577bf4f672ce0af0fe70, PL03 d159dc5c6bb9b09bbe490ca654114ecda91e12d6, TR10 10d75b40e481dd3642e76adf23fdfeb7c2807a52. Targeted review not exhaustive. PRD already specifies dynamic state matching; oracle verifies four fixed long/flat candidates, not entire project. Sources actually searched: https://www.statsmodels.org/stable/generated/statsmodels.tsa.regime_switching.markov_regression.MarkovRegression.html ; https://hmmlearn.readthedocs.io/en/stable/tutorial.html ; https://arxiv.org/abs/0710.3742 ; https://github.com/gwgundersen/bocd . MoE not separately verified.
Executed Python:
```python
import numpy as np
r=np.random.default_rng(271); n=2048; T=300
z=np.zeros((n,T),int); z[:,0]=r.integers(0,3,n)
for t in range(1,T): z[:,t]=np.where(r.random(n)<.06,(z[:,t-1]+r.integers(1,3,n))%3,z[:,t-1])
x=z+r.normal(0,.65,(n,T)); noise=r.normal(0,.004,(n,T,3)); mu=np.where(z[:,:,None]==np.arange(3),.002,-.0015)
for shift in [False,True]:
 y=noise+(np.roll(mu,1,axis=2) if shift else mu)
 p=np.ones((n,3))/3; pred=[]
 for t in range(T):
  pred.append(p.copy()); p=(p*.91+.03)*np.exp(-.5*((x[:,t,None]-np.arange(3))/.65)**2); p/=p.sum(1,keepdims=True)
 p=np.stack(pred,1); a=p.argmax(2); lag=np.concatenate([np.zeros((n,3),int),a[:,:-3]],1)
 for name,k in [('fixed0',np.zeros_like(z)),('fixed1',np.ones_like(z)),('fixed2',np.full_like(z,2)),('state_oracle',z),('causal',a),('lag3',lag),('cash_gate',np.where(p.max(2)>.8,a,3))]:
  v=np.take_along_axis(np.concatenate([y,np.zeros((n,T,1))],2),k[:,:,None],2)[:,:,0]; sw=np.sum(k[:,1:]!=k[:,:-1],1); net=v.sum(1)-.001*sw
  print(shift,name,round(net.mean(),5),round(sw.mean(),2),round((k==z).mean(),4))
```
stdout:
False fixed0 -0.10408 0.0 0.3298
False fixed1 -0.09644 0.0 0.3386
False fixed2 -0.10223 0.0 0.3317
False state_oracle 0.58069 17.91 1.0
False causal 0.38513 33.0 0.8281
False lag3 0.25535 32.66 0.7033
False cash_gate 0.30714 66.45 0.6868
True fixed0 -0.10212 0.0 0.3298
True fixed1 -0.10566 0.0 0.3386
True fixed2 -0.09498 0.0 0.3317
True state_oracle -0.46931 17.91 1.0
True causal -0.39411 33.0 0.8281
True lag3 -0.32727 32.66 0.7033
True cash_gate -0.36941 66.45 0.6868
Columns shifted payoff, arm, additive net return proxy, switches, fraction selecting original state index. Cash counts as mismatch, not classifier error. IMPORTANT filter transition is applied before emission update using x[t] and stored next period without a further transition; hence p used at t is posterior for t-1, not correct one-step predictive distribution. Causal but lagged. Parameters known, no fitting, no true independent OOS; shift is paired structural counterexample, not new paths. Oracle is known-state mapping in original environment, not hindsight optimal realized payoff or strict upper bound with switching costs; shifted oracle retains old mapping. No actual prices, portfolio, per-trade fees, risk or execution; switching fee proxy only. No cash baseline run (zero by definition), no soft mixture or changepoint runtime. 2048*300*14=8601600 scored steps, correlated across arms.
Minimal plan: existing PRD and ledger unchanged. Use causal observable state features and rolling baseline, fit HMM only on development and forward-filter, estimate conditional net utility of each candidate on development, freeze mapping and compare fixed strong baseline/cash, oracle diagnostic and dynamic selector on chronological independent test. Track uncertainty, state duration, switch cost, turnover, sample counts, conditional utility drift and refusal. Distinguish venue/instrument from temporal regime. Reuse existing fast screen, precise replay, RKA/ESA scope matcher and native execution. Do not promote conditional historical winner without independent evidence. No new gates, no PRD edit, no Dot dispatch, no real trading.
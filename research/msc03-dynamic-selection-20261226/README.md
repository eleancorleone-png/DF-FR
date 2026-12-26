# MSC03 — dynamic selection and mixture
Read MSC01 aed2410750946b3c189e93aeadf73c0f7ea6a7af, MSC02 dd5f6b0c6e9d1ebbbc47eadda25de3d192491e38, FSR10 0cc4b9a54ab1197f6f33ab71605e30d1540fcc43, ER08 e6f3a250b7841978d478f08772707f1dd33cd3e8, PL03 d159dc5c6bb9b09bbe490ca654114ecda91e12d6, TR10 10d75b40e481dd3642e76adf23fdfeb7c2807a52. Targeted review. Actual literature search: Jacobs et al https://people.eecs.berkeley.edu/~jordan/papers/mixtures-of-experts.pdf ; Freund Schapire https://doi.org/10.1006/jcss.1997.1504 ; VW https://vowpalwabbit.org/tutorials/contextual_bandits.html . DMA and conditional portfolio searched but not independently retrieved. No package runtime for VW.
Executed Python:
```python
import numpy as np
r=np.random.default_rng(303); n,T,K=1024,400,3
z=np.zeros((n,T),int); z[:,0]=r.integers(K,size=n)
for t in range(1,T): z[:,t]=np.where(r.random(n)<.06,(z[:,t-1]+r.integers(1,K,n))%K,z[:,t-1])
x=z+r.normal(0,.7,(n,T)); p=np.ones((n,K))/K; probs=[]
for t in range(T):
 p=(.91*p+.03)*np.exp(-.5*((x[:,t,None]-np.arange(K))/.7)**2); p/=p.sum(1,keepdims=True); probs.append(.91*p+.03)
p=np.stack(probs,1); common=r.normal(0,15,(n,T,1)); idio=r.normal(0,20,(n,T,K)); mu=np.where(z[:,:,None]==np.arange(K),8.,-5.)
for shift in [False,True]:
 y=mu.copy()
 if shift:y[:,200:]=np.roll(y[:,200:],1,axis=2)
 y+=common+idio-1
 for delay in [1,10]:
  for mode in ['fixed','hard','soft','hedge','gate','inertia','cash']:
   w=np.zeros((n,K)); score=np.zeros_like(w); net=[]; turns=[]
   for t in range(T):
    if t>=delay:score=.97*score+.03*y[:,t-delay]
    q=p[:,t]; hard=np.eye(K)[q.argmax(1)]
    if mode=='fixed':v=np.ones_like(w)/K
    elif mode=='hard':v=hard
    elif mode=='soft':v=q
    elif mode=='hedge':
     a=np.concatenate([np.log(q+1e-12)+score*.5,np.zeros((n,1))],1); a=np.exp(a-a.max(1,keepdims=True));v=(a/a.sum(1,keepdims=True))[:,:K]
    elif mode=='gate':v=hard*(q.max(1,keepdims=True)>.8)
    elif mode=='inertia':v=.8*w+.2*q
    else:v=np.zeros_like(w)
    turnover=np.abs(v-w).sum(1); net.append((v*y[:,t]).sum(1)-2*turnover); turns.append(turnover);w=v
   a=np.array(net); print(shift,delay,mode,*(round(float(v),3) for v in [a.mean(),a[:200].mean(),a[200:].mean(),np.mean(turns),np.std(a.sum(0))]))
```
Actual stdout (shift, delay, mode, mean bp/step, first half, second half, mean L1 turnover, SD cumulative bp across paths):
```
False 1 fixed -1.676 -1.715 -1.637 0.003 388.17
False 1 hard 4.763 4.736 4.79 0.232 548.181
False 1 soft 3.331 3.309 3.354 0.252 492.756
False 1 hedge 2.23 2.259 2.201 0.117 431.012
False 1 gate 3.789 3.811 3.767 0.248 458.979
False 1 inertia 2.174 2.113 2.235 0.088 474.152
False 1 cash 0.0 0.0 0.0 0.0 0.0
False 10 fixed -1.676 -1.715 -1.637 0.003 388.17
False 10 hard 4.763 4.736 4.79 0.232 548.181
False 10 soft 3.331 3.309 3.354 0.252 492.756
False 10 hedge 1.399 1.44 1.358 0.123 381.726
False 10 gate 3.789 3.811 3.767 0.248 458.979
False 10 inertia 2.174 2.113 2.235 0.088 474.152
False 10 cash 0.0 0.0 0.0 0.0 0.0
True 1 fixed -1.676 -1.715 -1.637 0.003 388.17
True 1 hard -0.397 4.736 -5.53 0.232 538.156
True 1 soft -0.795 3.309 -4.899 0.252 487.161
True 1 hedge 0.655 2.259 -0.95 0.126 358.887
True 1 gate -0.282 3.811 -4.374 0.248 450.059
True 1 inertia -0.857 2.113 -3.827 0.088 468.124
True 1 cash 0.0 0.0 0.0 0.0 0.0
True 10 fixed -1.676 -1.715 -1.637 0.003 388.17
True 10 hard -0.397 4.736 -5.53 0.232 538.156
True 10 soft -0.795 3.309 -4.899 0.252 487.161
True 10 hedge -0.045 1.44 -1.529 0.127 335.198
True 10 gate -0.282 3.811 -4.374 0.248 450.059
True 10 inertia -0.857 2.113 -3.827 0.088 468.124
True 10 cash 0.0 0.0 0.0 0.0 0.0
```
1024 shared paths x400 x28=11468800 scored steps, duplicate nonlearning delay arms; not independent arms. Conditional on state, shared shock covariance 225, variance 625, correlation .36. Important timing limitation: q is one-step forecast based on x[t], but payoff uses z[t], so it is causal if x[t] precedes payoff but horizon mismatched; not a strict next-state forecast evaluation. Full-information feedback includes unselected expert proxy outcomes, not bandit; delayed score is unconditional EWMA, not state-specific adaptation. Hedge label is heuristic, no classical regret guarantee. Fixed equal-weight not best fixed expert. No null edge arm, actual prices, native fills, risk limits, terminal liquidation, compounding or independent OOS. Costs proxy only. All parameters researcher chosen. Structural shift rotates payoff mapping at 200, paired same shocks. Hard wins stable; adaptive has positive overall with delay1 but negative after shift, delay10 worsens. No claim of real alpha.
Minimal integration: existing MSC01 posterior/forecast aligned to execution horizon; MSC02 conditional utility table with versioned sample evidence; selector candidates hard, soft, cash, inertia, contextual EWMA; evaluate on independent virtual accounts and same causal data; only aggregate target positions in separate permitted scope, not override current PRD independent competition accounts. Use actual order delta not weight delta for execution costs, existing ledger single writer, separate counterfactual expert proxy vs actual simulated fill feedback. No model per tick. No PRD change, no Dot dispatch, no new gate, no real orders.
# MSC01 — causal multidimensional regime representation
Read regime archive 57003c9f9ebfc737af0be3988aab8b5f5895ee49, FSR10 blob 0cc4b9a54ab1197f6f33ab71605e30d1540fcc43, ER08 e6f3a250b7841978d478f08772707f1dd33cd3e8, R25 51ca5c0f2c2f92fc4eda577bf4e672ce0af0fe70, annual catalog 8044ef87a1cc5f076c8d1a16fc13b925854ad677 (17520 rows, raw_rows_public=0), book variance d6614c3f7c5db8341bf808c128d5dee2f50d1f20 (89/66 hours, mixed metrics). No raw real market series accessed; real experiment NOT_RUN. Sources actually searched: https://arxiv.org/abs/0710.3742 and https://www.statsmodels.org/stable/_modules/statsmodels/tsa/regime_switching/markov_switching.html and https://www.statsmodels.org/stable/examples/notebooks/generated/markov_autoregression.html. BOCPD not executed. 
Actual Python:
```python
import numpy as np
r=np.random.default_rng(301); n=512; T=300
z=np.zeros((n,T),int); z[:,0]=r.integers(0,2,n)
for t in range(1,T): z[:,t]=z[:,t-1]^(r.random(n)<.05)
noise=r.normal(size=(n,T,3)); means=np.array([[-.5,-.6,.5],[.5,.6,-.5]])
for shift in [False,True]:
 x=means[z]+noise
 if shift:x[:,150:,2]*=-1
 for dims in [1,3]:
  for mode in ['instant','filter','predict']:
   p=np.full((n,2),.5); hist=[]
   for t in range(T):
    prior=.05+.9*p
    lik=np.exp(-.5*((x[:,t,None,:dims]-means[None,:,:dims])**2).sum(2))
    post=prior*lik; post/=post.sum(1,keepdims=True)
    if mode=='instant': v=lik/lik.sum(1,keepdims=True)
    elif mode=='filter':v=post
    else:v=prior
    hist.append(v[:,1]);p=post
   h=np.array(hist).T; a=h>=.5; sl=slice(150,None); yy=z[:,sl]; pp=h[:,sl]; aa=a[:,sl]
   delays=[]
   for i,t in zip(*np.where(z[:,151:]!=z[:,150:-1])):
    t+=151; end=t+1
    while end<T and z[i,end]==z[i,t]:end+=1
    hit=np.flatnonzero(a[i,t:end]==z[i,t]);delays.append(hit[0] if len(hit) else end-t)
   print(shift,dims,mode,round((aa==yy).mean(),4),round(((pp-yy)**2).mean(),4),round(np.mean(delays),3),round(np.mean(aa[:,1:]!=aa[:,:-1]),4))
print('true switch rate',np.mean(z[:,1:]!=z[:,:-1]))
```
stdout:
False 1 instant 0.689 0.1993 0.436 0.4349
False 1 filter 0.8275 0.124 1.971 0.1054
False 1 predict 0.7957 0.1473 2.652 0.1054
False 3 instant 0.8229 0.1242 0.216 0.3116
False 3 filter 0.9257 0.0561 0.972 0.0792
False 3 predict 0.8842 0.0923 1.835 0.0792
True 1 instant 0.689 0.1993 0.436 0.4349
True 1 filter 0.8275 0.124 1.971 0.1054
True 1 predict 0.7957 0.1473 2.652 0.1054
True 3 instant 0.6494 0.2379 0.542 0.4564
True 3 filter 0.7608 0.1735 1.479 0.1803
True 3 predict 0.7367 0.1865 2.073 0.1797
true switch rate 0.049448683110367896
Columns shift, dims, mode, accuracy, Brier, first correct detection delay capped at episode length (misses counted as length), inferred switch rate. 921600 scored steps across 12 arms, paired not independent. True expected duration 20 steps by construction. Brier is probability score not full calibration curve. Three synthetic correlated-by-state observations, not actual trend/vol/liquidity. Known parameters, no fitted out-of-sample test. Filter uses current observation, predict uses strictly prior; not same information set. Structural shift reverses third feature, no adaptation. No trading.
Actual statsmodels smoke test:
```python
import statsmodels, numpy as np
from statsmodels.tsa.regime_switching.markov_regression import MarkovRegression
r=np.random.default_rng(301); x=np.r_[r.normal(0,1,400),r.normal(0,3,400)]
m=MarkovRegression(x,k_regimes=2,trend='n',switching_variance=True); f=m.fit(disp=False); print(statsmodels.__version__,f.mle_retvals['converged'],f.params, f.filtered_marginal_probabilities.shape)
```
0.14.6 True [9.98715576e-01 1.28057143e-03 1.09414492e+00 8.08613391e+00] (800, 2)
Full sample fit smoke only, not causal OOS. 
Reuse: feature vector with venue/instrument, decision time, observation availability, trailing return/volatility, spread/depth/volume, funding/basis, missing flags; normalize on development only. Keep continuous features plus posterior and predicted probabilities, model version, uncertainty, run length proxy, no forced label. Fit rolling baseline then MarkovRegression or multivariate HMM candidate on development, forward filter fixed parameters on later periods; compare predictive observable targets and conditional net utility, not latent truth accuracy on real data. Separate liquidity missing from low liquidity. Existing fast screen stratifies by state, precision replay validates full dynamic path. No PRD change, Dot dispatch, new gate or real orders.
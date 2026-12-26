# R41 causal online regime detection
Status scoped synthetic diagnostics. Read R37 131650a91e41342e21e305089eccb302b973f378, R40 442131a70bccd8c6447ccd5a09990fc171728cfd, critical review 8d130d163b62132adfa1fb3c070f218383baa471; strategic index bd471aaf5e7403fc9b8c892c6447c26730e2c78c identifies R08/09/10/21 but original texts not reread.
Sources: https://arxiv.org/abs/0710.3742 ; https://github.com/online-ml/river/blob/main/river/drift/page_hinkley.py ; https://github.com/online-ml/river/blob/main/river/drift/adwin.py ; https://hmmlearn.readthedocs.io/en/stable/tutorial.html ; https://doi.org/10.1016/j.artint.2009.11.011 . No native package installation, license audit or independent forum review.
Actual executed NumPy reference code:
```python
import numpy as np,time
def detect(x,arm):
 a=[]; p=np.array([1.,0.,0.]); T=np.full((3,3),.005);np.fill_diagonal(T,.99); g=np.zeros(2); prev=0; states=[]
 for i,v in enumerate(x):
  if arm=='hmm':
   p=(p@T)*np.exp(-.5*((v-np.array([0,1,0]))/np.array([1,1,2]))**2)/np.array([1,1,2]);p/=p.sum();s=int(p.argmax());flag=s!=prev;prev=s
  else:
   z=v if arm=='mean' else v*v-1
   g=np.maximum(0,g+np.array([z,-z])-(.5 if arm=='mean' else 1.0));flag=max(g)>(12 if arm=='mean' else 30);s=-1
   if flag:g[:]=0
  a.append(flag);states.append(s)
 return np.array(a),np.array(states)
for kind in ['stable','step','gradual','variance','return']:
 for arm in ['mean','energy','hmm']:
  rows=[];start=time.perf_counter()
  for seed in range(100):
   rng=np.random.default_rng(seed);mu=np.zeros(600);sd=np.ones(600);labels=np.zeros(600,int)
   if kind=='step':mu[200:]=1;labels[200:]=1
   if kind=='gradual':mu[200:400]=np.linspace(0,1,200);mu[400:]=1;labels[300:]=1
   if kind=='variance':sd[200:]=2;labels[200:]=2
   if kind=='return':mu[200:400]=1;labels[200:400]=1
   x=mu+sd*rng.normal(size=600);a,s=detect(x,arm);b,t=detect(x[:200],arm);assert np.array_equal(a[:200],b) and np.array_equal(s[:200],t)
   hits=np.flatnonzero(a[200:400]);rows.append([a[:200].any(),a.any(),len(hits)==0,hits[0] if len(hits) else np.nan,(s==labels).mean() if arm=='hmm' and kind!='gradual' else np.nan, a[400:600].any()])
  v=np.array(rows);print(kind,arm,np.nanmean(v,axis=0).round(4),round(time.perf_counter()-start,3))
```
Actual outputs: columns pre200 alarm fraction, any alarm fraction, miss in [200,400), conditional delay, state accuracy, any alarm [400,600), elapsed seconds including prefix rerun and fixture generation.
stable mean 0 0 1 nan nan 0 .336; energy 0 0 1 nan nan 0 .343; hmm .6 .87 .46 87.9815 .9862 .51 .770
step mean 0 1 0 22.17 nan 1 .314; energy 0 .89 .33 105.9851 nan .71 .330; hmm .6 1 0 6.77 .9753 .51 .805
gradual mean 0 1 0 145.57 nan 1 .330; energy 0 .75 .90 177.2 nan .69 .305; hmm .6 1 0 66.72 nan .51 .681
variance mean 0 .96 .24 77.1974 nan .84 .279; energy 0 1 0 16.7 nan 1 .297; hmm .6 1 0 5.13 .9679 .73 .720
return mean 0 1 0 22.17 nan 0 .295; energy 0 .67 .33 105.9851 nan 0 .303; hmm .6 1 0 6.77 .9615 1 .721.
Stable miss/delay not meaningful. All 1500 prefix checks pass; 900000 full +300000 prefix observations. HMM known emission parameters oracle-like advantage; alarm any state change, not necessarily correct transition; post400 alarm not proof of correct return. CUSUM repeated alarms under persistent shifted reference; not state classifiers. No matched false alarm calibration, no inference intervals, no independent rerun; timing not production benchmark. Gradual has no unambiguous discrete label. Empty-slice warning expected for unavailable metrics.
Transfer: separate data validity, feature drift, state posterior, ESA applicability, risk and virtual intent. Drift triggers investigation not automatic strategy switch. Causal observed clock, frozen parameter version, UNKNOWN for stale/gaps, restart state and prefix tests. Stage A/B unchanged.
NOT_RUN: use dev seeds 100..199, test seeds 200..299, same fixtures plus heavy tails, autocorrelation, missing/gap and recurring states. Tune all detectors to matched stable sequence false alarm target (e.g. 5% per 600 observations), freeze then test; compare native River PageHinkley/ADWIN, BOCPD run-length posterior with explicit hazard and likelihood, fitted HMM and explicit-duration HSMM; report false alarms, correct transition delay, misses, censoring, Brier and confusion matrix, repeated alarms, resource usage and paired uncertainty. Add variance feature with independent calibration, no future smoothing. Qualified real chronological blocks and shadow trace parity separately NOT_RUN. No PRD or production changes, no paid resources, no real orders. R42 dynamic matching and switching costs next.

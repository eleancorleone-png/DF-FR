"""Recompute outcomes directly from packed records, without generator calls."""
import numpy as np,csv,math
def read(f):return list(csv.DictReader(open(f+'.csv')))
def check(x,y):assert abs(float(x)-float(y))<3e-9,(x,y)
a=np.load('trials.npz')['code']
assert a.shape==(6,32,4,8,128) and (a>=0).sum()==704512
W='null rare dense clone noisy flip'.split()
H='raw bonf fresh reuse8 adjust8 split8 freshZ dedup'.split()
values={}
for r in read('summary'):
    w,n,h=r['world'],int(r['n']),r['method']
    x=a[W.index(w),:,[8,32,128,512].index(n),H.index(h)]
    assert (x>=0).all() and (x%512<n).all()
    yes=(x&512)>0;pos=(x&1024)>0
    pre=np.where(pos,1.5,0 if w=='null' else -.1)
    future=pre*(-1 if w=='flip' else 1)
    for key,y in dict(accept=yes,positive_pick=pos,true_accept=yes&pos,false_accept=yes&~pos,
        bad_future=yes&(future<=0),value=yes*future,pre=yes*pre,reject=~yes).items():check(r[key],y.mean())
    values[w,n,h]=(yes*future).mean(1)
for r in read('contrasts'):
    d=values[r['world'],int(r['n']),r['arm']]-values[r['world'],int(r['ref_n']),r['ref']]
    m=d.mean();e=2.04*d.std(ddof=1)/math.sqrt(32)
    for k,v in zip(['delta','lo','hi'],[m,m-e,m+e]):check(r[k],v)
for r,x in zip(read('retry'),np.load('retry_trials.npz')['first']):
    check(r['any_error'],np.mean(x>0))
    if float(r['rho'])==0:
        q=.05/(1 if r['rule']=='fixed' else 32)
        assert abs(1-(1-q)**32-float(r['any_error']))<.01
for r,x in zip(read('failure'),np.load('failure_trials.npz')['codes']):
    check(r['value'],np.mean((x%2)*np.where(x>=2,1.5,-.1)))
b=read('bridge');assert len(b)==960
for r in b:check(float(r['D'])-float(r['O']),sum(float(r[k]) for k in ['optimism','shift','residual']))
print('PASS',len(read('summary')),len(b))

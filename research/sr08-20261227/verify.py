"""Independent labelled-state integer enumeration up to B=6, plus packed checks."""
from itertools import product
from functools import lru_cache
from fractions import Fraction
import csv,numpy as np,math
def labelled(B):
    # unnormalised probabilities, common denominator 5*20^B for hidden state,
    # extra 20 per observed experiment; utility in 1/25 units.
    hidden=list(product((0,1),repeat=B+1))
    prior=tuple((4 if z[0] else 1)*math.prod(3 if b else 17 for b in z[1:]) for z in hidden)
    @lru_cache(None)
    def rec(n,used,cal,b,weights):
        total=sum(weights)
        stop=max([0]+[sum(w*(150 if z[j] else -50) for w,z in zip(weights,hidden)) for j in range(1,n+1)])
        val=stop*20**b
        if not b:return val
        actions=[('G',n+1,1)]
        if not cal:actions.append(('C',0,1))
        if b>=2:actions.extend(('V',j,2) for j in range(1,n+1) if j not in used)
        for typ,j,u in actions:
            v=-2*u*total*20**b
            for obs in (0,1):
                def likelihood(z):
                    if typ=='G':return 17 if obs==(z[j] if z[0] else 1-z[j]) else 3
                    return 18 if obs==z[j] else 2
                W=tuple(w*likelihood(z) for w,z in zip(weights,hidden))
                v+=20**(u-1)*rec(n+(typ=='G'),used.union([j]) if typ=='V' else used,cal or typ=='C',b-u,W)
            val=max(val,v)
        return val
    result=Fraction(rec(0,frozenset(),False,B,prior),25*sum(prior)*20**B)
    rec.cache_clear()
    return result
def read(f):
    with open(f+'.csv') as h:return list(csv.DictReader(h))
def check(a,b):assert abs(float(a)-float(b))<2e-8,(a,b)
for b in range(7):
    v=labelled(b);check(v,next(r['utility'] for r in read('exact') if r['arm']=='optimal' and int(r['B'])==b));print(b,v)
data=np.load('records.npz')
X=data['counts'].astype(int);assert X.shape==(7,32,256,8,8)
g,v,c,neg,ch,other,i,y=np.moveaxis(X,-1,0)
sp=g+2*v+c;u=6*(y==1)-2*(y==-1)-.08*sp
assert ((sp<=12)&(v<=g)&(i<g)&(other<=ch)&(ch<=neg)&(neg<=v)&((i<0)==(y==0))).all()
W='calibrated reverse scarce weak badcal badverify flip'.split()
A='optimal noC greedy two info fixed random stop'.split()
for r in read('summary'):
    j=W.index(r['world']);a=A.index(r['arm'])
    for key,val in dict(utility=u,spent=sp,estimated=data['posterior']-.08*sp,win=y==1,bad=y==-1,reject=y==0,early=sp<12,negative=neg,change=ch,other=other,G=g,V=v,C=c).items():check(r[key],val[j,:,:,a].mean())
for r in read('contrasts'):
    z=u[W.index(r['world'])]
    d=(z[:,:,0]-z[:,:,A.index(r['ref'])]).mean(1)
    m=d.mean();e=2.04*np.std(d,ddof=1)/math.sqrt(32)
    for k,t in zip(('delta','lo','hi'),(m,m-e,m+e)):check(r[k],t)
print('PASS')

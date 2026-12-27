"""Post hoc numerical integration. Independent iid mixture model only."""
from run import *
from scipy.special import ndtr,roots_legendre
def curve(ns,t,p,nodes):
    x,w=roots_legendre(nodes);x*=10
    w=w*10*np.exp(-x*x/2)/math.sqrt(2*math.pi)
    q=[]
    for j in range(0,len(ns),128):
        N=ns[j:j+128,None];shift=.2*np.sqrt(t[j:j+128,None])
        F=p*ndtr(x)+(1-p)*ndtr(x+shift)
        q.extend(N[:,0]*p*((F**(N-1))*w).sum(1))
    return np.array(q)
def value(q):
    return q*1.5*ndtr(6-quant(1))-(1-q)*.1*ndtr(-.4-quant(1))
out=[];Ns=np.arange(1,3073)
for p in [.002,.02,.2]:
    for mode in ['fixed_budget','fixed_evidence']:
        t=3072//Ns if mode=='fixed_budget' else np.full_like(Ns,96)
        q=curve(Ns,t,p,256)
        assert np.max(abs(q-curve(Ns,t,p,384)))<1e-9
        if mode=='fixed_evidence':assert np.min(np.diff(q))>-1e-10
        for j in sorted(set([0,7,31,127,511,3071,int(value(q).argmax())])):
            out.append(dict(p=p,mode=mode,n=Ns[j],obs=t[j],total=Ns[j]*t[j]+1024,
                chosen=q[j],value=value(q[j]),best=int(j==value(q).argmax())))
write('analytic',out)

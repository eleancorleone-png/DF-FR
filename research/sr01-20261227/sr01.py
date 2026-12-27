"""SR01. python sr01.py > results.json. Independent synthetic episodes only."""
import numpy as np
from scipy.stats import binom
import json

B,N,K=600,720,6
gate=np.repeat(np.arange(3),12)
kind=np.tile(np.arange(12),3)
spec=kind<6
family=gate*9+np.where(spec,kind//2,kind-3)
M=len(gate)
worlds=dict(clean=(.08,0,0,.08,"same"),rare_clean=(.01,0,0,.08,"same"),base=(.08,.06,0,.08,'same'),rare=(.01,.06,0,.08,'same'),
 noisy=(.08,.32,0,.08,'same'),lag=(.08,.06,4,.08,'same'),
 cost=(.08,.06,0,.30,'same'),shift=(.08,.06,0,.08,'shift'),
 flip=(.08,.06,0,.08,'flip'),null=(.08,.06,0,.08,'null'))

def sample(seed,pi,e,d,c,mode):
    rng=np.random.default_rng(seed)
    past=rng.choice(3,N,p=pi)
    z=np.where(rng.random(N)<1-e,past,(past+rng.integers(1,3,N))%3)
    state=np.where(rng.random(N)<.8**d,past,rng.choice(3,N,p=pi))
    mu=np.where(spec,np.where(np.arange(3)[:,None]==gate,.58,-.26),
                np.where(kind<8,.18,0.))
    if mode=='flip': mu[:,spec]*=-1
    if mode=='null': mu[:]=c
    # Exact duplicate pairs deliberately share the same latent uniform.
    y=2*(rng.random((N,27))[:,family]<(1+mu[state])/2)-1
    active=z[:,None]==gate
    # Analytical conditional means, unavailable to selectors
    joint=(np.diag(pi)*(.8**d)+(1-.8**d)*np.outer(pi,pi)).T @ (
            np.eye(3)*(1-1.5*e)+e/2)
    mass=joint.sum(0)
    truth=((joint.T@mu)/mass[:,None])[gate,np.arange(M)]-c
    return y,active,truth

def select(y,a,c):
    x=(y-c)*a
    n=a.sum(0)
    local=x.sum(0)/np.maximum(n,1)
    local[n==0]=-10
    # Fixed tie break by candidate id. Same candidate panel, no additional simulation.
    def top(v,k=K): return np.argsort(-v,kind='stable')[:k]
    cell=np.concatenate([top(np.where(gate==g,local,-np.inf),2) for g in range(3)])
    cov=np.cov(x,rowvar=False,ddof=0)
    picks=[]
    for _ in range(K):
        gain=x.mean(0)-2/K*(cov.diagonal()+2*cov[picks].sum(0))
        gain[picks]=-np.inf
        picks.append(gain.argmax())
    # Only collapse identical observed gated paths within each declared scope.
    seen=set()
    unique=[]
    for j in top(local,M):
        key=(gate[j],x[:,j].tobytes())
        if key not in seen:
            seen.add(key)
            unique.append(j)
    unique.extend(j for j in top(local,M) if j not in unique)
    return dict(dedup=np.array(unique[:K]),global_raw=top(y.mean(0)-c),conditional=top(local),
                cells=cell,portfolio=np.array(picks),calendar=top(x.mean(0)))

def test(y,a,idx,c):
    n=a.sum(0)[idx]
    wins=((y>0)&a).sum(0)[idx]
    p=binom.sf(wins-1,n,(1+c)/2)
    order=np.argsort(p)
    ok=np.zeros(K,bool)
    ok[order]=np.logical_and.accumulate(p[order]<=.05/np.arange(K,0,-1))
    assert not ok[n==0].any()
    return ok,(p<=.05).any()

def trial(b,r,e,d,c,mode):
    pi=[.7-r,.3,r]
    def draw(j,review=False):
        return sample(2026122700+b*3+j,[.25,.3,.45] if review and mode=='shift' else pi,
                      e,d,c,mode if review or mode=='null' else 'same')
    y,a,t=draw(0)
    v,h,_=draw(1)
    w,l,u=draw(2,True)
    out={}
    for arm,i in select(y,a,c).items():
        ok,raw=test(v,h,i,c)
        chosen=i[ok]
        pnl=((w[:,chosen]-c)*l[:,chosen]).sum(1)/K
        good=t[i]>1e-10
        rare=(gate[i]==2)&spec[i]&good
        out[arm]=dict(families=len(set(family[i[spec[i]&good]])),
          rare_hit=rare.any(),rare_confirm=(rare&ok).any(),
          bad_slots=(~good).sum(),miss_valid=(good&~ok).sum(),
          confirmed=ok.sum(),any_false=(ok&~good).any(),
          review_bad=(u[chosen]<=1e-10).sum(),net=pnl.mean(),
          utility=pnl.mean()-2*pnl.var(),cells=len(set(gate[i])),
          nrare=h[:,24].sum(),raw_any=raw)
        if mode=='null':
            out[arm]['reuse_any']=test(y,a,i,c)[0].any()
    return out

def run():
    result={}
    for name,pars in worlds.items():
        rows=[trial(b,*pars) for b in range(B)]
        table={arm:{k:np.array([r[arm][k] for r in rows],float)
                    for k in rows[0][arm]} for arm in rows[0]}
        report={arm:{k:round(x.mean(),7) for k,x in vals.items()} for arm,vals in table.items()}
        for arm,vals in table.items():
            for k in ['families','rare_hit','rare_confirm','net','utility']:
                delta=vals[k]-table['global_raw'][k]
                report[arm]['diff_'+k]=[round(delta.mean(),7),round(delta.std(ddof=1)/B**.5,7)]
        result[name]=report
    print(json.dumps(result,sort_keys=True,indent=1))

if __name__=='__main__': run()

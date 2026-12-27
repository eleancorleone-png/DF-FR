"""SR06. Set OPENBLAS_NUM_THREADS=1 before starting Python."""
import numpy as np, csv, time, resource, itertools, math
from pathlib import Path
worlds='base sparse clone drift cost null'.split()
arms='random elite swap plane hybrid'.split()
T=96; B=64; tol=1e-7
def write(f,rows):
    with open(f+'.csv','w',newline='') as h:
        out=csv.DictWriter(h,fieldnames=list(rows[0]),lineterminator='\n')
        out.writeheader()
        for row in rows:out.writerow({k:round(float(v),8) if isinstance(v,(float,np.floating)) else v for k,v in row.items()})
def sample(n,w,i):
    seed=606000+1000*worlds.index(w)+i
    g=np.random.default_rng(seed)
    a=g.uniform(-.25,1,n); group=g.integers(0,8,n)
    def window(test):
        f=g.choice([-1.,1.],T)
        z=g.integers(0,8,T)
        r=(0 if w=='null' else (-3 if test and w=='drift' else 3))*f+g.normal(0,7,T)
        scores=a[:,None]*f+.7*g.normal(size=(8,T))[group]+g.normal(size=(n,T))
        x=np.sign(scores)*(np.abs(scores)>.35)
        if w=='sparse':x*=group[:,None]==z
        if w=='clone':x[n//2:]=x[:n//2]
        return np.diff(x,axis=1,prepend=0,append=0),x@r,x,r
    return window(False),window(True),4 if w=='cost' else .85,seed
def fee(d,c):return c*np.abs(d).sum(-1)+.45*(d*d).sum(-1)
def score(d,g,c,idx):return g[idx].mean(-1)-fee(d[idx].mean(-2),c)
def metrics(data,c,idx):
    d,g,x,r=data;q=x[idx].mean(0);u=d[idx].mean(0)
    pnl=np.r_[q*r,0]-c*abs(u)-.45*u*u
    path=np.r_[0,pnl.cumsum()]
    assert abs(path[-1]-score(d,g,c,idx))<tol
    return path[-1],(np.maximum.accumulate(path)-path).max(),abs(u).sum()
def top(y,k):
    # Stable index ties, linear partition
    t=np.partition(y,len(y)-k)[-k]
    high=np.flatnonzero(y>t)
    return np.sort(np.r_[high,np.flatnonzero(y==t)[:k-len(high)]])
def solve(data,c,k,seed,arm,single):
    d,g,_,_=data;n=len(g);rng=np.random.default_rng(seed+900000)
    start=time.perf_counter()
    first=top(single,k);elite=top(single,n//2)
    best=-np.inf;seen=set();U=np.full(n,np.inf);ub=np.inf
    z=d[first].mean(0)
    rounds={'hybrid':16,'plane':B}.get(arm,0)
    for t in range(B):
        if t<rounds:
            h=c*np.sign(z)+.9*z
            y=(g-d@h)/k;J=top(y,k)
            bound=.45*(z@z)+y[J].sum()
            ub=min(ub,bound)
            U=np.minimum(U,bound+np.minimum(0,y-y[J].min()))
            idx=first if t==0 else J
            z=z+(d[J].mean(0)-z)*(2/(t+2))
        elif arm=='random':idx=np.sort(rng.choice(n,k,replace=False))
        elif t==0:idx=first
        elif arm=='elite':idx=np.sort(rng.choice(elite,k,replace=False))
        else:
            j=rng.integers(n)
            while j in winner:j=rng.integers(n)
            idx=winner.copy();idx[rng.integers(k)]=j;idx.sort()
        v=score(d,g,c,idx);seen.add(tuple(idx))
        if v>best:best=v;winner=idx.copy()
    elapsed=time.perf_counter()-start
    return best,winner,ub,U,len(seen),elapsed
def pair_audit(d,g,c,s,idx,opt,true):
    n=len(s);k=idx.shape[1]
    A,H=np.triu_indices(n,1);p=np.c_[A,H]
    e=score(d,g,c,p)-s[p].mean(1)
    R=abs(d[A]).sum(1)+abs(d[H]).sum(1)-abs(d[A]+d[H]).sum(1)
    keep=np.argsort(-abs(e),kind='stable')[:len(e)//5]
    cut=e.copy();cut[keep]=0
    def sums(a):
        E=np.zeros((n,n));E[A,H]=a
        return E[idx[:,:,None],idx[:,None,:]].sum((1,2))
    rr=sums(R);full=s[idx].mean(1)+4/k**2*sums(e)
    thin=full-4/k**2*sums(cut)
    err=4/k**2*sums(abs(cut))
    lo=c*rr*(1/(k*(k-1))-2/k**2);hi=c*rr*(1/k-2/k**2)
    for f,b in [(full,0),(thin,err)]:
        assert (true>=f+lo-b-tol).all() and (true<=f+hi+b+tol).all()
    def loss(f):return opt-(true[f.argmax()] if f.max()>0 else 0)
    return dict(full_loss=loss(full),thin_loss=loss(thin),formula_max=abs(full-true).max(),
        trunc_max=abs(full-thin).max(),bound_max=err.max(),edge_nonzero=np.mean(abs(e)>tol),
        mass=abs(e[keep]).sum()/max(abs(e).sum(),1e-10))
def run(n,w,i):
    small=n==20;k=4 if small else 10
    start=time.perf_counter()
    dev,test,c,seed=sample(n,w,i);d,g,_,_=dev
    single=g-fee(d,c)
    prep=time.perf_counter()-start
    key=dict(n=n,world=w,rep=i)
    if small:
        idx=np.array(list(itertools.combinations(range(n),k)))
        true=score(d,g,c,idx);opt=max(0,true.max())
        forced=np.array([true[(idx==j).any(1)].max() for j in range(n)])
        audit.append(dict(**key,opt=opt,**pair_audit(d,g,c,single,idx,opt,true)))
    for arm in arms:
        v,j,ub,U,distinct,secs=solve(dev,c,k,seed,arm,single)
        val=max(0,v)
        rec=dict(**key,arm=arm,ids='-'.join(map(str,j)),distinct=distinct,train=v,accept=int(v>0))
        net,dd,turn=metrics(test,c,j)
        rec.update(forced=net,net=net if v>0 else 0.,dd=dd if v>0 else 0.,turn=turn if v>0 else 0.)
        if small:rec.update(loss=opt-val,hit=int(opt-val<=tol))
        rec.update(upper_gap='',excluded='')
        if np.isfinite(ub):
            assert ub>=v-tol and (U[j]>=v-tol).all()
            if small:assert ub>=true.max()-tol and (U>=forced-tol).all()
            rec.update(upper_gap=max(0,ub)-val,excluded=np.mean(U<val-tol))
        (raw if small else scale).append(rec)
        timing.append(dict(**key,arm=arm,prep_ms=1000*prep,search_ms=1000*secs,process_peak_KiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss))
def avg(rows,key):return np.mean([float(r[key]) for r in rows if r[key]!=''])
def summarize(rows,large=False):
    out=[]
    for n in sorted(set(r['n'] for r in rows)):
        for w in (['base','sparse'] if large else worlds+['ALL']):
            for a in arms:
                sel=[r for r in rows if r['n']==n and r['arm']==a and w in ('ALL',r['world']) and r['rep']>=100]
                out.append(dict(n=n,world=w,arm=a,**{key:avg(sel,key) if sel[0][key]!='' else '' for key in list(sel[0])[5:]}))
    return out
if __name__=='__main__':
    raw=[];audit=[];timing=[];scale=[]
    for w in worlds:
        for i in [*range(4),*range(100,132)]:run(20,w,i)
    for n in [1000,10000]:
        for w in ['base','sparse']:
            for i in range(200,203):run(n,w,i)
    write('small',raw);write('edges',audit);write('large',scale);write('timing',timing)
    write('summary',summarize(raw));write('sizes',summarize(scale,True))
    contrasts=[]
    for w in worlds+['ALL']:
        for metric in ['loss','net']:
            def vec(a):return np.array([r[metric] for r in raw if r['rep']>=100 and r['arm']==a and w in ('ALL',r['world'])]).reshape(-1,32).mean(0)
            delta=vec('hybrid')-vec('swap');m=delta.mean();e=2.04*delta.std(ddof=1)/math.sqrt(32)
            contrasts.append(dict(world=w,metric=metric,mean=m,lo=m-e,hi=m+e))
    write('contrasts',contrasts)

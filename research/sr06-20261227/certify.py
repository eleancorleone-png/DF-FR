"""Post hoc: discrete supporting planes + capped binary branch search.
Separate from the equal-query benchmark. Float64, development only.
"""
from run import *
def audit(n,k,w,i,limit):
    dev,test,c,seed=sample(n,w,i)
    d,g,_,_=dev
    start=time.perf_counter()
    single=g-fee(d,c)
    best,J,ub,U,_,_=solve(dev,c,k,seed,'plane',single)
    base=best
    pool=np.where(U>=best-tol)[0]
    pool=pool[np.argsort(-U[pool],kind='stable')]
    m=len(pool)
    assert set(J)<=set(pool)
    # Replay same planes. Tighten intercept on attainable per-coordinate grid.
    z=d[top(single,k)].mean(0)
    grid=np.arange(-2*k,2*k+1)/k
    A=[];H=[]
    for t in range(B):
        h=c*np.sign(z)+.9*z
        y=(g-d@h)/k;S=top(y,k)
        A.append(y[pool])
        H.append((h[:,None]*grid-c*abs(grid)-.45*grid**2).max(1).sum())
        z+=(d[S].mean(0)-z)*(2/(t+2))
    A=np.array(A).T;H=np.array(H)
    suf=np.full((m+1,k+1,B),-np.inf)
    suf[:,0]=0
    for j in reversed(range(m)):
        suf[j,1:]=np.maximum(suf[j+1,1:],suf[j+1,:-1]+A[j])
    stack=[(0,(),H)];nodes=leaves=0
    while stack and nodes<limit:
        j,L,f=stack.pop();nodes+=1
        need=k-len(L)
        if np.min(f+suf[j,need])<best-tol:continue
        if need==0 or need==m-j:
            idx=np.array(L+tuple(pool[j:j+need]),int)
            v=score(d,g,c,idx);leaves+=1
            if v>best:best=v;J=idx
        else:
            stack.append((j+1,L,f))
            stack.append((j+1,L+(pool[j],),f+A[j]))
    gap=max([0.]+[np.min(f+suf[j,k-len(L)])-best for j,L,f in stack])
    elapsed=time.perf_counter()-start
    if n==20:
        opt=score(d,g,c,np.array(list(itertools.combinations(range(n),k)))).max()
        assert best-tol<=opt<=best+gap+tol
    return dict(n=n,world=w,rep=i,pool=m,nodes=nodes,leaves=leaves,budget=limit,pending=len(stack),initial=base,best=best,gap=gap,
        ids='-'.join(map(str,sorted(J))),test=metrics(test,c,J)[0],ms=elapsed*1000)
if __name__=='__main__':
    check=[audit(20,4,w,i,20000) for w in worlds for i in range(300,304)]
    large=[audit(10000,10,w,i,100000) for w in ['base','sparse'] for i in range(200,203)]
    write('certificate',check+large)
    for r in large:print(r)

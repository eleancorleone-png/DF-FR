from study import *
def dp(r,s,t):
    # One state per final action. All shifts share the same feasible action paths.
    n=s.shape[1]
    shifts=np.stack([np.roll(r,j) for j in range(n)])[:,None,:]
    A=np.stack([s,t])
    v=np.log1p(A[:,None,:,0]*shifts[:,:,0]-fee*abs(A[:,None,:,0]))
    fixed=v.copy()
    for i in range(1,n):
        w=A[:,:,i];p=A[:,:,i-1]
        same=np.log1p(w[:,None,:]*shifts[:,:,i]-fee*abs(w-p)[:,None,:])
        diff=np.log1p(w[:,None,:]*shifts[:,:,i]-fee*abs(w-p[::-1])[:,None,:])
        v=np.maximum(v+same,v[::-1]+diff)
        fixed+=same
    return v.max(0)/n,fixed.max(0)/n
def constrained(r,s,t,K):
    A=np.stack([s,t]);N=s.shape[1]
    v=np.full((2,K+1,len(s)),-np.inf)
    v[:,0]=np.log1p(A[:,:,0]*r[0]-fee*abs(A[:,:,0]))
    for i in range(1,N):
        w=A[:,:,i];p=A[:,:,i-1]
        z=v+np.log1p(w*r[i]-fee*abs(w-p))[:,None,:]
        z[:,1:]=np.maximum(z[:,1:],v[::-1,:-1]+np.log1p(w*r[i]-fee*abs(w-p[::-1]))[:,None,:])
        v=z
    return v.max(axis=(0,1))/N
if __name__=='__main__':
    out=[];null=[]
    for k in mapping:
        r,u,s,*_=inputs(k);r=r[120:];s=s[:,120:];u=u[:,120:]
        h,b=dp(r,s,u);gap=h-b
        limit=constrained(r,s,u,15)
        assert np.allclose(b[0],np.maximum(net(u,r)[0].mean(1),net(s,r)[0].mean(1)),atol=1e-12,rtol=0)
        assert np.all(h[0]+1e-13>=limit) and np.all(limit+1e-13>=b[0])
        for i in range(16):out.append([k,i//8,i%8,b[0,i],h[0,i],limit[i],gap[0,i],limit[i]-b[0,i],gap[1:,i].mean()])
        for j in range(len(r)):null.append([k,j,gap[j].mean()])
    save('ceiling',out,'market grammar seed best_fixed perfect capped gain capped_gain shifted_gain')
    save('shifts',null,'market lag gain')
    # Exhaustive small-prefix tests with actual paths.
    n=9
    for k in ['TWD','BRL','JPY']:
        r,u,s,*_=inputs(k);r=r[120:120+n];s=s[:,120:120+n];u=u[:,120:120+n]
        mx=np.full((4,16),-np.inf)
        for bits in itertools.product([0,1],repeat=n):
            score=net(np.where(bits,u,s),r)[0].mean(1)
            for j,K in enumerate([0,1,3,8]):
                if abs(np.diff(bits)).sum()<=K:mx[j]=np.maximum(mx[j],score)
        for j,K in enumerate([0,1,3,8]):assert np.allclose(mx[j],constrained(r,s,u,K),atol=1e-12,rtol=0)
        assert np.allclose(mx[-1],dp(r,s,u)[0][0],atol=1e-12,rtol=0)
    print('24576 prefix paths checked')

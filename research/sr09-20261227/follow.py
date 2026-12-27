"""Post hoc new-seed mechanisms. Selected class & break hidden from policies."""
from run import *
scenarios=['stable','blind','moderate','pulse','counterfeit','censor','recovery']
choices=['strong','light','mixture','clean','clean_noisy']
def simulate(w):
    g=np.random.default_rng(909500+scenarios.index(w))
    b=g.integers(32,65,N);star=g.integers(4,8,N);ii=np.arange(N)
    p=np.broadcast_to(p0,(T,N,K)).copy()
    active=np.arange(T)[:,None]>=b
    if w=='pulse':active&=np.arange(T)[:,None]<b+16
    if w=='stable':active[:]=False
    p[:,ii,star]=np.where(active,.70 if w=='moderate' else .90,.14)
    if w=='recovery':p[:,ii,star]=np.where(np.arange(T)[:,None]>=b+32,.02,p[:,ii,star])
    u=g.random(p.shape);y=(u<p).astype(int)
    labels=y.copy() if w!='counterfeit' else (u<p0).astype(int)
    if w=='censor':labels[(y==1)&(p==.9)&(g.random(p.shape)<.9)]=-1
    noisy=np.where(g.random(p.shape)<.1,1-y,y)
    # Time mixture: 50% no change, else one uniform start and one grid rate.
    grid=np.arange(.05,1,.1)
    m=np.zeros((3,N,K,len(grid)));recent=np.zeros((24,N,K),int)
    out=np.zeros((5,N,4));valid=np.zeros(N)
    seen=np.zeros((5,N),bool)
    for t in range(T):
        j=t-D
        if j>=0:
            pair=np.arange(K)//2==j%4;single=np.arange(K)==j%8
            obs=np.stack([np.where(pair,labels[j],-1),np.where(single,y[j],-1),np.where(single,noisy[j],-1)])
            recent[j%24]=obs[0]+1
            # Noise-aware likelihood in last arm.
            signal0=np.broadcast_to(p0,(3,K)).copy();signal0[2]=.1+.8*p0
            h=np.broadcast_to(grid,(3,1,1,len(grid))).copy();h[2]=.1+.8*grid
            z=signal0[:,None,:,None]
            L=np.where(obs[...,None]==1,h/z,(1-h)/(1-z))
            m=(m+1)*np.where(obs[...,None]>=0,L,1)
        baseline=T+T-max(0,j+1)
        mix=(baseline*p0+(m*grid).mean(-1))/(baseline+m.mean(-1))
        n=(recent>0).sum(0);hits=(recent==2).sum(0)
        q=np.concatenate([np.stack([(r*p0+hits)/(r+n) for r in (8,1)]),mix])
        take=q.argmax(-1);go=q.max(-1)>.25
        value=(8*p[t,ii,take]-2)*go
        best=8*p[t].max(1)-2
        used=t>=b;valid+=used
        seen|=(take==star)&go&used
        out+=np.stack([best-value,((p[t]-q)**2).mean(-1),go&(take==star),value],axis=-1)*used[None,:,None]
    return np.concatenate([out/valid[None,:,None],seen[...,None]],axis=-1)
if __name__=='__main__':
    a=np.stack([simulate(w) for w in scenarios]);rows=[]
    for w,mat in zip(scenarios,a):
        for name,x in zip(choices,mat):
            d=(x[:,0]-mat[0,:,0]).reshape(32,16).mean(1)
            u=d.mean();e=2.04*d.std(ddof=1)/math.sqrt(32)
            rows.append(dict(world=w,arm=name,**dict(zip(['regret','mse','pick','utility','ever'],x.mean(0))),vs_strong=u,lo=u-e,hi=u+e))
    write('follow',rows);np.savez_compressed('follow',records=a)

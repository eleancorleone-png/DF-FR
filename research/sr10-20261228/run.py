import numpy as np,itertools,csv,time
worlds='aligned mismatch rare drift cost null'.split()
P=np.array(list(itertools.combinations(range(8),2)))
L=np.array(list(itertools.combinations(range(5),2)))
ix=np.zeros((8,8),int);ix[P[:,0],P[:,1]]=ix[P[:,1],P[:,0]]=np.arange(28)
B=((np.arange(512)[:,None]>>np.arange(9))&1).astype(bool)
I=np.arange(512);O=B[:,0].astype(int);N=B[:,3].astype(int)
fields='value net dd turn cost accept good bad gap confirm'.split()
def write(f,rows):
    with open(f+'.csv','w',newline='') as h:
        out=csv.DictWriter(h,fieldnames=rows[0],lineterminator='\n');out.writeheader()
        for r in rows:out.writerow({k:round(float(v),7) if isinstance(v,(float,np.floating)) else v for k,v in r.items()})
def generate(g,w,t):
    skill=np.array([.82,.82,.50,.50,.18,.18,0,0])
    if w=='mismatch':skill=skill[::-1]
    if w=='drift' and t>=4:skill=np.array([-.8,-.8,-.4,-.4,.2,.2,.85,.85])
    state=(g.random(48)<(.10 if w=='rare' else .5)).astype(int)
    f=g.choice([-1,1],48)
    mu=(0 if w=='null' else 3.6)*f
    r=mu+g.normal(0,7,48)
    active=state==np.arange(8)[:,None]%2
    x=f*np.where(g.random((8,48))<(1+active*skill[:,None])/2,1,-1)
    return np.stack([x,x*active]),r,mu,2.4 if w=='cost' else .55
def table(data):
    x,r,mu,c=data
    delta=np.diff(x,axis=-1,prepend=0,append=0)
    fee=lambda v:c*v+.28*v*v
    single=x@r-fee(abs(delta)).sum(-1)
    q=x[:,P].mean(2)
    v=np.stack([abs(delta[:,P]).mean(2),abs(delta[:,P].mean(2))],axis=1)
    fees=fee(v);cost=fees.sum(-1)
    pnl=-fees.copy();pnl[...,:48]+=q[:,None]*r
    eq=pnl.cumsum(-1)
    dd=(np.maximum.accumulate(np.maximum(0,eq),axis=-1)-eq).max(-1)
    return single,eq[...,-1],(q@mu)[:,None]-cost,dd,v.sum(-1),cost
def choose(g,D,C,prior,resid,cnt):
    # Gumbel top five; shared random priorities for all masks
    key=g.gumbel(size=8)+B[:,1,None]*(np.arange(8)<2)*1.25+B[:,2,None]*prior
    pool=np.argsort(-key,axis=1,kind='stable')[:,:5]
    d=D[0][O]
    correct=B[:,8,None]*resid/(cnt+4)
    sc=d+correct
    pairs=pool[:,L]
    ids=ix[pairs[:,:,0],pairs[:,:,1]]
    rr=g.gumbel(size=28)[ids]
    approx=sc[I[:,None,None],pairs].mean(2)
    rank=rr+B[:,5,None]*approx/22
    slots=np.argsort(-rank,axis=1)[:,:4]
    J=ids[I[:,None],slots]
    real=D[1][O[:,None],N[:,None],J]+correct[I[:,None,None],P[J]].mean(2)
    score=np.where(B[:,4,None],real,approx[I[:,None],slots])
    pick=J[I,score.argmax(1)]
    proposed=score.max(1)>0
    use=proposed&(~B[:,6]|(C[1][O,N,pick]>0))
    ranked=pool[I[:,None],np.argsort(-sc[I[:,None],pool],axis=1)]
    # Prefer rarely checked entrants; no confirmation outcomes in ranking
    explore=g.gumbel(size=8)-np.log1p(cnt)
    audit=ranked[:,:2].copy()
    audit[:,1]=np.where(B[:,7],ranked[I,1+explore[I[:,None],ranked[:,1:]].argmax(1)],audit[:,1])
    ii=I[:,None]
    mature=C[0][O[:,None],audit]
    prior*=.8;prior[ii,audit]+=.7*np.tanh(mature/32)
    resid[ii,audit]+=mature-d[ii,audit];cnt[ii,audit]+=1
    assert np.all(audit[:,0]!=audit[:,1])
    return np.stack([(1<<pool).sum(1),pick+32*use+64*(proposed&B[:,6]),(1<<audit).sum(1)],axis=1).astype('uint8')
def score(T,code):
    j=code[:,1]%32;accept=(code[:,1]&32)>0
    value,net,dd,turn,cost=[T[k][O,N,j]*accept for k in [2,1,3,4,5]]
    return np.stack([value,net,dd,turn,cost,accept,value>0,accept&(value<=0),
      np.maximum(0,T[2][O,N].max(1))-value,(code[:,1]&64)>0],axis=-1)
def path(w,i):
    seed=1010000+worlds.index(w)*1000+i
    g=np.random.default_rng(seed);rng=np.random.default_rng(seed+500000)
    memory=[np.zeros((512,8)) for _ in range(3)]
    trace=[];out=[]
    for t in range(8):
        D,C=[table(generate(g,w,t)) for _ in range(2)]
        code=choose(rng,D,C,*memory)
        T=table(generate(g,w,t))
        assert np.all(T[2][:,1]>=T[2][:,0]-1e-9)
        trace.append(code);out.append(score(T,code))
    return np.array(trace),np.array(out)
def summarize(A):
    rows=[];effects=[];pairs=[]
    for j,w in enumerate(worlds+['ALL']):
        x=A[j] if w!='ALL' else A.mean(0)
        v=x[:,:,0]
        for m in range(512):rows.append(dict(world=w,mask=m,**dict(zip(fields,x[:,m].mean(0)))))
        def log(out,name,d):
            u=d.mean();e=2.04*d.std(ddof=1)/np.sqrt(32)
            out.append(dict(world=w,term=name,mean=u,lo=u-e,hi=u+e))
        for m in (0,121):log(pairs,'full-'+str(m),v[:,511]-v[:,m])
        log(pairs,'full-cash',v[:,511])
        for i in range(9):
            log(effects,str(i+1),v[:,B[:,i]].mean(1)-v[:,~B[:,i]].mean(1))
            log(pairs,'drop'+str(i+1),v[:,511]-v[:,511-2**i])
            for k in range(i):
                log(effects,f'{k+1}x{i+1}',4*(v*np.where(B[:,i]==B[:,k],1,-1)).mean(1))
    write('means',rows);write('effects',effects);write('paired',pairs)
if __name__=='__main__':
    a=[];times=[]
    for w in worlds:
        t=time.perf_counter()
        raw,out=zip(*(path(w,i) for i in range(100,132)))
        np.savez_compressed(w,trace=np.array(raw))
        a.append(np.mean(out,axis=1));times.append(dict(world=w,seconds=time.perf_counter()-t))
    summarize(np.array(a));write('time',times)

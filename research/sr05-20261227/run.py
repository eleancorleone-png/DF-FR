"""Synthetic SR05. Python 3.12, numpy 2.3.5. No external inputs."""
import numpy as np, itertools as it, functools, math, csv
worlds='stable clone rare drift cost null'.split()
methods='single book delete shapley banzhaf owen pair team random cash'.split()
I=range(6); T=96
M=np.array([[(s>>i)&1 for i in I] for s in range(64)])
n=M.sum(1); W=M/np.maximum(1,n[:,None])
tri=np.where(n==3)[0]; bits=2**np.arange(6)
@functools.lru_cache(None)
def weights(groups):
    A=np.zeros((6,64))
    for i in I:
        peers=np.array([g==groups[i] for g in groups]); b=peers.sum()
        other=set(groups)-{groups[i]}; k=len(other)
        for s in np.where(M[:,i]==0)[0]:
            counts=[set(M[s,np.array(groups)==g]) for g in other]
            if any(len(x)>1 for x in counts):continue
            r=sum(1 in x for x in counts); a=M[s,peers].sum()
            p=1/((k+1)*math.comb(k,r)*b*math.comb(b-1,a))
            A[i,s]-=p;A[i,s+2**i]+=p
    return A
SH=weights(tuple(I))
def market(g,w,test):
    z=g.random(T)<(.06 if w=='rare' else .35)
    f=g.normal(size=(T,4))
    f[:,0]=np.sign(f[:,0])
    r=4*f[:,0]*np.where(z & (w=='drift') & test,-1,1)*(w!='null')+g.normal(0,8,T)
    return z.astype(int),f,r
def positions(P,data):
    z,f,r=data
    score=np.einsum('itj,tj->it',P[:,z,:],f)
    return np.sign(score)*(np.abs(score)>.35)
def game(X,data,c,mat=W):
    q=mat@X
    dq=np.diff(q,axis=1,prepend=0,append=0)
    v=np.abs(dq);cost=c*v+.45*v*v
    pnl=-cost.copy();pnl[:,:T]+=q*data[2]
    eq=np.cumsum(pnl,axis=1)
    dd=(np.maximum.accumulate(np.maximum(eq,0),axis=1)-eq).max(1)
    return eq[:,-1],cost.sum(1),v.sum(1),dd,cost
def evaluate(X,data,c,groups):
    v,_,_,_,cost=game(X,data,c)
    # Shared-account bookkeeping convention, including terminal liquidation
    change=np.abs(np.diff(X,axis=1,prepend=0,append=0))
    book=X@data[2]/6-change@(cost[-1]/np.maximum(1,change.sum(0)))
    shap=SH@v; owen=weights(tuple(groups))@v
    assert max(abs(x.sum()-v[-1]) for x in (book,shap,owen))<1e-8
    delete=v[-1]-v[63-bits]
    bz=(2*M-1).T@v/32
    s=v[bits];pairs=v[np.bitwise_or.outer(bits,bits)]-s[:,None]-s
    pairs=np.triu(pairs,1)
    approx=M[tri]@s+np.einsum('ti,ij,tj->t',M[tri],pairs,M[tri])
    return v,dict(single=s,book=book,delete=delete,shapley=shap,banzhaf=bz,owen=owen,pair=approx,team=v[tri])
def start(w):
    P=np.zeros((6,2,4))
    P[:,:,0]=[[1,0],[0,1],[.75,.75],[.6,-.8],[.5,.6],[.3,.9]]
    P[2:,:,1:]=np.array([[1,0,0],[0,.55,0],[0,0,.8],[-1,0,0]])[:,None,:]
    groups=np.array([0,1,2,3,4,5])
    if w=='clone':
        P[4:]=P[0];groups[4:]=0
    return P,groups
def one(w,i):
    g=np.random.default_rng(505000+1000*worlds.index(w)+i)
    c=4 if w=='cost' else .85
    states={}
    for t in range(4):
        dev=market(g,w,False);test=market(g,w,True)
        entrants=g.normal(0,.65,(3,2,4));entrants[:,:,0]+=.55
        mutation=g.normal(0,.28,(3,2,4))
        rand=g.choice(tri)
        for mode in ['common','mutate']:
            for name in methods:
                if t and name!='cash':
                    old,ids=states[mode,name]
                    P=np.concatenate([old,entrants if mode=='common' else old+mutation])
                    groups=np.r_[ids,np.arange(3)+6+3*t if mode=='common' else ids]
                else:P,groups=start(w)
                x=positions(P,dev)
                v,score=evaluate(x,dev,c,groups)
                if name in ('pair','team'):mask=tri[np.argmax(score[name])]
                elif name=='random':mask=rand
                elif name=='cash':mask=0
                else:mask=bits[np.argsort(-score[name],kind='stable')[:3]].sum()
                idx=np.where(M[mask])[0]
                states[mode,name]=P[idx],groups[idx]
                y=positions(P,test)
                net,cost,turn,dd,_=game(y,test,c)
                err=score[name].sum()-v[-1] if name in methods[:6] else 0
                yield dict(world=w,rep=i,mode=mode,gen=t,method=name,mask=mask,
                  train=v[mask],net=net[mask],cost=cost[mask],turn=turn[mask],dd=dd[mask],
                  gap=net[tri].max()-net[mask] if mask else 0,
                  unique=len(set(tuple(x[j]) for j in idx)),families=len(set(groups[idx])),
                  alloc_abs=abs(err),selected_family0=sum(groups[idx]==0),
                  synergy=v[mask]-score['single'][idx].mean() if mask else 0)
def write(file,rows):
    with open(file+'.csv','w',newline='') as f:
        out=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n');out.writeheader()
        for row in rows:out.writerow({k:round(float(v),6) if isinstance(v,(float,np.floating)) else v for k,v in row.items()})
if __name__=='__main__':
    rows=[r for w in worlds for i in [*range(4),*range(100,132)] for r in one(w,i)]
    write('raw',rows)
    a=[];b=[]
    for w in worlds+['ALL']:
        for mode in ['common','mutate']:
            pool=[r for r in rows if r['mode']==mode and r['rep']>=100 and w in (r['world'],'ALL')]
            E={}
            for name in methods:
                f=[r for r in pool if r['method']==name]
                E[name]=np.array([r['net'] for r in f]).reshape(-1,32,4).mean((0,2))
                a.append(dict(world=w,mode=mode,method=name,last=np.mean([r['net'] for r in f if r['gen']==3]),
                    **{k:np.mean([r[k] for r in f]) for k in list(f[0])[6:]}))
            for l,r in [('team','shapley'),('shapley','book'),('delete','book'),('owen','shapley'),('pair','team'),('team','cash')]:
                d=E[l]-E[r]; m=d.mean(); e=2.04*d.std(ddof=1)/np.sqrt(32)
                b.append(dict(world=w,mode=mode,pair=l+'-'+r,delta=m,lo=m-e,hi=m+e,wins=int(sum(d>1e-8))))
    write('summary',a);write('contrasts',b)

"""Post hoc falsification, fresh seeds 200..231. Same generator as run.py."""
from run import *
def scaled(w,i):
    g=np.random.default_rng(505000+1000*worlds.index(w)+i)
    c=4 if w=='cost' else .85
    states={}
    for t in range(4):
        dev=market(g,w,False);test=market(g,w,True)
        entrants=g.normal(0,.65,(3,2,4));entrants[:,:,0]+=.55
        mutation=g.normal(0,.28,(3,2,4))
        rand=g.choice(tri)
        for mode in ['common','mutate']:
            for name in ('pair','scaled','team'):
                if t and name!='cash':
                    old,ids=states[mode,name]
                    P=np.concatenate([old,entrants if mode=='common' else old+mutation])
                    groups=np.r_[ids,np.arange(3)+6+3*t if mode=='common' else ids]
                else:P,groups=start(w)
                x=positions(P,dev)
                v,score=evaluate(x,dev,c,groups)
                if name=='scaled':
                    s=v[bits]
                    excess=np.triu(v[np.bitwise_or.outer(bits,bits)]-(s[:,None]+s)/2,1)
                    guess=M[tri]@s/3+4/9*np.einsum('ti,ij,tj->t',M[tri],excess,M[tri])
                    mask=tri[np.argmax(guess)]
                    # independent triangle bounds for each triple
                    gain=np.abs(np.diff(x,axis=1,prepend=0,append=0)).sum(1)
                    R=np.triu((gain[:,None]+gain)-np.abs(np.diff(x[:,None,:]+x[None,:,:],axis=2,prepend=0,append=0)).sum(2),1)
                    R=np.einsum('ti,ij,tj->t',M[tri],R,M[tri])
                    # excess includes c*R/2 before scaling
                    assert np.all(v[tri]>=guess-c*R/18-1e-8)
                    assert np.all(v[tri]<=guess+c*R/9+1e-8)
                elif name in ('pair','team'):mask=tri[np.argmax(score[name])]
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
rows=[r for w in worlds for i in range(200,232) for r in scaled(w,i)]
write('scale_raw',rows)
a=[]
for w in worlds+['ALL']:
    for mode in ['common','mutate']:
        pool=[r for r in rows if r['mode']==mode and w in (r['world'],'ALL')]
        for k in ('pair','scaled','team'):
            vec=np.array([r['net'] for r in pool if r['method']==k]).reshape(-1,32,4).mean((0,2))
            if k=='pair':base=vec
            if k=='scaled':mid=vec
            if k=='team':
                for pair,d in [('scaled-pair',mid-base),('scaled-team',mid-vec)]:
                    m=d.mean();e=2.04*d.std(ddof=1)/np.sqrt(32)
                    a.append(dict(world=w,mode=mode,pair=pair,delta=m,lo=m-e,hi=m+e))
write('scale',a)
print(a[-4:])

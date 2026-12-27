"""SR07 Gaussian sufficient-statistic and retry trials. No I/O beyond local files."""
import numpy as np,csv,math
from statistics import NormalDist
worlds='null rare dense clone noisy flip'.split()
width=[8,32,128,512]
methods='raw bonf fresh reuse8 adjust8 split8 freshZ dedup'.split()
R=128;rows=np.arange(R)
def quant(m):return NormalDist().inv_cdf(1-.05/m)
def write(name,a):
    with open(name+'.csv','w',newline='') as h:
        out=csv.DictWriter(h,fieldnames=list(a[0]),lineterminator='\n')
        out.writeheader()
        for r in a:out.writerow({k:round(float(x),9) if isinstance(x,(float,np.floating)) else x for k,x in r.items()})
def panel(w,b):
    g=np.random.default_rng(7070700+1000*worlds.index(w)+b)
    mu=np.where(g.random((R,512))<(.2 if w=='dense' else .02),1.5,-.1)
    sd=np.full_like(mu,8.)
    if w=='null':mu[:]=0
    if w=='noisy':mu[:,3::4]=-.1;sd[:,3::4]=20
    # search, fresh, 128 per slot, rescreen 64, final 512
    Z=g.normal(size=(5,R,512))
    if w=='clone':
        ids=np.arange(512)//8
        mu=mu[:,ids];Z=Z[:,:,ids]
    return mu,sd,Z
def simulate():
    stats=[];raw=np.full((6,32,4,8,R),-1,dtype=np.int16)
    for wi,w in enumerate(worlds):
        for b in range(32):
            mu,sd,Z=panel(w,b)
            for j,n in enumerate(width):
                def search(m):return mu[:,:n]+sd[:,:n]*Z[0,:,:n]/np.sqrt(m)
                m=3072//n
                x=search(m);order=np.argsort(-x,axis=1,kind='stable')[:,:8]
                ix=order[:,0]; z=x/sd[:,:n]*np.sqrt(m)
                def confirm(I,t,layer):
                    return (mu[rows,I]*np.sqrt(t)/sd[rows,I]+Z[layer,rows,I])
                def rerank(t,layer):
                    V=(mu[rows[:,None],order]*np.sqrt(t)/sd[rows[:,None],order]+Z[layer,rows[:,None],order])
                    return order[rows,V.argmax(1)],V.max(1)
                r8,z8=rerank(128,2);s8,_=rerank(64,3)
                iz=z.argmax(1)
                tests=[(ix,z[rows,ix],1),(ix,z[rows,ix],n),(ix,confirm(ix,1024,1),1),
                  (r8,z8,1),(r8,z8,8),(s8,confirm(s8,512,4),1),(iz,confirm(iz,1024,1),1)]
                if w=='clone':
                    reduced=search(m*8);di=reduced.argmax(1)
                    tests.append((di,confirm(di,1024,1),1))
                for h,(I,v,l) in enumerate(tests):
                    acc=v>quant(l);truth=mu[rows,I]
                    future=-truth if w=='flip' else truth
                    raw[wi,b,j,h]=I+512*acc.astype(np.int16)+1024*(truth>0).astype(np.int16)
                    train=reduced if h==7 else x
                    stats.append(dict(world=w,batch=b,n=n,method=methods[h],accept=acc.mean(),
                        available=(mu[:,:n].max(1)>0).mean(),positive_pick=(truth>0).mean(),
                        true_accept=(acc&(truth>0)).mean(),false_accept=(acc&(truth<=0)).mean(),
                        bad_future=(acc&(future<=0)).mean(),value=(acc*future).mean(),
                        pre=(acc*truth).mean(),optimism=(train[rows,I]-truth).mean()))
    np.savez_compressed('trials',code=raw)
    return stats
def report(stats):
    S={};summary=[];pairs=[]
    for a in stats:S.setdefault((a['world'],a['n'],a['method']),[]).append(a)
    for (w,n,h),sub in S.items():
        r={k:np.mean([a[k] for a in sub]) for k in list(sub[0])[4:]}
        r['false_share']=r['false_accept']/r['accept'] if r['accept'] else ''
        r['reject']=1-r['accept']
        summary.append(dict(world=w,n=n,method=h,**r))
    def compare(w,n,h,n2,h2):
        d=np.array([a['value']-b['value'] for a,b in zip(S[w,n,h],S[w,n2,h2])])
        m=d.mean();e=2.04*d.std(ddof=1)/math.sqrt(32)
        pairs.append(dict(world=w,n=n,arm=h,ref_n=n2,ref=h2,delta=m,lo=m-e,hi=m+e))
    for n,n2 in zip(width[1:],width):compare('rare',n,'fresh',n2,'fresh')
    compare('noisy',128,'freshZ',128,'fresh')
    for n in width:compare('clone',n,'dedup',n,'fresh')
    write('summary',summary);write('contrasts',pairs)
def retry():
    g=np.random.default_rng(7079999);N=65536
    eps=g.normal(size=(N,32));common=g.normal(size=(N,1))
    results=[];codes=[]
    for rho in (0,.8):
        x=math.sqrt(rho)*common+math.sqrt(1-rho)*eps
        for name,q in [('fixed',quant(1)),('spend',quant(32))]:
            ok=x>q;first=np.where(ok.any(1),1+ok.argmax(1),0).astype('uint8')
            codes.append(first)
            results.append(dict(rho=rho,rule=name,any_error=(first>0).mean(),mean_checks=np.where(first>0,first,32).mean()))
    np.savez_compressed('retry_trials',first=np.array(codes))
    write('retry',results)
if __name__=='__main__':report(simulate());retry()

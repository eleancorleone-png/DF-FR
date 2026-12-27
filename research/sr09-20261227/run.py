"""SR09. Decisions see only requested labels at maturity."""
import numpy as np, csv, hashlib, math
worlds='stable balanced blind reverse pulse counterfeit censor'.split()
arms='fixed top explore uniform rotate pooled recent alarm'.split()
N=512;T=128;D=4;K=8
p0=np.array([.52]*4+[.14]*4)
alt=np.clip(p0[:,None]+np.array([-.35,.35]),.01,.99)
def write(name,rows):
    with open(name+'.csv','w',newline='') as f:
        out=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n')
        out.writeheader()
        for r in rows:out.writerow({k:round(float(x),9) if isinstance(x,(float,np.floating)) else x for k,x in r.items()})
def panel(w):
    g=np.random.default_rng(909000+(0 if w=='counterfeit' else worlds.index(w)))
    u=g.random((T,N,K));random=g.random((T,N,K))
    p=np.tile(p0,(T,1))
    if w=='balanced':p[48:]=[.05,.05,.99,.99,.53,.01,.01,.01]
    if w in ('blind','counterfeit','censor'):p[48:,7]=.90
    if w=='reverse':p[48:]=p0[::-1]
    if w=='pulse':p[48:64,7]=.90
    y=(u<p[:,None,:]).astype('int8')
    label=(u<p0).astype('int8') if w=='counterfeit' else y.copy()
    if w=='censor':
        drop=(label[48:,:,7]==1)&(g.random((T-48,N))>=.1)
        label[48:,:,7][drop]=-1
    return p,y,label,random
def experiment(w,trusted=False):
    p,y,label,random=panel(w)
    shape=(len(arms),N,K)
    request=np.zeros((T,*shape),bool)
    complete=np.zeros((T,*shape),np.int8)
    count=np.zeros(shape);sums=count.copy();rc=count.copy();rs=count.copy()
    R=np.zeros((*shape,2));first=np.full(shape[:2],T)
    peak=np.ones(shape[:2]);history=hashlib.sha256()
    names='regret expected realized mse bias brier pick7 miss7 bad reject uncovered'.split()
    stats=np.zeros((len(names),*shape[:2]))
    for t in range(T):
        j=t-D
        if j>=0:
            result=label[j]
            if trusted:
                # Post hoc substitute a clean result only for the second rotating slot.
                result=result.copy();z=2*(j%4)+1;result[:,z]=y[j,:,z]
            available=request[j] & (result>=0)
            complete[j]=np.where(available,1+result,0)
            history.update(complete[j].tobytes())
            win=complete[j]==2
            count+=available;sums+=win;rc+=available;rs+=win
            if j>=24:
                rc-=complete[j-24]>0;rs-=complete[j-24]==2
            L=np.where(win[...,None],alt/p0[:,None],(1-alt)/(1-p0[:,None]))
            R=(R+1)*np.where(available[...,None],L,1.)
            ev=(R.mean(axis=(-1,-2))+(T-j-1))/T
            first=np.where((first==T)&(ev>=20),t,first)
            peak=np.maximum(peak,ev)
        q=(8*p0+sums)/(8+count)
        q[0]=p0
        for group in [slice(0,4),slice(4,8)]:
            q[5,:,group]=(32*p0[group][0]+sums[5,:,group].sum(1,keepdims=True))/(32+count[5,:,group].sum(1,keepdims=True))
        q[6]=(8*p0+rs[6])/(8+rc[6])
        q[7]=np.where((first[7]<=t)[:,None],q[6],p0)
        order=np.argsort(-q,axis=2,kind='stable')
        take=order[:,:,0];active=q.max(2)>.25
        req=request[t]
        req[[0,4,5,6,7],:,2*(t%4):2*(t%4)+2]=True
        ii=np.arange(N)
        req[1,ii[:,None],order[1,:,:2]]=True
        req[2,ii,take[2]]=True
        req[2,ii,np.argmin(random[t]+req[2],axis=1)]=True
        req[3,ii[:,None],np.argsort(random[t],axis=1)[:,:2]]=True
        assert (req.sum(-1)==2).all()
        history.update(q.tobytes());history.update(req.tobytes());history.update(take.tobytes())
        if t>=48:
            true=p[t,take];actual=y[t,ii,take]
            expected=active*(8*true-2)
            error=q-p[t]
            stats+=np.stack([max(0,8*p[t].max()-2)-expected,expected,active*(8*actual-2),
              (error**2).mean(2),error.mean(2),((q-y[t])**2).mean(2),active&(take==7),
              (p[t,7]>p[t,:7].max())&(~active|(take!=7)),active&(actual==0),~active,(count==0).sum(2)])
    assert (first[4]==first[7]).all()
    metrics=dict(zip(names,stats/(T-48)))
    metrics.update(first=first,peak=peak,prealarm=first<48+D,detected=(first>=48+D)&(first<T),
        delay_capped=np.maximum(first-48,0),noalert=first==T,missing=2*(T-D)-count.sum(2),seen7=count[:,:,7])
    return metrics,history.hexdigest()
def summarize(w,m):
    return [dict(world=w,arm=a,**{k:float(x[i].mean()) for k,x in m.items()}) for i,a in enumerate(arms)]
def compare(w,m,a,b):
    d=(m['regret'][arms.index(a)]-m['regret'][arms.index(b)]).reshape(32,16).mean(1)
    u=d.mean();e=2.04*d.std(ddof=1)/math.sqrt(32)
    return dict(world=w,pair=a+'-'+b,delta=u,lo=u-e,hi=u+e)
if __name__=='__main__':
    summary=[];contrasts=[];hashes=[];packed=[]
    for w in worlds:
        m,digest=experiment(w)
        if w=='stable':ref=digest
        if w=='counterfeit':assert digest==ref
        hashes.append(dict(world=w,sha256=digest))
        summary.extend(summarize(w,m))
        packed.append(np.stack(list(m.values()),axis=-1))
        for name,a,b in [('blind','explore','top'),('balanced','rotate','pooled'),('stable','recent','fixed'),('counterfeit','rotate','fixed')]:
            if name==w:contrasts.append(compare(w,m,a,b))
    write('summary',summary);write('contrasts',contrasts);write('histories',hashes)
    for w,z in zip(worlds,packed):np.savez_compressed(w,records=z,fields=np.array(list(m)))

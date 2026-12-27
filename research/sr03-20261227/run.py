"""SR03. No external inputs except the adjacent synthetic profile."""
import json
from pathlib import Path
import numpy as np
C=json.loads(Path(__file__).with_name('profile.json').read_text())
assert C['scope']=='SR03_SYNTHETIC'
R,T=C['chains'],C['rounds']
I=np.arange(R)
F=np.arange(72)//12
J=np.arange(72)%12
FEATURE=np.array(C['risk'])[F]
WEIGHTS=np.array(C['generator_weights'])[F]
METRICS=['audit','latent','fast','gap','bad_family','positive','n_families','unique_winners',
         'g1','e1','verify_n','feedback','elite_match','population_families','near_opt']
ARMS=C['arms']
def panel(seed):
    rng=np.random.default_rng(seed)
    noise={k:rng.normal(0,s,(T,R,72)) for k,s in C['noise'].items()}
    return (rng.exponential(size=(T,R,72)),rng.integers(0,12,(R,6)),
            rng.random((T,R)),rng.integers(0,4,(T,R)),rng.integers(2,5,(T,R)),noise)

def landscape(world,t,peak):
    bad=world=='mismatch' or (world=='shift' and t>=16)
    center=np.array(C['centers_bad' if bad else 'centers_good'])[F]
    dist=abs(peak[:,F]-J)
    mu=center-.025*np.minimum(dist,12-dist)
    if world=='null':mu.fill(0.)
    return mu

def controller(a,t,q,coin,random_id,frozen):
    if a.startswith('G'):return np.full(R,int(a[1])*2+int(a[3]))
    if t<8:return np.full(R,t%4)
    if a in ('joint','separate'):
        if t<=9:
            if a=='joint':frozen[:]=q.argmax(1)
            else:
                g=q[:,2:].sum(1)>q[:,:2].sum(1)
                e=q[:,1::2].sum(1)>q[:,::2].sum(1)
                frozen[:]=2*g+e.astype(int)
        return frozen.copy()
    return np.where(coin<C['explore_rate'],random_id,q.argmax(1))

def simulate(world,a,data,mutate_audit=False):
    keys,peak,coin,rand,split,noise=data
    value=np.zeros((R,4))
    count=np.zeros_like(value)
    frozen=np.zeros(R,int)
    parent=np.full(R,-1)
    strength=np.zeros(R)
    log=[]
    events=[]
    winners=[]
    total=0
    for t in range(T):
        if t>=C['delay']:
            prev,who,reward,proxy=events[t-C['delay']]
            obs=proxy if a=='proxy' else reward
            if a=='no_negative':obs=np.maximum(0,obs)
            if a not in ('joint','separate'):
                value*=C['discount']
                count*=C['discount']
            value[I,prev]+=obs
            count[I,prev]+=1
            strength*=.82
            improve=reward>strength
            parent[improve]=who[improve]
            strength[improve]=reward[improve]
        q=value/(count+.5)
        pair=controller(a,t,q,coin[t],rand[t],frozen)
        g,e=pair//2,pair%2
        k=np.full(R,3)
        evolving=a in ('evolve','dynamic','random_split','explore','verify')
        if t>=8:
            if a=='dynamic':
                gap=np.diff(np.sort(q,1)[:,-2:],axis=1).ravel()
                # Low evidence: broader proposal. Close leaders: more rechecks.
                k=np.where(q.max(1)<.08,2,np.where(gap<.07,4,3))
            if a=='random_split':k=split[t]
            if a=='explore':k.fill(2)
            if a=='verify':k.fill(4)
        b=24-4*k
        assert np.all(b+4*k+4==C['charge'])
        total+=int((b+4*k+4).sum())
        w=np.where(g[:,None]==1,WEIGHTS,1.).astype(float)
        if evolving and t>=8:
            same=(F==parent[:,None]//12)&(parent[:,None]>=0)
            delta=np.abs(J-parent[:,None]%12)
            neighbor=same&(np.minimum(delta,12-delta)<=1)
            w*=1+np.minimum(strength[:,None],1.)*(3*same+7*neighbor)
        order=np.argsort(keys[t]/w,axis=1)
        mu=landscape(world,t,peak)
        raw=mu+(0 if world=='clean' else C['bias'])*FEATURE+noise['fast'][t]
        # Score only proposed IDs, using a shared pre-generated noise panel.
        selected=np.empty(R,int)
        diversity=np.empty(R)
        pool=np.empty(R)
        for n in np.unique(k):
            h=np.where(k==n)[0]
            ii=h[:,None]
            ids=order[h,:24-4*n]
            score=raw[ii,ids]+e[ii]*(noise['adjust'][t,ii,ids]-C['bias']*FEATURE[ids])
            ix=np.argsort(-score,axis=1,kind='stable')[:,:n]
            finalists=np.take_along_axis(ids,ix,axis=1)
            v=mu[ii,finalists]+noise['verify'][t,ii,finalists]
            selected[h]=finalists[np.arange(len(h)),v.argmax(1)]
            diversity[h]=1+(np.diff(np.sort(F[finalists],axis=1),axis=1)!=0).sum(1)
            pool[h]=1+(np.diff(np.sort(F[ids],axis=1),axis=1)!=0).sum(1)
        u=mu[I,selected]
        raw_w=raw[I,selected]
        mature=u+noise['feedback'][t,I,selected]
        events.append((pair,selected,mature,raw_w))
        audit=u+noise['audit'][t,I,selected]+(10 if mutate_audit else 0)
        winners.append(selected)
        log.append([audit,u,raw_w,raw_w-u,F[selected]==2,u>0,diversity,
                    np.zeros(R),g,e,k,mature,F[selected]==parent//12,pool,u>=mu.max(1)-.05])
    assert total==R*T*C['charge']
    z=np.asarray(log,float)
    # Cumulative distinct winning families since round 9, evaluated offline.
    seen=np.zeros((R,6),bool)
    for t in range(8,T):
        seen[I,F[winners[t]]]=True
        z[t,7]=seen.sum(1)
    return z,np.array(winners)

def estimate(v):
    m=v.mean()
    se=v.std(ddof=1)/np.sqrt(R)
    return [m,se,m-2.498*se,m+2.498*se]

def main(seed):
    data=panel(seed)
    result={}
    for world in C['worlds']:
        rows={}
        by={}
        for a in ARMS:
            x,w=simulate(world,a,data)
            rows[a]=x[8:].mean(0)
            by[a]=dict(mean=rows[a].mean(1),phase=[y[:,0].mean() for y in (x[8:16],x[16:24],x[24:])],
                       end_families=x[-1,7].mean())
        r,s,t,u=[rows[a] for a in ARMS[:4]]
        contrasts={'G':(t+u-r-s)/2,'E':(s+u-r-t)/2,'interaction':u-t-s+r,
                   'G_at_E0':t-r,'G_at_E1':u-s,'E_at_G0':s-r,'E_at_G1':u-t}
        for a,b in [('joint','separate'),('online','joint'),('proxy','online'),
                    ('evolve','online'),('dynamic','evolve'),('dynamic','random_split'),
                    ('dynamic','explore'),('dynamic','verify'),('no_negative','online'),
                    ('online','G0E0'),('joint','G1E1'),('separate','G1E1')]:
            contrasts[a+'-'+b]=rows[a]-rows[b]
        result[world]=dict(arms=by,contrasts={k:estimate(v[0]) for k,v in contrasts.items()})
    return result

def clean(v):
    if isinstance(v,dict):return {k:clean(x) for k,x in v.items()}
    return np.round(v,7).tolist()
if __name__=='__main__':
    print(json.dumps(clean({str(s):main(s) for s in C['seeds']}),sort_keys=True,separators=(',',':')))

"""SR02 standalone synthetic experiment. python run.py > results.json"""
import json, time, sys
from pathlib import Path
import numpy as np
C=json.loads(Path(__file__).with_name('profile.json').read_text())
assert C['scope']=='SR02_SYNTHETIC_ONLY'
R,T,J=C['replicas'],C['steps'],C['width']
idx=np.arange(R)
eta=C['noise']
ops=[x[0] for x in C['operators']]
assert ops==['sign_x','joint_xy','sign_z','placebo_xw']
def features(rng,n):
    x,y,z,w=rng.integers(0,2,(4,R,J,n),dtype=np.int8)*2-1
    return compile_panel(C,dict(x=x,y=y,z=z,w=w))

def compile_panel(profile,panel):
    out=[]
    for name,asset,node in profile['operators']:
        if asset!='negative_control' and asset not in profile['assets']:
            raise ValueError('missing asset')
        op,*args=node
        if op not in ('read','product') or len(args)!=(1 if op=='read' else 2):
            raise ValueError('operator signature')
        if any(k not in ('x','y','z','w') for k in args):
            raise ValueError('input unavailable')
        v=panel[args[0]]
        if op=='product': v=v*panel[args[1]]
        out.append(v)
    return np.concatenate(out,axis=1)

def task(seed,f):
    dev,test,plant,key=[np.random.default_rng(s) for s in seed.spawn(4)]
    target=f*J+plant.integers(J,size=R) if f>=0 else np.full(R,-1)
    def data(rng,n):
        a=features(rng,n)
        y=a[idx,target] if f>=0 else np.ones((R,n),dtype=np.int8)
        y=y*np.where(rng.random((R,n))<(eta if f>=0 else .5),-1,1)
        return a,y
    return data(dev,C['dev']),data(test,C['hold']),target,key.exponential(size=(R,4*J))

def posterior(p,ids,errors):
    # Unscored targets integrate to likelihood ratio 1, conditional on scored outputs.
    lr=(2*eta)**errors*(2*(1-eta))**(C['dev']-errors)
    L=np.ones_like(p)
    for f in range(3):
        L[:,f]+=np.where(ids//J==f,lr-1,0).sum(1)/J
    q=p*L
    return q/q.sum(1,keepdims=True)

def evaluate(arm,b,f,p,dev,key,paused):
    adaptive=arm in ('adaptive','flat_adapt','no_reset','switch')
    weights=np.ones((R,4))
    weights[:,3]=0
    if arm in ('correct','wrong','static_xy'):
        favorite=1 if arm=='static_xy' or f<0 else (f+int(arm=='wrong'))%3
        weights[:,favorite]=6
    if adaptive:
        weights[:,:3]=C['floor']+(1-C['floor'])*(3*p[:,:3]+p[:,3,None])
    if arm=='switch':
        paused[p[:,1]<.15]=True
        paused[p[:,1]>.55]=False
        weights[paused,1]=C['floor']
    if arm in ('compact','placebo'):
        weights[:,1]=0
        weights[:,3]=int(arm=='placebo')
    w=weights.repeat(J,axis=1)
    priority=np.divide(key,w,out=np.full_like(key,np.inf),where=w>0)
    ids=np.argsort(priority,axis=1,kind='stable')[:,:b]
    assert (w[idx[:,None],ids]>0).all()
    x,y=dev
    pred=x[idx[:,None],ids]
    errors=(pred!=y[:,None]).sum(2)
    pick=(errors*(4*J)+ids).argmin(1)
    win=ids[idx,pick]
    act=errors[idx,pick]/C['dev']<.5-(.5-eta)/2
    if adaptive:
        q=posterior(p,ids,errors)
        h=0 if arm=='no_reset' else C['reset']
        p=(1-h)*q+h/4
    return ids,win,act,p

def run():
    rows={}
    timers=dict.fromkeys(C['arms'],0.)
    for world,seq in C['worlds'].items():
        seeds=np.random.SeedSequence(C['seed']).spawn(T)
        states={}
        pauses={}
        for b in C['budgets']:
            for a in C['arms']:
                pauses[b,a]=np.zeros(R,bool)
                prior=[.1,.7,.1,.1] if a!='flat_adapt' else [.25]*4
                states[b,a]=np.tile(prior,(R,1))
                rows[world,b,a]=[]
        for t in range(T):
            f=seq[t%2] if world=='alternating' else seq[t//6]
            dev,(x,y),target,key=task(seeds[t],f)
            for (b,a),p in states.items():
                tic=time.perf_counter()
                ids,win,act,post=evaluate(a,b,f,p,dev,key,pauses[b,a])
                states[b,a]=post
                pred=x[idx,win]
                score=.5+(.5-eta)*pred*act[:,None]
                loss=((score-(1+y)/2)**2).mean(1)
                net=act*((pred*y).mean(1)-C['cost'])
                hit=(ids==target[:,None]).any(1)
                recovered=act&(win==target)
                assert np.all(~recovered|hit)
                rows[world,b,a].append(np.array([hit,recovered,loss,net,act,
                    (ids//J==1).mean(1),p[:,1],p[:,1]<.15,p[:,1]>.55],float))
                timers[a]+=time.perf_counter()-tic
    print(json.dumps(timers),file=sys.stderr)
    return rows

def summarize(rows):
    out={}
    for (world,b,a),v in rows.items():
        x=np.stack(v)
        ref=np.stack(rows[world,b,'uniform'])
        mean=x.mean((0,2))
        delta=(x-ref).mean(0)
        off=x[:,7].astype(bool)
        on=x[:,8].astype(bool)
        r=dict(mean=mean,delta_se=np.array([[d.mean(),d.std(ddof=1)/np.sqrt(R)] for d in delta[:4]]),
               phase=x.reshape(3,6,9,R).mean((1,3))[:,[0,1,2,3,5,6]],
               off_then_on=(off[6:12].any(0)&on[12:].any(0)).mean())
        out[f'{world}/{b}/{a}']=r
    return out

def clean(x):
    if isinstance(x,dict): return {k:clean(v) for k,v in x.items()}
    return np.round(x,8).tolist()

if __name__=='__main__':
    print(json.dumps(clean(summarize(run())),sort_keys=True,separators=(',',':')))

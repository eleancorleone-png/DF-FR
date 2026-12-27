from run import *
from pathlib import Path
import hashlib
p=Path('../sr06-20261227/small.csv')
if not p.exists():p=Path('../sr06/small.csv')
s=p.read_bytes()
assert hashlib.sha1(b'blob '+str(len(s)).encode()+b'\0'+s).hexdigest()=='2c7880045c682decc2f0f257c0c680842f6997a8'
src=list(csv.DictReader(p.open()))
rec=[];T=96;N=128
for wi,w in enumerate('base sparse clone drift cost null'.split()):
    for i in range(100,132):
        original=np.random.default_rng(606000+wi*1000+i)
        a=original.uniform(-.25,1,20);group=original.integers(0,8,20)
        g=np.random.default_rng(707000+wi*1000+i)
        f=g.choice([-1.,1.],(N,T));z=g.integers(0,8,(N,T))
        e=g.normal(0,7,(N,T))
        scores=a[:,None,None]*f+.7*g.normal(size=(8,N,T))[group]+g.normal(size=(20,N,T))
        x=np.sign(scores)*(np.abs(scores)>.35)
        if w=='sparse':x*=group[:,None,None]==z
        if w=='clone':x[10:]=x[:10]
        for r in src:
            if r['world']!=w or int(r['rep'])!=i:continue
            ids=list(map(int,r['ids'].split('-')))
            q=x[ids].mean(0)*int(r['accept'])
            d=np.diff(q,axis=1,prepend=0,append=0)
            fee=(4 if w=='cost' else .85)*abs(d).sum(1)+.45*(d*d).sum(1)
            def ret(sign):return (q*(sign*f+e)).sum(1)-fee
            A=ret(0 if w=='null' else 3);B=ret(-3) if w=='drift' else A
            D=max(0,float(r['train']));O=float(r['net'])
            rec.append(dict(world=w,rep=i,arm=r['arm'],D=D,S=A.mean(),T=B.mean(),O=O,
              optimism=D-A.mean(),shift=A.mean()-B.mean(),residual=B.mean()-O,mcse=B.std(ddof=1)/np.sqrt(N)))
write('bridge',rec);summary=[]
for w in 'base sparse clone drift cost null ALL'.split():
    for arm in 'random elite swap plane hybrid'.split():
        sel=[r for r in rec if w in ('ALL',r['world']) and r['arm']==arm]
        summary.append(dict(world=w,arm=arm,**{k:np.mean([r[k] for r in sel]) for k in list(sel[0])[3:]}))
write('bridge_summary',summary)

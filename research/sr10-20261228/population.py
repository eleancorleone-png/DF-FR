"""Post hoc exact finite distribution audit. No feedback to the search."""
from run import *
def distribution(w,t):
    skill=np.array([.82,.82,.5,.5,.18,.18,0.,0.])
    if w=='mismatch':skill=skill[::-1]
    if w=='drift' and t>=4:skill=np.array([-.8,-.8,-.4,-.4,.2,.2,.85,.85])
    c=2.4 if w=='cost' else .55
    mass=.10 if w=='rare' else .5
    out=np.zeros((2,2,28))
    for cond in [0,1]:
        for j,(a,b) in enumerate(P):
            atoms=[]
            for state,f,r,s in itertools.product([0,1],[-1,1],[-1,1],[-1,1]):
                u,v=a%2==state,b%2==state
                prob=(mass if state else 1-mass)*(1+r*u*skill[a])*(1+s*v*skill[b])/8
                atoms.append([prob,f*r*(u or not cond)/2,f*s*(v or not cond)/2,f*(0 if w=='null' else 3.6)])
            p,x,y,mu=np.array(atoms).T
            assert abs(p.sum()-1)<1e-9
            gross=48*sum(p*(x+y)*mu)
            def fee(X,Y):
                V=abs(X+Y) if net else abs(X)+abs(Y)
                return c*V+.28*V**2
            for net in [0,1]:
                start=p@fee(x,y)
                step=p@fee(x[:,None]-x,y[:,None]-y)@p
                out[cond,net,j]=gross-2*start-47*step
    return out
rows=[];masks=[0,121,127,255,383,447,511]
for wi,w in enumerate(worlds):
    raw=np.load(w+'.npz')['trace']
    for t in [0,4]:
        z=distribution(w,t)
        for m in masks:
            d=raw[:,t:t+4,m,1]
            val=z[O[m],N[m],d%32];yes=(d&32)>0
            pos=val>1e-8
            rows.append(dict(world=w,half=t//4,mask=m,accepted=yes.sum(),good=(yes&pos).sum(),bad=(yes&~pos).sum(),
                distinct=len(np.unique(d[yes&pos]%32)),expected=(yes*val).mean(),oracle=max(0,z[O[m],N[m]].max())))
write('population',rows)
for m in masks:
    a=[r for r in rows if r['mask']==m]
    print(m,sum(r['good'] for r in a),sum(r['bad'] for r in a),np.mean([r['expected'] for r in a]))

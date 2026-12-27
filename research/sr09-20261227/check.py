"""Reconstruct per-path reports and separately enumerate likelihood ratios."""
from run import *
from follow import scenarios,choices
def rows(name):
    with open(name+'.csv') as f:return list(csv.DictReader(f))
def check(a,b):
    assert math.isclose(float(a),float(b),abs_tol=2e-8,rel_tol=1e-10),(a,b)
allrows=rows('summary')
def packed(w):
    a=np.load(w+'.npz')
    return dict(zip(a['fields'],np.moveaxis(a['records'],-1,0)))
for w in worlds:
    M=packed(w)
    for i,a in enumerate(arms):
        r=next(t for t in allrows if t['world']==w and t['arm']==a)
        for k,y in M.items():check(r[k],y[i].mean())
        assert M['regret'][i].min()>-1e-9
    for i in (0,5,6,7):assert np.array_equal(M['first'][i],M['first'][4])
for r in rows('contrasts'):
    m=packed(r['world'])['regret']
    a,b=map(arms.index,r['pair'].split('-'))
    d=np.array([np.mean(m[a,i:i+16]-m[b,i:i+16]) for i in range(0,N,16)])
    u=d.mean();h=2.04*d.std(ddof=1)/math.sqrt(len(d))
    for k,v in zip(['delta','lo','hi'],[u,u-h,u+h]):check(r[k],v)
for key in ('first','peak','pick7','reject','uncovered','seen7'):
    assert np.array_equal(packed('stable')[key],packed('counterfeit')[key])
for w in ['stable','blind','reverse','censor']:
    p,y,z,_=panel(w)
    # Direct reverse cumulative products instead of forward recursion.
    for i in range(12):
        ob=np.arange(T)[:,None]%4==np.arange(K)[None,:]//2
        L=np.where((ob&(z[:,i]>=0))[:,:,None],np.where(z[:,i,:,None]==1,alt/p0[:,None],(1-alt)/(1-p0[:,None])),1.)
        seq=[]
        for end in range(1,T-D+1):
            prod=np.cumprod(L[:end][::-1],axis=0)
            seq.append((prod.sum()/(K*2)+T-end)/T)
        crossing=next((t+D for t,x in enumerate(seq) if x>=20),T)
        check(crossing,packed(w)['first'][4,i]);check(max(1,max(seq)),packed(w)['peak'][4,i])
a=np.load('follow.npz')['records']
for r in rows('follow'):
    z=a[scenarios.index(r['world']),choices.index(r['arm'])]
    for k,x in zip(['regret','mse','pick','utility','ever'],z.mean(0)):check(r[k],x)
print('PASS: 56 primary rows, 4 contrasts, 48 direct LR paths, 35 follow-up rows')

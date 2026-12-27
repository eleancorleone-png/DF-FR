"""Run from this directory. Compare primary replay, then fixed fresh seed."""
import numpy as np
import run as m
import json
from math import comb
from itertools import product
C=m.C
from copy import deepcopy
from pathlib import Path
source=Path(__file__).resolve().parent.parent/'ura-20261227'/'URA-ASSETS.jsonl'
if source.exists():
    assets={v['asset_id']:v['content_hash'] for v in map(json.loads,source.read_text().splitlines())}
    assert all(assets[k]==v for k,v in C['assets'].items())
else:
    print('URA file absent, skipping source pin verification',file=m.sys.stderr)
a=np.array(list(product([-1,1],repeat=4))).T
x,y,z,w=a
panel={k:v[:,None] for k,v in zip('xyzw',a)}
assert np.array_equal(m.compile_panel(C,panel),np.stack([x,x*y,z,x*w],1))
for bad in [['product','x'],['read','future'],['other','x']]:
    tmp=deepcopy(C)
    tmp['operators'][1][2]=bad
    try:m.compile_panel(tmp,panel)
    except ValueError:pass
    else:raise AssertionError('invalid expression accepted')
assert C['width']==12 and C['steps']==18
assert len(set(product(range(3),range(m.J))))==36
# Exact branch probabilities by enumeration for a small sampled panel.
ids=np.array([[0,1,13,24]])
errors=np.array([[18,31,34,29]])
p=np.array([[.1,.7,.1,.1]])
q=m.posterior(p,ids,errors)
mass=[]
for f in range(3):
    v=[]
    for j in range(12):
        a=np.flatnonzero(ids[0]==12*f+j)
        e=int(errors[0,a[0]]) if len(a) else 0
        v.append((.32**e*.68**(72-e)/.5**72) if len(a) else 1.)
    mass.append(np.mean(v)*p[0,f])
mass.append(.1)
assert np.allclose(q[0],mass/np.sum(mass))
# With a full budget, ordering must not affect choice.
dev,hold,target,key=m.task(np.random.SeedSequence(900),1)
for b in [6,12,36]:
    for arm in C['arms']:
        if b==36 and arm in ('compact','placebo'):continue
        i,w,a,_=m.evaluate(arm,b,1,np.tile(p,(m.R,1)),dev,key,np.zeros(m.R,bool))
        assert np.all(np.diff(np.sort(i,axis=1),axis=1)>0)
        assert i.shape==(m.R,b)
        if b==36:
            if arm=='uniform': base=(w,a)
            assert np.array_equal(base[0],w) and np.array_equal(base[1],a)
        if arm in ('compact','placebo'):assert not (i//12==1).any()
# Special case posterior null, and extreme updates.
assert np.isclose(q.sum(),1)
def pairs(rows):
    out={}
    for world in C['worlds']:
        for b in C['budgets']:
            for a,r in [('adaptive','flat_adapt'),('adaptive','no_reset'),('switch','adaptive'),
                        ('static_xy','uniform'),('uniform','placebo'),('uniform','compact'),
                        ('correct','uniform'),('wrong','uniform'),('adaptive','uniform'),
                        ('switch','uniform'),('uniform','half')]:
                if r=='half' and b!=12:continue
                x=np.array(rows[world,b,a])
                z=np.array(rows[world,6,'uniform'] if r=='half' else rows[world,b,r])
                d=(x-z).mean(0)
                out[f'{world}/{b}/{a}-{r}']=[[float(u.mean()),float(u.std(ddof=1)/np.sqrt(m.R))] for u in d[1:4]]
    return m.clean(out)
out={}
for seed in [2026122702,17012345]:
    C['seed']=seed
    rows=m.run()
    stats=m.clean(m.summarize(rows))
    if seed==2026122702:
        assert stats==json.load(open('results.json'))
    for k,v in stats.items():
        world,b,a=k.split('/')
        if a=='uniform' and world!='null':
            assert abs(v['mean'][0]-int(b)/36)<.03
        if world=='null':assert v['mean'][:2]==[0.,0.]
        if a=='placebo' and world=='aligned':assert v['mean'][0]==0.
    out[str(seed)]=dict(pairs=pairs(rows),returned=[stats['returning/'+str(b)+'/switch']['off_then_on'] for b in [6,12]])
print(json.dumps(out,separators=(',',':'),sort_keys=True))

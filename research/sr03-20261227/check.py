"""SR03 additional dynamic factorial and replay checks. python check.py > checks.json"""
import run as m
import numpy as np
import json
from pathlib import Path
orig=m.controller
def constrained(a,t,q,coin,random_id,frozen):
    if t<8 or a not in ('neither','gen','eval','both'):
        return orig(a,t,q,coin,random_id,frozen)
    options=np.array({'neither':[0],'gen':[0,2],'eval':[0,1],'both':[0,1,2,3]}[a])
    return options[np.where(coin<m.C['explore_rate'],random_id%len(options),
                            q[:,options].argmax(1))]
m.controller=constrained
results=json.loads(Path('results.json').read_text())
def run(seed):
    d=m.panel(seed)
    out={}
    for world in m.C['worlds']:
        raw=[]
        for arm in ('neither','gen','eval','both'):
            x,w=m.simulate(world,arm,d)
            raw.append(x[8:,0].mean(0))
        r,s,t,u=raw
        base=results[str(seed)][world]
        assert abs(r.mean()-base['arms']['G0E0']['mean'][0])<1e-7
        assert abs(u.mean()-base['arms']['online']['mean'][0])<1e-7
        out[world]=dict(means=np.mean(raw,1),interaction=m.estimate(u-s-t+r),
                        both_gen=m.estimate(u-s),both_eval=m.estimate(u-t))
        for n,v in base['arms'].items():
            a=v['mean']
            assert abs(a[2]-a[1]-a[3])<2e-7
            assert 2<=a[10]<=4 and 1<=a[6]<=a[10]+1e-7
            assert 1<=v['end_families']<=6
            if world=='null':assert a[1]==0 and a[5]==0
        cells=[base['arms'][name]['mean'][0] for name in m.ARMS[:4]]
        assert abs(np.dot(cells,[1,-1,-1,1])-base['contrasts']['interaction'][0])<3e-7
    return out
out={str(seed):run(seed) for seed in m.C['seeds']}
d=m.panel(m.C['seeds'][0])
for a in m.ARMS:
    x,w=m.simulate('complement',a,d)
    y,z=m.simulate('complement',a,d,True)
    assert np.array_equal(w,z) and np.array_equal(x[:,1:],y[:,1:])
    assert np.allclose(y[:,0]-x[:,0],10)
    assert np.isclose(x[8:,0].mean(),results['2026122703']['complement']['arms'][a]['mean'][0],atol=1e-7)
# Perturb round 11 feedback only. No decisions may change until round 13.
new=(*d[:-1],dict(d[-1]))
new[-1]['feedback']=d[-1]['feedback'].copy()
new[-1]['feedback'][10]+=10
changed={}
for a in ['online','dynamic','proxy']:
    _,w=m.simulate('complement',a,d)
    _,z=m.simulate('complement',a,new)
    assert np.array_equal(w[:12],z[:12])
    changed[a]=int((w[12:]!=z[12:]).sum())
assert changed['proxy']==0 and min(changed['online'],changed['dynamic'])>0
out['feedback_perturbation']=changed
print(json.dumps(m.clean(out),sort_keys=True,indent=1))

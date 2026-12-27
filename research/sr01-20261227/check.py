import json
import numpy as np
from math import comb
from sr01 import sample, select, worlds, test, K, gate
from scipy.stats import binom
for n in range(30):
    for h in range(n+1):
        exact=sum(comb(n,i)*.54**i*.46**(n-i) for i in range(h,n+1))
        assert abs(binom.sf(h-1,n,.54)-exact)<1e-12
for name,(r,e,d,c,mode) in worlds.items():
    y,a,t=sample(91,[.7-r,.3,r],e,d,c,mode)
    p=r*(1-e)/(r*(1-e)+(1-r)*e/2)
    expected=.84*(r+.8**d*(p-r))-.26
    expected={'null':c,'flip':-expected}.get(mode,expected)-c
    assert abs(t[24]-expected)<1e-12
    print(name, round(expected,6))
    arms=select(y,a,c)
    assert len(arms)==6 and all(len(set(i))==K for i in arms.values())
    assert np.array_equal(y[:,0],y[:,1])
    assert np.all(a[:,::12].sum(1)==1)
    assert not test(y,np.zeros_like(a),arms['cells'],c)[0].any()
with open('results.json') as f: data=json.load(f)
assert set(data)==set(worlds)
for name,arms in data.items():
    for arm,v in arms.items():
        assert 0<=v['rare_confirm']<=v['rare_hit']<=1
        assert abs(v['net']-arms['global_raw']['net']-v['diff_net'][0])<2e-7
        if name=='null': assert v['bad_slots']==6
        if name in ('flip','shift'):
            for key in ['rare_hit','rare_confirm','confirmed','bad_slots']:
                assert v[key]==data['base'][arm][key]
print('checks passed')

"""Post hoc: exact expectation of frozen policies under different calibration accuracy."""
from model import *
def fixed_value(arm,q):
    @cache
    def V(s,b,h):
        actions=policy(s,b,12,arm)
        if actions==('S',):
            j=stop(s)[1]
            return 0 if j<0 else 8*p[h][j]-2
        v=0.
        for a in actions:
            if a=='C':r=q if h else 1-q
            elif a=='G':r=m[h][1]
            else:r=.1+.8*p[h][int(a[1])]
            v+=(-price*cost[a]+(1-r)*V(update(s,a,0),b-cost[a],h)+r*V(update(s,a,1),b-cost[a],h))/len(actions)
        return v
    return .8*V(root,12,1)+.2*V(root,12,0)
out=[]
for arm in arms:
    lo=fixed_value(arm,0);hi=fixed_value(arm,1)
    for q in (0,.1,.5,.8,.9,1):
        y=fixed_value(arm,q)
        assert abs(y-(lo+q*(hi-lo)))<1e-9
        if q==.9:assert abs(y-evaluate(root,12,12,arm)[0])<1e-9
        out.append(dict(arm=arm,q=q,value=y))
    if arm=='optimal':print('switch',(dp(root,12,-1,True)[0]-lo)/(hi-lo))
write('sensitivity',out)
# reachable optimal states before action, with masses
flow={root:1.};rows=[]
for b in reversed(range(13)):
    for s,mass in list(flow.items()):
        if sum(s[:6])+2*sum(s[2:6])+int(s[6]>=0)!=12-b:continue
        val,a=dp(s,b)
        rows.append(dict(state=' '.join(map(str,s)),b=b,mass=mass,posterior_H=belief(s)[0],now=stop(s)[0],optimal=val,action=a))
        if a!='S':
            for r,t in transition(s,a):flow[t]=flow.get(t,0)+mass*r
assert abs(sum(x['mass'] for x in rows if x['action']=='S')-1)<1e-10
write('tree',rows)

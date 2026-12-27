"""SR04 deterministic artificial paths. Standard library, Python 3.12."""
import random, math, statistics as st, csv, itertools, json, functools
worlds='base stable fast mixed noisy drift decay low high overlap conflict thin shock lag'.split()
arms='cash single mix hard hysteresis band soft duration net joint blind'.split()
dev=range(8)
test=range(100,124)
T=192
def path(w,i):
    g=random.Random(404000+1000*worlds.index(w)+i)
    z=g.choice([-1,1]); left=0; history=[]; out=[]
    for t in range(T):
        if not left:
            z=-z; age=0
            left=g.choice(dict(stable=[64,96],fast=[1,2],mixed=[2,2,25,45]).get(w,[5,9,14]))
        age+=1; left-=1; history.append(z)
        sign=z*(-1 if g.random()<dict(noisy=.38,drift=0).get(w,.12) else 1)
        s=sign*g.uniform(.25,1)
        m=3*z
        if w=='drift' and t>=96:m=-m
        if w=='lag':m=3*history[max(0,t-3)]
        if w=='decay':m*=math.exp(-(age-1)/2)
        if w=='shock' and 90<=t<102:m=-14*z
        out.append((s,z,m,.35+g.gauss(0,5),m+g.gauss(0,8)))
    return out
def duration(paths):
    runs=[]
    for p in paths:
        runs.extend([len(list(v)) for _,v in itertools.groupby(p,key=lambda r:r[0]>0)][1:-1])
    return {a:st.fmean(min(8,n-a+1) for n in runs if n>=a) for a in range(1,max(runs)+1)}
def sim(w,p,D,k,h):
    b=1-h; cap=.28 if w=='thin' else 2
    c=dict(low=.08,high=8).get(w,1.6); impact=1.5 if w=='thin' else .35
    def fee(v):return c*v+impact*v*v
    x=y=prior=run=ew=net=peak=dd=vol=cost=wrong=delay=got=possible=flips=move=0
    pn=[]; seen=[0,0]; hit=[0,0]
    for t,(s,z,m,r,u) in enumerate(p):
        a=1 if s>0 else -1
        run=run+1 if prior==a else 1
        flips+=int(prior!=0 and prior!=a); prior=a
        H=min(T-t,D.get(run,1))
        def fill(A,B):
            dx=A-x;dy=B-y
            v=abs(dx)+abs(dy)
            if k=='hard':
                oldp=(x/h+y/b)/2 if h else max(y,0)
                oldn=(x/h-y/b)/2 if h else max(-y,0)
                v=abs((a==1)-oldp)+abs((a==-1)-oldn)
            f=min(1,cap/v) if v>1e-12 else 1
            return x+f*dx,y+f*dy,min(v,cap)
        X,Y=h,b*a
        if k=='cash':X=Y=0
        if k=='single':Y=b
        if k=='mix':Y=0
        if k=='hysteresis' and run<2:X,Y=x,y
        if k=='soft':Y=b*s
        if k=='band':
            width=b*min(.95,c/5)
            Y=max(b*s-width,min(y,b*s+width))
        if k=='duration' and H*2*a*(b*a-y)<=fee(abs(h-x)+abs(b*a-y)):X,Y=x,y
        if k in ('joint','blind'):
            alpha=a*(2 if k=='blind' else .6+max(-4,min(4,ew))*.7)
            def score(q):
                X,Y,v=q
                return H*(.35*X+alpha*Y-.015*(25*X*X+64*Y*Y))-fee(v)
            X,Y,v=max([(x,y,0),fill(0,0)]+[fill(h,b*j/4) for j in range(-4,5)],key=score)
        else:X,Y,v=fill(X,Y)
        assert abs(X)+abs(Y)<=1+1e-9 and abs(X-x)+abs(Y-y)<=v+1e-8 and v<=cap
        def mu(X,Y):return .35*X+m*Y
        wrong+=max(0,mu(x,y)-mu(X,Y))
        if t and m*p[t-1][2]<0: lagging=True
        if not t:lagging=False
        if Y*m>1e-10:lagging=False
        if lagging:delay+=abs(m)*b-Y*m
        got+=mu(X,Y);possible+=mu(h,b if m>0 else -b)
        j=int(z>0);seen[j]+=1; hit[j]+=int(Y*m>1e-10)
        move+=int(abs(Y-y)>1e-9 or abs(X-x)>1e-9)
        x,y=X,Y
        ew=.94*ew+.06*a*u
        vol+=v;cost+=fee(v); pnl=x*r+y*u-fee(v)
        pn.append(pnl);net+=pnl;peak=max(peak,net);dd=max(dd,peak-net)
    return dict(net=net,gross=net+cost,cost=cost,turn=vol,dd=dd,es=-st.fmean(sorted(pn)[:10]),
                capture=got/possible,coverage=min(hit[j]/seen[j] for j in range(2)),
                wrong=wrong,delay=delay,moves=move,signal_flips=flips)
def write(name,rows):
    with open(name+'.csv','w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n')
        writer.writeheader()
        for r in rows:writer.writerow({k:round(v,7) if isinstance(v,float) else v for k,v in r.items()})
def avg(rs):
    return {k:st.fmean(r[k] for r in rs) for k in metrics}
rows=[];cross=[];ds={}
for w in worlds:
    train=[path(w,i) for i in dev];D=duration(train);ds[w]=D
    h=dict(overlap=.9,conflict=0).get(w,.35)
    for i in [*dev,*test]:
        p=path(w,i)
        res={k:sim(w,p,D,k,h) for k in arms}
        if w!='thin':assert abs(res['hard']['gross']-res['net']['gross'])<1e-7
        if w!='thin':assert res['net']['cost']<=res['hard']['cost']+1e-7
        for k,r in res.items():
            for ref in ['mix','single','hard']:r['vs_'+ref]=r['net']-res[ref]['net']
            rows.append(dict(world=w,id=i,arm=k,**r))
        for h2 in (.1,.45,.8):
            for k in ('net','joint'):
                r=sim(w,p,D,k,h2)
                cross.append(dict(world=w,id=i,h=h2,arm=k,standalone=st.fmean(x*h2+(1-h2)*u for s,z,m,x,u in p if s>0),**r))
metrics=list(r.keys())+['vs_mix','vs_single','vs_hard']
write('raw',rows);write('population',cross)
json.dump(ds,open('duration.json','w'),sort_keys=True)
summary=[];contrasts=[];choice=[]
for w in worlds+['ALL']:
    group=[r for r in rows if r['id'] in test and w in ('ALL',r['world'])]
    for k in arms:summary.append(dict(world=w,arm=k,**avg([r for r in group if r['arm']==k])))
    for a,b in [('joint','mix'),('joint','net'),('net','hard'),('duration','hysteresis'),('joint','blind')]:
        d=[st.fmean(r['net'] for r in group if r['id']==i and r['arm']==a)-st.fmean(r['net'] for r in group if r['id']==i and r['arm']==b) for i in test]
        m=st.fmean(d);e=2.069*st.stdev(d)/math.sqrt(len(d))
        contrasts.append(dict(world=w,pair=a+'-'+b,delta=m,lo=m-e,hi=m+e,wins=sum(x>1e-7 for x in d)))
    if w=='ALL':continue
    for k in ('net','joint'):
        for method in ('standalone','net'):
            def value(h,ids,metric):
                return st.fmean(r[metric] for r in cross if r['world']==w and r['arm']==k and r['h']==h and r['id'] in ids)
            h=max((.1,.45,.8),key=lambda h:value(h,dev,method))
            choice.append(dict(world=w,router=k,criterion=method,h=h,test_net=value(h,test,'net'),test_dd=value(h,test,'dd')))
write('summary',summary);write('contrasts',contrasts);write('choice',choice)

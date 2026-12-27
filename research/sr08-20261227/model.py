"""SR08 exchangeable belief-state dynamic program. No external data."""
import csv,math
from functools import lru_cache
cache=lru_cache(None)
root=(0,0,0,0,0,0,-1)
price=.08
arms='optimal noC greedy two info fixed random stop'.split()
cost={'G':1,'C':1,'V0':2,'V1':2,'S':0}
def write(name,rows):
    with open(name+'.csv','w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n');w.writeheader()
        for row in rows:w.writerow({k:round(v,10) if isinstance(v,float) else v for k,v in row.items()})
def likelihood(p,x):return p if x else 1-p
def like(j,h,y):
    x=j if j<2 else (j-2)//2
    a=likelihood(.85 if h else .15,x==y)
    return a if j<2 else a*likelihood(.9,j%2==y)
m=[[.85*like(j,h,0)+.15*like(j,h,1) for j in range(6)] for h in (0,1)]
p=[[.15*like(j,h,1)/m[h][j] for j in range(6)] for h in (0,1)]
@cache
def belief(s):
    L=[likelihood(.8,h)*(.9 if s[6]==h else .1 if s[6]>=0 else 1)*math.prod(m[h][j]**n for j,n in enumerate(s[:6])) for h in (0,1)]
    q=L[1]/sum(L)
    return q,tuple((1-q)*p[0][j]+q*p[1][j] for j in range(6))
@cache
def stop(s):
    v=0.;who=-1
    for j,t in enumerate(belief(s)[1]):
        if s[j] and 8*t-2>v+1e-12:v=8*t-2;who=j
    return v,who
def update(s,a,x):
    t=list(s)
    if a=='G':t[x]+=1
    elif a=='C':t[6]=x
    else:
        j=int(a[1]);t[j]-=1;t[2+2*j+x]+=1
    return tuple(t)
@cache
def transition(s,a):
    q,P=belief(s)
    if a=='G':r=(1-q)*m[0][1]+q*m[1][1]
    elif a=='C':r=.1+.8*q
    else:r=.1+.8*P[int(a[1])]
    return ((1-r,update(s,a,0)),(r,update(s,a,1)))
def feasible(s,b):
    if b<1:return []
    return ['G']+(['C'] if s[6]<0 else [])+['V'+str(j) for j in (0,1) if s[j] and b>=2]
def ent(x):return -x*math.log2(x)-(1-x)*math.log2(1-x)
@cache
def dp(s,b,depth=-1,noC=False):
    best=stop(s)[0];action='S'
    if depth==0:return best,action
    for a in feasible(s,b):
        if noC and a=='C':continue
        v=-price*cost[a]+sum(r*dp(t,b-cost[a],max(-1,depth-1),noC)[0] for r,t in transition(s,a))
        if v>best+1e-12:best=v;action=a
    return best,action
@cache
def policy(s,b,B,method):
    A=feasible(s,b)
    if method=='stop' or not A:return ('S',)
    if method=='optimal':a=dp(s,b)[1]
    elif method=='noC':a=dp(s,b,-1,True)[1]
    elif method=='two':a=dp(s,b,2)[1]
    elif method=='greedy':
        v=0.;a='S'
        for u in A:
            gain=(sum(r*stop(t)[0] for r,t in transition(s,u))-stop(s)[0])/cost[u]-price
            if gain>v+1e-12:v=gain;a=u
    elif method=='info':
        a=max(A,key=lambda u:(ent(transition(s,u)[1][0])-ent(.85 if u=='G' else .9))/cost[u])
    elif method=='fixed':
        if sum(s[:6])<B//2:a='G'
        else:a=max((v for v in A if v.startswith('V')),key=lambda u:belief(s)[1][int(u[1])],default='S')
    elif method=='random':return tuple(A)
    else:raise ValueError(method)
    return (a,)
@cache
def evaluate(s,b,B,method):
    A=policy(s,b,B,method)
    if A==('S',):
        v,j=stop(s)
        return (v,0.,0.,0.,0.,float(j<0),0.)
    out=[0.]*7
    for a in A:
        for x,(r,t) in enumerate(transition(s,a)):
            z=evaluate(t,b-cost[a],B,method)
            delta=(-price*cost[a],cost[a],a=='G',a.startswith('V'),a=='C',0.,a.startswith('V') and not x)
            for j in range(7):out[j]+=r*(z[j]+delta[j])/len(A)
    return tuple(out)
if __name__=='__main__':
    import time
    tab=[]
    for B in range(17):
        for arm in arms:
            t=time.perf_counter();z=evaluate(root,B,B,arm)
            if arm=='optimal':assert abs(z[0]-dp(root,B)[0])<1e-10
            assert abs(z[1]-z[2]-2*z[3]-z[4])<1e-10
            tab.append(dict(B=B,arm=arm,first='/'.join(policy(root,B,B,arm)),**dict(zip('utility spent G V C reject negV'.split(),z))))
    write('exact',tab)
    print(dp.cache_info(),evaluate.cache_info())

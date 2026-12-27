"""Post hoc matched-model ablations, exact path probabilities."""
from model import *
# Pay for V and use its within-candidate likelihood, but keep H inference
# based solely on G and C. Optimize this approximation on its own tree.
@cache
def local(s):
    collapsed=(s[0]+s[2]+s[3],s[1]+s[4]+s[5],0,0,0,0,s[6])
    q=belief(collapsed)[0]
    return q,tuple((1-q)*p[0][i]+q*p[1][i] for i in range(6))
@cache
def choose(s,b):
    q,P=local(s)
    best,who=0.,-1
    for j in range(6):
        if s[j] and 8*P[j]-2>best+1e-12:best,who=8*P[j]-2,j
    a='S'
    for u in feasible(s,b):
        if u=='C':r=.1+.8*q
        elif u=='G':r=(1-q)*m[0][1]+q*m[1][1]
        else:r=.1+.8*P[int(u[1])]
        v=-price*cost[u]+sum((r if x else 1-r)*choose(update(s,u,x),b-cost[u])[0] for x in (0,1))
        if v>best+1e-12:a,best=u,v
    return best,a,who
@cache
def assess(s,b,mode):
    if mode=='local':_,a,j=choose(s,b)
    else:
        a=dp(s,b)[1];j=stop(s)[1]
        if mode=='quit_negative' and s[2]+s[4]:a='S'
    if a=='S':return 0 if j<0 else 8*belief(s)[1][j]-2
    return -price*cost[a]+sum(r*assess(t,b-cost[a],mode) for r,t in transition(s,a))
r=[]
for b in range(17):
    f=assess(root,b,'full');assert abs(f-dp(root,b)[0])<1e-10
    r.append(dict(B=b,full=f,local=assess(root,b,'local'),quit_negative=assess(root,b,'quit_negative')))
write('spillover',r)

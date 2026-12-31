"""Pure functions from the public Faber Worker kernel at c2abe4f6."""

def step(w,prev,ret,c,first=False):
    T=1.0 if first else sum(abs(a-b) for a,b in zip(w,prev))
    gross=sum(x*y for x,y in zip(w,ret))
    if abs(sum(w)-1)>1e-12 or min(w)<0 or gross<=-1 or not 0<=T<=2+1e-12:raise ValueError("economic identity")
    drift=[x*(1+y)/(1+gross) for x,y in zip(w,ret)]
    if abs(sum(drift)-1)>1e-12 or min(drift)<-1e-15:raise ValueError("drift")
    return (1-c*T)*(1+gross)-1,T,drift


def qtile(s,q):
    s=sorted(s);n=(len(s)-1)*q;i=int(n);return s[i]+(s[min(i+1,len(s)-1)]-s[i])*(n-i)

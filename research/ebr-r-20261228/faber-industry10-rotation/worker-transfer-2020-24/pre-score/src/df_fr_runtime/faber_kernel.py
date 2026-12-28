"""Pure function extracts from fixed public Faber source and Hold5 policy.
No original main, GET, private path or old experiment invocation.
"""
import math,statistics
H=[1,3,6,9,12]
def scores(rows,t,method):
    idx=list(rows);i=idx.index(t)
    r=[]
    for a in range(10):
        vals=[math.prod(1+rows[m][a] for m in idx[i-h:i])-1 for h in H]
        if i<12:raise ValueError("insufficient signal warmup")
        r.append(sum(vals)/5 if method=="combo" else vals[H.index(method)])
    return r
def weights(sc,k):
    order=sorted(range(len(sc)),key=lambda j:(-sc[j],j))
    s=set(order[:k]);return [1/k if j in s else 0 for j in range(len(sc))]
def step(w,prev,ret,c,first=False):
    T=1.0 if first else sum(abs(a-b) for a,b in zip(w,prev))
    gross=sum(x*y for x,y in zip(w,ret))
    if abs(sum(w)-1)>1e-12 or min(w)<0 or gross<=-1 or not 0<=T<=2+1e-12:raise ValueError("economic identity")
    drift=[x*(1+y)/(1+gross) for x,y in zip(w,ret)]
    if abs(sum(drift)-1)>1e-12 or min(drift)<-1e-15:raise ValueError("drift")
    return (1-c*T)*(1+gross)-1,T,drift
def summarize(seq,turn,member,dates):
    wealth=peak=1.;dd=0.;years={}
    for m,v in zip(dates,seq):
        wealth*=1+v;peak=max(peak,wealth);dd=min(dd,wealth/peak-1)
        yr=m//100;years[yr]=years.get(yr,1.)*(1+v)
    vol=statistics.stdev(seq)*math.sqrt(12)
    cagr=wealth**(12/len(seq))-1
    return {"months":len(seq),"cagr":cagr,"ann_vol_sample":vol,"max_month_end_dd":dd,"ann_total_mean_vol_ratio":statistics.mean(seq)*12/vol if vol else None,"paper_style_sharpe_3_81":(cagr-.0381)/vol if vol else None,"annual_gross_drift_l1":12*statistics.mean(turn),"annual_membership_oneway":sum(member)*12/(len(seq)-1),"year_return":{str(k):v-1 for k,v in years.items()}}
def policy(rank, incumbents):
    if sorted(rank)!=list(range(10)) or any(i not in range(10) for i in incumbents) or len(incumbents) not in (0,3):raise ValueError("rank/state")
    keep=set(incumbents).intersection(rank[:5])
    for j in rank:
        if len(keep)==3:break
        keep.add(j)
    assert len(keep)==3
    return keep
def qtile(s,q):
    s=sorted(s);n=(len(s)-1)*q;i=int(n);return s[i]+(s[min(i+1,len(s)-1)]-s[i])*(n-i)
def circular_boot(v,draws,n):
    # All windows divisible by 12. Sum fixed circular 12-month blocks.
    b=[sum(v[(i+j)%n] for j in range(12)) for i in range(n)]
    x=[sum(b[k] for k in row)/n for row in draws]
    return [qtile(x,.025),qtile(x,.975)]

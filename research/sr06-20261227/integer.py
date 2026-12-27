"""Post hoc integer verification of archived large branch candidates.
Inputs are literal generated binary64 returns, ternary holdings. k=10.
"""
from run import *
from fractions import Fraction
def verify(row):
    start=time.perf_counter()
    k=10; n=10000; Q=10**8
    dev,_,c,seed=sample(n,row['world'],int(row['rep']))
    d,g,x,r=dev
    assert c==.85 and abs(r).max()<100 and np.array_equal(x,x.astype('int64')) and abs(x).max()<=1
    # units: Q*k per bp. Every rounded period shifts one team's sum by <= k.
    a=np.array([round(Fraction(float(v))*Q) for v in r],dtype=np.int64)
    G=x.astype(np.int64)@a
    D=d.astype(np.int64)
    cost=lambda u:85*(Q//100)*abs(u)+45*(Q//1000)*u*u
    def val(I):
        return int(G[I].sum()-cost(D[I].sum(0)).sum())
    I=np.array(list(map(int,row['ids'].split('-'))))
    assert len(set(I))==k
    def exact(ids):
        qty=x[ids].sum(0).astype(int)
        return sum(int(q)*Fraction(float(v)) for q,v in zip(qty,r))/k-Fraction(int(cost(D[ids].sum(0)).sum()),k*Q)
    tied=[];ref=exact(I)
    L=val(I);margin=2*k*T
    assert L>margin
    # Any h gives a valid bound. Float heuristic only chooses integer slopes.
    z=d[top(g-fee(d,c),k)].mean(0);hs=[]
    for t in range(64):
        h=c*np.sign(z)+.9*z;hs.append(h)
        J=top(g-d@h,k);z+=(d[J].mean(0)-z)*2/(t+2)
    hs.extend([np.mean(hs[32:],axis=0),np.mean(hs[16:64],axis=0)])
    hs=np.rint(np.array(hs)*Q).astype(np.int64)
    assert abs(hs).max()<3*Q
    u=np.arange(-20,21,dtype=np.int64)
    H=(hs[:,:,None]*u-cost(u)).max(2).sum(1)
    A=G[:,None]-D@hs.T
    P=np.sort(A,axis=0)[-k:]
    U=(H+P.sum(0)+np.minimum(0,A-P[0])).min(1)
    pool=np.flatnonzero(U>=L-margin)
    pool=pool[np.argsort(-U[pool],kind='stable')]
    assert set(I)<=set(pool)
    m=len(pool);A=A[pool]
    dp=np.full((m+1,k+1,len(H)),-10**16,dtype=np.int64)
    dp[:,0]=0
    for j in reversed(range(m)):
        dp[j,1:]=np.maximum(dp[j+1,1:],dp[j+1,:-1]+A[j])
    stack=[(0,(),H)];nodes=leaves=near=0
    while stack and nodes<2000000:
        j,S,F=stack.pop();nodes+=1;need=k-len(S)
        if (F+dp[j,need]).min()<L-margin:continue
        if need==0 or m-j==need:
            ids=np.array(S+tuple(pool[j:j+need]));leaves+=1
            if val(ids)>=L-margin:
                near+=1
                assert exact(ids)<=ref
                if exact(ids)==ref:tied.append('-'.join(map(str,sorted(ids))))
        else:
            stack.extend([(j+1,S,F),(j+1,S+(pool[j],),F+A[j])])
    assert stack or row['ids'] in tied
    return dict(world=row['world'],rep=row['rep'],pool=m,nodes=nodes,leaves=leaves,
        pending=len(stack),contenders=near,optimal=int(not stack),ties=len(tied),winners="|".join(tied),
        units=L,error_units=k*T,units_per_bp=k*Q,ms=(time.perf_counter()-start)*1000)
if __name__=='__main__':
    rows=[verify(r) for r in csv.DictReader(open('certificate.csv')) if int(r['n'])==10000]
    write('integer_check',rows)

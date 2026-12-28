from study import *
def best(r,A,c):
    v=np.log1p(A[:,:,0]*r[0]-c*abs(A[:,:,0]))
    for j in range(1,len(r)):
        x=A[:,:,j]
        v=(v[None,:,:]+np.log1p(x[:,None,:]*r[j]-c*abs(x[:,None,:]-A[None,:,:,j-1]))).max(1)
    return v.max(0)/len(r)
rows=[]
for k in mapping:
    r,u,s,*_=inputs(k)
    r=r[120:];A=np.stack([s[:,120:],u[:,120:]])
    for c in [0,.0025,.005]:
        h=best(r,A,c);free=best(r,np.concatenate([A,np.zeros_like(A[:1])]),c)
        assert (free>=h-1e-13).all() and (free>=-1e-13).all()
        for i in range(16):rows.append([k,i//8,i%8,c,h[i],free[i]])
save('scope',rows,'market grammar seed fee two three')
d=pd.read_csv('scope.csv')
merged=d[d.fee==.0025].merge(pd.read_csv('ceiling.csv'))
assert len(merged)==336 and np.allclose(merged.perfect,merged.two,atol=1e-12,rtol=0)
print(d[d.market!='TWD'].groupby('fee')[['two','three']].mean()*10000)
print((merged[merged.market!='TWD'].two>0).sum())

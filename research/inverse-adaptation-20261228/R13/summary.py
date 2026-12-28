import pandas as pd,numpy as np,itertools
a=pd.read_csv('calibration.csv')
b=pd.read_csv('bins.csv')
m=pd.read_csv('metrics.csv')
c=pd.read_csv('coverage.csv')
t=pd.read_csv('attribution.csv')
assert np.max(abs(t.total-t.count_effect-t.selection_effect))<1e-12
codes=a.market.unique()
def group(k):return 'NewFX' if k in codes[:12] else ('OldFX' if k in codes[12:21] else 'Goods')
for df in (a,b,m,c,t):df['group']=df.market.map(group)
m.groupby(['group','arm'])[['log','gross','fee50','exposure','turn','risk']].mean().to_csv('economics.csv')
c.groupby(['group','rule'])[['fraction','delta']].mean().to_csv('frontier.csv')
t.groupby('group')[['total','count_effect','selection_effect','over_student']].mean().to_csv('decomposition.csv')
z=b.groupby(['group','bucket'])[['n','raw_sum','pred_sum','realized_sum','se_sum','wins']].sum()
z["wins"]=z["wins"].astype(float)
z.iloc[:,1:]=z.iloc[:,1:].div(z.n,axis=0)
z.columns=['n','raw','prediction','actual','se','win_fraction']
z.to_csv('bucket_means.csv')
d=a.groupby('group')[['raw_mse','mean_mse','fit_mse','zero_mse','negative_share']].mean()
d['vs_mean']=1-d.fit_mse/d.mean_mse
d['vs_raw']=1-d.fit_mse/d.raw_mse
d.to_csv('errors.csv')
u=pd.read_csv('matched.csv').sort_values('p_unadjusted')
u['holm']=(u.p_unadjusted*np.arange(len(u),0,-1)).cummax().clip(upper=1)
u.to_csv('matched_adjusted.csv',index=False)
# Verify the marginal-probability estimator against all subsets in small cases.
rng=np.random.default_rng(1321);checks=0
for n in range(1,9):
 for h in range(n+1):
    N=11;I=np.sort(rng.choice(N,n,replace=False))
    choices=np.zeros(N);choices[I]=1
    A=rng.uniform(size=N);B=rng.uniform(size=N);r=rng.uniform(-.2,.2,N)
    def leg(a,b):return np.log1p(b*r-.0025*abs(b-np.r_[0,a[:-1]]))
    p=choices*h/n;prev=np.r_[0,p[:-1]]
    both=choices*np.r_[0,choices[:-1]]*(h*(h-1)/(n*(n-1)) if n>1 else 0)
    expected=(1-p-prev+both)*leg(A,A)+(p-both)*leg(A,B)+(prev-both)*leg(B,A)+both*leg(B,B)
    paths=[]
    for J in itertools.combinations(I,h):
        x=A.copy();x[list(J)]=B[list(J)];paths.append(leg(x,x));checks+=1
    assert np.allclose(np.mean(paths,0),expected,atol=1e-13,rtol=0)
print(checks,'algebra controls')

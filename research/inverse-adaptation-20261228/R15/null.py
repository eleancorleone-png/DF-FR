# After seeing held-out ranking: retrospective timing sensitivity. Not a formal null.
from study import *
rows=[];summary=[]
for k in main:
    r,u,s,*_=inputs(k);r=r[test]
    dd=pd.read_csv('candidates/'+k+'.csv')
    observed=pd.read_csv('diagnosis/'+k+'.csv')
    all_w=np.array([make(markets[k][1][test],b[test]) for b in (u+s)/2])
    for arm in ['Random','Cover']:
        f=dd[dd.arm==arm]
        w=all_w[f.lineage.values,f.rule.values].reshape(16,48,180)
        dyn=np.abs(np.diff(w,axis=-1,prepend=0.))*fee
        j=f.log.values.reshape(16,48).argmax(1)
        vals=[]
        for lag in range(180):
            v=np.log1p(w*np.roll(r,lag)-dyn).mean(-1)
            if lag==0:assert np.allclose(v.ravel(),observed[observed.arm==arm].test.values,atol=1e-12,rtol=0)
            best=v.max(1);sel=v[np.arange(16),j]
            vals.append([np.mean(best>0),np.mean(sel>0),np.mean(v>0),np.mean(best),np.mean(sel),np.mean(v)])
            rows.append([k,arm,lag,*vals[-1]])
save('timing',rows,'market arm lag any_positive winner_positive fraction_positive best selected mean')
d=pd.read_csv('timing.csv')
z=d.groupby(['arm','lag']).mean(numeric_only=True)
z.to_csv('timing_core.csv')
for a in ['Random','Cover']:
    print(a,z.loc[a].iloc[0].to_dict(),z.loc[a].iloc[1:].mean().to_dict())

from study import *
from itertools import product
metrics15=pd.read_csv('metrics.csv')
jobs15=pd.read_csv('jobs.csv')
mov=pd.read_csv('movement.csv')
bo=pd.read_csv('bounds.csv')
assert np.allclose(mov.delta,mov[['exposure','timing','curvature','fees']].sum(axis=1),atol=1e-12,rtol=0)
old14base=pd.read_csv('../R14/metrics.csv').query("arm=='Blend'").set_index(['market','grammar','seed'])
Path('diagnosis').mkdir(exist_ok=True)
obs=[];total=0;replays=0
def score(w,r):
    turn=np.abs(w-np.column_stack([np.zeros(len(w)),w[:,:-1]]))
    return np.log(1+w*r-.0025*turn).mean(axis=1)
for k in keys:
    d=pd.read_csv('candidates/'+k+'.csv')
    assert d.groupby(['lineage','arm'])['hash'].nunique().eq(48).all()
    j=jobs15[jobs15.market==k].set_index(['lineage','arm'])
    r,u,s,*_=inputs(k);x=markets[k][1]
    perf=metrics15[metrics15.market==k].set_index(['lineage','arm'])
    rows=[]
    for i,b in enumerate((u+s)/2):
        if k in mapping:
            assert digest(b[test])==old14base.loc[k,i//8,i%8]['hash']
        q=x[test,0];sign=np.where(q>=.2,1,np.where(q<=-.2,0,np.nan))
        act=pd.Series(sign).ffill().fillna(0).values.astype(bool)
        assert digest(b[test]*act)==perf.loc[i,'Hyst']['hash']
        wt=make(x[test],b[test]);wd=make(x[development],b[development])
        a=d[d.lineage==i]
        assert np.array_equal(a[a.arm=='Random'].rule.values[:24],a[a.arm=='Cover'].rule.values[:24])
        for arm in ['Random','Cover']:
            e=a[a.arm==arm];ids=e.rule.values;bestrow=j.loc[i,arm]
            dv=score(wd[ids],r[development]);v=score(wt[ids],r[test])
            assert np.allclose(dv,e.log.values,atol=1e-12,rtol=0)
            assert ids[dv.argmax()]==bestrow['first']
            for suffix,cols in [('', ['first']),('Top',['first','top2','top3']),('Team',['first','greedy2','greedy3'])]:
                selected=bestrow[cols].values.astype(int)
                z=wt[selected].mean(0)
                assert abs(score(z[None,:],r[test])[0]-perf.loc[i,arm+suffix].log)<1e-12
                replays+=1
            for pos,rule in enumerate(ids):
                rows.append([i,arm,pos,rule,v[pos],digest(wt[rule])[:16]])
            total+=len(ids)
            one=v[dv.argmax()]
            obs.append([k,i,arm,dv.max(),one,v.max(),v.max()-one,(v>0).mean(),int(v.max()>0),int(one>0),int(dv.max()>0),np.corrcoef(dv,v)[0,1],len(np.unique(wt[ids],axis=0))])
    save('diagnosis/'+k,rows,'lineage arm slot rule test hash')
save('opportunity',obs,'market lineage arm development winner best_possible regret positive_fraction has_positive selected_positive promoted correlation test_unique')
core=pd.read_csv('opportunity.csv')
for df,name in [(core,'opportunity'),(metrics15,'metrics'),(jobs15,'jobs'),(bo,'bounds'),(mov,'movement')]:
    df=df[df.market.isin(main)]
    cols=df.select_dtypes('number').columns.difference(['lineage','seed'])
    result=df.groupby('arm')[cols].mean() if 'arm' in df.columns else df[cols].mean()
    result.to_csv('core_'+name+'.csv')
    if name in ['opportunity','bounds','movement']:print(name,result.to_string())
print('replayed',replays,'verified dev and posthoc scores',total)
print(core[core.market.isin(main)].groupby('arm')[['has_positive','selected_positive','promoted']].sum())
metrics15.groupby(['market','arm']).log.mean().unstack().to_csv('market.csv')
for i,h in enumerate(np.array_split(np.arange(len(metrics15)),4)):
    metrics15.iloc[h].to_csv('metrics'+str(i)+'.csv',index=False,float_format='%.13g')

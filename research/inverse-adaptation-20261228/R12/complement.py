# Post-result diagnostic. Keep main tests unchanged.
from pathlib import Path
exec(Path('study.py').read_text().split('metrics=[];')[0])
rows=[]
for k in names:
 r,x,d=markets[k];T=build(x)
 for plan in plans:
    g,seed,idx,elite,b,threshold,frac,pair,B,cuts,joint=plan
    P,mask,pick=policy(x,T,plan)
    s=P['Student'];active=pick>=0
    A=np.array([np.where(active,T[g,a].mean(0),s) for a in pair])
    assert np.allclose(A.mean(0),P['SameGate'])
    multi=net(P['Multi'],r)[0].mean()
    pooled=net(P['SameGate'],r)[0].mean()
    indiv=net(A,r)[0].mean()
    gap0=net(A.mean(0),r,0)[0].mean()-net(A,r,0)[0].mean()
    assert gap0>-1e-12 and pooled>=indiv-1e-12
    # Exact identity (pick minus equally mixed holdings) = selection - diversification
    rows.append([k,g,seed,multi-pooled,multi-indiv,pooled-indiv,gap0,pooled-indiv-gap0,np.mean(np.std(A,axis=0))])
save('complement',rows,'market grammar seed pick_minus_pool selection mix_gain gross_jensen cost_residual dispersion')
d=pd.read_csv('complement.csv').groupby('market').mean()
for k,l in sector.items():d.loc[k]=d.loc[l].mean()
d.loc['Balanced']=d.loc[list(sector)].mean()
assert np.allclose(d.pick_minus_pool,d.selection-d.mix_gain)
t=pd.read_csv('tests.csv').query('block==12 and contrast=="Multi-SameGate"').set_index('market')
assert np.allclose(d.pick_minus_pool,t.loc[d.index,'delta'],atol=1e-12,rtol=0)
print((10000*d.loc[['Balanced','FX','Commodities'],['pick_minus_pool','selection','mix_gain','gross_jensen','cost_residual']]).to_string())

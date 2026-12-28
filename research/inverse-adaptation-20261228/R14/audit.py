from study import *
metrics=pd.read_csv('metrics.csv')
fc=pd.read_csv('forecast.csv')
jobs14=pd.read_csv('jobs.csv')
ceiling=pd.read_csv('ceiling.csv')
assert len(jobs14)==21*15*4 and (jobs14.last_label_index==(jobs14.year-2001)*12-3).all()
assert (jobs14.pooled_rows==16*(jobs14.last_label_index+1)).all()
assert len(fc)==1680 and len(metrics)==3024
m=metrics.merge(ceiling,on=['market','grammar','seed'])
assert len(m)==len(metrics)
# Bound applies only to policies choosing one of the two actions.
assert (m[m.arm!='Blend'].log<=m[m.arm!='Blend'].perfect+1e-11).all()
count=0
for k in mapping:
    r,u,s,q,y,m,x=data(k)
    for row in fc[fc.market==k].itertuples():
        i=row.grammar*8+row.seed
        mask=np.unpackbits(np.frombuffer(bytes.fromhex(row.mask),dtype=np.uint8))[:180].astype(bool)
        w=np.where(mask,u[i,120:],s[i,120:])
        z=np.log(1+w*r[120:]-.0025*np.abs(w-np.r_[0,w[:-1]]))
        a=metrics[(metrics.market==k)&(metrics.grammar==row.grammar)&(metrics.seed==row.seed)&(metrics.arm==row.arm)].iloc[0]
        assert abs(z.mean()-a.log)<1e-12 and digest(w)==a['hash']
        count+=1
print('decoded paths',count)
for df in [metrics,fc,ceiling]:df['sample']=np.where(df.market=='TWD','TWD','Core')
metrics.groupby(['sample','arm'])[['log','gross','fee50','exposure','turnover','risk']].mean().to_csv('economics.csv')
fc.groupby(['sample','arm'])[['mse','coverage','direction']].mean().to_csv('prediction.csv')
ceiling.groupby('sample')[['best_fixed','perfect','capped','gain','capped_gain','shifted_gain']].mean().to_csv('limits.csv')
v=metrics.groupby(['market','arm']).log.mean().unstack()
c=ceiling.groupby('market').perfect.mean()
v['Perfect']=c
v.to_csv('by_market.csv')
print(v.round(6).to_string())

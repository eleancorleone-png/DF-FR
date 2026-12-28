import json,numpy as np,pandas as pd
from scipy.stats import spearmanr
def read(k):return json.load(open('../'+str(k)+'.json'))
out={}
a,b=[read(i)['actual'] for i in (87,94)]
def unpack(o):
 d=pd.json_normalize(o['blocks']).sort_values(['size_bin','prior_bin'])
 assert len(d)==9 and np.allclose(d.difference,d['high.mean_target_decimal_return']-d['low.mean_target_decimal_return'])
 assert np.isclose(d.weight@d.difference,o['primary_fixed_weight_high_minus_low'])
 return d.weight.values,d.difference.values
u,x=unpack(a);v,y=unpack(b)
# Two-period exact symmetric decomposition of change
composition=(v-u)@((x+y)/2);within=((u+v)/2)@(y-x)
assert np.isclose(composition+within,v@y-u@x)
mask=x>0
def conditional(w,r,mask):return w[mask]@r[mask]/w[mask].sum()
out['fund']={'earlier':u@x,'later':v@y,'composition':composition,'within':within,
 'sign_repeat':int(((x*y)>0).sum()),'rank_corr':spearmanr(x,y).statistic,
 'first_positive_cells':int(mask.sum()),'later_given_positive':conditional(v,y,mask),
 'later_given_other':conditional(v,y,~mask),
 'size_bins_2021_2023':[[conditional(w,r,np.arange(9)//3==i) for w,r in [(u,x),(v,y)]] for i in range(3)],
 'later_leave_one_out':[(v@y-v[i]*y[i])/(1-v[i]) for i in range(9)]}
d=read(55)['complete_month_aggregate_returns']
out['gilt']={k:{'tilt20':.2*o['high_minus_equal_mean'],'tilt20_interval':np.array(o['high_minus_equal_block_ci'])*.2,
 'mix':.8*o['mean']['EQUAL']+.2*o['mean']['HIGH']} for k,o in d.items()}
# Fixed published summaries only (EBR03, EBR12), native units
out['regional_mix_minus_momentum']={k:[.5*(h-m) for h,m in rows] for k,rows in dict(Europe=[(1.04075,.57950),(-.246083,.954583)],Japan=[(1.18225,-.190583),(-.14850,.044583)],APxJ=[(.787417,.637333),(.315,1.086)]).items()}
out['FEDS_equal_minus_excluding']=[]
for r in [np.array([.773145,.228252,.280631]),np.array([-.327799,1.042806,.631556])]:
 out['FEDS_equal_minus_excluding'].append([r.mean()-np.delete(r,i).mean() for i in range(3)])
out['US_half_HML_minus_SMB_bp']=[(h-s)/2 for h,s in [(42.69,27.62),(42.36,12.94),(-11.7,1.32)]]
s=pd.read_csv('../sp.csv',index_col=0).loc['1959':'2008-12-31']
s.index=s.index.str[:7]
r=s.SP500.pct_change()
m=pd.read_csv('../macro.csv')
iv=pd.Series(m.realinv.pct_change(4).values,index=['%04d-%02d'%(u,3*v) for u,v in zip(m.year,m.quarter)]).reindex(s.index).ffill().shift(6)
out['regime']={}
for feature,f in [('investment_yoy',iv),('CAPE',s.PE10.shift(6)),('earnings_yield_minus_long_rate',(s.Earnings/s.SP500-s['Long Interest Rate']/100).shift(6))]:
 cut=f.loc['1962':'1989-12'].median()
 z=f.loc['1990':'2008-12'];ret=r.loc[z.index];assert z.notna().all()
 out['regime'][feature]=[cut,int((z>cut).sum()),ret[z>cut].mean() if (z>cut).any() else None,ret[z<=cut].mean() if (z<=cut).any() else None]
json.dump(out,open('breadth.json','w'),indent=1,default=lambda x:x.tolist(),allow_nan=False)

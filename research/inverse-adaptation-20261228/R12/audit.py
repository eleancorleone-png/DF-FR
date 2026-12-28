from pathlib import Path
import numpy as np,pandas as pd,hashlib
from inputs import load_prices
from itertools import product
import math
prices=load_prices()
metrics=pd.read_csv('metrics.csv').set_index(['market','grammar','seed','arm'])
models=pd.read_csv('models.csv')
a=pd.read_csv('activation.csv').set_index(['market','grammar','seed'])
tests=pd.read_csv('tests.csv')
grid=np.array([v for v in product(range(-2,3),repeat=4) if any(v)])
def linear(b,x):return b[0]+x@b[1:]
def score(w,r,c=.0025):
 turn=np.abs(w-np.r_[0,w[:-1]])
 return np.log1p(w*r-c*turn).mean()
def mkt(k):
 r=(prices[k]/prices[k].shift(1)-1).to_numpy()
 def state(t):
    z=r[t-19:t-1]
    v=max(np.std(z[-12:],ddof=1),.0001)
    return np.tanh([z[-12:].mean()*math.sqrt(12)/v,z[-3:].mean()*math.sqrt(3)/v,-z[-1]/v,math.log(max(np.std(z,ddof=1),.0001)/max(np.std(z[-3:],ddof=1),.0001))])
 return np.array([state(t) for t in range(24,len(r))]),r[24:]
diagnostics=[];cnt=0
for k in prices:
 x,r=mkt(k)
 for (g,s),df in models.groupby(['grammar','seed']):
    student=1/(1+np.exp(-2*np.tanh(2*x)@grid[df.student.iloc[0]]))
    ts=[];vals=[];masks=[]
    for _,row in df.iterrows():
        ids=list(map(int,row.members.split()))
        raw=(x if g==0 else np.sign(x))@grid[ids].T
        T=(raw>0).astype(float) if g==0 else np.minimum(1,np.maximum(0,.5+.24*raw))
        t=T.mean(1)
        val=linear(row.loc['intercept':].to_numpy(float),np.c_[x,abs(x),t-.5,abs(t-.5),T.std(1)])
        ts.append(t);vals.append(val);masks.append(val>row.threshold)
    m=masks[0];u=ts[0]
    direct=np.where(m,u,student)
    V=np.array(vals[1:]);act=V.max(0)>df.joint.iloc[0]
    # strict ties favor earlier ranked pair, as in main
    multi=np.where(act,np.array(ts[1:])[V.argmax(0),np.arange(len(r))],student)
    assert m.sum()==a.loc[k,g,s].direct
    for arm,w in [('Student',student),('Teacher',u),('Direct',direct),('Multi',multi),('SameGate',np.where(act,u,student)),('Average',np.mean([np.where(b,t,student) for b,t in zip(masks[1:],ts[1:])],0))]:
        row=metrics.loc[k,g,s,arm]
        assert abs(score(w,r)-row.log)<1e-11,(k,g,s,arm)
        assert abs(w.mean()-row.exposure)<1e-11
        cnt+=1
    # identity: log net difference = exposure*mean return + covariance + log curvature + fee effects
    diff=direct-student
    exposure=diff.mean()*r.mean()
    timing=np.mean(diff*(r-r.mean()))
    gross=score(direct,r,0)-score(student,r,0)
    curvature=gross-exposure-timing
    delta=score(direct,r)-score(student,r)
    diagnostics.append([k,g,s,delta,exposure,timing,curvature,delta-gross,m.mean(),diff.mean()])
d=pd.DataFrame(diagnostics,columns='market grammar seed delta exposure_component covariance log_curvature fee_effect gate_fraction exposure_change'.split())
d.to_csv('diagnostics.csv',index=False,float_format='%.13g')
by=d.groupby('market').mean(numeric_only=True)
def balanced(b):
 return .5*b.loc[b.index.isin(prices.columns[:9])].mean()+.5*b.loc[b.index.isin(prices.columns[9:])].mean()
base=balanced(by)
assert np.isclose(base.delta,tests.query('market=="Balanced" and block==12 and contrast=="Direct-Student"').delta.item(),atol=1e-12,rtol=0)
rows=[]
for k in ['none']+list(prices):
 b=balanced(by if k=='none' else by.drop(k))
 rows.append([k,*b.iloc[2:]])
pd.DataFrame(rows,columns=['excluded']+list(by.columns[2:])).to_csv('leave_one_out.csv',index=False,float_format='%.13g')
s=metrics.reset_index().groupby(['arm','market']).mean(numeric_only=True)
table=pd.DataFrame({arm:balanced(s.loc[arm]) for arm in s.index.levels[0]}).T
table.drop(columns=['grammar','seed']).to_csv('economic.csv',float_format='%.13g',index_label='arm')
print(cnt,'reconstructed rows')
print(base)
print(table[['log','gross','fee50','turn','exposure']].round(7))

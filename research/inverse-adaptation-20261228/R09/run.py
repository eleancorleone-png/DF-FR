import numpy as np,pandas as pd,json,time,hashlib,itertools,sys
from scipy.special import expit
from scipy.stats import spearmanr
def read(k):return json.load(open('../'+str(k)+'.json'))
def dump(k,v):json.dump(v,open(k+'.json','w'),indent=1,allow_nan=False,default=lambda x:x.tolist())
def digest(a):return hashlib.sha256(np.round(a,10).astype('<f8').tobytes()).hexdigest()
s=pd.read_csv('../sp.csv',index_col=0).loc['1959':'2008-12-31']
s.index=s.index.str[:7]
y=s['Long Interest Rate']/100
m=pd.read_csv('../macro.csv')
short=pd.Series(m.tbilrate.to_numpy()/100,index=['%04d-%02d'%(u,3*v) for u,v in zip(m.year,m.quarter)]).reindex(s.index).ffill().shift(3)
# Par 10-year hypothetical bond repriced after one month on flat monthly curve
disc=(1+y/12)**-119
bond=y.shift()/12*(1+(1-disc)/(y/12))+disc-1
stock=s.SP500.pct_change()
markets={}
def panel(name,r,start,end):
    # r[t-2] is the latest observation for return t
    z=r.shift(2)
    vol=z.rolling(12).std().clip(lower=.0001)
    X=pd.concat([z.rolling(12).mean()*np.sqrt(12)/vol,z.rolling(3).mean()*np.sqrt(3)/vol,-z/vol,
                 np.log(z.rolling(18).std().clip(lower=.0001)/z.rolling(3).std().clip(lower=.0001))],axis=1)
    x=X.loc[start:end]
    assert np.isfinite(x.values).all() and r.loc[x.index].notna().all()
    markets[name]=(r.loc[x.index].values,np.tanh(x.values),x.index)
panel('dev',stock,'1962','1989-12')
for name,r in [('US',stock),('Bond',bond)]:panel(name,r,'1990','2008-12')
for name,o in zip(['BTC','ETH','LTC'],read('cm')):panel(name,pd.Series(o).sort_index().pct_change(),'2018','2025-12')
dump('panels',{k:[len(r),d[0],d[-1],digest(np.c_[r,x])] for k,(r,x,d) in markets.items()})
fee=.0025
def net(w,r,c=fee):
    turn=np.abs(np.diff(w,axis=-1,prepend=0.))
    return np.log1p(w*r-turn*c),turn
def weight(x,b,g):
    if g==0:return ((x@b)>0)*1.
    if g==1:return np.clip(.5+.24*np.sign(x)@b,0,1)
    return expit(2*np.tanh(2*x)@b)
# bias and four coefficients, uniform finite grid except zero slope
grid=np.array([v for v in itertools.product(range(-2,3),repeat=4) if any(v)])
theory=np.array([1.,1.,1.,1.])
R,X,_=markets['dev']
arms=['A','B','C','D','E','Wrong','Null','Blind']
logs=[];jobs=[];pred={};learn=[];progress=[]
for g in range(2):
 for seed in range(8):
  for arm in arms:
    t=time.process_time()
    rng=np.random.default_rng(91200+seed+g*100)
    train=np.random.default_rng(2310+seed).permutation(R) if arm=='Null' else R
    ids=rng.permutation(len(grid))
    seen=set();pool=[]
    for j in range(48):
        typ=g
        if j==24:
            top=sorted(pool,reverse=True)[:6]
            prior=grid[[p[1] for p in top]].mean(0)
            if arm=='C':learn.append([g,seed,*prior])
            if arm in ('D','E','Wrong','Blind'):
                direction={'D':prior,'E':.5*(prior+theory),'Wrong':-prior,'Blind':prior*0}[arm]
                # only mechanism centroid passed to a new grammar and RNG
                rng=np.random.default_rng(48200+seed+g*100)
                ids=np.argsort(-(grid@direction+rng.gumbel(size=len(grid))*2))
        if j==0 and arm=='B':ids=np.argsort(-(grid@theory+rng.gumbel(size=len(grid))*2))
        if j>=24 and arm in ('D','E','Wrong','Blind'):typ=2
        if (arm in ('C','Null','D','E','Wrong','Blind') and 12<=j<24) or (arm in ('C','Null') and j>=24):
            parent=sorted(pool,reverse=True)[rng.integers(6)][1]
            dist=np.abs(grid-grid[parent]).sum(1)
            ids=np.lexsort((rng.random(len(grid)),dist))
        idx=next(int(i) for i in ids if int(i) not in seen);seen.add(idx)
        w=weight(X,grid[idx],typ)
        z,h=net(w,train)
        score=z.mean()
        pool.append((score,idx,typ,j))
        logs.append([g,seed,arm,j,idx,typ,score,w.mean(),h.mean(),h.mean()*fee,z.std(),digest(w)[:16]])
    # New grammar must nominate from its own 24 outputs
    elig=pool[24:] if arm in ('D','E','Wrong','Blind') else pool
    winners=sorted(elig,reverse=True)[:3]
    effective=len(set(v[-1] for v in logs[-48:]))
    jobs.append([g,seed,arm,time.process_time()-t,effective,*[v[3] for v in winners]])
    progress.append([g,seed,arm,max(v[0] for v in pool[:24]),max(v[0] for v in pool[24:])])
    for k,(r,x,d) in markets.items():
        if k=='dev':continue
        W=np.array([weight(x,grid[i],a) for _,i,a,_ in winners])
        b=grid[winners[0][1]];a=winners[0][2]
        modes={'single':W[0],'mix':W.mean(0),'add':.4+.2*W[0],
               'dynamic':np.where(x[:,3]>0,W[0],W[1:].mean(0)),
               'matched':np.full(len(r),weight(X,b,a).mean())}
        if arm=='D':
            for i in range(4):modes['drop'+str(i)]=weight(x,b*(np.arange(4)!=i),a)
        for mode,w in modes.items():pred.setdefault((k,arm,mode),[]).append(w)
def save(n,a,cols):
    pd.DataFrame(a,columns=cols.split()).to_csv(n+'.csv',index=False,float_format='%.10g')
save('candidates',logs,'grammar seed arm slot grid_index type dev_log exposure turnover cost risk path')
save('jobs',jobs,'grammar seed arm cpu_seconds distinct_paths top second third')
save('priors',learn,'grammar seed trend12 trend3 reversal calm')
save('progress',progress,'grammar seed arm first second')
stats=[];tests=[];periods=[];corr=[];paths=[]
for k,(r,x,d) in markets.items():
 if k=='dev':continue
 Y={}
 for (market,arm,mode),ww in pred.items():
    if k!=market:continue
    w=np.array(ww);z,h=net(w,r)
    Y[arm,mode]=z.mean(0)
    stats.append([k,arm,mode,z.mean(),z.std(1).mean(),w.mean(),h.mean(),fee*h.mean(),net(w,r,0)[0].mean(),net(w,r,.005)[0].mean()])
    if mode=='single':
        for j in range(len(w)):paths.append([k,arm,j//8,j%8,z[j].mean(),w[j].mean(),h[j].mean(),digest(w[j])])
 base=net(np.full(len(r),.5),r)[0]
 for a in arms:
    u=Y[a,'single']
    for l,mask in [('early',np.arange(len(r))<len(r)//2),('late',np.arange(len(r))>=len(r)//2),('calm',x[:,3]>0),('turbulent',x[:,3]<=0)]:
        periods.append([k,a,l,mask.sum(),u[mask].mean(),(u-base)[mask].mean(),(Y[a,'add']-base)[mask].mean()])
 for label,mask in [('calm',x[:,3]>0),('turbulent',x[:,3]<=0)]:
    for a,b in itertools.combinations('ABCDE',2):
        corr.append([k,label,a,b,np.corrcoef((Y[a,'single']-base)[mask],(Y[b,'single']-base)[mask])[0,1]])
 pairs={a+'-A':Y[a,'single']-Y['A','single'] for a in arms[1:]}
 for a in arms:
    pairs[a+'add-base']=Y[a,'add']-base
 for a,b in [('D','C'),('E','B'),('E','D'),('D','Wrong'),('D','Blind'),('C','Null')]:pairs[a+'-'+b]=Y[a,'single']-Y[b,'single']
 pairs['Ddyn-mix']=Y['D','dynamic']-Y['D','mix']
 pairs['Dmix-single']=Y['D','mix']-Y['D','single']
 pairs['D-matched']=Y['D','single']-Y['D','matched']
 for i in range(4):pairs['D-drop'+str(i)]=Y['D','single']-Y['D','drop'+str(i)]
 if k=='US':
    br=markets['Bond'][0]
    def portfolio(w):
        ts=np.abs(np.diff(w,axis=-1,prepend=0.))
        return np.log1p(w*r+(1-w)*br-fee*(ts+np.abs(np.diff(1-w,axis=-1,prepend=0.))))
    static=portfolio(np.full(len(r),.6))
    for arm in arms:
        pair=portfolio(.48+.2*np.array(pred[k,arm,'single'])).mean(0)
        pairs[arm+'-6040']=pair-static
    pairs['D-A6040']=pairs['D-6040']-pairs['A-6040']
    slope=(y-short).shift(2).loc[d].values
    pairs['curve-6040']=portfolio(np.where(slope>0,.5,.7))-static
    pairs['carry-6040']=portfolio(np.where(y.shift(2).loc[d].values>.06,.5,.7))-static
    pairs['rate-6040']=portfolio(np.where(y.diff(3).shift(2).loc[d].values<0,.5,.7))-static
    assert np.isfinite(slope).all()
 for L in [6,12]:
    ix=(np.random.default_rng(900+L).integers(len(r),size=(3999,(len(r)+L-1)//L,1))+np.arange(L)).reshape(3999,-1)[:,:len(r)]%len(r)
    for label,v in pairs.items():
        boot=v[ix].mean(1);m=v.mean()
        tests.append([k,label,L,m,*np.quantile(boot,[.025,.975]),(1+(np.abs(boot-m)>=abs(m)).sum())/4000])
order=np.argsort([v[-1] for v in tests]);p=0
for i,j in enumerate(order):
    p=max(p,min(1,tests[j][-1]*(len(tests)-i)));tests[j].append(p)
save('tests',tests,'market contrast block delta lo hi p holm')
save('stats',stats,'market arm mode log risk exposure turnover fee gross fee50')
save('periods',periods,'market arm period n log excess marginal')
save('correlation',corr,'market state arm1 arm2 active_corr')
save('paths',paths,'market arm grammar seed log exposure turnover path')

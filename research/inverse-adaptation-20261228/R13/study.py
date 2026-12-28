from pathlib import Path
import shutil,sys
sys.path.insert(0,'../R12')
shutil.copyfile('../R12/sources.json','sources.json')
exec(Path('../R12/study.py').read_text().split('def policy(')[0])
assert json.load(open('panels.json'))==json.load(open('../R12/panels.json'))
codes='BRL CNY DKK HKD INR MYR MXN SGD ZAR KRW LKR THB'.split()
countries=['Brazil','China','Denmark','Hong Kong','India','Malaysia','Mexico','Singapore','South Africa','South Korea','Sri Lanka','Thailand']
fx=pd.read_csv('../fxm.csv')
fx=fx.pivot(index='Date',columns='Country',values='Exchange rate').loc['1999':'2025-12-31',countries]
fx.index=fx.index.str[:7]
assert fx.index.equals(prices.index) and np.isfinite(fx.values).all() and (fx.values>0).all()
for k,col in zip(codes,countries):
    panel(k,(1/fx[col]).pct_change(),'2001','2025-12')
groups={'NewFX':codes,'OldFX':names[:9],'Goods':names[9:]}
allkeys=codes+names
dump('panels',{k:[d[0],d[-1],digest(np.c_[r,x])] for k,(r,x,d) in markets.items() if k in allkeys})
old12=pd.read_csv('../R12/metrics.csv').query("arm=='Direct'").set_index(['market','grammar','seed'])
start=120
def calibrate(q,y):
    # Rows = lineages. Last label at t-3 includes the return and fee at t-2.
    buf=[]
    for t in range(start,300):
        n=t-2
        X=q[:,:n];Y=y[:,:n]
        mean=Y.mean(1);a=X-X.mean(1,keepdims=True)
        ss=(a*a).sum(1)
        slope=np.divide((a*Y).sum(1),ss,out=np.zeros(len(X)),where=ss>1e-24)
        u=q[:,t]-X.mean(1)
        pred=mean+u*slope
        weight=1/n+np.divide(u[:,None]*a,ss[:,None],out=np.zeros_like(a),where=ss[:,None]>1e-24)
        v=weight*(Y-mean[:,None]-slope[:,None]*a)
        var=(v*v).sum(1)
        for lag in range(1,4):
            var+=2*(1-lag/4)*(v[:,lag:]*v[:,:-lag]).sum(1)
        buf.append([mean,pred,np.sqrt(np.maximum(var,0)),slope])
    return np.array(buf).transpose(1,2,0)
def inputs(k):
    r,x,d=markets[k];T=build(x)
    U=[];S=[];Q=[];Y=[];F=[];M=[]
    for plan in plans:
        g,seed,idx,elite,b,threshold,frac=plan[:7]
        z=T[g,elite];u=z.mean(0);s=T[2,idx];q=linear(x,z,b)
        if k in names:assert digest(np.where(q>threshold,u,s))==old12.loc[k,g,seed].path
        U.append(u);S.append(s);Y.append(replace_gain(s,u,r));Q.append(q);F.append(frac);M.append(q>threshold)
    return r,np.array(U),np.array(S),np.array(Q),np.array(Y),np.array(F)[:,None],np.array(M)
def pack(m):return np.packbits(m).tobytes().hex()
metrics=[];forecast=[];decision=[];series={};bins=[]
for k in allkeys:
    r,u,s,q,y,f,m=inputs(k)
    mean,pred,se,slope=calibrate(q,y)
    u,s,q,y,m=[a[:,start:] for a in (u,s,q,y,m)];r=r[start:]
    chosen=m&(pred>se)
    mask={'Direct':m,'Guard':chosen,'History':m&(mean>0),'Positive':m&(pred>0),'Free':pred>0}
    policy={key:np.where(b,u,s) for key,b in mask.items()}
    policy.update(Student=s,Teacher=u,Constant=s+f*(u-s))
    for i in range(16):
        g,seed=divmod(i,8)
        forecast.append([k,g,seed,m[i].sum(),chosen[i].sum(),(m[i]&~chosen[i]).sum(),slope[i].mean(),(slope[i]<0).mean(),*((a[i]-y[i])@(a[i]-y[i])/len(r) for a in [q,mean,pred]),np.mean(y[i]**2),digest(np.stack((pred[i],se[i])))])
        decision.append([k,g,seed,*[pack(v[i]) for v in mask.values()]])
        for label,ix in [('accepted',chosen[i]),('rejected',m[i]&~chosen[i]),('inactive',~m[i])]:
            bins.append([k,g,seed,label,ix.sum(),*[a[i,ix].sum() for a in (q,pred,y,se)],(y[i,ix]>0).sum()])
    for arm in list(policy)+['Rotations']:
        zs=[]
        for i in range(16):
            w=policy[arm][i] if arm!='Rotations' else np.where(np.array([np.roll(chosen[i],j) for j in range(1,len(r))]),u[i],s[i])
            z,h=net(w,r)
            zs.append(np.atleast_2d(z).mean(0))
            metrics.append([k,i//8,i%8,arm,z.mean(),net(w,r,0)[0].mean(),net(w,r,.005)[0].mean(),w.mean(),h.mean(),fee*h.mean(),z.std(axis=-1).mean(),digest(w)])
        series[k,arm]=np.mean(zs,0)
save('metrics',metrics,'market grammar seed arm log gross fee50 exposure turn cost risk path')
save('calibration',forecast,'market grammar seed proposed accepted rejected slope negative_share raw_mse mean_mse fit_mse zero_mse forecast_hash')
save('masks',decision,'market grammar seed '+' '.join(mask))
save('bins',bins,'market grammar seed bucket n raw_sum pred_sum realized_sum se_sum wins')
for group,keys in groups.items():
    for arm in list(policy)+['Rotations']:series[group,arm]=np.mean([series[k,arm] for k in keys],0)
primary=['Student','Direct','History','Rotations']
pairs=[(k,a) for k in allkeys+list(groups) for a in primary+['Positive','Free','Teacher','Constant']]
diffs=np.array([series[k,'Guard']-series[k,a] for k,a in pairs])
tests=[]
for L in [12,6,24]:
    ix=(np.random.default_rng(13000+L).integers(180,size=(9999,(180+L-1)//L,1))+np.arange(L)).reshape(9999,-1)[:,:180]%180
    boot=(np.array([np.bincount(j,minlength=180) for j in ix])/180)@diffs.T
    for (k,a),v,b in zip(pairs,diffs,boot.T):
        family='primary' if k=='NewFX' and L==12 and a in primary else 'secondary'
        delta=v.mean()
        tests.append([k,L,a,delta,*np.quantile(b,[.025,.975]),(1+(abs(b-delta)>=abs(delta)).sum())/10000,v[:90].mean(),v[90:].mean(),family])
for fam in ('primary','secondary'):
    subset=sorted((r for r in tests if r[9]==fam),key=lambda x:x[6]);prev=0
    for j,row in enumerate(subset):
        prev=max(prev,min(1,row[6]*(len(subset)-j)));row.append(prev)
save('tests',tests,'market block comparator delta lo hi p early late family holm')
print('CPU including parent checks',time.process_time()-clock)

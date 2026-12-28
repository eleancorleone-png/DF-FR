from pathlib import Path
exec(Path('../R11/study.py').read_text().split('logs=[];')[0])
assert json.load(open('panels.json'))==json.load(open('../R11/panels.json'))
exec('def replace_gain'+Path('../R11/audit.py').read_text().split('def replace_gain')[1].split('checks=')[0])
from inputs import load_prices
clock=time.process_time()
jobs=pd.read_csv('../R11/jobs.csv')
frozen=pd.read_csv('../R11/replacement.csv')
old=pd.read_csv('../R11/direct_paths.csv').set_index(['grammar','seed','market'])
models=[];plans=[]
def linear(x,z,b):return predict(features(x,z),b)
for g,seed in itertools.product(range(2),range(8)):
    first=pool[g,seed,'C'][:24]
    elite=sorted(first,key=lambda i:(values(W[g][i]),i),reverse=True)[:6]
    idx=jobs.query("grammar==@g and seed==@seed and arm=='Uniform'").winner.item()
    student=W[2,idx]
    team=W[g,elite]
    f=features(X,team)
    b=fit(f,replace_gain(student,team.mean(0),R))
    saved=frozen.query("grammar==@g and seed==@seed and method=='Direct'").loc[:,'intercept':].to_numpy(float)
    assert saved.shape==(7,12) and np.allclose(saved,b,rtol=0,atol=1e-12)
    q=predict(f,b);threshold=cutoff(q);frac=(q>threshold).mean()
    for k,T in paths.items():
        r,x,d=markets[k];z=T[g,elite]
        w=np.where(linear(x,z,b)>threshold,z.mean(0),T[2,idx])
        ref=old.loc[g,seed,k]
        assert digest(w)==ref.path and abs(net(w,r)[0].mean()-ref.log)<1e-12
    pair=np.array([[elite[i],elite[5-i]] for i in range(3)])
    B=np.array([fit(features(X,W[g,a]),replace_gain(student,W[g,a].mean(0),R)) for a in pair])
    Q=np.array([linear(X,W[g,a],coef) for a,coef in zip(pair,B)])
    cuts=np.quantile(Q,.8,axis=1);joint=cutoff(Q.max(0))
    plans.append((g,seed,idx,elite,b,threshold,frac,pair,B,cuts,joint))
    models.append([g,seed,idx,'Direct',' '.join(map(str,elite)),threshold,joint,*b])
    for i,a in enumerate(pair):models.append([g,seed,idx,'Pair'+str(i),' '.join(map(str,a)),cuts[i],joint,*B[i]])
print('112 frozen R11 paths matched')
save('models',models,'grammar seed student model members threshold joint intercept '+' '.join('b'+str(i) for i in range(11)))
prices=load_prices()
names=list(prices)
sector={'FX':names[:9],'Commodities':names[9:]}
for k in names:
    panel(k,prices[k].pct_change(),'2001','2025-12')
    assert len(markets[k][0])==300
dump('panels',{k:[d[0],d[-1],digest(np.c_[r,x])] for k,(r,x,d) in markets.items() if k in names})
def policy(x,T,plan):
    g,seed,idx,elite,b,threshold,frac,pair,B,cuts,joint=plan
    z=T[g,elite];t=z.mean(0);s=T[2,idx]
    mask=linear(x,z,b)>threshold
    A=np.array([T[g,a].mean(0) for a in pair])
    V=np.array([linear(x,T[g,a],coef) for a,coef in zip(pair,B)])
    pick=V.argmax(0);active=V.max(0)>joint
    assert np.allclose(A.mean(0),t)
    P=dict(Student=s,Teacher=t,Direct=np.where(mask,t,s),Constant=s+frac*(t-s),
      Multi=np.where(active,A[pick,np.arange(len(s))],s),SameGate=np.where(active,t,s),
      Average=np.where(V>cuts[:,None],A,s).mean(0))
    return P,mask,np.where(active,pick,-1)
metrics=[];counts=[];series=defaultdict(list)
for k in names:
    r,x,d=markets[k];T=build(x)
    for plan in plans:
        g,seed=plan[:2]
        P,mask,pick=policy(x,T,plan)
        counts.append([k,g,seed,mask.sum(),*(np.sum(pick==i) for i in (-1,0,1,2))])
        P['Rotations']=np.where(np.array([np.roll(mask,i) for i in range(1,len(r))]),P['Teacher'],P['Student'])
        for arm,w in P.items():
            assert w.min()>=0 and w.max()<=1
            z,h=net(w,r)
            z0=net(w,r,0)[0];z50=net(w,r,.005)[0]
            series[k,arm].append(np.atleast_2d(z).mean(0))
            metrics.append([k,g,seed,arm,z.mean(),z0.mean(),z50.mean(),h.mean(),h.mean()*fee,w.mean(),z.std(axis=-1).mean(),digest(w)])
save('metrics',metrics,'market grammar seed arm log gross fee50 turn cost exposure risk path')
save('activation',counts,'market grammar seed direct fallback pair0 pair1 pair2')
primary=['Direct-Student','Direct-Teacher','Direct-Rotations','Direct-Constant']
comparisons=primary+['Multi-Direct','Multi-Student','Multi-Teacher','Multi-SameGate','Multi-Average','Average-Direct']
Z={key:np.mean(arr,0) for key,arr in series.items()}
for arm in P:
    for s,l in sector.items():Z[s,arm]=np.mean([Z[k,arm] for k in l],0)
    Z['Balanced',arm]=(Z['FX',arm]+Z['Commodities',arm])/2
labels=[];diffs=[]
for k in names+list(sector)+['Balanced']:
    for label in comparisons:
        a,b=label.split('-');labels.append((k,label));diffs.append(Z[k,a]-Z[k,b])
D=np.array(diffs)
assert D.shape==(150,300) and np.isfinite(D).all()
tests=[]
for L in [12,6,24]:
    n=300
    ix=(np.random.default_rng(12000+L).integers(n,size=(9999,(n+L-1)//L,1))+np.arange(L)).reshape(9999,-1)[:,:n]%n
    freq=np.array([np.bincount(i,minlength=n) for i in ix])/n
    samples=freq@D.T
    for (k,label),v,b in zip(labels,D,samples.T):
        family='primary' if k=='Balanced' and L==12 and label in primary else 'secondary'
        m=v.mean()
        tests.append([k,L,label,m,*np.quantile(b,[.025,.975]),(1+(abs(b-m)>=abs(m)).sum())/10000,v[:150].mean(),v[150:].mean(),family])
for family in ('primary','secondary'):
    rows=sorted((a for a in tests if a[-1]==family),key=lambda x:x[6])
    prev=0
    for i,a in enumerate(rows):
        prev=max(prev,min(1,(len(rows)-i)*a[6]));a.append(prev)
save('tests',tests,'market block contrast delta lo hi p early late family holm')
print('CPU after inherited input setup',time.process_time()-clock)

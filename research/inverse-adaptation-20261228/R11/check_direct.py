from pathlib import Path
exec(Path('study.py').read_text().split('logs=[];')[0])
rows=[];detail=[]
df=pd.read_csv('replacement.csv')
jobs=pd.read_csv('jobs.csv')
for k,T in paths.items():
 r,x,d=markets[k]
 contrasts=defaultdict(list)
 for g,seed in itertools.product(range(2),range(8)):
    first=pool[g,seed,'C'][:24]
    elite=sorted(first,key=lambda i:(values(W[g][i]),i),reverse=True)[:6]
    t=T[g,elite].mean(0)
    student=T[2,jobs.query("grammar==@g and seed==@seed and arm=='Uniform'").winner.item()]
    def gate(label):
        row=df.query('grammar==@g and seed==@seed and market==@k and method==@label').iloc[0]
        b=row.loc['intercept':].values.astype(float)
        m=predict(features(x,T[g,elite]),b)>cutoff(predict(features(X,W[g,elite]),b))
        assert np.isclose(m.mean(),row.fraction)
        return m
    mask=gate('Direct');old=gate('Gate')
    w=np.where(mask,t,student)
    # Retrospective timing control only, preserves total activity and circular runs
    shifts=np.array([np.where(np.roll(mask,i),t,student) for i in range(1,len(mask))])
    z=net(w,r)[0]
    for name,baseline in [('Uniform',student),('Gate',np.where(old,t,student)),('Teacher',t),('Rotations',shifts)]:
        base=net(baseline,r)[0]
        delta=z-(base if base.ndim==1 else base.mean(0))
        contrasts[name].append(delta)
    detail.append([k,g,seed,digest(w),mask.mean(),z.mean(),net(w,r,0)[0].mean(),net(w,r,.005)[0].mean(),net(w,r)[1].mean(),w.mean(),z.std()])
 n=len(r)
 for L in [6,12]:
    ix=(np.random.default_rng(11000+L).integers(n,size=(9999,(n+L-1)//L,1))+np.arange(L)).reshape(9999,-1)[:,:n]%n
    for name,vals in contrasts.items():
        v=np.mean(vals,0);m=v.mean();b=v[ix].mean(1)
        rows.append([k,L,name,m,*np.quantile(b,[.025,.975]),(1+(np.abs(b-m)>=abs(m)).sum())/10000,v[:n//2].mean(),v[n//2:].mean(),int((np.mean(vals,1)>0).sum())])
prev=0
for i,row in enumerate(sorted(rows,key=lambda a:a[6])):
 prev=max(prev,min(1,(len(rows)-i)*row[6]));row.append(prev)
save('direct_tests',rows,'market block comparator delta lo hi p early late wins holm')
save('direct_paths',detail,'market grammar seed path fraction log gross fee50 turn exposure risk')

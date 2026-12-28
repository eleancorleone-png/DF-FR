from pathlib import Path
exec(Path('../R10/study.py').read_text().split('rec=[];')[0])
assert json.load(open('panels.json'))==json.load(open('../R10/panels.json'))
p=pd.read_csv('../sp.csv',index_col=0).loc['2017':'2025-12-31','SP500']
p.index=p.index.str[:7]
panel('Recent',p.pct_change(),'2020','2025-12')
assert len(markets['Recent'][0])==72
paths['Recent']=build(markets['Recent'][1])
dump('panels',{k:[len(r),d[0],d[-1],digest(np.c_[r,x])] for k,(r,x,d) in markets.items()})
def influence(w,r):
 z=net(w,r)[0]
 changed=np.log1p(.5*r-fee*abs(.5-np.r_[0,w[:-1]]))
 after=np.log1p(w[1:]*r[1:]-fee*abs(w[1:]-.5))
 return z-changed+np.r_[z[1:]-after,0.]
def features(x,team):
 w=team.mean(0)
 return np.c_[x,abs(x),w-.5,abs(w-.5),team.std(0)]
def fit(f,y):
 u=f.mean(0);a=f-u
 b=np.linalg.solve(a.T@a+10*np.eye(a.shape[1]),a.T@(y-y.mean()))
 return np.r_[y.mean()-u@b,b]
def predict(f,m):return m[0]+f@m[1:]
def cutoff(v):return np.quantile(v,.8)
def share(v,mask):return v[mask].sum()/v.sum() if v.sum()!=0 else None
def top(v):return np.argsort(-v,kind='stable')[:int(np.ceil(len(v)/5))]
logs=[];perf=[];diagnostics=[];models=[];jobs=[];local=[];scores=defaultdict(list)
for g,seed in itertools.product(range(2),range(8)):
 first=pool[g,seed,'C'][:24]
 elite=sorted(first,key=lambda i:(values(W[g][i]),i),reverse=True)[:6]
 team=W[g,elite];w=team.mean(0);f=features(X,team);v=influence(w,R)
 mag=fit(f,abs(v));signed=fit(f,v)
 q=predict(f,signed);m=predict(f,mag);dist=abs(w-.5)
 for label,b,s in [('Signed',signed,q),('Magnitude',mag,m)]:
    models.append([g,seed,label,cutoff(s),cutoff(dist),*b])
 winner={}
 for a,s in [('Uniform',None),('RealAbs',abs(v)),('RealPos',np.maximum(v,0)),('Magnitude',m),('Signed',q),('Rotated',np.roll(q,len(q)//2)),('Distance',dist)]:
    start=time.process_time()
    weights=np.ones(len(R))
    if s is not None:weights[top(s)]=5
    loss=np.average((W[2]-w)**2,axis=1,weights=weights)
    if a=='Uniform':loss=((W[2]-w)**2).mean(1)
    seen={digest(W[g,i]) for i in first};cand=[]
    for i in np.argsort(loss,kind='stable'):
        key=digest(W[2,i])
        if i in first or key in seen:continue
        seen.add(key)
        z,h=net(W[2,i],R)
        cand.append((z.mean(),i))
        logs.append([g,seed,a,len(cand)-1,i,loss[i],z.mean(),h.mean(),W[2,i].mean(),key])
        if len(cand)==24:break
    assert len(cand)==24
    winner[a]=max(cand)[1]
    jobs.append([g,seed,a,winner[a],time.process_time()-start,624,len(cand)])
 for k,T in paths.items():
    r,x,d=markets[k]
    team=T[g,elite];u=team.mean(0);y=influence(u,r);F=features(x,team)
    sg=predict(F,signed);mg=predict(F,mag)
    masks={'Gate':sg>cutoff(q),'AbsGate':mg>cutoff(m),'DistanceGate':abs(u-.5)>cutoff(dist)}
    mask=np.zeros(len(r),bool);mask[top(abs(y))]=True
    for label,b in dict(masks,PostHoc=mask).items():
        diagnostics.append([g,seed,k,label,b.mean(),share(abs(y),b),share(y.clip(min=0),b),y[b].sum(),y[~b].sum(),(y[b]>0).mean() if b.any() else None])
    # No monthly raw prices/returns exported. Local values retained as window aggregates.
    P={a:T[2,i] for a,i in winner.items()}
    P['Teacher']=u
    for a,b in masks.items():P[a]=np.where(b,u,P['Uniform'])
    for a,z in P.items():
        znet,h=net(z,r)
        scores[k,a].append(znet)
        perf.append([g,seed,k,a,znet.mean(),h.mean(),fee*h.mean(),z.mean(),znet.std(),net(z,r,0)[0].mean(),net(z,r,.005)[0].mean(),np.mean((z-u)**2),digest(z)])
save('evaluations',logs,'grammar seed arm slot grid loss log turnover exposure path')
save('jobs',jobs,'grammar seed arm winner cpu_seconds probes slots')
save('models',models,'grammar seed target threshold distance_threshold intercept '+' '.join('b'+str(i) for i in range(11)))
save('metrics',perf,'grammar seed market arm log turn cost exposure risk gross fee50 mse path')
save('influence',diagnostics,'grammar seed market mask fraction abs_share positive_share signed_sum rest_sum positive_rate')
primary=['Signed-Uniform','Signed-Rotated','Gate-Uniform','Gate-DistanceGate']
other=['Gate-Teacher','AbsGate-Uniform','Magnitude-Uniform','RealAbs-Uniform','RealPos-Uniform','Distance-Uniform','Signed-Distance','Signed-RealPos','Teacher-Uniform']
tests=[]
for k in paths:
 n=len(markets[k][0])
 for L in (6,12):
    ix=(np.random.default_rng(11000+L).integers(n,size=(9999,(n+L-1)//L,1))+np.arange(L)).reshape(9999,-1)[:,:n]%n
    for label in primary+other:
        a,b=label.split('-')
        z=(np.array(scores[k,a])-scores[k,b]).mean(0)
        delta=z.mean();boot=z[ix].mean(1)
        family='primary' if k=='Recent' and L==6 and label in primary else 'secondary'
        tests.append([k,L,label,delta,*np.quantile(boot,[.025,.975]),(1+(abs(boot-delta)>=abs(delta)).sum())/10000,family])
for family in ('primary','secondary'):
 order=sorted((t for t in tests if t[7]==family),key=lambda t:t[6]);prev=0
 for rank,row in enumerate(order):
    prev=max(prev,min(1,(len(order)-rank)*row[6]));row.append(prev)
save('contrasts',tests,'market L contrast delta lo hi p family holm')

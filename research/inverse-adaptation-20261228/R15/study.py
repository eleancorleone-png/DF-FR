from pathlib import Path
exec(Path('../R14/study.py').read_text().split('def daily_x')[0])
assert json.load(open('panels.json'))==json.load(open('../R14/panels.json'))
exec('def best('+Path('../R14/scope.py').read_text().split('def best(')[1].split('rows=[]')[0])
sp=pd.read_csv('../sp.csv',index_col=0).loc['1999':'2025-12-31','SP500']
sp.index=sp.index.str[:7]
panel('SP',sp.pct_change(),'2001','2025-12')
keys=list(mapping)+['GOLD','WTI','GAS','SP']
dump('panels',{k:[d[0],d[-1],digest(np.c_[r,x])] for k,(r,x,d) in markets.items() if k in keys})
development=slice(0,118);test=slice(120,300)
# finite grammar: 384 rules
rules=list(itertools.product(range(8),[1,-1],[0.,.2,.4],[0.,.5],range(4)))
def make(z,b):
    scores=np.array([*z.T,(z[:,0]+z[:,1])/2,(z[:,1]+z[:,3])/2,(z[:,0]+z[:,3])/2,(z[:,1]+z[:,2])/2])
    i,sign,threshold,floor,mode=np.array(rules).T
    signal=scores[i.astype(int)]*sign[:,None]
    W=np.empty_like(signal)
    prev=np.zeros(len(i));active=np.zeros(len(i),bool)
    for j,v in enumerate(signal.T):
        on=((v>=threshold)&(v>0))
        off=v<=-threshold
        active=(active|on)&~off
        target=b[j]*np.where(active,1.,floor)
        band=~(on|off)
        prev=np.select([mode==1,mode==2,mode==3],[np.where(band,prev,target),.5*(target+prev),np.where(abs(target-prev)<.15,prev,target)],default=target)
        W[:,j]=prev
    return W
def fixed(x,b):
    active=False;ever=False;dead=False;H=[];hold=[];smooth=[];once=[]
    for q,v in zip(x[:,0],b):
        if q>=.2:active=True
        if q<=-.2:active=False
        dead=dead or (ever and not active)
        ever=ever or active
        H.append(active)
        target=v*active
        hold.append((hold[-1] if hold else 0.) if abs(q)<.2 else target)
        smooth.append(.5*((smooth[-1] if smooth else 0.)+target))
        once.append(target*(not dead))
    H=np.array(H)
    return dict(Base=b,Cash=b*0,Half=.5*b,Simple=b*(x[:,0]>0),Hyst=b*H,Reduce=b*(.5+.5*H),Hold=np.array(hold),Partial=np.array(smooth),Once=np.array(once)),H
def trial(k,idx,z,b,r,seed):
    starttime=time.process_time()
    W=make(z,b)
    ex=W.mean(1);turn=np.abs(np.diff(W,prepend=0.,axis=1)).mean(1)
    cells=5*np.digitize(ex,[.1,.25,.4,.55,.7])+np.digitize(turn,[.03,.07,.14,.22])
    perm=np.random.default_rng(seed).permutation(len(W))
    unique=[];seen=set()
    for j in perm:
        key=np.round(W[j],10).tobytes()
        if key not in seen:seen.add(key);unique.append(j)
    assert len(unique)>=48
    coverage=unique[:24];todo=unique[24:].copy()
    for step in range(24):
        frequency=np.bincount(cells[coverage],minlength=30)
        loc=frequency[cells[todo]].argmin();coverage.append(todo.pop(loc))
    shared=time.process_time()-starttime
    result={}
    for arm,slate in [('Random',unique[:48]),('Cover',coverage)]:
        tm=time.process_time();w=W[slate]
        values=net(w,r)[0].mean(1)
        order=np.argsort(-values,kind='stable')
        top=order[:3];selected=[top[0]]
        for size in [2,3]:
            left=np.array([j for j in range(48) if j not in selected])
            scores=net((w[selected].sum(0)+w[left])/size,r)[0].mean(1)
            selected.append(left[scores.argmax()])
        def ids(a):return [slate[j] for j in a]
        result[arm]=([slate[top[0]]],ids(top),ids(selected),values[top[0]]>0)
        for pos,j in enumerate(slate):cand.append([idx,arm,pos,j,cells[j],values[pos],ex[j],turn[j],digest(W[j])[:16]])
        logs.append([k,idx,arm,seed,len(unique),len(set(cells[slate])),shared,time.process_time()-tm,slate[top[0]],*ids(top)[1:],*ids(selected)[1:],values[top[0]],net(w[top].mean(0),r)[0].mean(),net(w[selected].mean(0),r)[0].mean()])
    return result
def switches(h):return np.sum(h[:-1]&~h[1:]),np.sum(~h[:-1]&h[1:])-int(not h[0] and h.any())
cand=[];logs=[];metrics=[];moves=[];bounds=[];paths15=defaultdict(list)
old14=pd.read_csv('../R14/scope.csv').query('fee==0.0025').set_index(['market','grammar','seed'])
def execute():
    Path('candidates').mkdir(exist_ok=True)
    for n,k in enumerate(keys):
        cand.clear()
        r,u,s,*_=inputs(k)
        x=markets[k][1];y=r[test]
        A=np.stack([s[:,test],u[:,test],np.zeros_like(u[:,test])])
        three=best(y,A,fee)
        five=best(y,np.concatenate([A,.5*A[:2]]),fee)
        assert np.all(five>=three-1e-12)
        for i,b in enumerate((u+s)/2):
            if k in mapping:assert abs(three[i]-old14.loc[k,i//8,i%8].three)<1e-12
            bounds.append([k,i,three[i],five[i],five[i]-three[i]])
            dev,_=fixed(x[development],b[development])
            P,h=fixed(x[test],b[test])
            w=P['Hyst']
            P['Static']=np.full(len(y),dev['Hyst'].mean())
            P['Matched']=np.full(len(y),w.mean())
            P['Shift']=np.stack([np.roll(w,j) for j in range(1,len(y))])
            P['Teacher']=u[i,test];P['Student']=s[i,test]
            winners=trial(k,i,x[development],b[development],r[development],150000+100*n+i)
            WT=make(x[test],b[test])
            for arm,(one,top,greedy,ok) in winners.items():
                P[arm]=WT[one[0]]
                P[arm+'Top']=WT[top].mean(0);P[arm+'Team']=WT[greedy].mean(0)
                P[arm+'Veto']=P[arm]*ok
            diff=w-b[test]
            exposure=diff.mean()*y.mean()
            timing=np.mean((diff-diff.mean())*(y-y.mean()))
            gross=net(w,y,0)[0].mean()-net(b[test],y,0)[0].mean()
            delta=net(w,y)[0].mean()-net(b[test],y)[0].mean()
            moves.append([k,i,h.mean(),*switches(h),exposure,timing,gross-exposure-timing,delta-gross,delta,pack(h)])
            for a,v in P.items():
                z,t=net(v,y);paths15[k,a].append(np.atleast_2d(z).mean(0))
                metrics.append([k,i,a,z.mean(),net(v,y,0)[0].mean(),net(v,y,.005)[0].mean(),v.mean(),t.mean(),fee*t.mean(),z.std(axis=-1).mean(),digest(v)])
        save('candidates/'+k,cand,'lineage arm slot rule cell log exposure turn hash')
    save('rules',[[i,*row] for i,row in enumerate(rules)],'rule signal sign band floor mode')
    save('jobs',logs,'market lineage arm seed distinct occupied shared_cpu search_cpu first top2 top3 greedy2 greedy3 solo top greedy')
    save('metrics',metrics,'market lineage arm log gross fee50 exposure turn cost risk hash')
    save('movement',moves,'market lineage active exits reentries exposure timing curvature fees delta mask')
    save('bounds',bounds,'market lineage three five gain')
    Z={key:np.mean(v,0) for key,v in paths15.items()}
    for a in P:Z['Core',a]=np.mean([Z[k,a] for k in main],0)
    primary=['Hyst-Base','Hyst-Cash','Hyst-Shift','Cover-Random']
    pairs=primary+['Hyst-'+a for a in ('Simple','Reduce','Hold','Partial','Once','Static','Matched','Half')]+['CoverTeam-CoverTop','RandomTeam-RandomTop','CoverTeam-RandomTeam','CoverVeto-RandomVeto','CoverVeto-Cash','Random-Cash','Cover-Cash','Cover-Hyst']
    tags=[(k,p) for k in keys+['Core'] for p in pairs]
    D=np.array([Z[k,p.split('-')[0]]-Z[k,p.split('-')[1]] for k,p in tags])
    tests=[]
    for L in (12,6,24):
        ix=(np.random.default_rng(15000+L).integers(180,size=(9999,(180+L-1)//L,1))+np.arange(L)).reshape(9999,-1)[:,:180]%180
        samples=(np.array([np.bincount(j,minlength=180) for j in ix])/180)@D.T
        for (k,a),v,boot in zip(tags,D,samples.T):
            fam='primary' if k=='Core' and L==12 and a in primary else 'secondary'
            m=v.mean()
            tests.append([k,L,a,m,*np.quantile(boot,[.025,.975]),(1+(abs(boot-m)>=abs(m)).sum())/10000,v[:90].mean(),v[90:].mean(),fam])
    for fam in ('primary','secondary'):
        subset=sorted((v for v in tests if v[9]==fam),key=lambda v:v[6]);prev=0
        for j,row in enumerate(subset):
            prev=max(prev,min(1,row[6]*(len(subset)-j)));row.append(prev)
    save('tests',tests,'market block contrast delta lo hi p early late family holm')
if __name__=='__main__':execute()

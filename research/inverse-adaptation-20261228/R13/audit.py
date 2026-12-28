from pathlib import Path
exec(Path('study.py').read_text().split('metrics=[];')[0])
def unpack(h):return np.unpackbits(np.frombuffer(bytes.fromhex(h),dtype=np.uint8))[:180].astype(bool)
masks=pd.read_csv('masks.csv',dtype=str)
metrics=pd.read_csv('metrics.csv')
tests=pd.read_csv('tests.csv')
ncheck=0;chron=0;rows=[];rand={};dec=[];cov=[]
for k in allkeys:
    r,u,s,q,y,f,m=inputs(k)
    mean,pred,se,slope=calibrate(q,y)
    r=r[start:];pooled=[]
    for i in range(16):
        g,i0=divmod(i,8)
        z=masks[(masks.market==k)&(masks.grammar==str(g))&(masks.seed==str(i0))].iloc[0]
        guard=unpack(z.Guard);direct=unpack(z.Direct)
        assert np.array_equal(m[i,start:],direct) and not (guard & ~direct).any()
        # independent sandwich calculation using pseudoinverse after centering and scaling
        for j in range(180):
            t=start+j;n=t-2
            a=q[i,:n];b=y[i,:n]
            assert n-1==t-3
            dx=a-a.mean();scale=np.linalg.norm(dx)
            C=np.ones((n,1));p0=np.ones(1)
            if scale>1e-12:
                C=np.column_stack((C,dx/scale));p0=np.r_[1,(q[i,t]-a.mean())/scale]
            H=np.linalg.pinv(C)
            beta=H@b;v=(p0@H)*(b-C@beta)
            # Bartlett HAC as squared zero-padded four-period moving sums
            err=np.linalg.norm(np.convolve(v,np.ones(4)))/2
            assert abs(p0@beta-pred[i,j])<1e-10 and abs(err-se[i,j])<1e-10
            assert guard[j]==(direct[j] and p0@beta>err)
            chron+=1
        U=u[i,start:];S=s[i,start:]
        def score(w):
            c=np.abs(w-np.concatenate([np.zeros(w.shape[:-1]+(1,)),w[...,:-1]],axis=-1))
            return np.log(1+w*r-.0025*c)
        base=score(S)
        full=score(np.where(direct,U,S))
        actual=score(np.where(guard,U,S))
        for arm,v in [('Direct',full),('Student',base),('Guard',actual)]:
            assert abs(metrics.query('market==@k and grammar==@g and seed==@i0 and arm==@arm').log.item()-v.mean())<1e-11
            ncheck+=1
        # Uniform subsets of original proposals, conditional on observed count.
        # Exact expectation of per-month log returns only needs adjacent inclusion probabilities.
        N=int(direct.sum());h=int(guard.sum());p=h/N if N else 0.
        marg=p*direct;prev=np.r_[0,marg[:-1]]
        both=(direct & np.r_[False,direct[:-1]])*(h*(h-1)/(N*(N-1)) if N>1 else 0.)
        def leg(a,b):return np.log1p(b*r-.0025*abs(b-np.r_[0,a[:-1]]))
        exact=(1-prev-marg+both)*base+(marg-both)*leg(S,U)+(prev-both)*leg(U,S)+both*leg(U,U)
        if h==0 or h==N:assert np.allclose(exact,actual)
        pooled.append(actual-exact)
        rows.append([k,g,i0,N,h,(actual-full).mean(),(exact-full).mean(),(actual-exact).mean(),(actual-base).mean()])
        for c,gate in [('all',direct),('point',direct&(pred[i]>0)),('half',direct&(pred[i]>.5*se[i])),('one',guard),('two',direct&(pred[i]>2*se[i])),('none',np.zeros(180,bool))]:
            cov.append([k,g,i0,c,gate.mean(),(score(np.where(gate,U,S))-base).mean()])
    rand[k]=np.mean(pooled,0)
save('attribution',rows,'market grammar seed proposed kept total count_effect selection_effect over_student')
save('coverage',cov,'market grammar seed rule fraction delta')
for group,keys in groups.items():
    v=np.mean([rand[k] for k in keys],0)
    for L in (6,12,24):
        ix=(np.random.default_rng(13000+L).integers(180,size=(9999,(180+L-1)//L,1))+np.arange(L)).reshape(9999,-1)[:,:180]%180
        b=v[ix].mean(1)
        dec.append([group,L,v.mean(),*np.quantile(b,[.025,.975]),(1+(np.abs(b-v.mean())>=abs(v.mean())).sum())/10000])
save('matched',dec,'group block delta lo hi p_unadjusted')
print('audit OK',chron,ncheck)
for group,keys in groups.items():
    d=pd.read_csv('attribution.csv');d=d[d.market.isin(keys)]
    print(group,d[['total','count_effect','selection_effect','over_student']].mean().values*10000)
    c=pd.read_csv('coverage.csv')
    print(c[c.market.isin(keys)].groupby('rule')[['fraction','delta']].mean().to_string())

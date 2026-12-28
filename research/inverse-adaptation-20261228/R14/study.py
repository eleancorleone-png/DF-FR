from pathlib import Path
exec(Path('../R13/study.py').read_text().split('metrics=[];')[0])
assert json.load(open('panels.json'))==json.load(open('../R13/panels.json'))
from sklearn.preprocessing import StandardScaler
from sklearn.ensemble import ExtraTreesRegressor
from sklearn.linear_model import Ridge
import sklearn,subprocess,base64
assert sklearn.__version__=='1.8.0'
if '--fetch' in sys.argv:
    sha='648c177fea6410698ff02cdbb71264e28820f6cb'
    b=base64.b64decode(json.loads(subprocess.check_output(['gh','api','repos/datasets/exchange-rates/git/blobs/'+sha]))['content'])
    assert hashlib.sha1(b'blob %d\0'%len(b)+b).hexdigest()==sha
    lines=b.decode().strip().split('\n')
    Path('../daily.csv').write_bytes('\n'.join(x for i,x in enumerate(lines) if i==0 or '2000'<=x<'2026').encode())
assert hashlib.sha256(Path('../daily.csv').read_bytes()).hexdigest()=='44c9b74e72a3cb4addcfde609cfac388c127494c1754a9ce2c7c5c3fdf5f2fbb'
mapping=dict(zip(codes,countries))
mapping.update(zip(names[:9],['Euro','United Kingdom','Canada','Japan','Switzerland','Australia','New Zealand','Sweden','Norway']))
del mapping['LKR']
main=list(mapping)
mapping['TWD']='Taiwan'
tw=pd.read_csv('../fxm.csv').query("Country=='Taiwan'").set_index('Date')['Exchange rate'].loc['1999':'2025-12-31']
tw.index=tw.index.str[:7]
assert tw.index.equals(prices.index)
panel('TWD',(1/tw).pct_change(),'2001','2025-12')
dump('panels',{k:[d[0],d[-1],digest(np.c_[r,x])] for k,(r,x,d) in markets.items() if k in mapping})
daily=pd.read_csv('../daily.csv')
def daily_x(k):
    z=daily.loc[daily.Country==mapping[k]].dropna(subset=['Exchange rate']).sort_values('Date')
    assert not z.Date.duplicated().any()
    f={}
    for m0,a in z.groupby(z.Date.str[:7]):
        v=1/a['Exchange rate'].values
        assert len(v)>=6 and np.min(v)>0
        f[str(pd.Period(m0,freq='M')+2)]=[v[-1]/v[0]-1,v[-1]/v.mean()-1,np.diff(np.log(v)).std(ddof=1),v.max()/v.min()-1,v[-1]/v[-6]-1]
    return np.array([f[d] for d in markets[k][2]])
def data(k):
    r,u,s,q,y,f,m=inputs(k);X=markets[k][1]
    x=np.concatenate([np.broadcast_to(X,(16,300,4)),np.stack([q,s,u,u-s,abs(u-s)],axis=2),np.broadcast_to(daily_x(k),(16,300,5))],axis=2)
    return r,u,s,q,y,m,x
def save14(n,rows,cols):save(n,rows,cols)
def predict14(x,y,k):
    H=defaultdict(list)
    for t in range(120,300,12):
        n=t-2;target=y[:,:n].ravel()
        H['Mean'].append(np.full((16,12),target.mean()))
        for w,sz in [('M',9),('D',14)]:
            train=x[:,:n,:sz].reshape(-1,sz);test=x[:,t:t+12,:sz].reshape(-1,sz)
            for tag,model in [('R',Ridge(alpha=100)),('T',ExtraTreesRegressor(n_estimators=40,min_samples_leaf=64,max_depth=6,random_state=1414,n_jobs=1))]:
                before=time.process_time()
                if tag=='R':
                    sc=StandardScaler().fit(train);a=sc.transform(train);b=sc.transform(test)
                else:a=train;b=test
                v=model.fit(a,target).predict(b).reshape(16,12)
                H[w+tag].append(v)
                jobs14.append([k,w+tag,2001+t//12,n-1,len(target),sz,time.process_time()-before,digest(v)])
    return {key:np.hstack(v) for key,v in H.items()}
def score_all():
    rec=[];fc=[];Z={}
    for k in mapping:
        r,u,s,q,y,m,x=data(k)
        pred=predict14(x,y,k)
        r=r[120:];u,s,y,m=[a[:,120:] for a in (u,s,y,m)]
        P=dict(Student=s,Teacher=u,Blend=(u+s)/2,Direct=np.where(m,u,s))
        for a,v in pred.items():
            P[a]=np.where(v>0,u,s)
            for i in range(16):
                fc.append([k,i//8,i%8,a,((v[i]-y[i])**2).mean(),(v[i]>0).mean(),np.mean((v[i]>0)==(y[i]>0)),pack(v[i]>0),digest(v[i])])
        for a,w in P.items():
            z,h=net(w,r);Z[k,a]=z.mean(0)
            for i in range(16):
                rec.append([k,i//8,i%8,a,z[i].mean(),net(w[i],r,0)[0].mean(),net(w[i],r,.005)[0].mean(),w[i].mean(),h[i].mean(),z[i].std(),digest(w[i])])
    save14('jobs',jobs14,'market arm year last_label_index pooled_rows features cpu hash')
    save14('metrics',rec,'market grammar seed arm log gross fee50 exposure turnover risk hash')
    save14('forecast',fc,'market grammar seed arm mse coverage direction mask hash')
    for a in P:Z['Core',a]=np.mean([Z[k,a] for k in main],0)
    tags=[];D=[]
    for k in list(mapping)+['Core']:
        d={a:Z[k,a] for a in P}
        vals={'Daily':(d['DR']-d['MR']+d['DT']-d['MT'])/2,'Trees':(d['DT']-d['DR']+d['MT']-d['MR'])/2,'Interaction':d['DT']-d['MT']-d['DR']+d['MR']}
        for a in ['Mean','Blend','Teacher','Student','Direct','MT','DR']:vals['DT-'+a]=d['DT']-d[a]
        for a,v in vals.items():tags.append((k,a));D.append(v)
    tests=[]
    for L in (12,6,24):
        ix=(np.random.default_rng(14000+L).integers(180,size=(9999,(180+L-1)//L,1))+np.arange(L)).reshape(9999,-1)[:,:180]%180
        samples=(np.array([np.bincount(j,minlength=180) for j in ix])/180)@np.array(D).T
        for (k,a),v,b in zip(tags,D,samples.T):
            fam='primary' if k=='Core' and L==12 and a in ('Daily','Trees','DT-Mean','DT-Blend') else 'secondary'
            delta=v.mean()
            tests.append([k,L,a,delta,*np.quantile(b,[.025,.975]),(1+(abs(b-delta)>=abs(delta)).sum())/10000,v[:90].mean(),v[90:].mean(),fam])
    for fam in ('primary','secondary'):
        subset=sorted((r for r in tests if r[9]==fam),key=lambda x:x[6]);prev=0
        for j,row in enumerate(subset):
            prev=max(prev,min(1,row[6]*(len(subset)-j)));row.append(prev)
    save14('tests',tests,'market block contrast delta lo hi p early late family holm')
jobs14=[]
if __name__=='__main__':score_all()

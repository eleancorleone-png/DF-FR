from pathlib import Path
import os
os.environ['OPENBLAS_NUM_THREADS']='1'
from collections import defaultdict
src=Path('../R09/run.py').read_text()
exec(src.split('arms=')[0])
assert read('cm') and json.load(open('panels.json'))==json.load(open('../R09/unique/panels.json'))
raw=Path('../sp.csv').read_bytes()
assert hashlib.sha1(b'blob %d\0'%len(raw)+raw).hexdigest()==json.load(open('../R09/inputs.json'))['sp']['sha']
p=pd.read_csv('../sp.csv',index_col=0).loc['2006':'2019-12-31','SP500']
p.index=p.index.str[:7]
panel('Extra',p.pct_change(),'2009','2019-12')
assert len(markets['Extra'][0])==132
dump('panels',{k:[len(r),d[0],d[-1],digest(np.c_[r,x])] for k,(r,x,d) in markets.items()})
c=pd.read_csv('../R09/unique/candidates.csv')
j9=pd.read_csv('../R09/unique/jobs.csv').set_index(['grammar','seed','arm'])
pool={(g,t,a):d.grid_index.values for (g,t,a),d in c.groupby(['grammar','seed','arm'])}
def save(name,rows,keys):
 pd.DataFrame(rows,columns=keys.split()).to_csv(name+'.csv',index=False,float_format='%.13g')
def values(w):return net(w,R)[0].mean()
def choose(ids,t):
 return max(ids,key=lambda i:(values(W[t][i]),i))
def build(x):
 return np.array([np.array([weight(x,b,t) for b in grid]) for t in range(3)])
W=build(X)
paths={k:build(x) for k,(r,x,d) in markets.items() if k!='dev'}
rec=[];tim=[];winners=[];metrics=[];dist=[];out=defaultdict(list)
for g,seed in itertools.product(range(2),range(8)):
 first=pool[g,seed,'C'][:24]
 assert all(np.array_equal(first,pool[g,seed,a][:24]) for a in ('Blind','D'))
 elite=sorted(first,key=lambda i:(values(W[g][i]),i),reverse=True)[:6]
 target=W[g,elite].mean(0)
 selected={}
 def single(label,t,i):selected[label]=[(t,i)]
 for a,t in [('C',g),('D',2),('Blind',2)]:
    ids=pool[g,seed,a]
    single(a,t,ids[j9.loc[(g,seed,a),'top']])
 late=choose(pool[g,seed,'C'][24:],g)
 single('Late',g,late);single('Switch',2,late)
 single('OldD',g,choose(pool[g,seed,'D'][24:],g))
 selected['Static']=selected['C']+selected['D']
 selected['Teacher']=[(g,i) for i in elite]
 for a,y0 in [('Mimic',target),('Shift',np.roll(target,len(target)//2))]:
    start=time.process_time()
    mse=((W[2]-y0)**2).mean(1)
    seen={digest(W[g,i]) for i in first};ids=[]
    for i in np.argsort(mse,kind='stable'):
        key=digest(W[2,i])
        if i in first or key in seen:continue
        seen.add(key);ids.append(i)
        rec.append([g,seed,a,len(ids)-1,-1,i,values(W[2,i]),mse[i],key])
        if len(ids)==24:break
    assert len(ids)==24
    best=max(rec[-24:],key=lambda v:(v[6],v[5]))
    single(a,2,best[5]);tim.append([g,seed,a,time.process_time()-start,24,624])
 for a in ['Random','Fixed','Alternate']:
    start=time.process_time()
    rng=np.random.default_rng(202612280+g*100+seed)
    proposals=rng.integers(len(grid),size=(48,2))
    seen=set();best=None
    for h,(i,b) in enumerate(proposals):
        if h>=12 and a!='Random':
            base=lock if a=='Fixed' else best
            if h%2==0:b=base[2]
            else:i=base[1]
        for attempt in range(len(grid)):
            w=(W[g,i]+W[2,b])/2
            key=digest(w)
            if key not in seen:break
            if h%2==0:i=(i+1)%len(grid)
            else:b=(b+1)%len(grid)
        assert key not in seen
        seen.add(key)
        score=values(w)
        rec.append([g,seed,a,h,i,b,score,None,key])
        if best is None or score>best[0]:best=(score,i,b)
        if h==11:lock=best
    selected[a]=[(g,best[1]),(2,best[2])]
    tim.append([g,seed,a,time.process_time()-start,48,0])
 for a,spec in selected.items():
    winners.append([g,seed,a,' '.join('%d/%d'%q for q in spec)])
    for k,T in paths.items():
        r=markets[k][0]
        w=np.mean([T[t,i] for t,i in spec],axis=0)
        z,h=net(w,r)
        e=np.mean((w-T[g,elite].mean(0))**2)
        metrics.append([g,seed,k,a,z.mean(),e,w.mean(),h.mean(),fee*h.mean(),z.std(),net(w,r,0)[0].mean(),net(w,r,.005)[0].mean(),digest(w)])
        out[k,a].append(z)
save('evaluations',rec,'grammar seed method slot left right log mse path')
save('compute',tim,'grammar seed method cpu_seconds evaluations mse_probes')
save('winners',winners,'grammar seed method rules')
save('metrics',metrics,'grammar seed market method log mse exposure turn cost risk gross fee50 path')
tests=[];summary=[];attribution=[]
primary=['D-C','Mimic-D','Alternate-Random','Alternate-Fixed']
for k in paths:
 Z={a:np.mean(out[k,a],0) for a in selected}
 for a,v in Z.items():summary.append([k,a,v.mean(),np.mean([q[5] for q in metrics if q[2:4]==[k,a]])])
 comps=primary+['Late-C','Switch-Late','D-Switch','OldD-Late','D-OldD','Mimic-Shift','Mimic-Blind','Mimic-C','Alternate-Static','Alternate-C','D-Blind','Teacher-C']
 v={s:Z[s.split('-')[0]]-Z[s.split('-')[1]] for s in comps}
 assert np.allclose(v['D-C'],v['Late-C']+v['Switch-Late']+v['D-Switch'])
 assert np.allclose(v['D-C'],v['Late-C']+v['OldD-Late']+v['D-OldD'])
 n=len(Z['C'])
 for L in (12,6):
    ix=(np.random.default_rng(10100+L).integers(n,size=(9999,(n+L-1)//L,1))+np.arange(L)).reshape(9999,-1)[:,:n]%n
    for key,z in v.items():
        b=z[ix].mean(1);m=z.mean()
        group='primary' if k=='Extra' and L==12 and key in primary else 'secondary'
        tests.append([k,L,key,m,*np.quantile(b,[.025,.975]),(1+(abs(b-m)>=abs(m)).sum())/10000,group])
 for i in range(16):
    attribution.append([k,i//8,i%8,*[np.mean(out[k,a][i])-np.mean(out[k,b][i]) for a,b in [s.split('-') for s in comps[:9]]]])
for family in ['primary','secondary']:
 ordered=sorted([row for row in tests if row[7]==family],key=lambda row:row[6]);adj=0
 for rank,row in enumerate(ordered):
    adj=max(adj,min(1,row[6]*(len(ordered)-rank)));row.append(adj)
save('results',summary,'market method log mse')
save('contrasts',tests,'market L contrast delta lo hi p family holm')
save('paired',attribution,'market grammar seed '+' '.join(comps[:9]))

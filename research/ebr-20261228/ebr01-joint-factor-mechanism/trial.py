import json, math, random, statistics as S, hashlib, time, resource
from itertools import combinations
N=12; REPS=12; FIT=60; DEV=40; TEST=60; K=8
RIDGE=.02; CAP=2.; RHO=.95; CORR=.8; COST=.0005; SCALE=.005
WORLDS=('SUPPRESSOR','MISMATCH','NULL')
ARMS=('STANDALONE','CORR_FILTER','MARGINAL')
def mean(x): return sum(x)/len(x)
def norm(x):
    m=mean(x); s=math.sqrt(mean([(v-m)**2 for v in x]))
    return [(v-m)/s for v in x] if s>1e-12 else [0.]*len(x)
def corr(a,b): return mean([x*y for x,y in zip(norm(a),norm(b))])
def rank(x):
    order=sorted(range(len(x)),key=lambda i:(x[i],i)); r=[0.]*len(x); i=0
    while i<len(x):
        j=i+1
        while j<len(x) and x[order[j]]==x[order[i]]: j+=1
        for k in range(i,j): r[order[k]]=(i+j-1)/2
        i=j
    return r
def panel(seed,world,phase,n):
    rng=random.Random(seed); rows=[]
    for t in range(n):
        # independently observed z,u and seven nuisance variables before future noise
        z=[rng.uniform(-1,1) for _ in range(N)]
        u=[rng.uniform(-1,1) for _ in range(N)]
        anchor=norm([RHO*a+math.sqrt(1-RHO**2)*b for a,b in zip(z,u)])
        features=[norm(z)]+[norm([rng.uniform(-1,1) for _ in range(N)]) for _ in range(K-1)]
        eps=[rng.uniform(-1,1) for _ in range(N)]
        active=world!='NULL' and not (world=='MISMATCH' and phase=='test')
        y=[(b if active else 0.)+.8*e for b,e in zip(u,eps)]
        rows.append((anchor,features,y))
    return rows
def fit(rows,j):
    a=[a for x,_,_ in rows for a in x]; b=[b for _,f,_ in rows for b in f[j]]
    y=[v for _,_,y in rows for v in y]
    aa=mean([x*x for x in a])+RIDGE; bb=mean([x*x for x in b])+RIDGE
    ab=mean([x*z for x,z in zip(a,b)])
    ay=mean([x*v for x,v in zip(a,y)]); by=mean([x*v for x,v in zip(b,y)])
    d=aa*bb-ab*ab
    w=[(bb*ay-ab*by)/d,(aa*by-ab*ay)/d]; l=sum(abs(v) for v in w)
    return [v*min(1.,CAP/l) for v in w] if l else w
def anchorfit(rows):
    return sum(a*v for x,_,y in rows for a,v in zip(x,y))/(len(rows)*N*(1+RIDGE))
def measures(rows,j,w):
    ic=[];ric=[];mse=[];prev=[0.]*N; turn=0.;gross=0.;wealth=peak=1.;dd=0.
    for a,f,y in rows:
        p=[w[0]*x+(w[1]*b if j is not None else 0.) for x,b in zip(a,f[j] if j is not None else [0.]*N)]
        ic.append(corr(p,y));ric.append(corr(rank(p),rank(y)));mse.extend([(x-v)**2 for x,v in zip(p,y)])
        # one common long/cash proxy; no true execution or shorting
        selected=[i for i in sorted(range(N),key=lambda i:(-p[i],i))[:3] if p[i]>0.]
        alloc=[1/3 if i in selected else 0. for i in range(N)]
        dt=sum(abs(a-b) for a,b in zip(alloc,prev)); g=SCALE*sum(a*b for a,b in zip(alloc,y))
        turn+=dt;gross+=g;wealth*=1+g-COST*dt;peak=max(peak,wealth);dd=max(dd,1-wealth/peak);prev=alloc
    dt=sum(prev);turn+=dt;wealth*=1-COST*dt;dd=max(dd,1-wealth/peak)
    return dict(ic=mean(ic),ric=mean(ric),mse=mean(mse),gross=gross,turnover=turn,cost=COST*turn,net=wealth-1,maxdd=dd)
def standalone(rows,j):
    return abs(mean([corr(f[j],y) for _,f,y in rows]))
def relation(rows,j):
    return abs(mean([corr(a,f[j]) for a,f,_ in rows]))
def run_one(rep,world):
    base=271828+rep*10000+WORLDS.index(world)*1000
    tr=panel(base+11,world,'fit',FIT); dv=panel(base+23,world,'dev',DEV); te=panel(base+37,world,'test',TEST)
    fits=[fit(tr,j) for j in range(K)]; aw=[anchorfit(tr),0.]
    anchor_d=measures(dv,None,aw); anchor_t=measures(te,None,aw)
    dev=[measures(dv,j,w) for j,w in enumerate(fits)]
    st=[standalone(dv,j) for j in range(K)]; rel=[relation(dv,j) for j in range(K)]
    eligible=[j for j in range(K) if rel[j]<=CORR]
    choices=[min(range(K),key=lambda j:(-st[j],j)),min(eligible,key=lambda j:(-st[j],j)) if eligible else None,min(range(K),key=lambda j:(dev[j]['mse'],j))]
    out={}
    for arm,j in zip(ARMS,choices):
        w=fits[j] if j is not None else aw
        out[arm]={'selected':j,'weights':w,'test':measures(te,j,w)}
    return {'rep':rep,'world':world,'standalone_ic':st,'anchor_corr':rel,'pair_dev_mse':[d['mse'] for d in dev],'anchor_dev_mse':anchor_d['mse'],'anchor_test':anchor_t,'arms':out,'pair_fits':K,'pair_dev_scores':K}
def report():
    rows=[run_one(r,w) for w in WORLDS for r in range(REPS)]
    agg={}
    for w in WORLDS:
        rr=[r for r in rows if r['world']==w]
        a={}
        for arm in ARMS:
            a[arm]={'suppressor_selected':sum(r['arms'][arm]['selected']==0 for r in rr),'test_means':{k:mean([r['arms'][arm]['test'][k] for r in rr]) for k in rr[0]['anchor_test']}}
        d=[r['arms']['STANDALONE']['test']['mse']-r['arms']['MARGINAL']['test']['mse'] for r in rr]
        ci=2.201*S.stdev(d)/math.sqrt(REPS)
        a['primary_pair_mse_improvement']={'mean':mean(d),'ci95_t':[mean(d)-ci,mean(d)+ci],'differences':d}
        a['anchor_means']={k:mean([r['anchor_test'][k] for r in rr]) for k in rr[0]['anchor_test']}
        agg[w]=a
    return {'parameters':{'replicates':REPS,'assets':N,'fit_days':FIT,'dev_days':DEV,'test_days':TEST,'slots':K,'ridge':RIDGE,'weight_l1_cap':CAP,'rho':RHO,'corr_filter':CORR,'cost':COST,'return_scale':SCALE,'cash_net':0.,'primary_material_mse':.01},'aggregate':agg,'replicates':rows}
def control():
    assert rank([3,1,1])==[2.,.5,.5]
    assert abs(corr([1,2,3],[2,4,6])-1)<1e-12
    rows=[([1.,-1.],[[1.,-1.]],[0.,0.])]
    # exact two-step allocation control with first day buy and liquidation
    r=[([1.]*3+[-1.]*(N-3),[],[0.]*N)]
    m=measures(r,None,[1.,0.]);assert abs(m['turnover']-2)<1e-12 and abs(m['net']-((1-COST)**2-1))<1e-12
    return {'passed':3,'dgp_calls':0}
if __name__=='__main__':
    import sys
    if sys.argv[1:]==['--control']: print(json.dumps(control(),sort_keys=True))
    elif sys.argv[1:]==['--execute']:
        t=time.perf_counter();r=report(); print(json.dumps(r,sort_keys=True,allow_nan=False));print(json.dumps({'wall_seconds':time.perf_counter()-t,'maxrss_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}),file=sys.stderr)
    else: raise SystemExit('explicit --control or --execute required')

"""Fixed synthetic prior x retention evaluation; no I/O, actual market or execution."""
import math
from itertools import combinations
import numpy as np
N=64; T=512; B=12; SEED=2026122705; Q=2.241402727604947; MARGIN=.005
WORLDS=('ALIGNED_RARE_DIMENSIONLESS','MISMATCH_RARE_ABSOLUTE','NULL')
GEN=('uniform','knowledge'); EVAL=('global','conditional')
C=tuple((fam,j,t,s) for fam in (0,1) for j in range(4) for t in (-1.,-.5,.5,1.) for s in (-1,1))
def plants(r,world):
    fams=(1,0) if world!='MISMATCH_RARE_ABSOLUTE' else (0,1)
    return tuple((fam,int(r.integers(4)),float(r.choice([-.6,-.4,.4,.6])),int(r.choice([-1,1]))) for fam in fams)
def event(seed,world,p,test):
    r=np.random.default_rng(seed); n0=256 if test else 410
    o=np.array([0]*n0+[1]*(T-n0),dtype=np.int64); r.shuffle(o)
    scale=r.uniform(4.,8.,(T,1)) if test else r.uniform(1.,2.,(T,1))
    raw=r.normal(0.,1.,(T,4))*scale; f=np.stack([raw/scale,raw])
    hidden=np.where(r.random(T)<.1,1-o,o)
    if world=='NULL': y=r.integers(0,2,T)
    else:
        z=np.empty(T,dtype=bool)
        for k,(a,j,t,s) in enumerate(p):
            mask=hidden==k; z[mask]=s*(f[a,mask,j]-t)>0
        y=np.logical_xor(z,r.random(T)<np.where(hidden==0,.35,.15)).astype(int)
    return f,o,y
def pred(f,c):
    a,j,t,s=C[c]; return s*(f[a,:,j]-t)>0
def propose(g,keys):
    w=np.ones(64)
    if g=='knowledge':w[:32]=4.
    return tuple(int(i) for i in np.argsort(keys/w,kind='stable')[:B])
def dev_scores(dev,ids):
    f,o,y=dev
    assert len(set(ids))==B and int((o==0).sum())==410
    return {c:tuple(int(((pred(f,c)!=y)&(o==k)).sum()) for k in (0,1)) for c in ids}
def brier(e,n): return .0225+.7*e/n
# Exact group Brier numerator with denominator 10000*n.
def brier_num(e,n): return 225*n+7000*e
def pairs(ids,err):
    gl=[]; co=[]
    for a,b in combinations(sorted(ids),2):
        g=sum(err[a])+sum(err[b])
        # Common denominator 10000*410*102: minimizers exact, no float ties.
        c=min(brier_num(err[a][0],410),brier_num(err[b][0],410),2500*410)*102+min(brier_num(err[a][1],102),brier_num(err[b][1],102),2500*102)*410
        gl.append((g,(a,b))); co.append((c,(a,b)))
    assert len(gl)==len(co)==66
    return {'global':min(gl)[1],'conditional':min(co)[1]}
def mapping(pair,err):
    return tuple(min([(2500*n,-1)]+[(brier_num(err[c][k],n),c) for c in pair])[1] for k,n in enumerate((410,102)))
def heldout(test,m):
    f,o,y=test; rows=[]
    for k,c in enumerate(m):
        mask=o==k; n=int(mask.sum()); assert n==256
        if c<0: rows.append([-1,n,0,0]); continue
        a=pred(f[:,mask,:],c); truth=y[mask]
        rows.append([int((a!=truth).sum()),n,int(a.sum()),int((a&truth.astype(bool)).sum())])
    g=[.25 if r[0]<0 else brier(r[0],r[1]) for r in rows]
    return {'test_counts':rows,'balanced_brier':sum(g)/2,'group_brier':g,'worst_brier':max(g),'abstract_utility':sum(20*r[3]-11*r[2] for r in rows)/(10*T),'coverage':sum(r[2] for r in rows)/T,'cash_scopes':sum(c<0 for c in m)}
def ci(v):
    a=np.asarray(v,float); mu=float(a.mean()); se=float(a.std(ddof=1)/math.sqrt(len(a)))
    return {'n':len(a),'mean':mu,'ci97_5_normal_approx':[mu-Q*se,mu+Q*se]}
def run_experiment():
    assert np.__version__=='2.3.5' and len(set(C))==64
    seeds=np.random.SeedSequence(SEED).spawn(len(WORLDS)*N); rows=[]; summary={}
    for wi,world in enumerate(WORLDS):
        group=[]
        for i in range(N):
            ps,ds,ts,ks=seeds[wi*N+i].spawn(4)
            p=plants(np.random.default_rng(ps),world)
            dev=event(ds,world,p,False); test=event(ts,world,p,True)
            keys=-np.log(np.maximum(np.random.default_rng(ks).random(64),np.finfo(float).tiny))
            arms={}; proposals={}
            for g in GEN:
                ids=propose(g,keys); err=dev_scores(dev,ids); choices=pairs(ids,err)
                proposals[g]={'ids':list(ids),'dev_errors':[list(err[c]) for c in ids]}
                for e in EVAL:
                    pair=choices[e]; m=mapping(pair,err)
                    arms[g+':'+e]={'retained':list(pair),'mapped':list(m),**heldout(test,m)}
            rows.append({'world':world,'replica':i,'plants':list(p) if world!='NULL' else None,'proposals':proposals,'arms':arms});group.append(arms)
        names=[g+':'+e for g in GEN for e in EVAL]
        means={name:{k:float(np.mean([a[name][k] for a in group])) for k in ('balanced_brier','worst_brier','abstract_utility','coverage','cash_scopes')} for name in names}
        for name in names:means[name]['group_brier']=[float(np.mean([a[name]['group_brier'][k] for a in group])) for k in (0,1)]
        def gain(a,g):return a[g+':global']['balanced_brier']-a[g+':conditional']['balanced_brier']
        u=[gain(a,'uniform') for a in group]; k=[gain(a,'knowledge') for a in group]
        inter=ci([b-a for a,b in zip(u,k)]); lo,hi=inter['ci97_5_normal_approx']
        direction='COMPLEMENTARY' if lo>MARGIN else 'SUBSTITUTION_OR_INTERFERENCE' if hi<-MARGIN else 'UNRESOLVED'
        summary[world]={'arm_means':means,'conditional_gain_uniform':ci(u),'conditional_gain_knowledge':ci(k),'interaction':inter,'direction':direction if world!='NULL' else 'NULL_DESCRIPTIVE_ONLY'}
    return {'status':'SCOPED_SYNTHETIC_GENERATOR_EVALUATION_INTERACTION','worlds':summary,'replicas':rows,'counters':{'candidate_scoring_calls':3*N*2*B,'dev_rows_scored':3*N*2*B*T,'pair_criterion_evaluations':3*N*2*66*2,'heldout_forecast_rows':3*N*4*T,'unique_generated_rows':3*N*T*2},'real_market_data':False,'real_orders':0,'esa_granted':False,'no_frozen_oos_read':True}

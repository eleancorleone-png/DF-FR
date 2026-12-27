"""Finite synthetic screen-audit budget study. No files, market, trading or strategy execution."""
import math
import numpy as np
N=24;K=4;REPS=256;SEEDS=(2026122717,2026122729)
WORLDS=('clean','blindspot','null')
ARMS=('top4','audit1','random4')
def guard(ok,why):
    if not ok: raise ValueError(why)
def paired(v):
    x=np.asarray(v,dtype=float);m=float(x.mean());h=1.959963984540054*float(x.std(ddof=1))/math.sqrt(len(x))
    return {'n':len(x),'mean':m,'ci95_normal_approx':[m-h,m+h],'halfwidth':h,'rmse':float(np.sqrt(np.mean(x*x)))}
def generate(seed,world):
    p=np.random.default_rng(seed);g=np.repeat([0,1],12)
    mu=np.zeros(N,dtype=np.int64) if world=='null' else np.where(g==0,160,-40)+p.integers(-100,101,N)
    bias=np.where(g==0,-300,120) if world=='blindspot' else np.zeros(N,dtype=np.int64)
    cheap=mu+bias+p.integers(-120,121,N)
    precision=mu+p.integers(-50,51,N)
    external=mu+p.integers(-50,51,N)
    return cheap,precision,external
def sample(cheap,r):
    ranked=tuple(sorted(range(N),key=lambda i:(-int(cheap[i]),i)))
    a=ranked[:3]+(int(r.choice(ranked[3:])),)
    z=tuple(int(i) for i in r.choice(N,K,replace=False))
    return ranked,{'top4':ranked[:4],'audit1':a,'random4':z}
def choose(observed):
    # Only observed precise scores enter the selector.
    v,c=max((int(v),-i) for i,v in observed.items())
    return -c if v>0 else -1
def ht_value(ids,observed,excluded,group,arm):
    if arm=='top4':return None
    if arm=='audit1':w=21
    else:w=6
    return sum(w for i in ids if i in excluded and (group is None or i//12==group) and observed[i]>=100)/(N if group is None else 12)
def run_experiment():
    guard(np.__version__=='2.3.5','NUMPY_PIN');rows=[];summary={}
    for seed in SEEDS:
        world_seed=np.random.SeedSequence(seed).spawn(len(WORLDS))
        summary[str(seed)]={}
        for wi,world in enumerate(WORLDS):
            group=[]
            for j,rep in enumerate(world_seed[wi].spawn(REPS)):
                ds,ss=rep.spawn(2)
                s,p,a=generate(ds,world)
                ranked,select=sample(s,np.random.default_rng(ss));excluded=set(ranked[4:])
                truth=sum(int(p[i]>=100) for i in excluded)/N
                truth_groups=[sum(int(p[i]>=100) for i in excluded if i//12==g)/12 for g in (0,1)]
                arms={}
                for arm,ids in select.items():
                    guard(len(set(ids))==K,'BUDGET')
                    observed={i:int(p[i]) for i in ids};winner=choose(observed)
                    ext=int(a[winner]) if winner>=0 else 0
                    est=ht_value(ids,observed,excluded,None,arm)
                    est_groups=[ht_value(ids,observed,excluded,g,arm) for g in (0,1)]
                    arms[arm]={'ids':list(ids),'observed_precise':[observed[i] for i in ids],'winner':winner,'external_value_milli':ext,'ht_missed_fraction':est,'ht_group_fraction':est_groups}
                row={'seed':seed,'world':world,'replica':j,'cheap':s.tolist(),'oracle_precise':p.tolist(),'oracle_external':a.tolist(),'truth_missed_fraction':truth,'truth_group_fraction':truth_groups,'arms':arms}
                rows.append(row);group.append(row)
            def arm_stats(arm):
                records=[r['arms'][arm] for r in group]
                return {'external_mean':float(np.mean([x['external_value_milli']/1000 for x in records])),'cash_fraction':float(np.mean([x['winner']<0 for x in records])),'ht_error':None if arm=='top4' else paired([r['arms'][arm]['ht_missed_fraction']-r['truth_missed_fraction'] for r in group]),'group_ht_error':None if arm=='top4' else [paired([r['arms'][arm]['ht_group_fraction'][g]-r['truth_group_fraction'][g] for r in group]) for g in (0,1)]}
            delta=paired([(r['arms']['audit1']['external_value_milli']-r['arms']['top4']['external_value_milli'])/1000 for r in group])
            e=arm_stats('audit1')['ht_error'];lo,hi=e['ci95_normal_approx'];dlo,dhi=delta['ci95_normal_approx']
            summary[str(seed)][world]={'truth_missed_fraction_mean':float(np.mean([r['truth_missed_fraction'] for r in group])),'arms':{arm:arm_stats(arm) for arm in ARMS},'audit_minus_top_external':delta,'diagnostic_interval_zero_and_halfwidth_le_005':lo<=0<=hi and e['halfwidth']<=.05,'external_practical_cost_status':'NO_LARGE_COST_OBSERVED' if dlo>=-.02 else 'LARGE_COST_OBSERVED' if dhi<-.02 else 'UNRESOLVED'}
    return {'status':'SCOPED_SYNTHETIC_RANDOM_AUDIT_BUDGET','seeds':list(SEEDS),'replicas_per_seed_world':REPS,'summary':summary,'replicas':rows,'counters':{'total_panels':len(rows),'shared_generated_candidate_rows':len(rows)*N,'cheap_score_slots_each_arm':len(rows)*N,'precise_observations_each_arm':len(rows)*K,'external_slots_each_arm_including_cash':len(rows),'arms':3},'limits':['finite constructed candidate distribution, no market or financial performance','oracle is offline diagnostic only; all selectors see same cheap array and only their four observed precise values','TOP4 has zero inclusion probabilities off list, HT unknown; audit1 uniform 1/21 outside top3; random4 pi=1/6','one audit cannot estimate within-panel finite population variance, use independent panel approximate intervals; separate seeds/worlds descriptive, not a new gate','count budgets equal, CPU resources not asserted equal'], 'real_market_data':False,'real_orders':0,'esa_granted':False,'no_frozen_oos_read':True}

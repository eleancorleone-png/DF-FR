"""URA X05 incremental synthetic inference experiment; not a strategy experiment.
Focus: clustered candidate tests and repeated inspection of common time blocks.
Fixed-endpoint correction vs unadjusted-in-time repeated Holm, and a valid
bounded conditional e-process in its applicable independent-block world only.
No market data, no strategy search, no orders or OOS.
"""
import json,math,time,resource,sys
import numpy as np
from scipy.special import ndtr
N=2000;K=20;T=80;LOOKS=(20,40,60,80);ALPHA=.05;RHO_X=.5;RHO_T=.8;LAMBDA=.5;MEAN=.4;SEED=2026122705

def holm(p):
    order=np.argsort(p,axis=1,kind='stable');v=np.take_along_axis(p,order,axis=1)
    pass_prefix=np.logical_and.accumulate(v <= ALPHA/(K-np.arange(K))[None,:],axis=1)
    out=np.zeros_like(pass_prefix);np.put_along_axis(out,order,pass_prefix,axis=1);return out

def by(p):
    order=np.argsort(p,axis=1,kind='stable');v=np.take_along_axis(p,order,axis=1)
    threshold=ALPHA*np.arange(1,K+1)/(K*sum(1/j for j in range(1,K+1)))
    cutoff=np.max(np.where(v<=threshold[None,:],np.arange(1,K+1)[None,:],0),axis=1)
    flags=np.arange(1,K+1)[None,:]<=cutoff[:,None];out=np.zeros_like(flags);np.put_along_axis(out,order,flags,axis=1);return out

def exact_binomial_tail(n):
    return np.array([sum(math.comb(n,j) for j in range(k,n+1))/2**n for k in range(n+1)])

def generate(kind,injected,rng):
    if kind=='bounded_independent_blocks':
        # All null coordinates retain exactly fair marginals. Independent fresh
        # global randomness at each time step; cross-expert dependence from shared U.
        common=rng.random((N,1,T));own=rng.random((N,K,T));use_common=rng.random((N,K,T))<math.sqrt(RHO_X)
        u=np.where(use_common,common,own);p=np.full((1,K,1),.5)
        if injected:p[:,0,:]=(1+MEAN)/2
        return (u<p).astype(np.int8)*2-1
    e=math.sqrt(RHO_X)*rng.normal(size=(N,1,T))+math.sqrt(1-RHO_X)*rng.normal(size=(N,K,T))
    x=np.empty_like(e);x[:,:,0]=e[:,:,0]
    for t in range(1,T):x[:,:,t]=RHO_T*x[:,:,t-1]+math.sqrt(1-RHO_T**2)*e[:,:,t]
    if injected:x[:,0,:]+=MEAN
    return x

def pvalue(kind,x,n):
    if kind=='bounded_independent_blocks':return exact_binomial_tail(n)[np.sum(x[:,:,:n]>0,axis=2)]
    variance=n+2*sum((n-j)*RHO_T**j for j in range(1,n))
    return ndtr(-np.sum(x[:,:,:n],axis=2)/math.sqrt(variance))

def outcome(flags,injected):
    null=flags[:,1:] if injected else flags
    false_any=np.any(null,axis=1);power=flags[:,0] if injected else None
    fdr=np.sum(null,axis=1)/np.maximum(1,np.sum(flags,axis=1))
    return false_any,power,fdr

def paired(values):
    v=np.asarray(values,dtype=float);m=float(v.mean());se=float(v.std(ddof=1)/math.sqrt(len(v)))
    return {'mean':m,'ci95_normal_approx':[m-1.96*se,m+1.96*se],'independent_replicas':len(v)}

def main():
    start=time.perf_counter();out=[];seeds=np.random.SeedSequence(SEED).spawn(4);j=0
    for kind in ('bounded_independent_blocks','gaussian_ar1_pressure'):
        for injected in (False,True):
            begin=time.perf_counter();x=generate(kind,injected,np.random.default_rng(seeds[j]));j+=1
            ps=[pvalue(kind,x,n) for n in LOOKS];final=holm(ps[-1]);repeat=np.logical_or.reduce([holm(p) for p in ps]);methods={'fixed_endpoint_holm':final,'repeated_holm_no_time_adjustment':repeat,'fixed_endpoint_by':by(ps[-1])}
            if kind=='bounded_independent_blocks':
                log_wealth=np.cumsum(np.log1p(LAMBDA*x),axis=2);methods['conditional_e_process']=np.max(log_wealth,axis=2)>=math.log(K/ALPHA)
            stats={};vectors={}
            for name,flags in methods.items():
                f,p,d=outcome(flags,injected);vectors[name]=(f,p)
                stats[name]={'false_any_true_null':paired(f),'injected_power':None if p is None else paired(p),'mean_false_discovery_proportion':paired(d),'total_rejections':int(flags.sum())}
            base=vectors['repeated_holm_no_time_adjustment'];comparisons={}
            for name in ('fixed_endpoint_holm','conditional_e_process'):
                if name not in vectors:continue
                v=vectors[name];error=paired(base[0].astype(float)-v[0].astype(float));loss=None if not injected else paired(base[1].astype(float)-v[1].astype(float))
                comparisons[name]={'false_any_reduction_vs_repeated':error,'power_loss_vs_repeated':loss,
                    'scoped_joint_disposition':('SUPPORTED' if error['ci95_normal_approx'][0]>0 and loss and loss['ci95_normal_approx'][1]<=.10 else 'UNRESOLVED_OR_TRADEOFF' if injected else 'ERROR_SIDE_ONLY')}
            # across-look selected family flags counted from identical global data; no independent re-use of looks
            out.append({'world':kind,'injected':injected,'replicas':N,'methods':stats,'comparisons':comparisons,'sequential_applicability':'APPLICABLE_BY_DGP' if kind=='bounded_independent_blocks' else 'REFUSED_CONDITIONAL_NULL_NOT_ASSUMED','seconds':time.perf_counter()-begin})
    result={'schema':'DF_FR_URA_X05_INCREMENTAL_SYNTHETIC','parameters':{'seed':SEED,'replicas_per_world':N,'K':K,'T':T,'looks':LOOKS,'alpha':ALPHA,'cross_correlation':RHO_X,'ar1':RHO_T,'e_lambda':LAMBDA,'injected_mean':MEAN,'power_loss_tolerance':.10},'results':out,'conditional_eprocess_counterexample':{'dependent_X1_equals_X2_fair_pm1_lambda':.5,'mean_product':1.25,'scope':'analytic, not independent simulation evidence'},'real_market_data':False,'real_orders':0,'new_strategy_search':False,'oos_access':False,'seconds':time.perf_counter()-start,'peak_rss_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}
    print(json.dumps(result,sort_keys=True,indent=2,allow_nan=False))
if __name__=='__main__':main()

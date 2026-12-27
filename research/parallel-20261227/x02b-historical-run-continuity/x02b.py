"""X02b fixed historical observation-run description, protocol 0cc5ebeb...
Usage: python -B x02b.py <archive> <pinned X01a loader> <prior X02a directory>.
Only modified Binance Vision descriptive aggregates; CC BY-NC-SA 4.0.
"""
import hashlib,importlib.util,json,sys
from pathlib import Path
import numpy as np
LO=1767225600000;FEB=1769904000000;MAR=1772323200000;HI=1775001600000
M=60000;H=3600000;N=129600
ARCHIVE='55fbdfd727db75861681a9a6bb6ed72c818651fd28c02f89faa6c8a3fe702acf'
LOADER='45bfcaabc61294373a21dd83666d79edf73899d40c5f3c25d0942381a9113723'
PREV={'freeze.json':'f467a6251fbd80b51ff7f7836ad7e2cbccec87c5bc07063c5c62d83fcdfd1425','summarize.py':'39677fd9eea5d774e39d64263bdd525817c07dd8f77c42f4c604d83bb5db23c1','execute.py':'d18d45617194db134b884918bdb22c27812804f2062ea3b5492b877f4e5478b7'}
def need(ok,why):
    if not ok:raise ValueError(why)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def ratio(a,b):return a/b if b else None
def lag_counts(tags,idx,d):
    now=tags[idx];past=tags[idx-d];continuity=np.logical_and.reduce([tags[idx-j] for j in range(d+1)])
    S=int(continuity.sum())
    B=int((now&past&~continuity).sum())
    missed=int((now&~past).sum())
    F=int((~now&past).sum())
    normal=int((~now&~past).sum())
    high=int(now.sum());n=len(idx)
    need(S+B+missed==high and S+B+missed+F+normal==n,'COUNTS')
    # independently reconstruct the partition using a scalar per-hour loop
    counts=dict.fromkeys(('S','B','M','F','N'),0)
    for i in idx:
        if tags[i]:
            k='S' if all(tags[i-d:i+1]) else ('B' if tags[i-d] else 'M')
        else:k='F' if tags[i-d] else 'N'
        counts[k]+=1
    need(counts==dict(S=S,B=B,M=missed,F=F,N=normal),'INDEPENDENT_COUNTS')
    return {'n':n,'high':high,'S':S,'B':B,'M':missed,'F':F,'N':normal,'C':ratio(S,high),'lag_high_agreement':ratio(S+B,high),'lag_high_count':S+B+F}
def grouped(tags,idx):
    a,b=lag_counts(tags,idx,1),lag_counts(tags,idx,3)
    need(b['S']<=a['S'],'CONTINUITY_MONOTONIC')
    delta=None if a['C'] is None else b['C']-a['C']
    return {'lag_1':a,'lag_3':b,'delta_C3_minus_C1':delta,'decline_ge_10pp':None if delta is None else -delta>=.10}
def runs(tags,idx):
    lo=int(idx[0]);hi=int(idx[-1])+1
    need(np.array_equal(idx,np.arange(lo,hi)),'RUN_SCOPE')
    bins={'length_1':0,'length_2_to_3':0,'length_4plus':0}
    classes={'complete':0,'left_only':0,'right_only':0,'both':0}
    hours=dict.fromkeys(classes,0);covered=0;i=lo
    while i<hi:
        if not tags[i]:i+=1;continue
        start=i
        while i<hi and tags[i]:i+=1
        length=i-start
        left=(start==lo and bool(tags[lo-1]))
        right=(i==hi)
        key='both' if left and right else ('left_only' if left else ('right_only' if right else 'complete'))
        classes[key]+=1;hours[key]+=length;covered+=length
        if key=='complete':
            k='length_1' if length==1 else ('length_2_to_3' if length<=3 else 'length_4plus')
            bins[k]+=1
    n=sum(classes.values())
    need(covered==int(tags[idx].sum())==sum(hours.values()),'RUN_HOURS')
    need(sum(bins.values())==classes['complete'],'COMPLETE_BINS')
    # Transition-based count independent of scan.
    need(n==int(tags[lo])+int((~tags[lo:hi-1]&tags[lo+1:hi]).sum()),'RUN_COUNT')
    return {'high_hours':covered,'high_runs':n,'status_counts_exclusive':classes,'high_hours_by_run_status':hours,'left_censored_total':classes['left_only']+classes['both'],'right_censored_total':classes['right_only']+classes['both'],'complete_lengths':bins,'complete_unavailable_lag_1_count':bins['length_1'],'complete_unavailable_lag_3_count':bins['length_1']+bins['length_2_to_3'],'complete_unavailable_lag_1_fraction':ratio(bins['length_1'],classes['complete']),'complete_unavailable_lag_3_fraction':ratio(bins['length_1']+bins['length_2_to_3'],classes['complete'])}
def summarize(times,panel):
    need(np.__version__=='2.3.5','NUMPY_PIN')
    need(np.array_equal(times,np.arange(LO,HI,M,dtype=np.int64)),'TIME_SCOPE')
    ends=times.reshape(-1,60)[:,-1]+M
    need(np.array_equal(ends,np.arange(LO+H,HI+H,H,dtype=np.int64)),'HOUR_SCOPE')
    def proxy(kind):
        p=panel[kind];need(len(p)==N and np.isfinite(p).all(),'PRICE_SCOPE')
        r=np.empty(N);r[0]=np.nan;r[1:]=np.diff(p)
        # Same frozen X02a formula. Final Apr1 label not constructed.
        a=10000*np.sqrt(np.sum(r.reshape(-1,60)[:-1]**2,axis=1))
        need(np.isnan(a[0]) and np.isfinite(a[1:]).all(),'PROXY_SCOPE')
        return a
    trade=proxy('klines');mark=proxy('markPriceKlines');ends=ends[:-1]
    cal=np.flatnonzero((ends<FEB)&np.isfinite(trade))
    need(len(cal)==742 and ends[cal[-1]]==FEB-H,'CALIBRATION_SCOPE')
    threshold=np.quantile(trade[cal],.75,method='linear')
    need(np.isfinite(threshold) and threshold>0,'ZERO_THRESHOLD')
    spans={'2026-02':np.flatnonzero((ends>=FEB)&(ends<MAR)),'2026-03':np.flatnonzero((ends>=MAR)&(ends<HI)),'combined':np.flatnonzero((ends>=FEB)&(ends<HI))}
    need([len(spans[k]) for k in spans]==[672,744,1416] and spans['combined'][0]>=4,'MONTH_SCOPE')
    out={}
    for name,vector in [('trade',trade),('mark',mark)]:
        tags=vector>=threshold
        # The first incomplete label is never queried.
        for idx in spans.values():need(np.isfinite(vector[idx-3]).all(),'LAG_SCOPE')
        groups={k:grouped(tags,idx) for k,idx in spans.items()}
        for d in (1,3):
            for k in ('n','high','S','B','M','F','N','lag_high_count'):
                label='lag_'+str(d)
                need(groups['combined'][label][k]==groups['2026-02'][label][k]+groups['2026-03'][label][k],'MONTH_PARTITION')
        out[name]={'groups':groups,'combined_runs':runs(tags,spans['combined'])}
    return {'status':'SCOPED_EXPOSED_HISTORICAL_RUN_CONTINUITY','protocol_commit':'0cc5ebeb0ac89cd2e7af529735d5321be18b6bad','protocol_blob':'67d175aab60388f1c8b0a7c8ceb3fca2a35bbf31','source':'Source: Binance Vision, https://data.binance.vision/; modified descriptive aggregates, CC BY-NC-SA 4.0','calibration_hours':742,'views':out,'actual_availability':'UNKNOWN','prior_exposure':'YES','raw_rows_public':0,'threshold_public':False,'new_market_requests':0,'model_training':False,'model_fitting':False,'strategy_generation':False,'real_orders':0,'esa_granted':False,'no_frozen_oos_read':True,'limits':['same nominal historical market, two dependent price views; no independent sample','lag is hypothetical, not observed publication, availability or execution latency','thresholded realized-volatility proxy is not latent market truth or strategy applicability','only aggregate descriptive measures, no forecasts, trading or causal inference','right-end Apr1 label not constructed; previous-Jan history only resolves left boundary']}
def run(archive,loader,prior):
    need(sha(loader)==LOADER and all(sha(prior/f)==pin for f,pin in PREV.items()),'SOURCE_PIN')
    need(np.__version__=='2.3.5','NUMPY')
    spec=importlib.util.spec_from_file_location('pinned_x01a_loader',loader)
    old=importlib.util.module_from_spec(spec);spec.loader.exec_module(old)
    need(old.OUTER==ARCHIVE and old.LO==LO and old.HI==HI,'LOADER_SCOPE')
    times,panel,source=old.load(archive)
    need(len(source)==6,'SIX_MEMBERS')
    r=summarize(times,panel)
    r.update({'archive_sha256':ARCHIVE,'loader_sha256':LOADER,'prior_sha256':PREV,'source_members_count':len(source)})
    return r
if __name__=='__main__':
    try:
        need(len(sys.argv)==4,'ARGS')
        print(json.dumps(run(*(Path(a) for a in sys.argv[1:])),sort_keys=True,indent=2,allow_nan=False))
    except Exception as ex:
        print(json.dumps({'status':'REFUSED','error_type':type(ex).__name__}));sys.exit(2)

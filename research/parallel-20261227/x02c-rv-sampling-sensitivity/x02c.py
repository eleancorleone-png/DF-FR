"""X02c fixed sampling-sensitivity description, preregistered 261531b...
Usage: python -B x02c.py <archive> <pinned X01a loader> <prior X02a directory>.
Modified Binance Vision aggregates only; CC BY-NC-SA 4.0.
"""
import hashlib,importlib.util,json,sys,math
from pathlib import Path
import numpy as np
LO=1767225600000;FEB=1769904000000;MAR=1772323200000;HI=1775001600000
M=60000;H=3600000;N=129600
ARCHIVE='55fbdfd727db75861681a9a6bb6ed72c818651fd28c02f89faa6c8a3fe702acf'
LOADER='45bfcaabc61294373a21dd83666d79edf73899d40c5f3c25d0942381a9113723'
PREV={'freeze.json':'f467a6251fbd80b51ff7f7836ad7e2cbccec87c5bc07063c5c62d83fcdfd1425','summarize.py':'39677fd9eea5d774e39d64263bdd525817c07dd8f77c42f4c604d83bb5db23c1','execute.py':'d18d45617194db134b884918bdb22c27812804f2062ea3b5492b877f4e5478b7'}
RTOL=1e-10;ATOL=1e-18
def need(ok,why):
    if not ok:raise ValueError(why)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def close(a,b):return math.isclose(a,b,rel_tol=RTOL,abs_tol=ATOL)
def ratio(a,b):return a/b if b else None
def group(p,idx):
    # Each i identifies a nominal ending hour t. Return j uses close j and j-1.
    r=np.diff(p,prepend=np.nan).reshape(-1,60)[idx]
    need(r.shape==(len(idx),60) and np.isfinite(r).all(),'COMPLETE_HOURS')
    v={k:np.sum(np.sum(r.reshape(len(idx),60//k,k),axis=2)**2,axis=1) for k in (1,5,15)}
    need(all(np.isfinite(x).all() and (x>=0).all() for x in v.values()),'RV_FINITE')
    arrays={k:[] for k in (1,5,15)};resid={5:0.,15:0.};numchecks=0
    relation={'above':0,'equal':0,'below':0}
    for row,i in enumerate(idx):
        i=int(i);first=60*i
        # Independently reconstruct same endpoints from log-close values, then math.fsum.
        ret=[float(p[j])-float(p[j-1]) for j in range(first,first+60)]
        need(len(ret)==60 and all(math.isfinite(z) for z in ret),'SCALAR_SCOPE')
        base=math.fsum(z*z for z in ret)
        need(close(base,float(v[1][row])),'INDEPENDENT_RV1')
        arrays[1].append(base);numchecks+=1
        for k in (5,15):
            blocks=[ret[j:j+k] for j in range(0,60,k)]
            alt=math.fsum(math.fsum(b)**2 for b in blocks)
            # Check block endpoint identity separately, not a phase-offset estimate.
            endpoint=math.fsum((float(p[first+j+k-1])-float(p[first+j-1]))**2 for j in range(0,60,k))
            need(close(alt,endpoint) and close(alt,float(v[k][row])),'INDEPENDENT_RV_K')
            cross=2*math.fsum(a*b for block in blocks for ii,a in enumerate(block) for b in block[ii+1:])
            err=abs(alt-base-cross)
            need(err<=ATOL+RTOL*max(base,alt,abs(cross)),'CROSS_TERM_IDENTITY')
            resid[k]=max(resid[k],err);arrays[k].append(alt);numchecks+=3
        z=arrays[5][-1]
        relation['equal' if close(z,base) else ('above' if z>base else 'below')]+=1
    need(sum(relation.values())==len(idx),'RELATION_COUNTS')
    totals={k:float(v[k].sum()) for k in (1,5,15)}
    for k in (1,5,15):
        need(close(totals[k],math.fsum(arrays[k])),'INDEPENDENT_TOTAL');numchecks+=1
    r5=ratio(totals[5],totals[1]);r15=ratio(totals[15],totals[1])
    return {'n':len(idx),'missing_hours':0,'zero_rv1_hours':int((v[1]==0).sum()),'total_rv':{str(k):totals[k] for k in (1,5,15)},'ratio_R5':r5,'material_abs_R5_minus_1_ge_0_10':None if r5 is None else abs(r5-1)>=.10,'ratio_R15_secondary':r15,'hourly_RV5_vs_RV1':relation,'max_cross_term_identity_residual':{str(k):resid[k] for k in (5,15)},'arithmetic_checks':numchecks}
def summarize(times,panel):
    need(np.__version__=='2.3.5','NUMPY')
    need(np.array_equal(times,np.arange(LO,HI,M,dtype=np.int64)),'TIME_SCOPE')
    ends=times.reshape(-1,60)[:,-1]+M
    need(np.array_equal(ends,np.arange(LO+H,HI+H,H,dtype=np.int64)),'HOUR_SCOPE')
    spans={'2026-02':np.flatnonzero((ends>=FEB)&(ends<MAR)),'2026-03':np.flatnonzero((ends>=MAR)&(ends<HI))}
    need([len(spans[k]) for k in spans]==[672,744] and spans['2026-02'][0]>=1,'MONTH_SCOPE')
    out={}
    for month,idx in spans.items():
        g={}
        for view,kind in [('trade','klines'),('mark','markPriceKlines')]:
            p=panel[kind];need(len(p)==N and np.isfinite(p).all(),'PRICE_SCOPE')
            g[view]=group(p,idx)
        x,y=g['trade']['ratio_R5'],g['mark']['ratio_R5']
        g['trade_minus_mark_R5']=None if x is None or y is None else x-y
        out[month]=g
    return {'status':'SCOPED_EXPOSED_HISTORICAL_RV_SAMPLING_DESCRIPTION','protocol_commit':'261531b8e03186ca779c0741ea734aeb1d6fc19e','protocol_blob':'a9099180998244f71979c87e55c12b11eee19d30','source':'Source: Binance Vision, https://data.binance.vision/; modified descriptive aggregates CC BY-NC-SA 4.0','numeric_equality':{'rel_tol':RTOL,'abs_tol':ATOL,'identity_bound':'abs residual <= abs_tol + rel_tol*max(RV1,RVk,abs(cross-term))'},'months':out,'prior_exposure':'YES','first_availability':'UNKNOWN','original_vintage':'UNKNOWN','raw_rows_public':0,'new_market_requests':0,'model_training':False,'model_fitting':False,'strategy_generation':False,'real_orders':0,'esa_granted':False,'no_frozen_oos_read':True,'limits':['same market and time with dependent price views, no independent OOS','finite-path dependence, smoothing and price formation may affect differences; no causal identification of noise','sampling sensitivity is not an estimate of true volatility or economic value; no prediction, inference, strategy or qualification']}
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
        print(json.dumps({'status':'HOLD','error_type':type(ex).__name__}));sys.exit(2)

"""PFR06 isolated synthetic causal allocation mechanism probe; no feed or real order path."""
import hashlib,json,math,random,statistics as st,sys
from pathlib import Path
from faber_reused import step
ROOT=Path(__file__).resolve().parent
P=json.loads((ROOT/'protocol.json').read_text())
ARM=P['arms']; SC=P['scenarios']; CAP=P['cap_per_group']; DEN=P['grid_denominator']; CASH=(0.,0.,1.)
# These three views are declarations of EXACT SAME contract/target semantics for A1/A2;
# unrelated or merely correlated products must never be netted through this adapter.
IDENTITIES={'A1':('A','ARTIFICIAL.A.CASH_BENCHMARK','long_unit_v1'),
 'A2':('A','ARTIFICIAL.A.CASH_BENCHMARK','long_unit_v1'),
 'B1':('B','ARTIFICIAL.B.CASH_BENCHMARK','long_unit_v1')}
def groups(identity_map):
    if type(identity_map) is not dict or not identity_map: raise ValueError('empty manifest')
    found={}
    for label,v in identity_map.items():
        if label not in IDENTITIES or type(v) is not tuple or v!=IDENTITIES[label]:
            raise ValueError('unverified identity')
        k=v[0]
        if k in found and found[k]!=v[1:]: raise ValueError('nonfungible product')
        found[k]=v[1:]
    if set(found)!= {'A','B'}: raise ValueError('incomplete exposure groups')
    return tuple(sorted(found))
def finite_weights(w):
    return len(w)==3 and all(type(x) in (int,float) and math.isfinite(x) and x>=-1e-12 for x in w) and abs(sum(w)-1)<1e-12
def feas(w):
    return finite_weights(w) and max(w[:2])<=CAP+1e-12
GRID=tuple((i/DEN,j/DEN,1-(i+j)/DEN) for i in range(7) for j in range(7)
           if i+j<=DEN and i/DEN<=CAP and j/DEN<=CAP)
assert all(feas(w) for w in GRID) and CASH in GRID
def make_data(scenario,seed,n,phase):
    """Return [(visible state, (A,B,cash) future block total simple return)]; phases disjoint RNG."""
    rng=random.Random(seed); states=[i%2 for i in range(n)]; rng.shuffle(states)
    sigma=P['innovation_sigma']; rho=P['correlation_shift'] if phase=='test' and scenario=='correlation_shift' else P['correlation_dev']
    ans=[]; unmatched={}
    for k in states:
        if scenario=='null_exact' and phase=='dev':
            # *Designed* exact zero mean conditional sample: paired +/- block returns,
            # distinct from stochastic null and not evidence of Type-I control.
            if k in unmatched:
                rr=tuple(-x for x in unmatched.pop(k)); ans.append((k,(*rr,0.))); continue
            z0=rng.gauss(0,1); z1=rng.gauss(0,1); rr=(sigma*math.sqrt(8)*z0,sigma*math.sqrt(8)*(rho*z0+math.sqrt(1-rho*rho)*z1))
            unmatched[k]=rr; ans.append((k,(*rr,0.))); continue
        ma=[0.,0.]
        if scenario not in ('null','null_exact'):
            best=1-k if phase=='test' and scenario=='semantic_reversal' else k
            ma=[P['other_per_period']]*2;ma[best]=P['edge_per_period']
        growth=[1.,1.]
        for _ in range(P['block_periods']):
            z0=rng.gauss(0,1);z1=rng.gauss(0,1)
            growth[0]*=1+ma[0]+sigma*z0
            growth[1]*=1+ma[1]+sigma*(rho*z0+math.sqrt(1-rho*rho)*z1)
        ans.append((k,(growth[0]-1,growth[1]-1,0.)))
    assert not unmatched and all(min(r)>-1 for _,r in ans)
    return tuple(ans)
def fit(rows):
    if len(rows)!=P['dev_blocks']: raise ValueError('development row count')
    ans={}
    for k in (0,1):
        a=[r[0] for s,r in rows if s==k]
        b=[r[1] for s,r in rows if s==k]
        n=len(a);assert n==len(b)>=30
        mu=(st.mean(a),st.mean(b)); var=(st.variance(a),st.variance(b))
        cov=sum((x-mu[0])*(y-mu[1]) for x,y in zip(a,b))/(n-1)
        # Shrink off diagonal then use the max against perfect positively correlated
        # two-asset covariance with same estimated marginal variances.
        ans[k]=(mu,var,cov*(1-P['shrinkage']),n)
    return ans
def score(w,prev,f,c):
    mu,var,cov,n=f
    lower=sum(w[i]*(mu[i]-P['lower_mean_z']*math.sqrt(var[i]/n)) for i in (0,1))
    shrink=w[0]**2*var[0]+w[1]**2*var[1]+2*w[0]*w[1]*cov
    stress=(w[0]*math.sqrt(var[0])+w[1]*math.sqrt(var[1]))**2
    # Score estimates conservative one-block utility. Exit reserve is a planning
    # penalty only; actual fees are debited only for changed weights via step().
    return lower-P['variance_aversion']*max(stress,shrink)-c*sum(abs(a-b) for a,b in zip(w,prev))-2*c*sum(w[:2])
def decide(arm,prev,state,fitted,single,c,manifest=IDENTITIES):
    groups(manifest)
    if arm=='CASH': return CASH
    if arm=='EQUAL_GROUP_STATIC':return (.5,.5,0.)
    if arm=='EQUAL_LABEL_STATIC':
        n=len(manifest);a=sum(v[0]=='A' for v in manifest.values())/n
        b=sum(v[0]=='B' for v in manifest.values())/n
        # clipping leaves residual cash rather than violating shared-group cap.
        a,b=min(a,CAP),min(b,CAP)
        return (a,b,1-a-b)
    if arm=='SINGLE_DEV':return (CAP,0.,1-CAP) if single==0 else (0.,CAP,1-CAP)
    if arm!='ROBUST_GROUP': raise ValueError('unknown arm')
    options=GRID+((tuple(prev),) if feas(prev) else ())
    # deterministic ties favor lower total risky exposure, then lower A.
    return max(options,key=lambda w:(score(w,prev,fitted[state],c),-sum(w[:2]),-w[0]))
def settle(w,prev,r,c):
    if not feas(w) or not finite_weights(prev) or len(r)!=3 or r[-1]!=0. or not all(math.isfinite(x) and x>-1 for x in r):
        raise ValueError('settle contract')
    net,t,drift=step(w,prev,r,c,False)
    # independent arithmetic readback (not a second ledger).
    gross=sum(wi*ri for wi,ri in zip(w,r));t0=sum(abs(a-b) for a,b in zip(w,prev))
    assert abs(t-t0)<1e-12 and abs((1-c*t0)*(1+gross)-1-net)<1e-12
    assert all(abs(a-b*(1+x)/(1+gross))<1e-12 for a,b,x in zip(drift,w,r))
    return net,t,tuple(drift),gross
def run(arm,dev,test,c,keep_trace=False):
    fitted=fit(dev)
    single=max(range(2),key=lambda i: (st.mean(r[i] for _,r in dev),-i))
    prev=CASH; wealth=1.; gross_wealth=1.;fees=turn=dd=0.;peak=1.;ncash=0;targets=[]
    for state,ret in test:
        # data intentionally passed to decision only as prior drift + known state + frozen dev fit.
        w=decide(arm,prev,state,fitted,single,c)
        assert feas(w); targets.append(w);ncash+=sum(w[:2])>1e-12
        net,t,prev,gross=settle(w,prev,ret,c)
        turn+=t;fees+=wealth*c*t;wealth*=1+net;gross_wealth*=1+gross
        peak=max(peak,wealth);dd=max(dd,1-wealth/peak)
    net,t,prev,gross=settle(CASH,prev,(0.,0.,0.),c)
    turn+=t;fees+=wealth*c*t;wealth*=1+net
    peak=max(peak,wealth);dd=max(dd,1-wealth/peak)
    out={'net':wealth-1,'gross_path_counterfactual_no_fee':gross_wealth-1,
      'fees_initial_capital_fraction':fees,'l1_turnover':turn,'block_close_max_dd':dd,
      'noncash_decisions':ncash,'count':len(test),'ending_cash':prev==(0.,0.,1.)}
    if keep_trace:out['targets']=targets
    return out
def checks():
    check_n=0
    def ck(b):
        nonlocal check_n
        assert b;check_n+=1
    ck(len(GRID)>20);ck(groups(IDENTITIES)==('A','B'));ck(groups({'A1':IDENTITIES['A1'],'B1':IDENTITIES['B1']})==('A','B'))
    try:groups({'A1':('A','OTHER_CONTRACT','long_unit_v1'),'B1':IDENTITIES['B1']})
    except ValueError:check_n+=1
    else:raise AssertionError('false alias accepted')
    dev=make_data('stable',P['train_seed_base'],P['dev_blocks'],'dev')
    te=make_data('stable',P['test_seed_base'],P['test_blocks'],'test')
    fit0=fit(dev); c=2e-4
    for state in (0,1):
        for p in GRID:
            ck(decide('ROBUST_GROUP',p,state,fit0,0,c)==decide('ROBUST_GROUP',p,state,fit0,0,c,{'A1':IDENTITIES['A1'],'B1':IDENTITIES['B1']}))
    ck(all(abs(x-y)<1e-12 for x,y in zip(decide('EQUAL_LABEL_STATIC',CASH,0,fit0,0,c),(2/3,1/3,0.))))
    ck(decide('EQUAL_LABEL_STATIC',CASH,0,fit0,0,c,{'A1':IDENTITIES['A1'],'B1':IDENTITIES['B1']})==(.5,.5,0.))
    # Change current outcome and entire future while preserving first open-state.
    tail=tuple((s,(-0.1,0.1,0.)) for s,_ in te)
    r0=run('ROBUST_GROUP',dev,te,c,True);r1=run('ROBUST_GROUP',dev,tail,c,True)
    ck(r0['targets'][0]==r1['targets'][0])
    for j in (1,10,32):
        t_aug=te[:j]+tail[j:]
        ck(run('ROBUST_GROUP',dev,t_aug,c,True)['targets'][:j+1]==r0['targets'][:j+1])
    for w in GRID:
        net,t,dr,g=settle(w,CASH,(.01,-.02,0.),c)
        ck(abs(t-2*sum(w[:2]))<1e-12)
        ck(abs(net-(1-c*t)*(1+g)+1)<1e-12)
        ck(abs(sum(dr)-1)<1e-12)
    for scen in SC:
        d=make_data(scen,101,P['dev_blocks'],'dev');t=make_data(scen,201,P['test_blocks'],'test')
        for cbp in P['costs_bp_l1_includes_cash']:
            for a in ARM:
                o=run(a,d,t,cbp/10000,True)
                ck(o['ending_cash']);ck(all(feas(x) for x in o['targets']))
                if a=='CASH' or (scen=='null_exact' and a=='ROBUST_GROUP'):
                    ck(o['net']==0 and o['noncash_decisions']==0 and o['fees_initial_capital_fraction']==0)
    return check_n
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    assert sha(ROOT/'faber_reused.py')=='77a0ca5cb7907df779dc5b89fef6d849c7af969ddb0171d44a89da98b8cf72f6'
    check_n=checks()
    outdir=Path(sys.argv[1]);outdir.mkdir(exist_ok=False)
    rows=[]
    for si,s in enumerate(SC):
        for rep in range(P['replicates']):
            ds=P['train_seed_base']+si*P['seed_stride']+rep;ts=P['test_seed_base']+si*P['seed_stride']+rep
            assert ds!=ts
            d=make_data(s,ds,P['dev_blocks'],'dev'); t=make_data(s,ts,P['test_blocks'],'test')
            for cbp in P['costs_bp_l1_includes_cash']:
                rr={a:run(a,d,t,cbp/10000) for a in ARM}
                rows.append({'scenario':s,'fee_bp_l1':cbp,'rep':rep,'train_seed':ds,'test_seed':ts,'arms':rr})
    summaries=[]
    for s in SC:
        for cbp in P['costs_bp_l1_includes_cash']:
            subset=[r['arms'] for r in rows if r['scenario']==s and r['fee_bp_l1']==cbp]
            m={}
            for a in ARM:
                values=[r[a] for r in subset]
                m[a]={k:st.mean(v[k] for v in values) for k in ('net','gross_path_counterfactual_no_fee','fees_initial_capital_fraction','l1_turnover','block_close_max_dd','noncash_decisions')}
                m[a]['net_median']=st.median(v['net'] for v in values)
                m[a]['net_positive_paths']=sum(v['net']>1e-12 for v in values)
                m[a]['worst_path_net']=min(v['net'] for v in values)
                m[a]['any_noncash_paths']=sum(v['noncash_decisions']>0 for v in values)
            contrasts={}
            for a in ARM[1:]:
                ds=[r['ROBUST_GROUP']['net']-r[a]['net'] for r in subset]
                contrasts[a]={'mean':st.mean(ds),'median':st.median(ds),'positive_paths':sum(x>0 for x in ds),'negative_paths':sum(x<0 for x in ds)}
            summaries.append({'scenario':s,'fee_bp_l1':cbp,'n_paired_paths':len(subset),'arms':m,'robust_group_minus':contrasts})
    def dump(p,x): p.write_text(json.dumps(x,sort_keys=True,indent=2,allow_nan=False)+'\n')
    dump(outdir/'raw.json',rows);dump(outdir/'summary.json',summaries)
    receipt={'classification':P['classification'],'assertions_passed':check_n,'scenario_cost_cells':len(summaries),'paired_path_cost_rows':len(rows),
     'arm_paths':len(rows)*len(ARM),'test_blocks_per_arm_path':P['test_blocks'],'protocol_sha256':sha(ROOT/'protocol.json'),'implementation_sha256':sha(Path(__file__)),
     'kernel_sha256':sha(ROOT/'faber_reused.py'),'raw_sha256':sha(outdir/'raw.json'),'summary_sha256':sha(outdir/'summary.json'),
     'real_data_reads':0,'market_requests':0,'real_execution':0,'real_orders':0,'production_deployment':False,
     'formal_qualification':'NOT_RUN','scope':'author synthetic test; independent cold review pending'}
    dump(outdir/'receipt.json',receipt)
    print(json.dumps(receipt,sort_keys=True))
if __name__=='__main__':main()

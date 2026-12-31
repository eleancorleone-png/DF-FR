# Fixed-decision retrospective sensitivity only; no access on import.
import hashlib, math, json, types, os, sys, stat
from pathlib import Path
HERE=Path(__file__).resolve().parent
ADAPTER=Path.home()/'df-fr-candidate-descriptive-20270101-r2/adapter.py'
ADAPTER_SHA='e034d7ef582713843667f2c399897317cc5f62976fd190941c3d52697aa41faf'
ARMS=('adaptive','fixed','static','random','cash')
# bps of actual risky notional, not sum including cash. A 10 bp rate is a
# fee-only public regular Spot reference, not evidence of attainable cost.
BPS=(0,10,25,50,100)
BASE=.0025
# Predeclared numerical boundary, not an economic threshold. Reconstructed
# compound arithmetic uses logs while native settlement multiplies binary64
# wealth. Preserve exact native semantics for A1; other cases near zero are
# numerically indeterminate, never silently positive or negative.
SIGN_ABS_TOL=2e-12
def direction(value, *, native=False):
    need(finite(value))
    if native:
        return 'POSITIVE' if value>0 else 'NEGATIVE' if value<0 else 'EXACT_NATIVE_ZERO'
    if abs(value)<=SIGN_ABS_TOL:return 'NUMERICAL_UNKNOWN'
    return 'POSITIVE' if value>0 else 'NEGATIVE'
def assign_native(row, prior_net, prior_dd=None):
    need(near(row['net_compounded'],prior_net))
    row['reconstructed_net_compounded']=row['net_compounded']
    row['net_compounded']=prior_net
    row['sign_authority']='ORIGINAL_NATIVE_A1'
    row['direction']=direction(prior_net,native=True)
    row['gross_minus_net_compounded']=row['gross_minus_net_compounded']+row['reconstructed_net_compounded']-prior_net
    if prior_dd is not None:
        need(near(row['max_period_end_drawdown'],prior_dd))
        row['reconstructed_max_period_end_drawdown']=row['max_period_end_drawdown']
        row['max_period_end_drawdown']=prior_dd

def need(v):
    if not v:raise ValueError('SCOPE_OR_PARITY_HOLD')
def near(x,y):return type(x) in (int,float) and type(y) in (int,float) and math.isfinite(x) and math.isfinite(y) and math.isclose(x,y,rel_tol=2e-10,abs_tol=2e-12)
def finite(x):return type(x) in (int,float) and math.isfinite(x)
def log_path(points,bps,step):
    # points=(settled origin, immutable target, movement, original net, original L1).
    # Binary risk/cash weights imply 1 risky leg per full switch, not 2 fills.
    previous=0.; logs={b:[] for b in bps}; gross=[]; turns=[];origins=[]
    for i,t,m,n,tr in points:
        need(type(i)is int and (not origins or i==origins[-1]+1))
        need(type(t) in (int,float,bool) and t in (0,1) and finite(m) and m>-1)
        t=float(t);previous=float(previous);turn=abs(t-previous)
        original_net,original_turn,drift=step([t,1-t],[previous,1-previous],[m,0.],BASE,first=False)
        need(near(original_net,n) and near(original_turn,2*turn) and (tr is None or near(tr,2*turn)) and near(drift[0],t))
        g=math.log1p(t*m);gross.append(g);turns.append(turn);origins.append(i)
        for b in bps:
            c=b/20000 # kernel coefficient = risky-notional rate / 2
            net,lt,w=step([t,1-t],[previous,1-previous],[m,0.],c,first=False)
            need(near(lt,turn*2) and near(w[0],t))
            direct=g+math.log1p(-b/10000*turn)
            need(near(math.log1p(net),direct))
            logs[b].append(direct)
        previous=t
    return origins,gross,turns,logs
def aggregate(gross,turns,logs):
    n=len(gross)
    if not n:return {'observations':0,'status':'NO_MATURE_FEEDBACK','sensitivity':{},'break_even_bps':None}
    switches=sum(turns);g=math.fsum(gross)
    out={}
    for b,vals in logs.items():
        cur=peak=0.;dd=0.
        for l in vals:
            cur+=l;peak=max(cur,peak);dd=min(dd,math.expm1(cur-peak))
        net=math.expm1(math.fsum(vals))
        out[str(b)]={'net_compounded':net,'max_period_end_drawdown':dd,'cost_log_drag':math.fsum(math.log1p(-b/10000*t) for t in turns),'gross_minus_net_compounded':math.expm1(g)-net,'direction':direction(net),'sign_authority':'RECONSTRUCTED_LOG_NUMERIC_INTERVAL'}
    # For binary risk/cash, notional switches are integer and the exact net
    # growth factor is exp(gross_log)*(1-rate)^switches.
    need(switches==int(switches))
    if not switches:status='COST_INVARIANT_NO_SWITCH';be=None
    elif abs(g)<=SIGN_ABS_TOL:status='GROSS_BREAK_EVEN_NUMERICAL_UNKNOWN';be=0. if g==0 else None
    elif g<0:status='NO_POSITIVE_BREAK_EVEN_RATE';be=None
    else:status='POSITIVE_RETROSPECTIVE_BREAK_EVEN';be=-10000*math.expm1(-g/switches)
    return {'observations':n,'risky_notional_turnover':switches,'model_risky_leg_switches':int(switches),'actual_trade_count':'UNKNOWN_NO_ACTUAL_ORDERS','original_l1_turnover':2*switches,'gross_compounded':math.expm1(g),'break_even_bps':be,'break_even_status':status,'sensitivity':out}
def arm_points(receipts, *, first_origin=50, decision_locks=191):
    need(type(first_origin)is int and first_origin>=1 and type(decision_locks)is int and decision_locks>=3)
    last_lock=first_origin+decision_locks-1
    need([i for i,_ in receipts]==list(range(first_origin,last_lock+1)))
    out={a:[] for a in ARMS}
    seen=[]
    for i,r in receipts:
        need(type(i)is int and type(r)is dict and r['record_index']==i)
        s=r['settlement']
        if s is None:continue
        origin=s['origin'];need(type(origin)is int and origin==i-2 and s['cost']==BASE and (not seen or origin==seen[-1]+1))
        seen.append(origin);p=s['paired'];need(p['all_paired'] is True and p['origin']==origin and set(p['arms'])==set(ARMS))
        move=s['movement']
        for a in ARMS:
            v=p['arms'][a];need(type(v)is dict and 'target' in v and 'turn' in v and 'net' in v)
            out[a].append((origin,v['target'],move,v['net'],v['turn']))
    need(seen==list(range(first_origin,last_lock-1)))
    return out
def evaluate_fixed(receipts,state,baseline,step, *, first_origin=50,decision_locks=191):
    # Reusable pure fixed-path arithmetic. Caller separately validates exact
    # source/terminal/causal/ledger proof and actual bounds before calling.
    need(type(first_origin)is int and first_origin>=1 and type(decision_locks)is int and decision_locks>=3)
    paired_intervals=decision_locks-2
    last_lock=first_origin+decision_locks-1;last_mature=last_lock-2
    need(baseline['status']=='DESCRIPTIVE_COMMON_PREFIX' and baseline['paired_intervals']==paired_intervals and baseline['pending_unscored']==2 and baseline['fee_reference_multiplier']==BASE)
    arms={}
    for a,rows in arm_points(receipts,first_origin=first_origin,decision_locks=decision_locks).items():
        i,g,t,l=log_path(rows,BPS,step);summary=aggregate(g,t,l)
        summary['risk_target_intervals']=sum(bool(x[1]) for x in rows);summary['cash_target_intervals']=len(rows)-summary['risk_target_intervals']
        prior=baseline['arms'][a];orig=summary['sensitivity']['50']
        need(prior['intervals']==len(i) and near(prior['net_compounded'],orig['net_compounded']) and near(prior['max_period_end_drawdown'],orig['max_period_end_drawdown']) and near(prior['turnover_l1_sum'],summary['original_l1_turnover']))
        assign_native(orig,prior['net_compounded'],prior['max_period_end_drawdown'])
        arms[a]=summary
    pop=state['population']; need(set(pop)==set(state['book']))
    ids=sorted(pop,key=lambda x:(pop[x]['origin'],x));alias={cid:f'C{k+1:02}' for k,cid in enumerate(ids)}
    # Reuse original candidate feedback and exact baseline summary. No new
    # strategy training, selection, signals, prices, network or evaluation window.
    by={cid:[] for cid in ids}
    for x in state['feedback']:
        cid=x['candidate_id'];need(cid in by and type(x['target']) is bool and type(x['origin'])is int and first_origin<=x['origin']<=last_mature)
        by[cid].append((x['origin'],x['target'],x['movement'],x['net'],None))
    saved={p['candidate_alias']:p for p in baseline['candidate_descriptive']['candidate_paths']}
    need(set(saved)==set(alias.values()))
    candidates=[];paths={};pairs=[]
    original_pairs={(p['child_alias'],p['parent_alias']):p for p in baseline['candidate_descriptive']['parent_child_pairs']}
    need(len(original_pairs)==len(baseline['candidate_descriptive']['parent_child_pairs']))
    for cid in ids:
        points=sorted(by[cid]);need(type(pop[cid]['origin'])is int and first_origin<=pop[cid]['origin']<=last_lock and (not points or points[0][0]==pop[cid]['origin']))
        i,g,t,l=log_path(points,BPS,step);a=alias[cid];s=aggregate(g,t,l);old=saved[a]
        s['risk_target_intervals']=sum(bool(x[1]) for x in points);s['cash_target_intervals']=len(points)-s['risk_target_intervals']
        need(len(i)==old['mature_feedback_count'])
        if i:
            need(near(old['as_run_lifetime_net_compounded'],s['sensitivity']['50']['net_compounded']))
            assign_native(s['sensitivity']['50'],old['as_run_lifetime_net_compounded'])
        else:need(old['as_run_lifetime_net_compounded'] is None)
        s.update(candidate_alias=a,path_status=old['path_status'],formal_qualification='NOT_EVALUATED')
        candidates.append(s);paths[cid]={b:dict(zip(i,ls)) for b,ls in l.items()}
    for cid in ids:
        parent=pop[cid]['parent']
        if parent is None:continue
        need(parent in paths)
        c,p=paths[cid],paths[parent];common=sorted(c[50].keys()&p[50].keys())
        z={'child_alias':alias[cid],'parent_alias':alias[parent],'matched_origins':len(common),'independent_improvement':'UNKNOWN','scope':'SAME_ORIGINS_DIFFERENT_INHERITED_BOOKS'}
        native_pair=original_pairs[(z['child_alias'],z['parent_alias'])]
        need(native_pair['matched_mature_origins']==len(common))
        if common:
            need(common==list(range(common[0],common[-1]+1)))
            z['net_difference']={str(b):math.expm1(math.fsum(c[b][i] for i in common))-math.expm1(math.fsum(p[b][i] for i in common)) for b in BPS}
            reconstructed=z['net_difference']['50'];old=native_pair['child_minus_parent_overlap_net']
            need(near(reconstructed,old))
            z['reconstructed_a1_net_difference']=reconstructed
            z['net_difference']['50']=old
            z['direction']={k:direction(v,native=(k=='50')) for k,v in z['net_difference'].items()}
        else:
            need(native_pair['child_minus_parent_overlap_net'] is None)
            z['net_difference']={};z['direction']={}
        pairs.append(z)
    need(len(pairs)==len(original_pairs))
    counts={}
    for b in BPS:
        full=[s for s in candidates if s['path_status']=='COMPLETE_MATURE_LIFETIME' and s['observations']]
        status=[s['sensitivity'][str(b)]['direction'] for s in full]
        npositive=status.count('POSITIVE');negative=status.count('NEGATIVE');zero=status.count('EXACT_NATIVE_ZERO');unknown=status.count('NUMERICAL_UNKNOWN')
        need(npositive+negative+zero+unknown==len(full))
        determinate=len(full)-unknown
        counts[str(b)]={'complete_mature_lifetimes':len(full),'determinate_count':determinate,'positive':npositive,'negative':negative,'exact_native_zero':zero,'numerical_unknown':unknown,'positive_fraction':npositive/len(full) if full else None,'positive_fraction_among_determinate':npositive/determinate if determinate else None}
        if b==50:need(npositive==baseline['candidate_descriptive']['known_positive_complete_mature_paths'])
    contrasts={}
    groups={}
    resilience={}
    for b in BPS:
        k=str(b)
        net=lambda a:arms[a]['sensitivity'][k]['net_compounded']
        contrasts[k]={a:{'net_minus_cash':net(a)-net('cash'),'net_minus_static':net(a)-net('static'),'direction_vs_cash':direction(net(a)-net('cash'),native=(b==50)),'direction_vs_static':direction(net(a)-net('static'),native=(b==50))} for a in ARMS}
        matches=[p['net_difference'][k] for p in pairs if p['matched_origins']]
        statuses=[p['direction'][k] for p in pairs if p['matched_origins']]
        pos=statuses.count('POSITIVE');neg=statuses.count('NEGATIVE');zero=statuses.count('EXACT_NATIVE_ZERO');unk=statuses.count('NUMERICAL_UNKNOWN')
        need(pos+neg+zero+unk==len(matches))
        groups[k]={'matched_parent_child_pairs':len(matches),'determinate_count':len(matches)-unk,'child_positive_increment':pos,'child_equal_increment':zero,'child_negative_increment':neg,'child_numerical_unknown':unk,'mean_child_minus_parent':math.fsum(matches)/len(matches) if matches else None,'independent_improvement':'UNKNOWN'}
    # Exactly count full lifetime candidates surviving increasing fixed rates,
    # without treating the unequal durations as interchangeable evidence.
    def loss(a,b):
        x=[(s['sensitivity'][a]['direction'],s['sensitivity'][b]['direction']) for s in full]
        return {'known_lost':sum(u=='POSITIVE' and v in ('NEGATIVE','EXACT_NATIVE_ZERO') for u,v in x),'numerical_unknown_endpoint_count':sum('NUMERICAL_UNKNOWN' in (u,v) for u,v in x)}
    resilience={'complete_mature_lifetimes':len(full),'gross_positive':counts['0']['positive'],'fee_only_positive':counts['10']['positive'],'original_cost_positive':counts['50']['positive'],'stress_positive':counts['100']['positive'],'gross_positive_lost_at_fee_only':loss('0','10'),'fee_only_positive_lost_at_original':loss('10','50'),'qualification':'NOT_EVALUATED'}
    # Closed form continuous cost scan; not a search over strategy parameters.
    # Formula per path is exact for binary holdings and fixed targets.
    case={'A0':{'bps':0,'status':'GROSS_DIAGNOSTIC'},'A1':{'bps':50,'status':'ORIGINAL_L1_MODEL'},'A2':{'bps':10,'status':'PUBLIC_REGULAR_SPOT_FEE_ONLY_ACCOUNT_UNKNOWN'},'A3':{'status':'UNKNOWN_NO_CAUSALLY_MATCHED_LEVEL1_DEPTH_OR_FILLS_IN_C01','rate_bps':None},'A4':{'bps':25,'status':'PREDECLARED_HYPOTHETICAL_ALL_IN_NOT_MEASURED'},'A5':{'bps':100,'status':'PREDECLARED_ADVERSE_STRESS_NOT_MEASURED'},'A6':{'status':'ANALYTIC_CONTINUOUS_BREAK_EVEN_PER_BINARY_FIXED_PATH','formula':'10000*(1-exp(-gross_log/switches))'}}
    return {'scope':'FIXED_DECISION_RETROSPECTIVE_SENSITIVITY_ONLY','formal_qualification':'NOT_EVALUATED','numeric_abs_tolerance':SIGN_ABS_TOL,'scenario_sign_rule':'A1_NATIVE_EXACT_SIGN; OTHER_SCENARIOS_NEAR_ZERO_NUMERICAL_UNKNOWN','actual_fill_cost':'UNKNOWN','actual_spread_slippage':'UNKNOWN','actual_account_fee':'UNKNOWN','prospective_inference':'UNKNOWN','paired_intervals':paired_intervals,'decision_locks':decision_locks,'bps_risky_notional_grid':BPS,'original_bps_risky_notional':50,'fee_only_reference_bps':10,'cases':case,'arms':arms,'cash_static_contrasts':contrasts,'candidate_paths':candidates,'positive_candidate_counts':counts,'parent_child_pairs':pairs,'parent_child_group':groups,'cost_resilience':resilience}
def load_adapter():
    raw=ADAPTER.read_bytes()
    need(not ADAPTER.is_symlink() and hashlib.sha256(raw).hexdigest()==ADAPTER_SHA)
    mod=types.ModuleType('_pfr02_pinned_c01_adapter');mod.__file__=str(ADAPTER)
    sys.path.insert(0,str(ADAPTER.parent));exec(compile(raw,str(ADAPTER),'exec'),mod.__dict__)
    return mod
def from_snapshot(q,baseline,step):
    need(q.in_transaction and q.execute('PRAGMA query_only').fetchone()==(1,))
    rows=[(i,json.loads(r)) for i,r in q.execute('SELECT i,receipt FROM commits ORDER BY i LIMIT 192')]
    need([i for i,_ in rows]==list(range(50,241)))
    state=json.loads(q.execute('SELECT state FROM commits WHERE i=240').fetchone()[0])
    return evaluate_fixed(rows,state,baseline,step)
def save_private(folder,report):
    need(folder==HERE and folder.is_dir() and not folder.is_symlink() and folder.stat().st_uid==os.getuid() and stat.S_IMODE(folder.stat().st_mode)==0o700)
    fd=os.open(folder/'cost-sensitivity.private.json',os.O_CREAT|os.O_EXCL|os.O_WRONLY|os.O_NOFOLLOW,0o600)
    with os.fdopen(fd,'wb') as f:f.write((json.dumps(report,sort_keys=True,allow_nan=False)+'\n').encode());f.flush();os.fsync(f.fileno())
    fd=os.open(folder,os.O_DIRECTORY|os.O_NOFOLLOW)
    try:os.fsync(fd)
    finally:os.close(fd)
def actual():
    # Private deterministic read only; root must separately approve exact
    # candidate and independently cold-review this adapter. No actual run on import.
    need(os.getuid()==1000 and HERE==Path.home()/'df-fr-pfr02-cost-sensitivity-20270101-synthetic-r2')
    a=load_adapter();original=a.evaluate
    def evaluate(q,rows,scope,epoch,marker,arm,fee,step):
        need(scope['evidence']=='REFERENCE_ONLY' and fee==BASE)
        base=original(q,rows,scope,epoch,marker,arm,fee,step)
        return from_snapshot(q,base,step)
    a.evaluate=evaluate
    a.save_private=lambda _,report: save_private(HERE,report)
    a.actual()
def main():
    # Fixed technical status only, even if a dependency accidentally prints.
    fd=os.dup(1);null=os.open(os.devnull,os.O_WRONLY);os.dup2(null,1);os.dup2(null,2);os.close(null)
    result={'status':'HOLD_PFR02_LOCAL_SENSITIVITY','actual_market_requests':0,'real_orders':0,'economic_values_output':0,'private_hashes_output':0,'raw_market_values_output':0}
    rc=1
    try:
        need(sys.argv[1:]==['--actual-c01-private-only'])
        actual();result.update(status='PASS_PFR02_PRIVATE_FIXED_DECISION_RETROSPECTIVE_ONLY',paired_intervals=189,cost_scenarios=5,formal_qualification='NOT_EVALUATED');rc=0
    except BaseException:pass
    with os.fdopen(fd,'w') as f:f.write(json.dumps(result,sort_keys=True)+'\n')
    return rc
if __name__=='__main__':sys.exit(main())

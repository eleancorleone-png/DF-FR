"""Pure prospective passive refused-risk diagnostic. Synthetic candidate only.
No IO, market requests, trading, source mutation, or actual gate changes.
Caller must furnish separately accepted fresh nonoverlapping source custody.
Private state/receipts never leave original host. No formal qualification.
"""
import copy, hashlib, json, math, statistics
from collections import Counter
VERSION='PFR02_C_PROSPECTIVE_REFUSED_V2'
POLICIES=('SUPPORT_LT3','CONTEXT_UNKNOWN','MEAN_SE_VETO','COST_VETO','NONPOSITIVE_RAW_MEAN')
ARMS=('original','cash')+POLICIES
def need(x):
    if not x: raise ValueError('PASSIVE_REFUSED_HOLD')
def dig(x): return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()
def finite(x):return type(x) in (int,float) and math.isfinite(x)
def near(x,y):return finite(x) and finite(y) and math.isclose(x,y,rel_tol=2e-10,abs_tol=2e-12)
def scope(*,cohort,source,session,boot,first_preheat_open_ms,prior_last_open_ms,locks,fee):
    need(all(type(x)is str and x for x in (cohort,source,session,boot)) and locks in (30,191) and type(locks)is int)
    need(type(first_preheat_open_ms)is int and type(prior_last_open_ms)is int and 0<=prior_last_open_ms<first_preheat_open_ms and first_preheat_open_ms%60000==prior_last_open_ms%60000==0)
    need(finite(fee) and 0<=fee<=.05)
    d={'schema':VERSION,'evidence':'SYNTHETIC_ONLY','cohort':cohort,'source':source,'session':session,'boot':boot,'first_preheat_open_ms':first_preheat_open_ms,'prior_last_open_ms':prior_last_open_ms,'locks':locks,'fee':fee,'policies':list(POLICIES),'actual_gate_changes':False,'formal_qualification':'NOT_EVALUATED'}
    return {**d,'scope_id':dig(d)}
def check_scope(d):
    need(d==scope(**{k:d[k] for k in ('cohort','source','session','boot','first_preheat_open_ms','prior_last_open_ms','locks','fee')}))
def classify(score,m,se,fee):
    need(all(finite(x) for x in (score,m,se,fee)) and se>=0 and fee<=0 and near(score,(1+fee)*(1+m-se)-1))
    if score>0:return 'POSITIVE_RANK'
    if m<=0:return 'NONPOSITIVE_RAW_MEAN'
    if m-se<=0:return 'MEAN_SE_VETO'
    if fee<0 and (1+m-se)-1>0:return 'COST_VETO'
    return 'NUMERICAL_BOUNDARY'
def initial(spec):
    check_scope(spec)
    return {'scope':copy.deepcopy(spec),'next':50,'pending':{},'books':{a:{'weight':0.,'wealth':1.,'turnover':0.,'count':0} for a in ARMS},'opportunity_counts':{a:0 for a in POLICIES},'plan_count':0,'matched_calendar_count':0,'candidate_reference_count':0,'risk_action_count':0,'private_reason_count':{},'status':'OPEN'}
def prepare(spec,prev,current,receipt,event,native):
    """Call after native.advance returns, before its durable commit. Only prior
    state history/calibration/route is used; current contains post-lock
    settlement and is NOT a source of mature feedback."""
    check_scope(spec)
    i=event['record_index'];need(type(i)is int and 50<=i<50+spec['locks'])
    need(event['source']==spec['source'] and event['session_id']==spec['session'] and event['open_ms']==spec['first_preheat_open_ms']+(i-1)*60000)
    need(native.COST==native.strategy.COST==spec['fee'] and native.strategy.MIN_SUPPORT==3)
    need(current['schema']=='MINUTE_AUTO_V1' and current['source']==spec['source'] and current['session']==spec['session'] and len(current['rows'])==i)
    need(current['rows'][0]['close_ms']-60000==spec['first_preheat_open_ms'] and current['rows'][-1]['available_ms']==event['received_mono_ns'])
    if prev is None:
        need(i==50);hist=[];w=[0.,1.];priority=[];recipe=0
    else:
        need(len(prev['rows'])==i-1 and current['rows'][:-1]==prev['rows'] and prev['source']==spec['source'] and prev['session']==spec['session'])
        hist=prev['feedback'];w=prev['route']['weights'];priority=prev['priority'];recipe=prev['recipe']
    need(w in ([0.,1.],[1.,0.]) and all(type(x['origin'])is int and 50<=x['origin']<=i-3 for x in hist))
    d=receipt['decision'];l=d['lock'];need(receipt['record_index']==i and l['origin']==i and l['source']==spec['source'] and l['session']==spec['session'] and l['source_receive_mono']==event['received_mono_ns'] and l['cost']==spec['fee'] and l['witness'] is None)
    need(l['id']==dig({k:v for k,v in l.items() if k!='id'}) and d['mature_feedback']==len(hist) and current['feedback'][:len(hist)]==hist)
    signals=l['candidates'];need(signals.keys()==current['population'].keys()==current['suitability'].keys())
    rs=[{k:v for k,v in x.items() if k!='event_ms'} for x in current['rows']]
    bank=native.bank_features(rs);snap=native.feature_snapshot(rs,bank,priority,recipe)
    need(current['snapshots'][str(i)]=={k:snap[k] for k in ('status','recipe','raw')} and d['state_status']==snap['status'] and d['features_used']==len(snap['selected']))
    rank={};causes={};details=[]
    for cid,signal in signals.items():
        need(signal is None or type(signal)is bool)
        need(native.r3.eval_series(current['population'][cid]['ast'],bank,native.entries,native.env)[-1] is signal)
        complete=True if prev is None or cid not in prev['book'] else prev['book'][cid]['complete']
        need(type(complete)is bool)
        score=None;support=0
        if signal is None:reason='SIGNAL_UNKNOWN'
        elif not complete:reason='TRUNCATED_PATH_UNKNOWN'
        elif snap['status']!='VALID':reason='CONTEXT_UNKNOWN'
        else:
            past=[]
            for x in hist:
                if x['candidate_id']==cid and x['target'] is signal:
                    delta=native.distance(snap,prev['snapshots'][str(x['origin'])])
                    if delta is not None and delta<=2:past.append(x['movement'])
            support=len(past);v=native.strategy.estimate(native.env['economic']['step'],w,signal,past)
            need((v is None)==(support<3))
            if v is None:reason='SUPPORT_LT3'
            else:
                score,k,m,se,fee,turn=v;need(k==support)
                need(near(m,statistics.mean(past) if signal else 0.) and near(se,statistics.stdev(past)/math.sqrt(k) if signal else 0.))
                ef,et,_=native.env['economic']['step']([float(signal),float(not signal)],w,[0.,0.],spec['fee'],first=False)
                need(near(ef,fee) and near(et,turn))
                reason=classify(score,m,se,fee)
                if score>0:rank[cid]=score
        expected='UNKNOWN_INSUFFICIENT' if score is None else 'POSITIVE_RANK_HEURISTIC' if score>0 else 'NONPOSITIVE_RANK_HEURISTIC'
        need(current['suitability'][cid]==expected)
        details.append({'candidate':cid,'signal':signal,'complete_before_lock':complete,'reason':reason,'matched_support':support if reason not in ('SIGNAL_UNKNOWN','TRUNCATED_PATH_UNKNOWN','CONTEXT_UNKNOWN') else None})
        if signal is True and complete and reason in POLICIES:causes.setdefault(reason,[]).append(cid)
    chosen=max(rank,key=lambda k:(rank[k],k),default=None);need(chosen==l['selected'] and (signals[chosen] if chosen else False) is l['target'])
    # Only refused risk when the original lock actually chooses cash.
    eligible=sorted(causes) if not l['target'] else []
    targets={'original':l['target'],'cash':False,**{a:bool(l['target'] or a in eligible) for a in POLICIES}}
    plan={'schema':VERSION,'scope_id':spec['scope_id'],'origin':i,'native_lock_id':l['id'],'source_receive_mono':event['received_mono_ns'],'source_open_ms':event['open_ms'],'history_cut_origin':i-3,'mature_feedback_count':len(hist),'calibration_recipe':recipe,'calibration_priority':list(priority),'asof_risk_weight':w[0],'fee_multiplier':spec['fee'],'native_selected':chosen,'native_target':l['target'],'targets':targets,'details':details,'eligible_reasons':eligible,'risk_action_id':dig({'scope':spec['scope_id'],'origin':i,'action':True,'same_book':w[0]}) if eligible else None}
    return {**plan,'plan_id':dig(plan)}
def verify_plan(plan,spec):
    need(plan['schema']==VERSION and plan['scope_id']==spec['scope_id'] and plan['fee_multiplier']==spec['fee'])
    need(plan['plan_id']==dig({k:v for k,v in plan.items() if k!='plan_id'}))
    i=plan['origin'];need(plan['source_open_ms']==spec['first_preheat_open_ms']+(i-1)*60000 and plan['history_cut_origin']==i-3)
    need(type(plan['native_target'])is bool and plan['asof_risk_weight'] in (0.,1.) and set(plan['targets'])==set(ARMS))
    details=plan['details'];need(type(details)is list and len(details)<=16)
    candidates=set()
    for x in details:
        need(type(x)is dict and set(x)=={'candidate','signal','complete_before_lock','reason','matched_support'})
        cid=x['candidate'];signal=x['signal'];complete=x['complete_before_lock'];reason=x['reason'];support=x['matched_support']
        need(type(cid)is str and cid and cid not in candidates and (signal is None or type(signal)is bool) and type(complete)is bool)
        candidates.add(cid)
        if signal is None:need(reason=='SIGNAL_UNKNOWN' and support is None)
        elif not complete:need(reason=='TRUNCATED_PATH_UNKNOWN' and support is None)
        else:
            need(reason in (*POLICIES,'POSITIVE_RANK','NUMERICAL_BOUNDARY'))
            if reason=='CONTEXT_UNKNOWN':need(support is None)
            elif reason=='SUPPORT_LT3':need(type(support)is int and 0<=support<3)
            else:need(type(support)is int and support>=3)
    causes=sorted({x['reason'] for x in plan['details'] if x['signal'] is True and x['complete_before_lock'] is True and x['reason'] in POLICIES}) if not plan['native_target'] else []
    need(plan['eligible_reasons']==causes and plan['targets']=={'original':plan['native_target'],'cash':False,**{a:bool(plan['native_target'] or a in causes) for a in POLICIES}})
    want=dig({'scope':spec['scope_id'],'origin':i,'action':True,'same_book':plan['asof_risk_weight']}) if causes else None
    need(plan['risk_action_id']==want)
def economic(step,target,previous,movement,fee):
    need(type(target)is bool and previous in (0.,1.) and finite(movement) and movement>-1)
    net,turn,drift=step([float(target),float(not target)],[previous,1-previous],[movement,0.],fee,first=False)
    need(near(turn,2*abs(float(target)-previous)) and near(net,(1-fee*turn)*(1+float(target)*movement)-1) and near(drift[0],float(target)) and net>-1)
    return net,turn,float(target)
def advance(passive,spec,native_prev,native_current,receipt,event,native, *, historical_context=None):
    """Bind to same atomic state/receipt commit as native lock. Return new
    private auxiliary state/receipt; caller must persist together or HOLD.
    Never mutate native inputs, economic gate or generation state.
    Settlement requires a trusted callback-supplied historical_context from
    the exact original native commit and its preceding durable state; never
    use today's state or passive record as authority for its own reasons.
    Future adapter must independently prove native+passive same-row custody
    and read historical context from that row, with original source witness.
    No actual adapter is provided here."""
    check_scope(spec);s=initial(spec) if passive is None else copy.deepcopy(passive)
    need(s['scope']==spec and s['status']=='OPEN' and s['next']==event['record_index'])
    plan=prepare(spec,native_prev,native_current,receipt,event,native);verify_plan(plan,spec);i=plan['origin']
    need(str(i) not in s['pending']);s['pending'][str(i)]=plan;s['plan_count']+=1;s['next']+=1
    r={'plan':plan,'settlement':None,'scope_id':spec['scope_id'],'actual_gate_changes':False}
    if i<52:need(receipt['settlement'] is None and historical_context is None)
    else:
        z=receipt['settlement'];o=i-2;need(z['origin']==o and z['reference_start']==o+1 and z['reference_end']==i and z['cost']==spec['fee'] and z['source']==spec['source'] and z['session']==spec['session'])
        p=s['pending'].pop(str(o));verify_plan(p,spec)
        old=native_prev['pending'][str(o)]
        need(old['id']==p['native_lock_id']==z['lock_id'] and old['origin']==o and old['source_receive_mono']==p['source_receive_mono'] and old['target'] is p['native_target'])
        need(old['id']==dig({**{k:v for k,v in old.items() if k!='id'},'witness':None}))
        need({x['candidate']:x['signal'] for x in p['details']}==old['candidates'])
        need(type(historical_context)is dict and set(historical_context)=={'prior','current','receipt','event'})
        h=historical_context
        need(h['event']['record_index']==o and h['event']['received_mono_ns']==p['source_receive_mono'])
        need(h['current']['rows']==native_prev['rows'][:o])
        need(h['current']['feedback']==[x for x in native_prev['feedback'] if x['origin']<=o-2])
        need(h['current']['snapshots']=={k:v for k,v in native_prev['snapshots'].items() if int(k)<=o})
        current_pop={k:v for k,v in native_prev['population'].items() if v['origin']<=o}
        need(h['current']['population']==current_pop and set(current_pop)==set(old['candidates']))
        if h['prior'] is None:need(o==50)
        else:
            prior=h['prior'];need(prior['rows']==native_prev['rows'][:o-1])
            need(prior['feedback']==[x for x in native_prev['feedback'] if x['origin']<=o-3])
            need(prior['snapshots']=={k:v for k,v in native_prev['snapshots'].items() if int(k)<=o-1})
            prior_pop={k:v for k,v in current_pop.items() if v['origin']<o}
            need(prior['population']==prior_pop and set(prior['book'])==set(prior_pop))
            need(prior['recipe']==native_prev['snapshots'][str(o)]['recipe'])
            # Completeness is independently derivable from contiguous mature
            # candidate feedback before the lock; no arbitrary claimed flag.
            for cid,v in prior_pop.items():
                seen=[x['origin'] for x in prior['feedback'] if x['candidate_id']==cid]
                predicted=seen==list(range(v['origin'],o-2))
                need(type(prior['book'][cid]['complete'])is bool and prior['book'][cid]['complete']==predicted)
        # Independent semantic replay with the original native as-of feedback,
        # book-completeness, calibration, signal and rank, never from plan.
        replay=prepare(spec,h['prior'],h['current'],h['receipt'],h['event'],native)
        verify_plan(replay,spec)
        need(replay==p)
        need(type(old['witness'])is int and p['source_receive_mono']<old['witness']<native_prev['rows'][-1]['available_ms']<event['received_mono_ns'])
        movement=z['movement'];need(near(movement,native_current['rows'][-1]['close']/native_prev['rows'][-1]['close']-1))
        step=native.env['economic']['step'];econ={}
        for a in ARMS:
            b=s['books'][a];net,turn,w=economic(step,p['targets'][a],b['weight'],movement,spec['fee'])
            after=b['wealth']*(1+net);need(finite(after) and after>0)
            s['books'][a]={'weight':w,'wealth':after,'turnover':b['turnover']+turn,'count':b['count']+1}
            econ[a]={'net':net,'turn':turn,'wealth':after,'target':p['targets'][a]}
        # Verify original separate path against actual native adaptive receipt;
        # cash is independent static cash. Never call same-book option actual.
        for a,native_a in (('original','adaptive'),('cash','cash')):
            ref=z['paired']['arms'][native_a]
            need(near(econ[a]['net'],ref['net']) and near(econ[a]['turn'],ref['turn']) and near(econ[a]['wealth'],ref['wealth']) and econ[a]['target']==ref['target'])
        action=None
        if p['eligible_reasons']:
            w=p['asof_risk_weight'];risk=economic(step,True,w,movement,spec['fee']);cash=economic(step,False,w,movement,spec['fee'])
            action={'risk_action_id':p['risk_action_id'],'risk_net':risk[0],'cash_net':cash[0],'risk_minus_cash':risk[0]-cash[0],'scope':'ONE_STEP_SAME_ASOF_BOOK_NOT_REALIZED_OR_FULL_POLICY'}
            s['risk_action_count']+=1;s['candidate_reference_count']+=sum(x['signal'] is True and x['complete_before_lock'] and x['reason'] in p['eligible_reasons'] for x in p['details'])
        for reason in p['eligible_reasons']:s['opportunity_counts'][reason]+=1
        for x in p['details']:
            k=x['reason'];s['private_reason_count'][k]=s['private_reason_count'].get(k,0)+1
        s['matched_calendar_count']+=1
        r['settlement']={'origin':o,'plan_id':p['plan_id'],'native_lock_id':p['native_lock_id'],'same_book_action':action,'separate_calendar_books':econ,'eligible_reasons':p['eligible_reasons']}
    need(len(s['pending'])==min(2,s['plan_count']))
    if i==49+spec['locks']:
        s['status']='COMPLETE_BOUNDED_REFERENCE_ONLY'
    return s,r
def summary(s):
    """Private aggregates only. No candidate identities/time series emitted.
    Dependent common-origin observations are not independent samples."""
    check_scope(s['scope']);n=s['matched_calendar_count']
    need(s['plan_count']==n+len(s['pending']) and all(b['count']==n for b in s['books'].values()))
    return {'status':s['status'],'common_calendar_mature_origins':n,'pending_unscored':len(s['pending']),
      'unique_origin_refused_risk_actions':s['risk_action_count'],'candidate_plan_references_not_samples':s['candidate_reference_count'],
      'overlapping_reason_origin_counts':copy.deepcopy(s['opportunity_counts']),'predeclared_policy_count':len(POLICIES),
      'calendar_net_by_policy':{a:b['wealth']-1 for a,b in s['books'].items()},'calendar_turnover_l1_by_policy':{a:b['turnover'] for a,b in s['books'].items()},
      'effective_independent_sample_size':'UNKNOWN_DEPENDENT_COMMON_ORIGINS_AND_POLICY_SELECTION','p_values':'NOT_EVALUATED','causal_gate_improvement':'UNKNOWN_REQUIRES_FRESH_PREREGISTERED_REPLICATION',
      'actual_cost':'UNKNOWN_MODEL_ONLY','formal_qualification':'NOT_EVALUATED','actual_gate_changes':False}

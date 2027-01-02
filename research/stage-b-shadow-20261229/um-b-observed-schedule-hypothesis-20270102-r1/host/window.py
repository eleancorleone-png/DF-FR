"""Source-only intraday perpetual reference window. No source IO or authority.
Caller must independently verify same-product shared Kline and Mark witnesses.
Any missing/changed schedule or reader backlog isolates this experiment, not the source.
A/B never publish net/funding/account status as complete."""
import hashlib,json,re,copy
from fractions import Fraction
SCOPE='UM_PREDECLARED_OBSERVED_SCHEDULE_NO_CROSS_REFERENCE_ONLY'
MIN_MARGIN_MS=60_000;MARK_MAX_AGE_MS=6_000
def need(v,r):
    if not v:raise ValueError(r)
def intv(v):return type(v) is int and v>0
def digest(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()
def policy_1x(policy,tiers):
    z=copy.deepcopy(policy);m=max(Fraction(t['max_initial_leverage']) for t in tiers)
    need(m>=1,'TIER_LEVERAGE')
    z['leverage_fractions']=[str(1/m)]
    cap=z.get('virtual_ratio_cap')
    z['virtual_ratio_cap']=str(min(Fraction(cap),Fraction(1))) if cap is not None else '1'
    need(Fraction(z['virtual_ratio_cap'])>0,'VIRTUAL_CAP')
    return z
def mark_ok(m):
    need(type(m)is dict and set(m)=={'symbol','boot','clock','source_scope','segment','event_ms','boundary_ms','witness_ns','coverage_start_ms','schedule_observed_constant','local_sequence_contiguous','strict_event_cadence','observed_pairs','over3_lt6_pairs','receipt_id'},'MARK_SCHEMA')
    need(all(type(m[k])is str and m[k] for k in ('symbol','boot','clock','source_scope','segment','receipt_id')) and re.fullmatch('[A-Z0-9]{1,30}USDT',m['symbol']) and m['symbol'] not in ('BTCUSDT','ETHUSDT','SOLUSDT'),'MARK_ID')
    need(all(intv(m[k]) for k in ('event_ms','boundary_ms','witness_ns','coverage_start_ms')) and m['coverage_start_ms']<=m['event_ms']<m['boundary_ms'] and m['schedule_observed_constant'] is True and m['local_sequence_contiguous'] is True,'MARK_COVERAGE')
    need(type(m['observed_pairs']) is int and type(m['over3_lt6_pairs']) is int and 0<=m['over3_lt6_pairs']<=m['observed_pairs']<=1023 and type(m['strict_event_cadence']) is bool and m['strict_event_cadence']==(m['over3_lt6_pairs']==0),'MARK_OBSERVED_CADENCE')
def plan(anchor,source_scope,first_open,final_open,locked_ns,mode):
    mark_ok(anchor)
    need(type(source_scope)is str and source_scope and mode in ('A_1X','B_INTRADAY_LEVERAGE'),'WINDOW_SCOPE')
    need(all(intv(v) for v in (first_open,final_open,locked_ns)) and first_open%60000==final_open%60000==0 and anchor['event_ms']<first_open and final_open>=first_open+120000 and final_open+60000+MIN_MARGIN_MS<anchor['boundary_ms'] and anchor['witness_ns']<locked_ns,'WINDOW_CHRONOLOGY')
    p={'scope':SCOPE,'anchor':copy.deepcopy(anchor),'source_scope':source_scope,'first_open_ms':first_open,'flat_lock_open_ms':final_open-60000,'final_settle_open_ms':final_open,'plan_lock_ns':locked_ns,'mode':mode,'actual_authority':'HOLD','funding_status':'UNKNOWN_NOT_ZERO','complete_mark_path':'UNKNOWN_NOT_PROVED','schedule_hypothesis':'CONSECUTIVE_LOCAL_OBSERVATIONS_LT6S_ONLY'}
    return {**p,'window_id':digest(p)}
def validate(p):
    need(type(p)is dict and all(k in p for k in ('anchor','source_scope','first_open_ms','final_settle_open_ms','plan_lock_ns','mode')),'WINDOW_SCHEMA')
    q=plan(p['anchor'],p['source_scope'],p['first_open_ms'],p['final_settle_open_ms'],p['plan_lock_ns'],p['mode'])
    need(digest(q)==digest(p),'WINDOW_PIN')
def phase(p,prior,event,witness,marker,cut_ns,prior_commit=None):
    validate(p);mark_ok(marker);a=p['anchor']
    need(type(event)is dict and set(event)=={'session_id','record_index','received_mono_ns','open_ms','event_ms','open','close'},'SOURCE_EVENT')
    need(type(witness)is dict and set(witness)=={'symbol','boot','clock','source_scope','session_id','record_index','witness_ns'},'SOURCE_WITNESS')
    need(all(witness[k]==a[k] for k in ('symbol','boot','clock')) and witness['source_scope']==p['source_scope'] and witness['session_id']==event['session_id'] and type(witness['record_index'])is int and witness['record_index']==event['record_index'],'SOURCE_BIND')
    need(all(intv(event[k]) for k in ('record_index','received_mono_ns','open_ms','event_ms')) and intv(witness['witness_ns']) and intv(cut_ns) and p['plan_lock_ns']<event['received_mono_ns']<witness['witness_ns']<cut_ns,'SOURCE_CLOCK')
    need(all(marker[k]==a[k] for k in ('symbol','boot','clock','source_scope','segment','boundary_ms')) and marker['coverage_start_ms']<=a['event_ms']<=marker['event_ms'] and a['witness_ns']<=marker['witness_ns']<cut_ns and 0<=event['event_ms']-marker['event_ms']<MARK_MAX_AGE_MS,'MARK_SCHEDULE_CHANGED_OR_STALE')
    o=event['open_ms'];need(o%60000==0 and o+59999<=event['event_ms']<a['boundary_ms']-MIN_MARGIN_MS and o<=p['final_settle_open_ms'],'WINDOW_OUTSIDE')
    if prior is None:need(o==p['first_open_ms'] and prior_commit is None,'WINDOW_START')
    else:
        need(type(prior_commit)is dict and set(prior_commit)=={'window_id','source_index','state_digest','durable_witness_ns'} and prior_commit['window_id']==p['window_id'] and prior_commit['source_index']==prior['source_index'] and intv(prior_commit['durable_witness_ns']),'PRIOR_DECISION_WITNESS')
        need(prior['window_id']==p['window_id'] and prior['session_id']==event['session_id'] and prior['source_index']+1==event['record_index'] and prior['open_ms']+60000==o and prior['decision_cut_ns']<prior_commit['durable_witness_ns']<event['received_mono_ns'] and prior['mark_event_ms']<=marker['event_ms'] and prior['mark_witness_ns']<=marker['witness_ns'] and prior['phase']!='FINAL_SETTLE','WINDOW_GAP_OR_READER_BACKLOG')
        need(prior['mark_observed_pairs']<=marker['observed_pairs'] and prior['mark_over3_lt6_pairs']<=marker['over3_lt6_pairs'],'MARK_OBSERVED_COUNTER_ROLLBACK')
    ph='FINAL_SETTLE' if o==p['final_settle_open_ms'] else 'FLAT_LOCK' if o==p['flat_lock_open_ms'] else 'NORMAL'
    return {'window_id':p['window_id'],'session_id':event['session_id'],'source_index':event['record_index'],'open_ms':o,'decision_cut_ns':cut_ns,'mark_event_ms':marker['event_ms'],'mark_witness_ns':marker['witness_ns'],'phase':ph,'regular_funding_boundary_status':'NOT_CROSSED_OBSERVED_SCHEDULE_ONLY_NOT_COMPLETE_PATH','special_funding_status':'UNKNOWN','mark_observed_pairs':marker['observed_pairs'],'mark_over3_lt6_pairs':marker['over3_lt6_pairs'],'strict_3s_counterfactual_gate':'PASS' if marker['strict_event_cadence'] else 'HOLD_MARK_WINDOW_GAP_OR_CLOCK','complete_mark_path':'UNKNOWN_NOT_PROVED','net':None}
def advance(cb,p,prior,event,witness,marker,cut_ns,prior_commit=None):
    """Shared reader entry. Persist returned state/receipt atomically before next RX.
    Missing authority => caller holds this cohort; no retrospective filtering.
    The supplied cut time is before computation; next call must bind a separate durable commit witness, strictly before the next source receive."""
    need(prior is None or (type(prior_commit)is dict and prior_commit.get('state_digest')==digest(prior)),'PRIOR_STATE_DIGEST')
    w=phase(p,None if prior is None else prior['window'],event,witness,marker,cut_ns,prior_commit)
    out=cb(None if prior is None else prior['economic'],event,window_phase=w['phase'])
    need(type(out)is dict and set(out)=={'state','receipt'} and out['receipt'].get('net') is None,'REFERENCE_RESULT')
    need(out['receipt'].get('window_id')==p['window_id'] and out['receipt'].get('window_phase')==w['phase'],'WINDOW_CALLBACK_BIND')
    return {'state':{'window':w,'economic':out['state']},'receipt':{**out['receipt'],'window':w,'funding_status':'UNKNOWN_NOT_ZERO','net':None}}
def shared_witness(descriptor,result):
    # Pure projection of the exact shared_um.read_next result. It does not
    # open a DB or confer authority; shared_um already validates descriptor.
    need(type(result)is dict and set(result)=={'event','witness_mono_ns','cursor'},'SHARED_RESULT')
    e=result['event'];c=result['cursor'];n=descriptor['namespace']
    need(c['namespace']==n and c['pending'] is True and c['last_index']==e['record_index'] and c['last_witness_ns']==result['witness_mono_ns'] and c['last_open_ms']==e['open_ms'] and e['session_id']==f"GEN-{c['generation']}-SEG-{c['segment']}",'SHARED_CURSOR_BIND')
    return {'symbol':descriptor['symbol'],'boot':descriptor['boot'],'clock':'WSL_MONOTONIC_LOCAL_BOOT','source_scope':n,'session_id':e['session_id'],'record_index':e['record_index'],'witness_ns':result['witness_mono_ns']}
def advance_shared(cb,p,prior,descriptor,result,marker,cut_ns,prior_commit=None):
    return advance(cb,p,prior,result['event'],shared_witness(descriptor,result),marker,cut_ns,prior_commit)
def advance_reference_only(cb,trial_id,prior,descriptor,result,cut_ns,prior_commit=None):
    # A with missing Mark schedule, or ordinary unqualified reference work,
    # remains distinct from a B admitted window; no boundary status claimed.
    need(type(trial_id)is str and re.fullmatch('[0-9a-f]{64}',trial_id),'TRIAL_ID')
    w=shared_witness(descriptor,result);e=result['event']
    need(intv(cut_ns) and e['received_mono_ns']<w['witness_ns']<cut_ns,'SOURCE_CLOCK')
    if prior is not None:
        need(type(prior_commit)is dict and prior_commit.get('state_digest')==digest(prior) and prior_commit.get('window_id')==trial_id and prior_commit.get('source_index')==prior['source_index'] and intv(prior_commit.get('durable_witness_ns')) and prior['decision_cut_ns']<prior_commit['durable_witness_ns']<e['received_mono_ns'],'PRIOR_DECISION_WITNESS')
        need(prior['trial_id']==trial_id and prior['source_scope']==w['source_scope'] and prior['session_id']==e['session_id'] and prior['source_index']+1==e['record_index'],'REFERENCE_SEGMENT')
    else:need(prior_commit is None,'REFERENCE_START')
    out=cb(None if prior is None else prior['economic'],e,window_phase='NORMAL')
    need(type(out)is dict and set(out)=={'state','receipt'} and out['receipt'].get('net') is None,'REFERENCE_RESULT')
    need(out['receipt'].get('window_id')==trial_id and out['receipt'].get('window_phase')=='NORMAL','REFERENCE_CALLBACK_BIND')
    return {'state':{'trial_id':trial_id,'source_scope':w['source_scope'],'session_id':e['session_id'],'source_index':e['record_index'],'decision_cut_ns':cut_ns,'economic':out['state']},'receipt':{**out['receipt'],'mark_schedule_status':'UNKNOWN_NOT_ADMITTED_TO_NONCROSSING_WINDOW','funding_status':'UNKNOWN_NOT_ZERO','net':None}}
if __name__=='__main__':raise SystemExit(78)

"""Local synthetic target/receipt adapter; *no matcher*, no external dispatch.
Reuses exact integer/Decimal Stage C ledger; synthetic qualification is never ESA.
"""
import argparse, fcntl, json, os, sys, re
import spot_offline as spot
import provider_port as provider
import instrument_preflight as preflight
from pathlib import Path
from df_fr_c import ledger_mock as L
from df_fr_c.mock_contract import DYNAMIC_APP as APP,DYNAMIC_SCOPE as SCOPE,canonical,sha,need,unit,transaction,risk_decision,coupon_cost,ContractError
ROOT=Path(__file__).resolve().parent
Q={'strategy':'SYNTHETIC_TEST_ALPHA','version':1,'account':'SYNTHETIC_ACCOUNT','source':'SYNTHETIC_TEST_SOURCE','scope':'SIMULATED_QUALIFICATION_ONLY','max_target_ticks':6,'real_execution_authorized':False}
Q2={**Q,'strategy':'SYNTHETIC_TEST_BETA','version':2,'max_target_ticks':4}
AUTH={x['strategy']:x for x in (Q,Q2)}
# Fixed *simulated* independently reviewed test contract. Not actual ESA or Owner identity authentication.
GRANTS={k:{'schema':'synthetic-esa-test-grant/v1','qualification_sha':sha(v),
           'status':'SIMULATED_QUALIFICATION_ONLY','strategy':k,'version':v['version'],
           'account':v['account'],'source':v['source'],'max_target_ticks':v['max_target_ticks'],
           'first_tick':1,'valid_until_tick':9,'actual_qualification':'NOT_RUN','real_execution_authorized':False}
        for k,v in AUTH.items()}
ACTIVATION={'schema':'synthetic-owner-control/v1','mode':'OFFLINE_MOCK_ONLY','controller':'SIMULATED_OWNER_FIXTURE',
            'account':'SYNTHETIC_ACCOUNT','revision':1,'grant_hashes':sorted(sha(g) for g in GRANTS.values()),
            'real_execution_authorized':False,'credential_access':False,'external_dispatch_allowed':False,'cancel_existing_risk_only':True}
def revoke_payload(revision):
    return {'schema':'synthetic-owner-control-revoke/v1','mode':'OFFLINE_MOCK_ONLY',
            'controller':'SIMULATED_OWNER_FIXTURE','account':'SYNTHETIC_ACCOUNT',
            'activation_sha':sha(ACTIVATION),'expected_revision':revision,'real_execution_authorized':False}
def admit_envelope(obj,active,paused,revoked,revision):
    fields(obj,'schema mode target grant control_revision activation_sha')
    need(active and not paused and not revoked and obj['schema']=='synthetic-strategy-target-boundary/v1' and obj['mode']=='OFFLINE_MOCK_ONLY' and type(obj['control_revision'])is int and obj['control_revision']==revision and obj['activation_sha']==sha(ACTIVATION),'ACTIVATION_AUTHORITY_HOLD')
    t=target(obj['target']);g=GRANTS[t['strategy']]
    need(same(obj['grant'],g) and g['first_tick']<=t['tick']<g['valid_until_tick'] and t['target_ticks']<=g['max_target_ticks'],'GRANT_SCOPE_STALE_OR_RESEARCH_ONLY')
    return t
OPEN=L.entry('L01','opening',[L.line('origin','PAPER','debit','10.00'),L.line('wallet','PAPER','credit','10.00'),L.line('origin','COUPON','debit','0.020'),L.line('storage','COUPON','credit','0.020')])
# Opening storage PAPER required to simulate SELL settlement. Separate opening economic event (fixed mock counterparty).
OPEN2=L.entry('L02','opening',[L.line('origin','PAPER','debit','10.00'),L.line('storage','PAPER','credit','10.00')])
START_POST=((('origin','PAPER',-1000),('wallet','PAPER',1000),('origin','COUPON',-20),('storage','COUPON',20)),(('origin','PAPER',-1000),('storage','PAPER',1000)))
def fields(o,keys):
    need(type(o)is dict and set(o)==set(keys.split()),'FIELDS_HOLD')
def write(p,o):
    fd=os.open(p,os.O_CREAT|os.O_EXCL|os.O_WRONLY|os.O_NOFOLLOW,0o600)
    with os.fdopen(fd,'w') as f:f.write(canonical(o)+'\n');f.flush();os.fsync(f.fileno())
    fd=os.open(p.parent,os.O_RDONLY|os.O_DIRECTORY)
    try:os.fsync(fd)
    finally:os.close(fd)
def read(p):
    need(p.is_file() and not p.is_symlink(),'SOURCE_HOLD')
    return json.loads(p.read_text())
def same(x,y):return canonical(x)==canonical(y)
def target(o):
    fields(o,'scope strategy version account source qualification_sha tick target_ticks')
    need(o['scope']=='SYNTHETIC_TARGET_ONLY' and type(o['strategy'])is str and o['strategy'] in AUTH,'QUALIFICATION_HOLD')
    q=AUTH[o['strategy']]
    need(type(o['version'])is int and o['version']==q['version'] and o['account']==q['account'] and o['source']==q['source'] and o['qualification_sha']==sha(q),'QUALIFICATION_HOLD')
    need(type(o['tick'])is int and 1<=o['tick']<=40 and type(o['target_ticks'])is int and 0<=o['target_ticks']<=q['max_target_ticks'],'TARGET_HOLD')
    return o
def intent(t,holding,cash):
    t=target(t);delta=t['target_ticks']-holding
    if delta>0:need(risk_decision(cash,holding,False,0,delta)=='ACCEPTED_MOCK','RISK_HOLD')
    if delta<0:need(-delta<=holding and cash>=0,'RISK_HOLD')
    return {'target':t,'intent_id':sha(t),'delta':delta,'mode':'SYNTHETIC','control':'UNPAUSED_AT_ADMISSION','real_orders':0}

from df_fr_c.mock_contract import event_row,coupon_reserve
EMPTY_HEAD=sha({'scope':SCOPE,'journal':'EMPTY'})
def ident(s):need(type(s)is str and re.fullmatch(r'[A-Za-z0-9_-]{1,40}',s) is not None,'REPORT_ID_HOLD')
def mkorder(i):
    return {'intent':i,'qty':abs(i['delta']),'cumulative_qty':0,'cum_quote':0,'cum_fee':0,
            'order_id':None,'status':'UNKNOWN','cancel_pending':False,'uncertain':True}
def report_fields(r):
    fields(r,'scope source report_id intent_id order_id side execution status last_qty cumulative_qty last_price last_quote cumulative_quote fee_asset last_fee cumulative_fee trade_id')
    need(r['scope']=='SYNTHETIC_ORDER_REPORT_ONLY' and r['source']=='SYNTHETIC_TEST_SOURCE','REPORT_SCOPE_HOLD')
    ident(r['report_id']);ident(r['order_id'])
    need(type(r['intent_id'])is str and len(r['intent_id'])==64 and r['side'] in ('BUY','SELL'),'REPORT_IDENTITY_HOLD')
    for k in ('last_qty','cumulative_qty','last_price','last_quote','cumulative_quote','last_fee','cumulative_fee'):unit(r[k])
    need(r['execution'] in ('ACK','TRADE','CANCEL','REJECT') and r['status'] in ('NEW','PARTIALLY_FILLED','FILLED','CANCELED','REJECTED'),'REPORT_ENUM_HOLD')
    if r['execution']=='TRADE':ident(r['trade_id']);need(r['fee_asset']=='PAPER','FEE_ASSET_UNKNOWN_HOLD')
    else:need(r['trade_id'] is None and r['fee_asset'] is None and all(r[k]==0 for k in ('last_qty','last_price','last_quote','last_fee')),'NONTRADE_EFFECT_HOLD')
    return r
def same_trade_scope(a,b):
    return all(a[k]==b[k] for k in ('intent_id','order_id','side','source','scope'))
def plausible_duplicate_trade(r,o):
    q=r['last_qty'];c=r['cumulative_qty']
    need(r['execution']=='TRADE' and r['order_id']==o['order_id'] and r['intent_id']==o['intent']['intent_id'] and
         r['side']==('BUY' if o['intent']['delta']>0 else 'SELL') and
         0<q<=c<=o['qty'] and r['last_price']==25 and r['last_quote']==25*q and r['cumulative_quote']==25*c and
         0<=r['last_fee']<=q and r['last_fee']<=r['cumulative_fee']<=c and
         r['status']==('FILLED' if c==o['qty'] else 'PARTIALLY_FILLED'),'DUPLICATE_TRADE_SCOPE_HOLD')
def duplicate_report(r,reports,orders):
    """Pure historical match, no side effects. Only proven-scope plausible trade changes are contradictory."""
    rid=r['report_id'];prior=reports.get(rid)
    if prior is not None and same(r,prior):return 'REPLAY'
    previous_trade=next((v for v in reports.values() if r['execution']=='TRADE' and v['execution']=='TRADE' and v['trade_id']==r['trade_id']),None)
    if r['execution']=='CANCEL' and prior is None:
        past=next((v for v in reports.values() if v['execution']=='CANCEL' and same_trade_scope(r,v)),None)
        if past is not None:
            if same({k:v for k,v in r.items() if k!='report_id'},{k:v for k,v in past.items() if k!='report_id'}):return 'CANCEL_REPLAY'
            return 'CANCEL_ID_CONTRADICTION'
    if prior is None and previous_trade is None:return 'NEW'
    ref=prior if prior is not None else previous_trade
    if ref['execution']=='CANCEL' and r['execution']=='CANCEL' and same_trade_scope(r,ref):
        return 'CANCEL_ID_CONTRADICTION'
    need(ref['execution']=='TRADE' and r['execution']=='TRADE' and same_trade_scope(r,ref) and r['intent_id'] in orders,'DUPLICATE_ID_UNRELATED_HOLD')
    plausible_duplicate_trade(r,orders[r['intent_id']])
    if prior is None and same({k:v for k,v in r.items() if k!='report_id'},{k:v for k,v in ref.items() if k!='report_id'}):
        return 'TRADE_REPLAY'
    return 'REPORT_ID_CONTRADICTION' if prior is not None else 'TRADE_ID_CONTRADICTION'
def conflict_seen(ss,r):
    return any(body['kind']=='report_identity_conflict' and same(body['data']['report'],r) for body in (json.loads(row[2]) for row in ss))

def evolve(o,r,trades):
    r=report_fields(r);i=o['intent'];d=i['delta'];prev=o['cumulative_qty'];kind=r['execution'];new={**o}
    need(r['intent_id']==i['intent_id'] and r['side']==('BUY' if d>0 else 'SELL') and o['status'] not in ('FILLED','CANCELED','REJECTED'),'REPORT_PHASE_HOLD')
    need(o['order_id'] is None or o['order_id']==r['order_id'],'ORDER_ID_HOLD')
    if kind=='TRADE':
        q=r['last_qty'];price=r['last_price'];fee=r['last_fee']
        need(r['trade_id'] not in trades and 0<q<=o['qty']-prev and price==25 and r['last_quote']==q*price and fee<=q,'TRADE_EFFECT_HOLD')
        cum=prev+q;total=o['cum_quote']+r['last_quote'];fees=o['cum_fee']+fee
        need((r['cumulative_qty'],r['cumulative_quote'],r['cumulative_fee'])==(cum,total,fees) and r['status']==('FILLED' if cum==o['qty'] else 'PARTIALLY_FILLED'),'CUMULATIVE_HOLD')
        new.update(cumulative_qty=cum,cum_quote=total,cum_fee=fees,status=r['status'],uncertain=bool(o['cancel_pending'] and cum<o['qty']))
        if cum==o['qty']:new['cancel_pending']=False
    else:
        need((r['cumulative_qty'],r['cumulative_quote'],r['cumulative_fee'])==(prev,o['cum_quote'],o['cum_fee']),'CUMULATIVE_GAP_HOLD')
        if kind=='ACK':need(prev==0 and o['status']=='UNKNOWN' and r['status']=='NEW','ACK_PHASE_HOLD')
        elif kind=='CANCEL':need(o['cancel_pending'] and r['status']=='CANCELED' and prev<o['qty'],'CANCEL_PHASE_HOLD')
        else:need(prev==0 and o['status']=='UNKNOWN' and r['status']=='REJECTED','REJECT_PHASE_HOLD')
        new.update(status=r['status'],uncertain=bool(o['cancel_pending'] and kind=='ACK'))
        if kind in ('CANCEL','REJECT'):new['cancel_pending']=False
    new['order_id']=r['order_id']
    return new
def money(n,scale):return f'{n//10**scale}.{n%10**scale:0{scale}d}'
def posting(o,r,eid):
    q=r['last_qty'];d=q if o['intent']['delta']>0 else -q;v=r['last_quote'];fee=r['last_fee']
    ds=(('storage','COUPON',-d),('wallet','COUPON',d),('wallet','PAPER',-v-fee if d>0 else v-fee),('storage','PAPER',v if d>0 else -v))
    if fee:ds+= (('fee-sink','PAPER',fee),)
    return L.entry(eid,'allocation',[L.line(a,u,'credit' if delta>0 else 'debit',money(abs(delta),L.SCALES[u])) for a,u,delta in ds]),ds
def chain(rows):
    h=EMPTY_HEAD
    for row in rows:h=sha([h,list(row)])
    return h
def fact(seq,kind,data,link=None):
    sid='S'+str(seq);body={'id':sid,'kind':kind,'data':data}
    receipt={'scope':SCOPE,'event_id':sid,'status':'SYNTHETIC_SOURCE_COMMITTED','real_orders':0,'external_dispatches':0,'real_funds':False}
    return (*event_row(seq,body,receipt,APP),link)
def open_order(orders):
    active=[o for o in orders.values() if o['status'] not in ('FILLED','CANCELED','REJECTED','LOCAL_ABANDONED')]
    need(len(active)<=1,'ACTIVE_ORDER_HOLD')
    return active[0] if active else None
def snapshot_fields(obj):
    fields(obj,'scope source cash holding remaining reserved_cash reserved_units')
    need(obj['scope']=='SYNTHETIC_ACCOUNT_SNAPSHOT_ONLY' and obj['source']=='SYNTHETIC_TEST_SOURCE','SNAPSHOT_SCOPE_HOLD')
    for k in ('cash','holding','remaining','reserved_cash','reserved_units'):unit(obj[k])
    return obj
def snapshot_expected(bal,o):
    rem=o['qty']-o['cumulative_qty'] if o else 0
    return {'cash':bal.get(('wallet','PAPER'),0),'holding':bal.get(('wallet','COUPON'),0),'remaining':rem,
            'reserved_cash':coupon_reserve(rem) if o and o['intent']['delta']>0 else 0,
            'reserved_units':rem if o and o['intent']['delta']<0 else 0}
def profile(rows):
    entries=[OPEN,OPEN2];postings=list(START_POST);balances=[{}];bal={}
    def add(ds):
        for a,u,d in ds:bal[(a,u)]=bal.get((a,u),0)+d
        need(all(v>=0 for (a,u),v in bal.items() if a!='origin'),'MOCK_SOURCE_BALANCE_HOLD')
        balances.append({k:v for k,v in bal.items() if v})
    for ds in postings:add(ds)
    intents=[];reports={};orders={};trades=set();conflicts=set();prepared=set();sent={};cancel_sent={};preflights={};paused=False;hold=False;activated=False;revoked=False;revision=0
    for seq,row in enumerate(rows,1):
        body=json.loads(row[2]);fields(body,'id kind data');kind=body['kind'];data=body['data'];link=None
        active=open_order(orders)
        if kind=='activate':
            need(not activated and not paused and not revoked and not hold and active is None and not intents and same(data,ACTIVATION),'ACTIVATION_SOURCE_HOLD')
            activated=True;revision=1
        elif kind=='revoke':
            need(activated and not revoked and same(data,revoke_payload(revision)),'REVOCATION_SOURCE_HOLD')
            revoked=True;revision+=1
        elif kind=='intent':
            fields(data,'envelope intent')
            t=admit_envelope(data['envelope'],activated,paused,revoked,revision);n=len(intents)+1
            need(not hold and active is None and t['tick']==n,'INTENT_SEQUENCE_HOLD')
            i=data['intent']
            need(same(i,intent(t,bal.get(('wallet','COUPON'),0),bal.get(('wallet','PAPER'),0))),'INTENT_RECONCILE_HOLD')
            intents.append(i)
            if i['delta']:orders[i['intent_id']]=mkorder(i)
        elif kind=='instrument_preflight':
            fields(data,'request proof');iid=data['request']['intent_id']
            need(active is not None and active['intent']['intent_id']==iid and iid not in preflights and iid not in prepared and iid not in sent and activated and not paused and not revoked and not hold and not active['cancel_pending'],'PREFLIGHT_AUTHORITY_HOLD')
            proof=preflight.verify(active,data['request'],snapshot_expected(bal,active),revision)
            need(same(data['proof'],proof),'PREFLIGHT_BINDING_HOLD');preflights[iid]=proof
        elif kind=='send_attempt':
            iid=data['intent_id']
            need(active is not None and iid==active['intent']['intent_id'] and iid in prepared and iid not in sent and activated and not paused and not revoked and not hold and active['status']=='UNKNOWN' and active['order_id'] is None and not active['cancel_pending'],'SEND_AUTHORITY_HOLD')
            need(iid in preflights and same(data,provider.attempt(active,revision,sha(preflights[iid]))),'SEND_BINDING_HOLD');sent[iid]=data
        elif kind=='cancel_attempt':
            iid=data['intent_id']
            need(active is not None and iid==active['intent']['intent_id'] and iid in sent and iid not in cancel_sent and activated and not hold and ACTIVATION['cancel_existing_risk_only'] and active['cancel_pending'] and active['uncertain'] and active['order_id'] is not None and active['status'] in ('NEW','PARTIALLY_FILLED'),'CANCEL_SEND_AUTHORITY_HOLD')
            need(same(data,provider.cancel_attempt(active,revision)),'CANCEL_SEND_BINDING_HOLD');cancel_sent[iid]=data
        elif kind=='local_abandon':
            fields(data,'intent_id reason');iid=data['intent_id']
            need(active is not None and active['intent']['intent_id']==iid and iid not in sent and iid not in cancel_sent and not hold and active['status']=='UNKNOWN' and active['order_id'] is None and not active['cancel_pending'] and active['cumulative_qty']==0,'LOCAL_ABANDON_HOLD')
            if iid in prepared:
                # A descriptor is inert. Only the durable send_attempt can
                # precede this local provider effect. After a committed stop,
                # a never-attempted descriptor may be released, not cancelled.
                need((paused or revoked) and iid in preflights and data['reason']=='PREPARED_NEVER_SENT_AFTER_DURABLE_STOP_ONLY','PREPARED_ABANDON_REQUIRES_STOP')
            else:need(data['reason']=='NEVER_PREPARED_LOCAL_INTENT_ONLY','LOCAL_ABANDON_HOLD')
            active.update(status='LOCAL_ABANDONED',uncertain=False)
        elif kind=='local_abandon_artifact_conflict':
            fields(data,'intent_id provider_present cancel_provider_present reason');iid=data['intent_id']
            need(not hold and iid in orders and orders[iid]['status']=='LOCAL_ABANDONED' and iid not in sent and iid not in cancel_sent and type(data['provider_present']) is bool and type(data['cancel_provider_present']) is bool and (data['provider_present'] or data['cancel_provider_present']) and data['reason']=='ORPHAN_ARTIFACT_AFTER_LOCAL_ABANDON_NO_ECONOMIC_EFFECT','ABANDON_ARTIFACT_CONFLICT_SCOPE')
            hold=True
        elif kind=='unmatched_provider_artifact_conflict':
            fields(data,'intent_id provider_unmatched cancel_provider_unmatched reason');iid=data['intent_id']
            pu=data['provider_unmatched'];cu=data['cancel_provider_unmatched']
            need(not hold and iid in orders and orders[iid]['status']!='LOCAL_ABANDONED' and type(pu) is bool and type(cu) is bool and (pu or cu) and (not pu or iid not in sent) and (not cu or iid not in cancel_sent) and data['reason']=='ARTIFACT_WITHOUT_DURABLE_ATTEMPT_NO_ECONOMIC_EFFECT','UNMATCHED_ARTIFACT_CONFLICT_SCOPE')
            hold=True
        elif kind=='stranded_provider_namespace_conflict':
            # Namespace-only observation: never parse or follow orphan files.
            fields(data,'artifact_kind intent_id reason')
            orphan=data['intent_id']
            need(not hold and data['artifact_kind'] in ('ORDER','CANCEL') and ((data['reason']=='NONCANONICAL_PROVIDER_ARTIFACT_NAME' and orphan is None) or (data['reason']=='CANONICAL_ARTIFACT_WITHOUT_ORDER' and type(orphan)is str and re.fullmatch(r'[0-9a-f]{64}',orphan) is not None and orphan not in orders)),'STRANDED_ARTIFACT_CONFLICT_SCOPE')
            hold=True
        elif kind in ('unknown','cancel_request'):
            fields(data,'intent_id')
            need(active is not None and active['intent']['intent_id']==data['intent_id'],'OUTSTANDING_HOLD')
            if kind=='unknown':active['uncertain']=True
            else:need(active['intent']['intent_id'] in sent,'CANCEL_BEFORE_ATTEMPT_HOLD');active['cancel_pending']=True;active['uncertain']=True
        elif kind=='report':
            r=report_fields(data);rid=r['report_id'];iid=r['intent_id']
            need(duplicate_report(r,reports,orders)=='NEW' and iid in orders and iid in sent,'REPORT_SOURCE_HOLD')
            o=orders[iid];need(r['execution']!='CANCEL' or iid in cancel_sent,'CANCEL_SEND_REQUIRED');new=evolve(o,r,trades)
            need(all(k==iid or v['order_id']!=r['order_id'] for k,v in orders.items()),'ORDER_ID_REUSE_HOLD')
            if r['execution']=='TRADE':
                entry,ds=posting(o,r,f'L{len(entries)+1:02}');entries.append(entry);postings.append(ds);add(ds);link=entry['id'];trades.add(r['trade_id'])
            orders[iid]=new;reports[rid]=r
        elif kind=='pause':
            need(not paused and same(data,{'mode':'SYNTHETIC','paused':True}),'CONTROL_HOLD');paused=True;revision+=1
        elif kind=='report_alias':
            r=report_fields(data);classification=duplicate_report(r,reports,orders);need(r['intent_id'] in sent and classification in ('TRADE_REPLAY','CANCEL_REPLAY') and (classification!='CANCEL_REPLAY' or r['intent_id'] in cancel_sent),'REPORT_ALIAS_SCOPE_HOLD');reports[r['report_id']]=r
        elif kind=='report_identity_conflict':
            fields(data,'report classification')
            r=report_fields(data['report']);classification=duplicate_report(r,reports,orders)
            need(r['intent_id'] in sent and classification in ('REPORT_ID_CONTRADICTION','TRADE_ID_CONTRADICTION','CANCEL_ID_CONTRADICTION') and (classification!='CANCEL_ID_CONTRADICTION' or r['intent_id'] in cancel_sent) and data['classification']==classification and sha(r) not in conflicts,'REPORT_CONFLICT_SCOPE_HOLD')
            conflicts.add(sha(r));hold=True
        elif kind=='order_prepare':
            fields(data,'intent_id descriptor preflight_sha')
            iid=data['intent_id'];need(active is not None and active['intent']['intent_id']==iid and iid not in prepared and iid not in sent and activated and not revoked and not paused and not hold and active['status']=='UNKNOWN' and active['order_id'] is None and not active['cancel_pending'],'PREPARATION_STATE_HOLD')
            need(iid in preflights and data['preflight_sha']==sha(preflights[iid]) and preflights[iid]['control_revision']==revision and same(data['descriptor'],spot.prepare(active)),'PREPARATION_BINDING_HOLD');prepared.add(iid)
        elif kind=='raw_trace':
            fields(data,'raw normalized')
            norm=spot.decode_execution(data['raw'],orders,reports)
            need(norm['intent_id'] in sent and same(norm,data['normalized']) and seq>=2,'RAW_TRACE_BINDING_HOLD')
            expect=provider.receipt(orders[norm['intent_id']],sent[norm['intent_id']])['raw']
            need(data['raw']['event']['i']==expect['event']['i'] and (norm['execution']!='ACK' or same(data['raw'],expect)),'LOCAL_PROVIDER_REPORT_BINDING_HOLD')
            if norm['execution']=='CANCEL':
                need(norm['intent_id'] in cancel_sent,'CANCEL_SEND_REQUIRED')
                provider.bound_cancel(data['raw'],cancel_sent[norm['intent_id']])
            prev=json.loads(rows[seq-2][2]);pk=prev['kind'];pd=prev['data']
            need(pk in ('report','report_alias','report_identity_conflict','terminal_conflict') and same(pd['report'] if pk=='report_identity_conflict' else pd,norm),'RAW_TRACE_PREDECESSOR_HOLD')
        elif kind=='query_conflict':
            q=spot.query(data,orders);need(not hold and spot.query_classification(q,orders[q['intent_id']])=='MISMATCH_HOLD_NO_POSTING','QUERY_CONFLICT_SCOPE_HOLD');hold=True
        elif kind=='snapshot_conflict':
            r=snapshot_fields(data);expected=snapshot_expected(bal,active)
            need(not hold and any(r[k]!=v for k,v in expected.items()),'SNAPSHOT_CONFLICT_SCOPE_HOLD');hold=True
        elif kind=='terminal_conflict':
            r=report_fields(data);iid=r['intent_id'];need(not hold and iid in sent and iid in orders and orders[iid]['status'] in ('FILLED','CANCELED','REJECTED') and orders[iid]['order_id']==r['order_id'] and r['side']==('BUY' if orders[iid]['intent']['delta']>0 else 'SELL') and (r['execution']=='TRADE' or r['execution']=='CANCEL' and iid in cancel_sent) and r['report_id'] not in reports and r['trade_id'] not in trades,'CONFLICT_SCOPE_HOLD')
            hold=True
        else:raise ContractError('SOURCE_KIND_HOLD')
        need(tuple(row)==fact(seq,kind,data,link),'SOURCE_EVIDENCE_HOLD')
        o=open_order(orders)
        if o:
            rem=o['qty']-o['cumulative_qty'];d=o['intent']['delta']
            need(rem>0,'RESERVE_STATE_HOLD')
            if d>0:need(coupon_reserve(rem)<=bal.get(('wallet','PAPER'),0) and (bal.get(('wallet','COUPON'),0)+rem)*25<=150,'BUY_RESERVE_HOLD')
            else:need(rem<=bal.get(('wallet','COUPON'),0),'SELL_RESERVE_HOLD')
    p=L.FixedProfile(APP,SCOPE,tuple(entries),{e['id']:(k,e) for k,e in enumerate(entries,1)},tuple(postings),tuple(balances),tuple(None for _ in entries))
    return p,intents,reports,orders,paused,hold,trades,activated,revoked,revision,prepared,sent,cancel_sent,preflights
def rows(db):return db.execute('SELECT seq,source_id,payload,payload_sha256,receipt,linked_event FROM source_facts ORDER BY seq').fetchall()
def state(db):
    ss=rows(db)
    need(db.execute('SELECT id,event_count,head FROM authority_checkpoint').fetchall()==[(1,len(ss),chain(ss))],'AUTHORITY_CHECKPOINT_HOLD')
    p,ii,rr,oo,paused,hold,trades,activated,revoked,revision,prepared,sent,cancel_sent,preflights=profile(ss)
    er,b=L._audit(db,p);need(len(er)==len(p.fixed),'ECONOMIC_SOURCE_PREFIX_HOLD')
    o=open_order(oo);rem=o['qty']-o['cumulative_qty'] if o else 0
    res={'status':'HOLD_CONTRADICTORY_SOURCE' if hold else 'HOLD_OUTSTANDING_ORDER' if o else 'RECONCILED_SYNTHETIC_ONLY','decisions':len(ii),'ledger_events':len(er),'cash':b['wallet','PAPER'],'holding':b['wallet','COUPON'],'fees':b['fee-sink','PAPER'],'remaining':rem,
         'reserved_cash':coupon_reserve(rem) if o and o['intent']['delta']>0 else 0,'reserved_units':rem if o and o['intent']['delta']<0 else 0,
         'pending':o['intent']['intent_id'] if o else None,'order_status':o['status'] if o else None,'cancel_pending':bool(o and o['cancel_pending']),'uncertain':bool(o and o['uncertain']),'paused':paused,'pending_preflight':bool(o and o['intent']['intent_id'] in preflights),'local_preflight_count':len(preflights),'pending_prepared':bool(o and o['intent']['intent_id'] in prepared),'pending_send_attempted':bool(o and o['intent']['intent_id'] in sent),'local_send_attempt_count':len(sent),'local_cancel_attempt_count':len(cancel_sent),'pending_cancel_attempted':bool(o and o['intent']['intent_id'] in cancel_sent),'local_abandoned_count':sum(x['status']=='LOCAL_ABANDONED' for x in oo.values()),'activated_synthetic_only':activated,'revoked':revoked,'control_revision':revision,'actual_qualification':'NOT_RUN','real_execution_authorized':False,'real_orders':0,'external_dispatches':0}
    return ss,ii,rr,oo,paused,hold,trades,res
def append(db,ss,kind,data,link=None):
    new=fact(len(ss)+1,kind,data,link);candidate=ss+[new];p,*_=profile(candidate)
    if link:need(L._apply_in_transaction(db,link,profile=p)=='ARTIFICIAL_LEDGER_APPENDED','LEDGER_APPEND_HOLD')
    db.execute('INSERT INTO source_facts VALUES(?,?,?,?,?,?)',new)
    need(db.execute('UPDATE authority_checkpoint SET event_count=?,head=? WHERE id=1 AND event_count=? AND head=?',(len(candidate),chain(candidate),len(ss),chain(ss))).rowcount==1,'AUTHORITY_WRITE_HOLD')
    return state(db)[-1]
def stranded_namespace(root,orders):
    # Check names only, not content or targets of symlinks. Every name under
    # the provider artifact namespace must belong to a canonical order id.
    with os.scandir(root) as entries:
        for e in sorted(entries,key=lambda x:x.name):
            kind=next((k for prefix,k in (('provider-','ORDER'),('cancel-provider-','CANCEL')) if e.name.startswith(prefix)),None)
            if kind is None:continue
            match=re.fullmatch(r'(?:provider-|cancel-provider-)([0-9a-f]{64})\.json',e.name)
            if match is None:
                return {'artifact_kind':kind,'intent_id':None,'reason':'NONCANONICAL_PROVIDER_ARTIFACT_NAME'}
            iid=match.group(1)
            if iid not in orders:
                return {'artifact_kind':kind,'intent_id':iid,'reason':'CANONICAL_ARTIFACT_WITHOUT_ORDER'}
    return None

def run(root,action,obj,fault):
    need(root.parent.resolve()==ROOT and root.name.startswith('case-') and not root.is_symlink(),'ROOT_HOLD')
    dbpath=root/'mock.sqlite'
    if action=='init':
        root.mkdir(mode=0o700);L._init_storage(dbpath,APP)
        with transaction(dbpath,APP,'rw') as db:
            db.execute('CREATE TABLE authority_checkpoint(id INTEGER PRIMARY KEY CHECK(id=1),event_count INTEGER NOT NULL,head TEXT NOT NULL)')
            db.execute('INSERT INTO authority_checkpoint VALUES(1,0,?)',(EMPTY_HEAD,))
            p,*_=profile([])
            for e in p.fixed:L._apply_in_transaction(db,e['id'],profile=p)
            return state(db)[-1]
    need(dbpath.is_file() and not dbpath.is_symlink(),'DB_SCOPE_HOLD')
    fd=os.open(root/'writer.lock',os.O_CREAT|os.O_WRONLY|os.O_NOFOLLOW,0o600)
    try:
        fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
        # Inspection/recovery may append only a local artifact contradiction
        # fact. All ordinary reads remain non-mutating; this is the existing
        # serialized synthetic authority transaction, not a provider action.
        with transaction(dbpath,APP,'rw') as db:
            ss,ii,rr,oo,paused,hold,trades,s=state(db)
            if not hold:
                send_ids={j['data']['intent_id'] for row in ss if (j:=json.loads(row[2]))['kind']=='send_attempt'}
                cancel_ids={j['data']['intent_id'] for row in ss if (j:=json.loads(row[2]))['kind']=='cancel_attempt'}
                for iid,o in sorted(oo.items()):
                    a=root/('provider-'+iid+'.json');b=root/('cancel-provider-'+iid+'.json')
                    pa=a.exists() or a.is_symlink();pb=b.exists() or b.is_symlink()
                    pu=pa and iid not in send_ids;cu=pb and iid not in cancel_ids
                    if pu or cu:
                        if o['status']=='LOCAL_ABANDONED':
                            z=append(db,ss,'local_abandon_artifact_conflict',{'intent_id':iid,'provider_present':pa,'cancel_provider_present':pb,'reason':'ORPHAN_ARTIFACT_AFTER_LOCAL_ABANDON_NO_ECONOMIC_EFFECT'})
                        else:
                            z=append(db,ss,'unmatched_provider_artifact_conflict',{'intent_id':iid,'provider_unmatched':pu,'cancel_provider_unmatched':cu,'reason':'ARTIFACT_WITHOUT_DURABLE_ATTEMPT_NO_ECONOMIC_EFFECT'})
                        if fault=='precommit':os._exit(72)
                        # The first detecting action stops. No content read,
                        # no reserve restoration, no posting or provider call.
                        break
                else:
                    z=None
                    stranded=stranded_namespace(root,oo)
                    if stranded is not None:
                        z=append(db,ss,'stranded_provider_namespace_conflict',stranded)
                        if fault=='precommit':os._exit(72)
            else:z=None
            if z is not None:result=z
            elif action in ('inspect','recover'):return s
            else:
                sent={v['data']['intent_id']:v['data'] for row in ss if (v:=json.loads(row[2]))['kind']=='send_attempt'}
                cancel_sent={v['data']['intent_id']:v['data'] for row in ss if (v:=json.loads(row[2]))['kind']=='cancel_attempt'}
                preflights={v['data']['request']['intent_id']:v['data']['proof'] for row in ss if (v:=json.loads(row[2]))['kind']=='instrument_preflight'}
                if action=='instrument_preflight':
                    iid=obj['intent_id'];need(iid in oo and s['pending']==iid and s['activated_synthetic_only'] and not paused and not s['revoked'] and not hold and not s['pending_prepared'] and iid not in sent,'PREFLIGHT_AUTHORITY_HOLD')
                    proof=preflight.verify(oo[iid],obj,s,s['control_revision'])
                    if iid in preflights:
                        need(same(proof,preflights[iid]),'PREFLIGHT_CONFLICT_HOLD');return proof
                    result=append(db,ss,'instrument_preflight',{'request':obj,'proof':proof})
                    result={**result,'preflight_proof':proof}
                    if fault=='precommit':os._exit(72)
                elif action=='prepare':
                    fields(obj,'intent_id');iid=obj['intent_id'];need(iid in oo and open_order(oo) is not None and open_order(oo)['intent']['intent_id']==iid and s['activated_synthetic_only'] and not s['revoked'] and not paused and not hold,'PREPARATION_STATE_HOLD')
                    o=oo[iid];need(o['status']=='UNKNOWN' and o['order_id'] is None and not o['cancel_pending'] and iid not in sent,'PREPARATION_STATE_HOLD')
                    descriptor=spot.prepare(o)
                    need(iid in preflights and preflights[iid]['control_revision']==s['control_revision'],'PREFLIGHT_REQUIRED')
                    if any((v:=json.loads(row[2]))['kind']=='order_prepare' and v['data']['intent_id']==iid for row in ss):return descriptor
                    append(db,ss,'order_prepare',{'intent_id':iid,'descriptor':descriptor,'preflight_sha':sha(preflights[iid])});return descriptor
                if action=='instrument_preflight':pass
                elif action=='account_snapshot':
                    r=snapshot_fields(spot.account(obj,s))
                    if all(r[k]==s[k] for k in ('cash','holding','remaining','reserved_cash','reserved_units')):
                        return {**s,'snapshot':'MATCHED_SYNTHETIC_ONLY'}
                    if hold:return s
                    return {**append(db,ss,'snapshot_conflict',r),'snapshot':'MISMATCH_HOLD_NO_POSTING'}
                if action=='instrument_preflight':pass
                elif action=='order_status':
                    q=spot.query(obj,oo);o=oo[q['intent_id']]
                    classification=spot.query_classification(q,o)
                    if classification!='MISMATCH_HOLD_NO_POSTING':return {**s,'order_status_evidence':classification}
                    if hold:return {**s,'order_status_evidence':classification}
                    result={**append(db,ss,'query_conflict',obj),'order_status_evidence':classification}
                elif action=='send':
                    fields(obj,'intent_id');iid=obj['intent_id'];need(iid in oo,'SEND_ID_HOLD')
                    if iid in sent:return {**s,'provider_status':'HOLD_ATTEMPT_ALREADY_RECORDED_NO_RESEND'}
                    o=oo[iid];need(s['pending']==iid and s['pending_prepared'] and s['activated_synthetic_only'] and not paused and not s['revoked'] and not hold,'SEND_AUTHORITY_HOLD')
                    effect_path=root/('provider-'+iid+'.json');need(not effect_path.exists() and not effect_path.is_symlink(),'PREEXISTING_LOCAL_PROVIDER_RECEIPT_HOLD')
                    need(iid in preflights and preflights[iid]['control_revision']==s['control_revision'],'PREFLIGHT_REQUIRED')
                    a=provider.attempt(o,s['control_revision'],sha(preflights[iid]));result=append(db,ss,'send_attempt',a)
                    # No provider file created until this authority transaction commits.
                    effect_receipt=provider.receipt(o,a)
                elif action=='cancel_send':
                    fields(obj,'intent_id');iid=obj['intent_id'];need(iid in oo,'CANCEL_SEND_ID_HOLD')
                    if iid in cancel_sent:return {**s,'cancel_provider_status':'HOLD_CANCEL_ATTEMPT_ALREADY_RECORDED_NO_RESEND'}
                    o=oo[iid];need(s['pending']==iid and iid in sent and s['activated_synthetic_only'] and not hold and ACTIVATION['cancel_existing_risk_only'] and o['cancel_pending'] and o['uncertain'] and o['order_id'] is not None and o['status'] in ('NEW','PARTIALLY_FILLED'),'CANCEL_SEND_AUTHORITY_HOLD')
                    # Pure local receipt must correspond to the existing provider order.
                    need(same(read(root/('provider-'+iid+'.json')),provider.receipt(o,sent[iid])),'PROVIDER_RECEIPT_HOLD')
                    effect_path=root/('cancel-provider-'+iid+'.json');need(not effect_path.exists() and not effect_path.is_symlink(),'PREEXISTING_CANCEL_PROVIDER_RECEIPT_HOLD')
                    a=provider.cancel_attempt(o,s['control_revision']);effect_receipt=provider.cancel_receipt(a)
                    result=append(db,ss,'cancel_attempt',a)
                elif action=='recover_cancel':
                    fields(obj,'intent_id');iid=obj['intent_id'];need(iid in cancel_sent and iid in oo,'CANCEL_QUERY_ID_HOLD')
                    path=root/('cancel-provider-'+iid+'.json')
                    if not path.exists():return {**s,'cancel_provider_status':'HOLD_NO_LOCAL_CANCEL_RECEIPT_NO_RESEND'}
                    need(same(read(path),provider.cancel_receipt(cancel_sent[iid])),'CANCEL_RECEIPT_HOLD')
                    return {**s,'cancel_provider_status':'LOCAL_FAKE_CANCEL_COMMAND_RECEIPT_MATCHED_NO_ORDER_STATUS_CHANGE'}
                elif action=='abandon_unsent':
                    fields(obj,'intent_id');iid=obj['intent_id']
                    if iid in oo and oo[iid]['status']=='LOCAL_ABANDONED':return s
                    need(iid in oo and s['pending']==iid and iid not in sent and iid not in cancel_sent and not hold,'LOCAL_ABANDON_HOLD')
                    # No provider file or symlink may contradict never-attempted
                    # source authority. Never read/delete orphan contents.
                    for path in (root/('provider-'+iid+'.json'),root/('cancel-provider-'+iid+'.json')):
                        need(not path.exists() and not path.is_symlink(),'LOCAL_ABANDON_ORPHAN_PROVIDER_HOLD')
                    reason='PREPARED_NEVER_SENT_AFTER_DURABLE_STOP_ONLY' if s['pending_prepared'] else 'NEVER_PREPARED_LOCAL_INTENT_ONLY'
                    result=append(db,ss,'local_abandon',{'intent_id':iid,'reason':reason})
                elif action=='activate':
                    need(same(obj,ACTIVATION) and not paused and not s['revoked'] and not hold,'ACTIVATION_AUTHORITY_HOLD')
                    if s['activated_synthetic_only']:return s
                    result=append(db,ss,'activate',obj)
                elif action=='revoke':
                    if s['revoked']:
                        need(any((v:=json.loads(row[2]))['kind']=='revoke' and same(v['data'],obj) for row in ss),'REVOCATION_AUTHORITY_HOLD')
                        return s
                    need(s['activated_synthetic_only'] and same(obj,revoke_payload(s['control_revision'])),'REVOCATION_AUTHORITY_HOLD')
                    result=append(db,ss,'revoke',obj)
                elif action=='pause':
                    result=s if paused else append(db,ss,'pause',{'mode':'SYNTHETIC','paused':True})
                elif action=='target':
                    t=admit_envelope(obj,s['activated_synthetic_only'],paused,s['revoked'],s['control_revision']);n=t['tick']
                    if n<=len(ii):need(same(t,ii[n-1]['target']),'DECISION_CONFLICT');return {'status':'REPLAY_IDENTICAL_NO_NEW_EFFECT','intent_id':ii[n-1]['intent_id'],'real_orders':0}
                    need(not paused and not hold and open_order(oo) is None and n==len(ii)+1,'ADMISSION_HOLD')
                    i=intent(t,s['holding'],s['cash']);result=append(db,ss,'intent',{'envelope':obj,'intent':i});result={**result,'intent_id':i['intent_id'],'delta':i['delta']}
                elif action in ('unknown','cancel_request'):
                    fields(obj,'intent_id');o=open_order(oo)
                    need(o is not None and o['intent']['intent_id']==obj['intent_id'] and not hold,'OUTSTANDING_HOLD')
                    # Idempotent administrative markers; no external cancellation submission.
                    if action=='unknown' and o['uncertain'] or action=='cancel_request' and o['cancel_pending']:return s
                    result=append(db,ss,action,obj)
                elif action in ('ingress','recover_provider'):
                    if action=='recover_provider':
                        fields(obj,'intent_id');iid=obj['intent_id'];need(iid in sent and iid in oo,'PROVIDER_QUERY_ID_HOLD')
                        expect=provider.receipt(oo[iid],sent[iid])
                        path=root/('provider-'+iid+'.json')
                        if not path.exists():return {**s,'provider_status':'HOLD_NO_LOCAL_PROVIDER_RECEIPT_NO_RESEND'}
                        need(same(read(path),expect),'PROVIDER_RECEIPT_HOLD')
                        obj=expect['raw']
                    r=report_fields(spot.decode_execution(obj,oo,rr));iid=r['intent_id'];rid=r['report_id']
                    need(iid in sent,'OFFLINE_SEND_ATTEMPT_REQUIRED')
                    expect=provider.receipt(oo[iid],sent[iid])
                    need(same(read(root/('provider-'+iid+'.json')),expect),'PROVIDER_RECEIPT_HOLD')
                    need(obj['event']['i']==expect['raw']['event']['i'] and (r['execution']!='ACK' or same(obj,expect['raw'])),'LOCAL_PROVIDER_REPORT_BINDING_HOLD')
                    if r['execution']=='CANCEL':
                        need(iid in cancel_sent,'CANCEL_SEND_REQUIRED')
                        provider.bound_cancel(obj,cancel_sent[iid])
                        need(same(read(root/('cancel-provider-'+iid+'.json')),provider.cancel_receipt(cancel_sent[iid])),'CANCEL_RECEIPT_HOLD')
                    classification=duplicate_report(r,rr,oo)
                    if classification=='REPLAY':return s
                    if classification in ('TRADE_REPLAY','CANCEL_REPLAY'):
                        result=append(db,ss,'report_alias',r)
                    elif classification in ('REPORT_ID_CONTRADICTION','TRADE_ID_CONTRADICTION','CANCEL_ID_CONTRADICTION'):
                        if conflict_seen(ss,r):return s
                        result=append(db,ss,'report_identity_conflict',{'report':r,'classification':classification})
                    else:
                        need(iid in oo,'REPORT_IDENTITY_HOLD')
                        o=oo[iid]
                        if o['status'] in ('FILLED','CANCELED','REJECTED'):
                            # Preserve contradictory unseen postterminal trade observation but never fabricate ledger effects.
                            result=append(db,ss,'terminal_conflict',r)
                        else:
                            evolve(o,r,trades);link=f'L{s["ledger_events"]+1:02}' if r['execution']=='TRADE' else None
                            result=append(db,ss,'report',r,link)
                else:raise ContractError('ACTION_HOLD')
                if action in ('ingress','recover_provider'):result=append(db,rows(db),'raw_trace',{'raw':obj,'normalized':r})
                if fault=='precommit':os._exit(72)
        if fault=='postcommit':os._exit(71)
        if z is not None:return result
        if action in ('send','cancel_send'):
            # Existing exclusive fsynced local receipt helper; not economic ledger or network.
            write(effect_path,effect_receipt)
            if fault=='post_effect':os._exit(73)
            if action=='cancel_send':return {**result,'cancel_provider_status':'LOCAL_FAKE_CANCEL_COMMAND_RECEIPT_AVAILABLE_NOT_DEFINITIVE','cancel_descriptor':a['descriptor']}
            return {**result,'provider_status':'LOCAL_FAKE_ACK_AVAILABLE_RECOVER_BY_ID_NO_RESEND'}
        return result
    finally:os.close(fd)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('root',type=Path);p.add_argument('action',choices=('init','inspect','recover','activate','revoke','target','instrument_preflight','ingress','recover_provider','send','cancel_send','recover_cancel','abandon_unsent','prepare','pause','unknown','cancel_request','order_status','account_snapshot'));p.add_argument('--json');p.add_argument('--fault',choices=('none','precommit','postcommit','post_effect'),default='none');a=p.parse_args()
    try:
        need(a.fault=='none' or a.action in ('inspect','recover','target','instrument_preflight','ingress','recover_provider','send','cancel_send','abandon_unsent','pause','unknown','cancel_request','order_status','activate','revoke'),'FAULT_SCOPE_HOLD')
        need(a.fault!='post_effect' or a.action in ('send','cancel_send'),'POST_EFFECT_SCOPE_HOLD')
        print(canonical(run(a.root,a.action,json.loads(a.json) if a.json else None,a.fault)))
    except (ContractError,ValueError,TypeError,OSError,KeyError):print('{"status":"HOLD","real_orders":0}');raise SystemExit(2)


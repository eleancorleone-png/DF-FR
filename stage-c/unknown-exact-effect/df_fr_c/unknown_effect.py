"""Single fixed artificial UNKNOWN-effect composition. No external input/dispatch."""
import argparse,json,os,sqlite3
from pathlib import Path
from . import ledger_mock as ledger
from .mock_contract import (UNKNOWN_EFFECT_APP as APP,UNKNOWN_EFFECT_SCOPE as SCOPE,
    ContractError,need,sha,event_row,audit_prefix,event_disposition,transaction,risk_decision,coupon_cost,coupon_reserve)
from .unknown_effect_oracle import POSTINGS,BALANCES,STATES,STATUSES,LINKS

OPEN=ledger.entry('L01','opening',[ledger.line('origin','PAPER','debit','10.00'),ledger.line('wallet','PAPER','credit','10.00'),
    ledger.line('origin','COUPON','debit','0.006'),ledger.line('storage','COUPON','credit','0.006')])
FILL=ledger.entry('L02','allocation',[ledger.line('storage','COUPON','debit','0.002'),ledger.line('wallet','COUPON','credit','0.002'),
    ledger.line('wallet','PAPER','debit','0.51'),ledger.line('storage','PAPER','credit','0.50'),ledger.line('fee-sink','PAPER','credit','0.01')])
PROFILE=ledger.FixedProfile(APP,SCOPE,(OPEN,FILL),{'opening':(1,OPEN),'partial':(2,FILL)},POSTINGS,BALANCES,(None,None))
def fact(id,kind,q=0,fee=0,intent=None,link=None,evidence='FIXED_LOCAL_ARTIFICIAL'):
    return {'id':id,'kind':kind,'quantity':q,'fee':fee,'intent_id':intent,'evidence':evidence,
            'target_event':link['id'] if link else None,'target_sha256':sha(link) if link else None}
FACTS=(fact('Q01','opening',link=OPEN),
       fact('Q02','unknown_intent',3,evidence='FIXED_ACK_ABSENT'),
       fact('Q03','unknown_cancel',intent='Q02',evidence='FIXED_CANCEL_ACK_ABSENT'),
       fact('Q04','risk_probe',1,intent='Q02'),
       fact('Q05','confirmed_partial',2,1,'Q02',FILL,'FIXED_CONFIRMED_ARTIFICIAL_FACT'),
       fact('Q06','risk_probe',1,intent='Q02'),
       fact('Q07','confirmed_cancel',1,0,'Q02',evidence='FIXED_CONFIRMED_ARTIFICIAL_FACT'))
LABELS={name:(i,f) for i,(name,f) in enumerate(zip(('opening','unknown-intent','unknown-cancel','risk-before','late-partial','risk-after','confirmed-cancel'),FACTS),1)}
LABELS['conflict-partial']=(5,{**FACTS[4],'quantity':1})
UNKNOWN={'UNKNOWN','UNKNOWN_CANCEL','PARTIAL_UNKNOWN_REMAINDER'}
def receipt(seq,f):
    r={'scope':SCOPE,'event_id':f['id'],'status':STATUSES[seq-1],
       'reserve_paper_ticks':STATES[seq][3],'phase':STATES[seq][4],'linked_event':f['target_event'],
       'real_orders':0,'real_funds':False,'external_dispatches':0}
    if f['kind']=='risk_probe':r['numeric_capacity']='ACCEPTED_MOCK'
    return r
EXPECTED=[event_row(i,f,receipt(i,f),APP) for i,f in enumerate(FACTS,1)]
def audit(db):
    er,b=ledger._audit(db,PROFILE)
    rows=db.execute('SELECT seq,source_id,payload,payload_sha256,receipt FROM source_facts ORDER BY seq').fetchall()
    n=audit_prefix(rows,EXPECTED)
    links=db.execute('SELECT source_id,linked_event FROM source_facts ORDER BY seq').fetchall()
    need(links==list(LINKS[:n]),'UNKNOWN_EFFECT_LINKS')
    linked=db.execute('SELECT s.payload,e.event_id,e.payload_sha256 FROM source_facts s JOIN events e ON e.event_id=s.linked_event ORDER BY s.seq').fetchall()
    need(len(linked)==len(er),'UNKNOWN_EFFECT_ORPHAN')
    for raw,eid,d in linked:
        f=json.loads(raw);need((f['target_event'],f['target_sha256'])==(eid,d),'UNKNOWN_EFFECT_LINK_HASH')
    phase='EMPTY';remaining=0
    for _,_,body,_,_ in rows:
        f=json.loads(body);kind=f['kind']
        if kind=='opening':need(phase=='EMPTY','PHASE');phase='OPENING'
        elif kind=='unknown_intent':need(phase=='OPENING','PHASE');remaining=f['quantity'];phase='UNKNOWN'
        elif kind=='unknown_cancel':need(phase=='UNKNOWN' and f['intent_id']=='Q02','PHASE');phase='UNKNOWN_CANCEL'
        elif kind=='risk_probe':need(phase in UNKNOWN,'PHASE')
        elif kind=='confirmed_partial':
            need(phase=='UNKNOWN_CANCEL' and f['intent_id']=='Q02' and 0<f['quantity']<remaining,'PHASE')
            remaining-=f['quantity'];phase='PARTIAL_UNKNOWN_REMAINDER'
        elif kind=='confirmed_cancel':
            need(phase=='PARTIAL_UNKNOWN_REMAINDER' and f['intent_id']=='Q02' and f['quantity']==remaining,'PHASE')
            remaining=0;phase='CONFIRMED_CANCELLED_REMAINDER'
        else:raise ContractError('PHASE')
    reserve=coupon_reserve(remaining);state=(b['wallet','PAPER'],b['wallet','COUPON'],remaining,reserve,phase,len(er))
    need(state==STATES[n] and reserve<=state[0],'UNKNOWN_EFFECT_ORACLE')
    return rows,b,state
def reconcile(path):
    with transaction(path,APP) as db:
        rows,b,s=audit(db);cash,holding,rem,reserve,phase,n=s
        return {'scope':SCOPE,'status':'HOLD_UNRESOLVED_MOCK' if phase in UNKNOWN else 'RECONCILED_FIXED_MOCK_ONLY',
                'source_facts':len(rows),'ledger_events':n,'posting_rows':db.execute('SELECT count(*) FROM postings').fetchone()[0],
                'cash':cash,'holding':holding,'remaining':rem,'reserve':reserve,'available':cash-reserve,'phase':phase,
                'unknown':phase in UNKNOWN,'historical_unknown_facts':sum(json.loads(r[2])['kind'] in ('unknown_intent','unknown_cancel') for r in rows),
                'fees':b['fee-sink','PAPER'],'balanced_by_unit':{u:sum(b[a,u] for a in ledger.ACCOUNTS) for u in ledger.SCALES},
                'real_orders':0,'real_funds':False,'external_dispatches':0}
def apply(path,label,fault):
    need(label in LABELS and fault in ('none','postcommit'),'FIXTURE_ONLY')
    need(fault=='none' or label=='late-partial','FIXTURE_FAULT_SCOPE')
    seq,f=LABELS[label];rec=receipt(seq,f)
    with transaction(path,APP,'rw') as db:
        rows,b,s=audit(db);old=next((r for r in rows if r[1]==f['id']),None)
        if event_disposition(old,seq,len(rows),f,rec,APP)=='REPLAY_NO_NEW_EFFECT':
            return {'scope':SCOPE,'status':'REPLAY_NO_NEW_EFFECT','real_orders':0,'real_funds':False,'external_dispatches':0}
        need(f==FACTS[seq-1],'FIXED_FACT')
        cash,holding,rem,reserve,phase,_=s;kind=f['kind'];target=None;q=f['quantity'];fee=f['fee']
        if kind=='opening':target='opening'
        elif kind=='unknown_intent':
            need(phase=='OPENING' and f['evidence']=='FIXED_ACK_ABSENT' and risk_decision(cash,holding,False,rem,q)=='ACCEPTED_MOCK','INTENT_GUARD')
        elif kind=='unknown_cancel':
            need(phase=='UNKNOWN' and f['intent_id']=='Q02' and f['evidence']=='FIXED_CANCEL_ACK_ABSENT','CANCEL_GUARD')
        elif kind=='risk_probe':
            # Numeric capacity alone accepts this fixed probe; unresolved outcome blocks added risk.
            need(phase in UNKNOWN and risk_decision(cash,holding,False,rem,q)=='ACCEPTED_MOCK','RISK_CONTROL')
            need(rec['status']=='REFUSED_NEW_RISK_UNKNOWN','RISK_STATUS')
        elif kind=='confirmed_partial':
            need(phase=='UNKNOWN_CANCEL' and f['intent_id']=='Q02' and f['evidence']=='FIXED_CONFIRMED_ARTIFICIAL_FACT' and
                 0<q<rem and coupon_cost(q,fee)<=reserve and coupon_reserve(rem-q)+coupon_cost(q,fee)<=cash,'PARTIAL_GUARD')
            deltas=ledger.normalize(FILL)
            need(dict(((a,u),d) for a,u,d in deltas)=={('storage','COUPON'):-q,('wallet','COUPON'):q,('wallet','PAPER'):-coupon_cost(q,fee),('storage','PAPER'):coupon_cost(q,0),('fee-sink','PAPER'):fee},'PARTIAL_UNIT_MISMATCH')
            target='partial'
        elif kind=='confirmed_cancel':
            need(phase=='PARTIAL_UNKNOWN_REMAINDER' and f['intent_id']=='Q02' and f['evidence']=='FIXED_CONFIRMED_ARTIFICIAL_FACT' and q==rem and q>0 and fee==0,'CANCEL_GUARD')
        else:raise ContractError('FIXED_FACT')
        link=None
        if target:
            _,event=PROFILE.labels[target]
            need((f['target_event'],f['target_sha256'])==(event['id'],sha(event)),'LINK_HASH')
            need(ledger._apply_in_transaction(db,target,profile=PROFILE)=='ARTIFICIAL_LEDGER_APPENDED','DUPLICATE_EFFECT')
            link=event['id']
        else:need(f['target_event'] is None and f['target_sha256'] is None,'NO_EFFECT_REQUIRED')
        db.execute('INSERT INTO source_facts VALUES(?,?,?,?,?,?)',(*event_row(seq,f,rec,APP),link))
        audit(db)
    # The actual transaction context has committed and closed. Deliberate local loss of response.
    if fault=='postcommit':os._exit(71)
    return rec
def main():
    p=argparse.ArgumentParser(description=__doc__);a=p.add_subparsers(dest='action',required=True)
    for name in ('init','reconcile'):a.add_parser(name).add_argument('db',type=Path)
    s=a.add_parser('step');s.add_argument('db',type=Path);s.add_argument('label',choices=tuple(LABELS));s.add_argument('--fault',choices=('none','postcommit'),default='none')
    x=p.parse_args()
    try:
        if x.action=='init':
            ledger._init_storage(x.db,APP);v={'status':'CREATED_FIXED_ONLY','real_orders':0}
        elif x.action=='reconcile':v=reconcile(x.db)
        else:v=apply(x.db,x.label,x.fault)
    except (ContractError,OSError,ValueError,TypeError,sqlite3.Error):
        print(json.dumps({'status':'REFUSED','real_orders':0}));return 2
    print(json.dumps(v,sort_keys=True));return 0
if __name__=='__main__':raise SystemExit(main())

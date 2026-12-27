"""One fixed no-funds execution-effect profile, reusing exact original ledger writer.
No generic order input, routing, credentials, market, real authority or transport.
"""
import argparse
import json
from pathlib import Path
import sqlite3
import sys
import ledger_mock as ledger
from mock_contract import (EFFECT_LEDGER_APP as APP,EFFECT_LEDGER_SCOPE as SCOPE,
                           ContractError,need,sha,event_row,audit_prefix,event_disposition,
                           transaction,risk_decision,coupon_cost,coupon_reserve)
from effect_oracle import POSTINGS,BALANCES,REVERSE_LINKS,STATES,STATUSES,LINKS

# New artificial units deliberately defined for this profile:
# COUPON .001 ticks, PAPER .01 ticks; fee and reserve in PAPER ticks.
OPEN=ledger.entry('L01','opening',[
    ledger.line('origin','PAPER','debit','10.00'),ledger.line('wallet','PAPER','credit','10.00'),
    ledger.line('origin','COUPON','debit','0.006'),ledger.line('storage','COUPON','credit','0.006')])
FILL=ledger.entry('L02','allocation',[
    ledger.line('storage','COUPON','debit','0.002'),ledger.line('wallet','COUPON','credit','0.002'),
    ledger.line('wallet','PAPER','debit','0.51'),ledger.line('storage','PAPER','credit','0.50'),
    ledger.line('fee-sink','PAPER','credit','0.01')])
PROFILE=ledger.FixedProfile(APP,SCOPE,(OPEN,FILL),{'opening':(1,OPEN),'partial':(2,FILL)},
                            POSTINGS,BALANCES,REVERSE_LINKS)

def source(id,kind,q=0,fee=0,intent=None,link=None):
    return {'id':id,'kind':kind,'quantity_coupon_ticks':q,'fee_paper_ticks':fee,
            'intent_id':intent,'target_event':link['id'] if link else None,
            'target_sha256':sha(link) if link else None}
FACTS=(source('S01','opening',link=OPEN),source('S02','intent',3),
       source('S03','denied_probe',4),source('S04','confirmed_partial',2,1,'S02',FILL),
       source('S05','confirmed_cancel',1,0,'S02'))
CONFLICT={**FACTS[3],'quantity_coupon_ticks':1}
LABELS={'opening':(1,FACTS[0]),'admit':(2,FACTS[1]),'over-limit':(3,FACTS[2]),
        'partial':(4,FACTS[3]),'cancel':(5,FACTS[4]),'conflict-partial':(4,CONFLICT)}
def source_receipt(seq,f):
    return {'scope':SCOPE,'event_id':f['id'],'status':STATUSES[seq-1],
            'reserve_paper_ticks':STATES[seq][3],'linked_event':f['target_event'],
            'real_funds':False,'real_orders':0,'external_dispatches':0}
EXPECTED=[event_row(i,f,source_receipt(i,f),APP) for i,f in enumerate(FACTS,1)]

def audit(db):
    result,b=ledger._audit(db,PROFILE)
    rows=db.execute('SELECT seq,source_id,payload,payload_sha256,receipt FROM source_facts ORDER BY seq').fetchall()
    n=audit_prefix(rows,EXPECTED)
    actual_links=db.execute('SELECT source_id,linked_event FROM source_facts ORDER BY seq').fetchall()
    need(actual_links==list(LINKS[:n]),'FIXED_EFFECT_LINKS_MISMATCH')
    linked=db.execute('SELECT s.payload,e.event_id,e.payload_sha256 FROM source_facts s JOIN events e ON e.event_id=s.linked_event ORDER BY s.seq').fetchall()
    need(len(linked)==len(result),'FIXED_EFFECT_ORPHAN_LEDGER')
    for raw,eid,h in linked:
        fact=json.loads(raw);need((fact['target_event'],fact['target_sha256'])==(eid,h),'FIXED_EFFECT_SOURCE_HASH_MISMATCH')
    # Reserve is derived from the same immutable source rows; no mutable reserve ledger.
    remainder=0
    for seq,_,body,_,_ in rows:
        f=json.loads(body)
        if f['kind']=='intent':remainder+=f['quantity_coupon_ticks']
        elif f['kind'] in ('confirmed_partial','confirmed_cancel'):
            need(f['intent_id']=='S02' and 0<f['quantity_coupon_ticks']<=remainder,'FIXED_EFFECT_INTENT_MISMATCH')
            remainder-=f['quantity_coupon_ticks']
    reserve=coupon_reserve(remainder)
    state=(b['wallet','PAPER'],b['wallet','COUPON'],remainder,reserve,len(result))
    need(state==STATES[n] and state[0]>=state[3],'FIXED_EFFECT_ORACLE_MISMATCH')
    return rows,result,b,state

def reconcile(path):
    with transaction(path,APP) as db:
        rows,events,b,state=audit(db)
        cash,holding,remainder,reserve,ne=state
        return {'scope':SCOPE,'status':'RECONCILED_FIXED_PROFILE_ONLY','source_facts':len(rows),
                'ledger_events':ne,'posting_rows':db.execute('SELECT count(*) FROM postings').fetchone()[0],
                'cash_paper_ticks':cash,'holding_coupon_ticks':holding,'remaining_coupon_ticks':remainder,
                'reserve_paper_ticks':reserve,'available_paper_ticks':cash-reserve,
                'fee_paper_ticks':b['fee-sink','PAPER'],'balanced_by_unit':{u:sum(b[a,u] for a in ledger.ACCOUNTS) for u in ledger.SCALES},
                'real_orders':0,'real_funds':False,'external_dispatches':0}

def apply(path,label,abort=False):
    need(type(label) is str and label in LABELS and type(abort) is bool,'FIXED_EFFECT_LABEL_REQUIRED')
    seq,f=LABELS[label];rec=source_receipt(seq,f)
    with transaction(path,APP,'rw') as db:
        rows,events,b,state=audit(db)
        old=next((row for row in rows if row[1]==f['id']),None)
        if event_disposition(old,seq,len(rows),f,rec,APP)=='REPLAY_NO_NEW_EFFECT':return {'status':'REPLAY_NO_NEW_EFFECT','real_orders':0}
        need(f==FACTS[seq-1],'FIXED_EFFECT_FACT_REQUIRED')
        cash,holding,remainder,reserve,_=state
        q=f['quantity_coupon_ticks'];fee=f['fee_paper_ticks'];kind=f['kind'];linked=None
        if kind=='opening':
            target='opening'
        elif kind in ('intent','denied_probe'):
            # Actual independent existing risk kernel, not source assertion/oracle result.
            decision=risk_decision(cash,holding,False,remainder,q)
            need(decision==rec['status'],'FIXED_EFFECT_RISK_MISMATCH')
            target=None
        elif kind=='confirmed_partial':
            # No execution model here: fixed synthetic confirmed fact and existing
            # risk/cost units bind the predeclared exact effect.
            need(f['intent_id']=='S02' and 0<q<remainder and
                 coupon_cost(q,fee)<=reserve and coupon_reserve(remainder-q)+coupon_cost(q,fee)<=cash,
                 'FIXED_EFFECT_PARTIAL_HOLD')
            deltas=ledger.normalize(FILL)
            need(dict(((a,u),d) for a,u,d in deltas)=={
                 ('storage','COUPON'):-q,('wallet','COUPON'):q,
                 ('wallet','PAPER'):-coupon_cost(q,fee),('storage','PAPER'):coupon_cost(q,0),
                 ('fee-sink','PAPER'):fee},'FIXED_EFFECT_DIMENSION_MISMATCH')
            target='partial'
        elif kind=='confirmed_cancel':
            need(f['intent_id']=='S02' and q==remainder and q>0 and fee==0,'FIXED_EFFECT_CANCEL_HOLD')
            target=None
        else:raise ContractError('FIXED_EFFECT_FACT_REQUIRED')
        if target is not None:
            _,e=PROFILE.labels[target]
            need((f['target_event'],f['target_sha256'])==(e['id'],sha(e)),'FIXED_EFFECT_SOURCE_HASH_MISMATCH')
            need(ledger._apply_in_transaction(db,target,profile=PROFILE)=='ARTIFICIAL_LEDGER_APPENDED','FIXED_EFFECT_LEDGER_CONFLICT')
            linked=e['id']
        else:need(f['target_event'] is None and f['target_sha256'] is None,'FIXED_EFFECT_UNEXPECTED_LEDGER')
        db.execute('INSERT INTO source_facts VALUES(?,?,?,?,?,?)',(*event_row(seq,f,rec,APP),linked))
        audit(db)
        if abort:raise ContractError('FIXED_EFFECT_TEST_ABORT')
        return rec

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    q=p.add_subparsers(dest='action',required=True)
    for name in ('init','reconcile'):q.add_parser(name).add_argument('db',type=Path)
    s=q.add_parser('step');s.add_argument('db',type=Path);s.add_argument('label',choices=tuple(LABELS));s.add_argument('--fixture-abort',action='store_true')
    a=p.parse_args(argv)
    try:
        if a.action=='init':
            ledger._init_storage(a.db,APP);out={'scope':SCOPE,'status':'FIXED_EFFECT_PROFILE_CREATED','real_orders':0}
        elif a.action=='reconcile':out=reconcile(a.db)
        else:out=apply(a.db,a.label,a.fixture_abort)
    except ContractError as e:
        print(json.dumps({'status':'REFUSED','reason':str(e),'real_orders':0},sort_keys=True));return 2
    except (OSError,ValueError,TypeError,sqlite3.Error):
        print(json.dumps({'status':'REFUSED','reason':'FIXED_EFFECT_REJECTED','real_orders':0}));return 2
    print(json.dumps(out,sort_keys=True));return 0
if __name__=='__main__':raise SystemExit(main())

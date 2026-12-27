"""Closed, fixed artificial reserve shortfall case. No real funding, data or execution."""
import argparse,json,sqlite3
from pathlib import Path
from . import ledger_mock as ledger
from .mock_contract import SHORTFALL_APP as APP,SHORTFALL_SCOPE as SCOPE,ContractError,need,sha,event_row,audit_prefix,event_disposition,transaction,risk_decision,coupon_reserve
from .shortfall_oracle import POSTINGS,BALANCES,STATES,LINKS,STATUSES

OPEN=ledger.entry('L01','opening',[ledger.line('origin','PAPER','debit','1.00'),ledger.line('wallet','PAPER','credit','1.00')])
FEE=ledger.entry('L02','allocation',[ledger.line('wallet','PAPER','debit','0.50'),ledger.line('fee-sink','PAPER','credit','0.50')])
PROFILE=ledger.FixedProfile(APP,SCOPE,(OPEN,FEE),{'opening':(1,OPEN),'confirmed-fee':(2,FEE)},POSTINGS,BALANCES,(None,None))
def fact(id,kind,q,fee,proof,link=None):
    return {'id':id,'kind':kind,'account':'FIXED_PAPER_POOL','q':q,'fee':fee,'proof':proof,'target_event':link['id'] if link else None,'target_sha256':sha(link) if link else None}
FACTS=(fact('S01','open',0,0,'FIXED_OPENING',OPEN),
       fact('S02','reserve',3,0,'FIXED_UNKNOWN_INTENT'),
       fact('S03','fee',0,50,'FIXED_OWNER_CONFIRMED',FEE),
       fact('S04','cancel_unknown',None,None,'FIXED_ACK_MISSING'),
       fact('S05','risk_probe',1,0,'FIXED_PROBE'),
       fact('S06','cancel_confirmed',1,0,'FIXED_AUTHORITY_CONFIRMATION_1'),
       fact('S07','cancel_confirmed',1,0,'FIXED_AUTHORITY_CONFIRMATION_2'))
LABELS={k:(i,f) for i,(k,f) in enumerate(zip(('opening','unknown-reserve','confirmed-fee','cancel-unknown','risk-probe','confirmed-cancel-1','confirmed-cancel-2'),FACTS),1)}
LABELS['conflict-fee']=(3,{**FACTS[2],'fee':49})
def receipt(i,f):
    return {'scope':SCOPE,'event_id':f['id'],'status':STATUSES[i-1],'linked_event':f['target_event'],'real_orders':0,'real_funds':False,'external_dispatches':0}
EXPECTED=[event_row(i,f,receipt(i,f),APP) for i,f in enumerate(FACTS,1)]
def audit(db):
    events,b=ledger._audit(db,PROFILE)
    rows=db.execute('SELECT seq,source_id,payload,payload_sha256,receipt FROM source_facts ORDER BY seq').fetchall()
    n=audit_prefix(rows,EXPECTED)
    need(db.execute('SELECT source_id,linked_event FROM source_facts ORDER BY seq').fetchall()==list(LINKS[:n]),'SOURCE_LINKS')
    linked=db.execute('SELECT s.payload,e.event_id,e.payload_sha256 FROM source_facts s JOIN events e ON e.event_id=s.linked_event ORDER BY s.seq').fetchall()
    need(len(linked)==len(events),'ORPHAN_EFFECT')
    for raw,eid,h in linked:
        f=json.loads(raw);need((f['target_event'],f['target_sha256'])==(eid,h),'LINK_HASH')
    rem=fee=0;unknown=False
    for _,_,raw,_,_ in rows:
        f=json.loads(raw);kind=f['kind']
        if kind=='reserve':rem+=f['q']
        elif kind=='fee':fee+=f['fee']
        elif kind=='cancel_unknown':unknown=True;need(f['q'] is None and f['fee'] is None,'UNKNOWN_AMOUNT')
        elif kind=='cancel_confirmed':rem-=f['q'];need(rem>=0,'CONFIRMATION_OVER_RELEASE')
    cash=b['wallet','PAPER'];reserve=coupon_reserve(rem);nominal=cash-reserve
    need(cash>=0 and cash==(100 if rows else 0)-fee and fee==b['fee-sink','PAPER'],'CONSERVATION')
    state=(cash,rem,reserve,nominal,max(0,-nominal),fee,unknown,len(events))
    need(state==STATES[n],'LITERAL_STATE')
    return rows,state
def reconcile(path):
    with transaction(path,APP) as db:
        rows,s=audit(db);cash,rem,res,nominal,short,fee,unknown,events=s
        return {'scope':SCOPE,'cash':cash,'remaining':rem,'reserve':res,'nominal_available':nominal,'reserve_shortfall':short,
                'available_for_new_risk':None,'new_risk_authorized':False,'risk_status':'HOLD_SHORTFALL' if short else ('HOLD_UNRESOLVED' if rem or unknown else 'FIXED_ARTIFICIAL_ONLY'),
                'fee':fee,'cancel_unknown':unknown,'source_facts':len(rows),'ledger_events':events,
                'postings':db.execute('SELECT count(*) FROM postings').fetchone()[0],'real_orders':0,'real_funds':False}
def apply(path,label):
    i,f=LABELS[label];rec=receipt(i,f)
    with transaction(path,APP,'rw') as db:
        rows,s=audit(db);existing=next((r for r in rows if r[1]==f['id']),None)
        if event_disposition(existing,i,len(rows),f,rec,APP)=='REPLAY_NO_NEW_EFFECT':return {'status':'REPLAY_NO_NEW_EFFECT','real_orders':0}
        need(f==FACTS[i-1],'FIXED_FACT');cash,rem,res,nominal,short,fee,unknown,_=s
        target=None
        if label=='opening':target='opening'
        elif label=='unknown-reserve':need(risk_decision(cash,0,False,rem,3)=='ACCEPTED_MOCK','INITIAL_RESERVE')
        elif label=='confirmed-fee':need(f['proof']=='FIXED_OWNER_CONFIRMED','FEE_PROOF');target='confirmed-fee'
        elif label=='cancel-unknown':need(f['q'] is None,'UNKNOWN')
        elif label=='risk-probe':need(short>0 and risk_decision(cash,0,False,rem,1)=='REFUSED_FIXTURE_CASH','SHORTFALL_GUARD')
        elif label in ('confirmed-cancel-1','confirmed-cancel-2'):need(unknown and 0<f['q']<=rem,'CANCEL_PROOF')
        else:raise ContractError('FIXED')
        link=None
        if target:
            _,e=PROFILE.labels[target];need((f['target_event'],f['target_sha256'])==(e['id'],sha(e)),'EVENT_LINK')
            need(ledger._apply_in_transaction(db,target,profile=PROFILE)=='ARTIFICIAL_LEDGER_APPENDED','EFFECT_DUPLICATE')
            link=e['id']
        else:need(f['target_event'] is None and f['target_sha256'] is None,'NO_EFFECT')
        db.execute('INSERT INTO source_facts VALUES(?,?,?,?,?,?)',(*event_row(i,f,rec,APP),link))
        audit(db);return rec
def main():
    p=argparse.ArgumentParser(description=__doc__);a=p.add_subparsers(dest='action',required=True)
    for n in ('init','reconcile'):a.add_parser(n).add_argument('db',type=Path)
    q=a.add_parser('step');q.add_argument('db',type=Path);q.add_argument('label',choices=tuple(LABELS));x=p.parse_args()
    try:
        if x.action=='init':ledger._init_storage(x.db,APP);v={'status':'CREATED_FIXED_ONLY','real_orders':0}
        elif x.action=='reconcile':v=reconcile(x.db)
        else:v=apply(x.db,x.label)
    except (ContractError,OSError,ValueError,TypeError,sqlite3.Error):
        print(json.dumps({'status':'REFUSED','real_orders':0}));return 2
    print(json.dumps(v,sort_keys=True));return 0
if __name__=='__main__':raise SystemExit(main())

"""Fixed artificial one-account/pool attribution profile. No external inputs, funds or real strategies."""
import argparse,json,sqlite3
from pathlib import Path
from . import ledger_mock as ledger
from .mock_contract import (ATTRIBUTION_APP as APP,ATTRIBUTION_SCOPE as SCOPE,ContractError,need,sha,event_row,audit_prefix,event_disposition,transaction,risk_decision,coupon_reserve,coupon_cost)
from .attribution_oracle import POSTINGS,BALANCES,STATES,RESP,STATUSES,LINKS
ACTORS=('A:v1','A:v2','OWNER_EXTERNAL','UNKNOWN_ATTRIBUTION')
ACCOUNT='FIXED_ARTIFICIAL_ACCOUNT';POOL='FIXED_ARTIFICIAL_POOL'
OPEN=ledger.entry('L01','opening',[ledger.line('origin','PAPER','debit','10.00'),ledger.line('wallet','PAPER','credit','10.00'),ledger.line('origin','COUPON','debit','0.006'),ledger.line('storage','COUPON','credit','0.006')])
V1=ledger.entry('L02','allocation',[ledger.line('storage','COUPON','debit','0.002'),ledger.line('wallet','COUPON','credit','0.002'),ledger.line('wallet','PAPER','debit','0.51'),ledger.line('storage','PAPER','credit','0.50'),ledger.line('fee-sink','PAPER','credit','0.01')])
OWNER=ledger.entry('L03','allocation',[ledger.line('storage','COUPON','debit','0.001'),ledger.line('wallet','COUPON','credit','0.001'),ledger.line('wallet','PAPER','debit','0.26'),ledger.line('storage','PAPER','credit','0.25'),ledger.line('fee-sink','PAPER','credit','0.01')])
FEE=ledger.entry('L04','allocation',[ledger.line('wallet','PAPER','debit','0.02'),ledger.line('fee-sink','PAPER','credit','0.02')])
PROFILE=ledger.FixedProfile(APP,SCOPE,(OPEN,V1,OWNER,FEE),{'opening':(1,OPEN),'v1-partial':(2,V1),'owner-confirmed':(3,OWNER),'unknown-fee':(4,FEE)},POSTINGS,BALANCES,(None,None,None,None))
def fact(id,kind,actor,q=0,fee=0,link=None,evidence='FIXED_LOCAL_ARTIFICIAL',strategy=None):
    return {'id':id,'kind':kind,'account':ACCOUNT,'pool':POOL,'actor':actor,'strategy_version':strategy,
            'q':q,'fee':fee,'evidence':evidence,'target_event':link['id'] if link else None,'target_sha256':sha(link) if link else None}
FACTS=(fact('A01','opening','POOL',link=OPEN),
 fact('A02','reserve','STRATEGY',3,strategy='A:v1'),
 fact('A03','partial','STRATEGY',2,1,V1,'FIXED_CONFIRMED_ARTIFICIAL','A:v1'),
 fact('A04','activate','STRATEGY',strategy='A:v2'),
 fact('A05','reserve','STRATEGY',2,strategy='A:v2'),
 fact('A06','external_confirmed','OWNER_EXTERNAL',1,1,OWNER,'FIXED_CONFIRMED_ARTIFICIAL'),
 fact('A07','risk_probe','STRATEGY',1,strategy='A:v2'),
 fact('A08','external_unknown','UNKNOWN_ATTRIBUTION',None,None,evidence='FIXED_UNCONFIRMED_ARTIFICIAL'),
 fact('A09','fee_confirmed','UNKNOWN_ATTRIBUTION',0,2,FEE,'FIXED_CONFIRMED_ARTIFICIAL'))
NAMES=('opening','v1-reserve','v1-partial','activate-v2','v2-reserve','owner-confirmed','global-risk-probe','external-unknown','unknown-fee')
LABELS={n:(i,f) for i,(n,f) in enumerate(zip(NAMES,FACTS),1)}
LABELS['conflict-owner']=(6,{**FACTS[5],'strategy_version':'A:v2','actor':'STRATEGY'})
def receipt(seq,f):
    r={'scope':SCOPE,'event_id':f['id'],'status':STATUSES[seq-1],'linked_event':f['target_event'],'real_orders':0,'real_funds':False,'external_dispatches':0}
    if f['kind']=='risk_probe':r.update(local_numeric='ACCEPTED_MOCK',account_numeric='REFUSED_FIXTURE_EXPOSURE')
    return r
EXPECTED=[event_row(i,f,receipt(i,f),APP) for i,f in enumerate(FACTS,1)]
def attribution(f):
    if f['actor']=='STRATEGY':need(f['strategy_version'] in ('A:v1','A:v2'),'VERSION_REQUIRED');return f['strategy_version']
    need(f['actor'] in ('POOL','OWNER_EXTERNAL','UNKNOWN_ATTRIBUTION') and f['strategy_version'] is None,'EXTERNAL_VERSION_REFUSED')
    return f['actor']
def audit(db):
    events,b=ledger._audit(db,PROFILE)
    rows=db.execute('SELECT seq,source_id,payload,payload_sha256,receipt FROM source_facts ORDER BY seq').fetchall()
    n=audit_prefix(rows,EXPECTED)
    need(db.execute('SELECT source_id,linked_event FROM source_facts ORDER BY seq').fetchall()==list(LINKS[:n]),'ATTRIBUTION_LINKS')
    linked=db.execute('SELECT s.payload,e.event_id,e.payload_sha256 FROM source_facts s JOIN events e ON e.event_id=s.linked_event ORDER BY s.seq').fetchall()
    need(len(linked)==len(events),'ORPHAN_EFFECT')
    for raw,eid,h in linked:
        f=json.loads(raw);need((f['target_event'],f['target_sha256'])==(eid,h),'LINK_HASH')
    buckets={a:[0,0,0,0] for a in ACTORS};version=None;unknown=False
    for _,_,body,_,_ in rows:
        f=json.loads(body);a=attribution(f);kind=f['kind']
        need(f['account']==ACCOUNT and f['pool']==POOL,'POOL_IDENTITY')
        if kind=='opening':version='A:v1'
        elif kind=='activate':version=a
        elif kind=='reserve':
            need(a==version,'VERSION_NOT_CURRENT');buckets[a][1]+=f['q']
        elif kind in ('partial','external_confirmed'):
            v=buckets[a];v[0]+=f['q'];v[2]+=coupon_cost(f['q'],0);v[3]+=f['fee']
            if kind=='partial':need(v[1]>=f['q'],'UNBACKED_PARTIAL');v[1]-=f['q']
        elif kind=='fee_confirmed':buckets[a][3]+=f['fee']
        elif kind=='external_unknown':unknown=True;need(f['q'] is None and f['fee'] is None,'NO_INVENTED_QUANTITY')
        elif kind=='risk_probe':pass
        else:raise ContractError('FACT')
    resp=tuple(tuple(buckets[a]) for a in ACTORS)
    need(resp==RESP[n],'LITERAL_ATTRIBUTION_MISMATCH')
    holding=sum(v[0] for v in resp);rem=sum(v[1] for v in resp);cost=sum(v[2] for v in resp);fee=sum(v[3] for v in resp);reserve=coupon_reserve(rem)
    cash=b['wallet','PAPER'];need(holding==b['wallet','COUPON'] and fee==b['fee-sink','PAPER'] and (0 if not rows else 1000)-cost-fee==cash and reserve<=cash,'SINGLE_POOL_CONSERVATION')
    state=(cash,holding,reserve,cash-reserve,fee,version,unknown,len(events))
    need(state==STATES[n],'POOL_ORACLE')
    return rows,b,state,buckets
def reconcile(path):
    with transaction(path,APP) as db:
        rows,b,s,bs=audit(db);cash,h,res,avail,fee,version,unknown,events=s
        responsibility={a:dict(zip(('holding','remaining','principal','fee'),v))|{'reserve':coupon_reserve(v[1])} for a,v in bs.items()}
        return {'scope':SCOPE,'account':ACCOUNT,'pool':POOL,'status':'HOLD_EXTERNAL_UNKNOWN' if unknown else 'RECONCILED_FIXED_ARTIFICIAL_ONLY',
                'cash':cash,'holding':h,'pool_reserve':res,'pool_available':avail,'fee':fee,'current_version':version,
                'external_unknown':unknown,'new_risk_status':'HOLD_UNKNOWN_EXTERNAL' if unknown else 'FIXED_MOCK_ONLY','new_risk_authorized':False,'pool_available_scope':'KNOWN_ARTIFICIAL_BALANCE_MINUS_KNOWN_RESERVES_NOT_AUTHORITY','responsibility':responsibility,'source_facts':len(rows),'ledger_events':events,
                'posting_rows':db.execute('SELECT count(*) FROM postings').fetchone()[0],
                'balanced_by_unit':{u:sum(b[a,u] for a in ledger.ACCOUNTS) for u in ledger.SCALES},
                'real_orders':0,'real_funds':False,'external_dispatches':0}
def apply(path,label):
    need(label in LABELS,'FIXED_LABEL');seq,f=LABELS[label];rec=receipt(seq,f)
    with transaction(path,APP,'rw') as db:
        rows,b,s,bs=audit(db);existing=next((r for r in rows if r[1]==f['id']),None)
        if event_disposition(existing,seq,len(rows),f,rec,APP)=='REPLAY_NO_NEW_EFFECT':
            return {'status':'REPLAY_NO_NEW_EFFECT','real_orders':0,'real_funds':False}
        need(f==FACTS[seq-1],'FIXED_FACT')
        a=attribution(f);kind=f['kind'];cash,holding,res,avail,fee,version,unknown,_=s;rem=sum(v[1] for v in bs.values());q=f['q'];target=None
        if kind=='opening':target='opening'
        elif kind=='reserve':
            need(a==version and not unknown and risk_decision(cash,holding,False,rem,q)=='ACCEPTED_MOCK','POOL_RISK_GUARD')
        elif kind=='partial':
            need(a=='A:v1' and f['evidence']=='FIXED_CONFIRMED_ARTIFICIAL' and 0<q<bs[a][1] and coupon_cost(q,f['fee'])<=coupon_reserve(bs[a][1]),'PARTIAL_GUARD')
            target='v1-partial'
        elif kind=='activate':need(version=='A:v1' and a=='A:v2','VERSION_TRANSITION')
        elif kind=='external_confirmed':
            need(a=='OWNER_EXTERNAL' and f['evidence']=='FIXED_CONFIRMED_ARTIFICIAL','EXTERNAL_SOURCE')
            target='owner-confirmed'
        elif kind=='risk_probe':
            need(a==version and risk_decision(cash,bs[a][0],False,bs[a][1],q)=='ACCEPTED_MOCK' and
                 risk_decision(cash,holding,False,rem,q)=='REFUSED_FIXTURE_EXPOSURE','ACCOUNT_RISK_CONTROL')
        elif kind=='external_unknown':need(a=='UNKNOWN_ATTRIBUTION' and q is None and f['fee'] is None,'UNKNOWN_SOURCE')
        elif kind=='fee_confirmed':
            need(unknown and a=='UNKNOWN_ATTRIBUTION' and f['evidence']=='FIXED_CONFIRMED_ARTIFICIAL','FEE_SOURCE')
            target='unknown-fee'
        else:raise ContractError('FIXED_FACT')
        link=None
        if target:
            _,event=PROFILE.labels[target]
            need((f['target_event'],f['target_sha256'])==(event['id'],sha(event)),'LINK_HASH')
            need(ledger._apply_in_transaction(db,target,profile=PROFILE)=='ARTIFICIAL_LEDGER_APPENDED','EFFECT_DUPLICATE')
            link=event['id']
        else:need(f['target_event'] is None and f['target_sha256'] is None,'NO_EFFECT_REQUIRED')
        db.execute('INSERT INTO source_facts VALUES(?,?,?,?,?,?)',(*event_row(seq,f,rec,APP),link))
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

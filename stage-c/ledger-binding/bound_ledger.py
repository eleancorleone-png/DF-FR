"""Fixed synthetic source receipt -> existing artificial ledger, no transaction service.
One local database and existing posting engine. No new order state machine, money,
transport, credentials, market or general event ingestion.
"""
from pathlib import Path
import argparse
import json
import sqlite3
import sys
from mock_contract import (BOUND_LEDGER_APP,BOUND_LEDGER_SCOPE,LEDGER_APP,ContractError,need,
                           sha,event_row,event_disposition,audit_prefix,transaction,check_integrity)
import ledger_mock as ledger

# Source facts bind exact fixed artificial ledger payload, not any financial intent.
OPEN_HASH=sha(ledger.OPEN)
ALLOC_HASH=sha(ledger.ALLOC)
def fact(id,kind,tid,thash,resolves=None):
    return {'id':id,'kind':kind,'target_event_id':tid,'target_sha256':thash,'resolves':resolves}

OPEN=fact('B01','FIXED_MOCK_CONFIRMED','L01',OPEN_HASH)
UNKNOWN=fact('B02','FIXED_MOCK_UNKNOWN','L02',ALLOC_HASH)
CONFIRMED=fact('B03','FIXED_MOCK_CONFIRMED','L02',ALLOC_HASH,'B02')
FIXED=(OPEN,UNKNOWN,CONFIRMED)
CONFLICT={**CONFIRMED,'target_sha256':'0'*64}
WRONG_HASH=fact('B04','FIXED_MOCK_CONFIRMED','L03','0'*64)
WRONG_TARGET=fact('B04','FIXED_MOCK_CONFIRMED','L99',sha(ledger.REVERSE))
DUPLICATE=fact('B04','FIXED_MOCK_CONFIRMED','L02',ALLOC_HASH,'B02')
WRONG_PREDECESSOR=fact('B03','FIXED_MOCK_CONFIRMED','L02',ALLOC_HASH,'B01')
LABELS={'opening-source':(1,OPEN),'unknown-source':(2,UNKNOWN),'confirmed-source':(3,CONFIRMED),
        'conflicting-source':(3,CONFLICT),'wrong-hash':(4,WRONG_HASH),'wrong-target':(4,WRONG_TARGET),
        'second-confirmation':(4,DUPLICATE),'wrong-predecessor':(3,WRONG_PREDECESSOR)}
TARGETS={'L01':('opening',ledger.OPEN),'L02':('allocation',ledger.ALLOC),'L03':('reverse',ledger.REVERSE)}

def source_receipt(f):
    known=f['kind']=='FIXED_MOCK_CONFIRMED'
    return {'scope':BOUND_LEDGER_SCOPE,'event_id':f['id'],
       'status':'CONFIRMED_MOCK_FACT_LINKED' if known else 'UNKNOWN_MOCK_NO_LEDGER_EFFECT',
       'target_event_id':f['target_event_id'],'target_sha256':f['target_sha256'],
       'external_dispatches':0,'real_orders':0,'real_funds':False}

EXPECTED=[event_row(i,f,source_receipt(f),BOUND_LEDGER_APP) for i,f in enumerate(FIXED,1)]
# Independent fixture-level literal relationship oracle.
LINKS=[('B01','L01'),('B02',None),('B03','L02')]
LEDGER_COUNTS=[0,1,1,2]
POSTING_COUNTS=[0,6,6,12]

def init(path):ledger._init_storage(path,BOUND_LEDGER_APP)

def _audit(db):
    need(db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='source_facts'").fetchone() is not None,
         'BOUND_RECONCILIATION_HOLD')
    ledger_rows,balance=ledger._audit(db)
    source_rows=db.execute('SELECT seq,source_id,payload,payload_sha256,receipt FROM source_facts ORDER BY seq').fetchall()
    n=audit_prefix(source_rows,EXPECTED)
    actual_links=db.execute('SELECT source_id,linked_event FROM source_facts ORDER BY seq').fetchall()
    need(actual_links==LINKS[:n] and len(ledger_rows)==LEDGER_COUNTS[n] and
         db.execute('SELECT COUNT(*) FROM postings').fetchone()[0]==POSTING_COUNTS[n],'BOUND_RECONCILIATION_HOLD')
    # Independently require each confirmed reference to match the existing
    # immutable ledger body hash, and no orphan ledger effect or unknown link.
    linked=db.execute('''SELECT s.source_id,s.payload,e.event_id,e.payload_sha256 FROM source_facts s
       JOIN events e ON e.event_id=s.linked_event ORDER BY s.seq''').fetchall()
    need(len(linked)==len(ledger_rows),'BOUND_RECONCILIATION_HOLD')
    for _,raw,eid,bodyhash in linked:
        f=json.loads(raw)
        need(f['kind']=='FIXED_MOCK_CONFIRMED' and f['target_event_id']==eid and
             f['target_sha256']==bodyhash,'BOUND_RECONCILIATION_HOLD')
    check_integrity(db)
    return source_rows,ledger_rows,balance

def reconcile(path):
    with transaction(path,BOUND_LEDGER_APP) as db:
        src,events,balance=_audit(db)
        return {'scope':BOUND_LEDGER_SCOPE,'status':'BOUND_RECONCILED_SYNTHETIC',
          'source_facts':len(src),'confirmed_links':len(events),'ledger_events':len(events),
          'posting_rows':db.execute('SELECT COUNT(*) FROM postings').fetchone()[0],
          'historical_unknown_facts':db.execute('SELECT COUNT(*) FROM source_facts WHERE linked_event IS NULL').fetchone()[0],
          'unresolved_unknown_facts':sum(f['kind']=='FIXED_MOCK_UNKNOWN' and f['id'] not in
              {x['resolves'] for x in map(lambda row:json.loads(row[2]),src) if x['kind']=='FIXED_MOCK_CONFIRMED'}
              for f in map(lambda row:json.loads(row[2]),src)),
          'balanced_by_unit':{u:sum(balance[a,u] for a in ledger.ACCOUNTS) for u in ledger.SCALES},
          'balances':{a:{u:balance[a,u] for u in ledger.SCALES} for a in ledger.ACCOUNTS},
          'real_orders':0,'real_funds':False,'external_dispatches':0}

def _target(db,f):
    target=f['target_event_id']
    need(target in TARGETS,'BOUND_TARGET_ID_MISMATCH')
    label,event=TARGETS[target]
    need(sha(event)==f['target_sha256'],'BOUND_TARGET_HASH_MISMATCH')
    if f['kind']=='FIXED_MOCK_UNKNOWN':
        need(f['resolves'] is None,'BOUND_PREDECESSOR_MISMATCH')
        return None
    need(f['kind']=='FIXED_MOCK_CONFIRMED','BOUND_FACT_KIND')
    if target!='L01':
        pred=db.execute('SELECT payload,linked_event FROM source_facts WHERE source_id=?',(f['resolves'],)).fetchone()
        need(pred is not None and pred[1] is None,'BOUND_PREDECESSOR_MISMATCH')
        p=json.loads(pred[0])
        need(p['kind']=='FIXED_MOCK_UNKNOWN' and p['target_event_id']==target and
             p['target_sha256']==f['target_sha256'],'BOUND_PREDECESSOR_MISMATCH')
    else:need(f['resolves'] is None,'BOUND_PREDECESSOR_MISMATCH')
    need(db.execute('SELECT 1 FROM source_facts WHERE linked_event=?',(target,)).fetchone() is None,'BOUND_LEDGER_ALREADY_LINKED')
    return label

def apply(path,label,abort=False):
    """Only fixed synthetic fact labels; source and postings in one local transaction."""
    need(type(label) is str and label in LABELS and type(abort) is bool,'FIXED_BOUND_STEP_REQUIRED')
    seq,f=LABELS[label];rec=source_receipt(f)
    with transaction(path,BOUND_LEDGER_APP,'rw') as db:
        src,events,balance=_audit(db)
        old=next((row for row in src if row[1]==f['id']),None)
        if event_disposition(old,seq,len(src),f,rec,BOUND_LEDGER_APP)=='REPLAY_NO_NEW_EFFECT':
            return 'REPLAY_NO_NEW_EFFECT'
        target_label=_target(db,f)
        need(seq<=len(FIXED) and f==FIXED[seq-1],'FIXED_BOUND_STEP_REQUIRED')
        linked=None
        if target_label is not None:
            # Calls original ledger mutation logic within our same transaction.
            result=ledger._apply_in_transaction(db,target_label)
            need(result=='ARTIFICIAL_LEDGER_APPENDED','BOUND_LEDGER_POSTING_CONFLICT')
            linked=f['target_event_id']
        db.execute('INSERT INTO source_facts VALUES(?,?,?,?,?,?)',(*event_row(seq,f,rec,BOUND_LEDGER_APP),linked))
        _audit(db)
        if abort:raise ContractError('SYNTHETIC_BOUND_LOCAL_ABORT')
        return rec['status']


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest='action',required=True)
    for name in ('init','reconcile'):sub.add_parser(name).add_argument('database',type=Path)
    q=sub.add_parser('step');q.add_argument('database',type=Path);q.add_argument('label',choices=tuple(LABELS));q.add_argument('--fixture-abort',action='store_true')
    a=p.parse_args(argv)
    try:
        if a.action=='init':
            init(a.database);out={'status':'BOUND_MOCK_CREATED','scope':BOUND_LEDGER_SCOPE,'real_orders':0}
        elif a.action=='reconcile':out=reconcile(a.database)
        else:out={'status':apply(a.database,a.label,a.fixture_abort),'scope':BOUND_LEDGER_SCOPE,'real_orders':0}
    except ContractError as exc:
        print(json.dumps({'status':'REFUSED','reason':str(exc),'real_orders':0},sort_keys=True),file=sys.stderr);return 2
    except (OSError,sqlite3.Error,ValueError,TypeError):
        print(json.dumps({'status':'REFUSED','reason':'BOUND_MOCK_REJECTED','real_orders':0},sort_keys=True),file=sys.stderr);return 2
    print(json.dumps(out,sort_keys=True));return 0

if __name__=='__main__':raise SystemExit(main())

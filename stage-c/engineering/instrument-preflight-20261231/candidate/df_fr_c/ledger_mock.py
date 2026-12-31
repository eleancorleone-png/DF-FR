"""Fixed artificial multi-unit ledger; no order state machine or actual accounting.
Only enumerated fixture labels append local, balanced, artificial bookkeeping facts.
"""
from decimal import Decimal
from dataclasses import dataclass
from pathlib import Path
import json
import os
import re
import sqlite3
from .mock_contract import (LEDGER_APP,BOUND_LEDGER_APP,EFFECT_LEDGER_APP,UNKNOWN_EFFECT_APP,DYNAMIC_APP,LEDGER_SCOPE,VERSION,MAX_INT,ContractError,need,unit,
                           event_row,event_disposition,audit_prefix,transaction,check_integrity)
from .ledger_oracle import POSTINGS,BALANCES,REVERSE_LINKS

SCALES={'COUPON':3,'PAPER':2,'STAMP':4}
ACCOUNTS=('origin','wallet','storage','fee-sink')
KEYS={(a,u) for a in ACCOUNTS for u in SCALES}
def line(account,u,side,value):return {'account':account,'unit':u,'side':side,'amount':value}
def entry(eid,kind,rows,reverse_of=None):
    return {'id':eid,'kind':kind,'reverse_of':reverse_of,'postings':rows}

OPEN=entry('L01','opening',[line('origin','COUPON','debit','1.000'),line('wallet','COUPON','credit','1.000'),
     line('origin','PAPER','debit','20.00'),line('wallet','PAPER','credit','20.00'),
     line('origin','STAMP','debit','3.0000'),line('wallet','STAMP','credit','3.0000')])
ALLOC=entry('L02','allocation',[line('wallet','COUPON','debit','0.250'),line('storage','COUPON','credit','0.250'),
     line('wallet','PAPER','debit','5.50'),line('storage','PAPER','credit','5.50'),
     line('wallet','STAMP','debit','0.1250'),line('fee-sink','STAMP','credit','0.1250')])
REVERSE=entry('L03','reverse',[line('wallet','COUPON','credit','0.250'),line('storage','COUPON','debit','0.250'),
     line('wallet','PAPER','credit','5.50'),line('storage','PAPER','debit','5.50'),
     line('wallet','STAMP','credit','0.1250'),line('fee-sink','STAMP','debit','0.1250')],reverse_of='L02')
REPLACE=entry('L04','allocation',[line('wallet','COUPON','debit','0.200'),line('storage','COUPON','credit','0.200'),
     line('wallet','PAPER','debit','5.00'),line('storage','PAPER','credit','5.00'),
     line('wallet','STAMP','debit','0.1000'),line('fee-sink','STAMP','credit','0.1000')])
FIXED=(OPEN,ALLOC,REVERSE,REPLACE)
CONFLICT={**ALLOC,'kind':'opening'}
SECOND_REVERSE={**REVERSE,'id':'L05'}
WRONG_TARGET={**REVERSE,'id':'L05','reverse_of':'L01'}
WRONG_INVERSE={**REVERSE,'id':'L05','reverse_of':'L04'}
LABELS={'opening':(1,OPEN),'allocation':(2,ALLOC),'reverse':(3,REVERSE),'replacement':(4,REPLACE),
        'conflict':(2,CONFLICT),'repeat-reverse':(5,SECOND_REVERSE),'wrong-target':(5,WRONG_TARGET),
        'wrong-inverse':(5,WRONG_INVERSE)}

def ticks(value,u):
    need(type(u) is str and u in SCALES,'ARTIFICIAL_UNIT_INVALID')
    need(type(value) is str and len(value)<=32 and re.fullmatch(r'(0|[1-9][0-9]*)(\.[0-9]+)?',value) is not None,
         'DECIMAL_TEXT_REQUIRED_NONNEGATIVE')
    scale=SCALES[u]
    need(len(value.partition('.')[2])<=scale,'ARTIFICIAL_PRECISION_MISMATCH')
    # Decimal ratio avoids float conversion and ambient context rounding.
    num,den=Decimal(value).as_integer_ratio();q,r=divmod(num*10**scale,den)
    need(r==0,'ARTIFICIAL_PRECISION_MISMATCH');return unit(q,1)

def signed(value):
    need(type(value) is int and -MAX_INT<=value<=MAX_INT,'ARTIFICIAL_SIGNED_OVERFLOW')
    return value

def normalize(event):
    need(type(event) is dict and set(event)=={'id','kind','reverse_of','postings'},'ARTIFICIAL_EVENT_SHAPE')
    need(type(event['id']) is str and re.fullmatch(r'L[0-9]{2}',event['id']) is not None,'ARTIFICIAL_EVENT_ID')
    kind=event['kind'];target=event['reverse_of']
    need(kind in ('opening','allocation','reverse'),'ARTIFICIAL_KIND')
    need((kind=='reverse' and type(target) is str and re.fullmatch(r'L[0-9]{2}',target) and target!=event['id']) or
         (kind!='reverse' and target is None),'ARTIFICIAL_REVERSE_ID')
    rows=event['postings']
    need(type(rows) is list and 2<=len(rows)<=12,'ARTIFICIAL_POSTING_COUNT')
    total={};result=[];seen=set()
    for row in rows:
        need(type(row) is dict and set(row)=={'account','unit','side','amount'},'ARTIFICIAL_POSTING_SHAPE')
        a,u,side=row['account'],row['unit'],row['side']
        need(type(a) is str and type(u) is str and (a,u) in KEYS,'ARTIFICIAL_ACCOUNT_UNIT_INVALID')
        need((a,u) not in seen,'ARTIFICIAL_DUPLICATE_LINE');seen.add((a,u))
        need(side in ('debit','credit'),'ARTIFICIAL_DIRECTION')
        n=ticks(row['amount'],u);delta=n if side=='credit' else -n
        result.append((a,u,delta));total[u]=total.get(u,0)+delta
    need(all(x==0 for x in total.values()),'ARTIFICIAL_UNIT_NOT_BALANCED')
    return result

def project_balances(balances,rows):
    """Exact per-unit projection, no FX, venue or order knowledge."""
    need(set(balances)==KEYS,'ARTIFICIAL_BALANCE_KEYS')
    b={k:signed(v) for k,v in balances.items()}
    for a,u,d in rows:
        key=(a,u);need(key in b,'ARTIFICIAL_ACCOUNT_UNIT_INVALID')
        b[key]=signed(b[key]+signed(d))
    need(all(v>=0 for (a,u),v in b.items() if a!='origin'),'ARTIFICIAL_BALANCE_NEGATIVE')
    need(all(sum(v for (a,unit_),v in b.items() if unit_==u)==0 for u in SCALES),'ARTIFICIAL_BALANCE_NOT_ZERO')
    return b

def receipt(event,scope=LEDGER_SCOPE):
    return {'scope':scope,'event_id':event['id'],'status':'ARTIFICIAL_LEDGER_APPENDED',
            'reverses':event['reverse_of'],'posting_count':len(event['postings']),
            'external_dispatches':0,'real_orders':0,'real_funds':False}

@dataclass(frozen=True)
class FixedProfile:
    # Internal fixed literals, not a caller-provided configuration or new venue.
    app: int
    scope: str
    fixed: tuple
    labels: dict
    postings: tuple
    balances: tuple
    reverse_links: tuple

    def expected(self):
        return [event_row(i,e,receipt(e,self.scope),self.app) for i,e in enumerate(self.fixed,1)]

DEFAULT_PROFILE=FixedProfile(LEDGER_APP,LEDGER_SCOPE,FIXED,LABELS,tuple(POSTINGS),tuple(BALANCES),tuple(REVERSE_LINKS))
EXPECTED=DEFAULT_PROFILE.expected()

def init(path):return _init_storage(path,LEDGER_APP)

def _init_storage(path,app):
    need(app in (LEDGER_APP,BOUND_LEDGER_APP,EFFECT_LEDGER_APP,UNKNOWN_EFFECT_APP,DYNAMIC_APP),'FIXED_LEDGER_IDENTITY_REQUIRED')
    fd=os.open(Path(path),os.O_CREAT|os.O_EXCL|os.O_RDWR,0o600);os.close(fd)
    db=sqlite3.connect(path,isolation_level=None)
    try:
        db.execute('PRAGMA journal_mode=DELETE');db.execute('PRAGMA synchronous=FULL')
        db.executescript(f"""BEGIN IMMEDIATE;
           PRAGMA application_id={app};PRAGMA user_version={VERSION};
           CREATE TABLE events(seq INTEGER PRIMARY KEY,event_id TEXT UNIQUE NOT NULL,
             payload TEXT NOT NULL,payload_sha256 TEXT NOT NULL,receipt TEXT NOT NULL,
             reverse_of TEXT UNIQUE REFERENCES events(event_id));
           CREATE TABLE postings(event_id TEXT NOT NULL REFERENCES events(event_id),ordinal INTEGER NOT NULL,
             mock_account TEXT NOT NULL,unit TEXT NOT NULL,delta INTEGER NOT NULL CHECK(typeof(delta)='integer'),
             PRIMARY KEY(event_id,ordinal));
           CREATE TABLE balances(mock_account TEXT,unit TEXT,amount INTEGER NOT NULL CHECK(typeof(amount)='integer'),
             PRIMARY KEY(mock_account,unit));""")
        if app in (BOUND_LEDGER_APP,EFFECT_LEDGER_APP,UNKNOWN_EFFECT_APP,DYNAMIC_APP):
            db.execute('''CREATE TABLE source_facts(seq INTEGER PRIMARY KEY,source_id TEXT UNIQUE NOT NULL,
             payload TEXT NOT NULL,payload_sha256 TEXT NOT NULL,receipt TEXT NOT NULL,
             linked_event TEXT UNIQUE REFERENCES events(event_id))''')
        db.executemany('INSERT INTO balances VALUES(?,?,0)',sorted(KEYS));db.commit()
    finally:db.close()

def _read_balances(db):
    return {(a,u):v for a,u,v in db.execute('SELECT mock_account,unit,amount FROM balances')}

def _audit(db,profile=DEFAULT_PROFILE):
    app=db.execute("PRAGMA application_id").fetchone()[0]
    need((profile is DEFAULT_PROFILE and app in (LEDGER_APP,BOUND_LEDGER_APP)) or
         (profile.app==app and app in (EFFECT_LEDGER_APP,UNKNOWN_EFFECT_APP,DYNAMIC_APP)),'FIXED_LEDGER_PROFILE_IDENTITY_REQUIRED')
    rows=db.execute('SELECT seq,event_id,payload,payload_sha256,receipt FROM events ORDER BY seq').fetchall()
    n=audit_prefix(rows,profile.expected())
    need(db.execute('SELECT reverse_of FROM events ORDER BY seq').fetchall()==[(v,) for v in profile.reverse_links[:n]],
         'MOCK_RECONCILIATION_HOLD')
    expect=[(event['id'],i,a,u,d) for event,p in zip(profile.fixed[:n],profile.postings[:n]) for i,(a,u,d) in enumerate(p)]
    got=db.execute('SELECT p.event_id,p.ordinal,p.mock_account,p.unit,p.delta FROM postings p JOIN events e USING(event_id) ORDER BY seq,ordinal').fetchall()
    need(got==expect,'MOCK_RECONCILIATION_HOLD')
    balance=_read_balances(db)
    need(set(balance)==KEYS and {k:v for k,v in balance.items() if v}==profile.balances[n],
         'MOCK_RECONCILIATION_HOLD')
    need(all(type(v) is int for v in balance.values()),'MOCK_RECONCILIATION_HOLD')
    need(all(sum(v for (a,unit_),v in balance.items() if unit_==u)==0 for u in SCALES),'MOCK_RECONCILIATION_HOLD')
    check_integrity(db)
    return rows,balance

def reconcile(path):
    with transaction(path,LEDGER_APP) as db:
        rows,b=_audit(db)
        return {'scope':LEDGER_SCOPE,'status':'ARTIFICIAL_LEDGER_RECONCILED','events':len(rows),
         'postings':db.execute('SELECT COUNT(*) FROM postings').fetchone()[0],
         'balances':{a:{u:b[a,u] for u in SCALES} for a in ACCOUNTS},
         'balanced_by_unit':{u:sum(b[a,u] for a in ACCOUNTS) for u in SCALES},'real_orders':0,'real_funds':False}

def _require_inverse(db,event,rows):
    target=event['reverse_of']
    prior=db.execute('SELECT payload FROM events WHERE event_id=?',(target,)).fetchone()
    need(prior is not None and json.loads(prior[0])['kind']=='allocation','ARTIFICIAL_REVERSE_TARGET')
    need(db.execute('SELECT 1 FROM events WHERE reverse_of=?',(target,)).fetchone() is None,'ARTIFICIAL_ALREADY_REVERSED')
    previous=db.execute('SELECT mock_account,unit,delta FROM postings WHERE event_id=? ORDER BY ordinal',(target,)).fetchall()
    need(sorted(rows)==sorted((a,u,-d) for a,u,d in previous),'ARTIFICIAL_REVERSE_NOT_EXACT')

def apply(path,label,abort=False):
    with transaction(path,LEDGER_APP,'rw') as db:
        return _apply_in_transaction(db,label,abort)

def _apply_in_transaction(db,label,abort=False,profile=DEFAULT_PROFILE):
    need(type(label) is str and label in profile.labels and type(abort) is bool,'FIXED_LEDGER_STEP_REQUIRED')
    seq,event=profile.labels[label];rec=receipt(event,profile.scope)
    prior,b=_audit(db,profile)
    existing=next((row for row in prior if row[1]==event['id']),None)
    if event_disposition(existing,seq,len(prior),event,rec,profile.app)=='REPLAY_NO_NEW_EFFECT':
        return 'REPLAY_NO_NEW_EFFECT'
    rows=normalize(event)
    if event['kind']=='reverse':_require_inverse(db,event,rows)
    need(seq<=len(profile.fixed) and event==profile.fixed[seq-1],'FIXED_LEDGER_STEP_REQUIRED')
    balances=project_balances(b,rows)
    db.execute('INSERT INTO events VALUES(?,?,?,?,?,?)',(*event_row(seq,event,rec,profile.app),event['reverse_of']))
    db.executemany('INSERT INTO postings VALUES(?,?,?,?,?)',[(event['id'],i,*p) for i,p in enumerate(rows)])
    db.executemany('UPDATE balances SET amount=? WHERE mock_account=? AND unit=?',[(v,a,u) for (a,u),v in balances.items()])
    _audit(db,profile)
    if abort:raise ContractError('SYNTHETIC_LOCAL_ABORT')
    return 'ARTIFICIAL_LEDGER_APPENDED'

"""DF-FR isolated C MOCK fixture, NOT a real execution service.

Only predetermined artificial coupon events, integer bookkeeping units, and
local SQLite. No market/strategy, account identifiers, networking, execution
adapters or real capital. The in-process mock is an event source, not a matcher.
"""
import argparse
from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import sys

APP_ID=0x4446434D  # distinct from A/B 0x44465231
VERSION=1
SCOPE="STAGE_C_ISOLATED_FIXED_MOCK_NO_FUNDS"
INITIAL=1000
MAX_EXPOSURE=150
FIXED_PRICE=25
STEPS=(
    ("admit-a",{"id":"f01","kind":"admit","order":"A","quantity":4}),
    ("fill-a-1",{"id":"f02","kind":"fill","order":"A","quantity":1,"fee":1}),
    ("admit-over-limit",{"id":"f03","kind":"admit","order":"X","quantity":10}),
    ("admit-b",{"id":"f04","kind":"admit","order":"B","quantity":2}),
    ("fill-a-2",{"id":"f05","kind":"fill","order":"A","quantity":3,"fee":1}),
    ("stop",{"id":"f06","kind":"stop"}),
    ("admit-after-stop",{"id":"f07","kind":"admit","order":"Y","quantity":1}),
    ("late-fill-b",{"id":"f08","kind":"fill","order":"B","quantity":1,"fee":1}),
    ("cancel-b",{"id":"f09","kind":"cancel","order":"B"}),
)
# Fixed conflicting duplicate test only. Not reachable via arbitrary input.
CONFLICT={"id":"f02","kind":"fill","order":"A","quantity":2,"fee":1}

class MockError(ValueError):pass

def canonical(o):
    return json.dumps(o,sort_keys=True,separators=(",",":"),allow_nan=False)

def sha(o):
    return hashlib.sha256(canonical(o).encode()).hexdigest()

@contextmanager
def opened(path,mode):
    try:
        db=sqlite3.connect(Path(path).resolve().as_uri()+"?mode="+mode,uri=True,isolation_level=None,timeout=5)
    except sqlite3.Error:
        raise MockError("DATABASE_UNAVAILABLE") from None
    try:
        if db.execute("PRAGMA application_id").fetchone()!=(APP_ID,) or db.execute("PRAGMA user_version").fetchone()!=(VERSION,):
            raise MockError("MOCK_DATABASE_IDENTITY_MISMATCH")
        db.execute("PRAGMA foreign_keys=ON")
        if mode=="rw":db.execute("PRAGMA synchronous=FULL")
        else:db.execute("PRAGMA query_only=ON")
        yield db
    except sqlite3.Error:
        raise MockError("DATABASE_ERROR") from None
    finally:
        db.close()

def init(path):
    fd=os.open(path,os.O_CREAT|os.O_EXCL|os.O_RDWR,0o600);os.close(fd)
    db=sqlite3.connect(path,isolation_level=None)
    try:
        db.execute("PRAGMA journal_mode=DELETE")
        db.execute("PRAGMA synchronous=FULL")
        db.executescript(f"""
        BEGIN IMMEDIATE;
        PRAGMA application_id={APP_ID};
        PRAGMA user_version={VERSION};
        CREATE TABLE state(id INTEGER PRIMARY KEY CHECK(id=1),cash INTEGER NOT NULL,units INTEGER NOT NULL,
            halted INTEGER NOT NULL CHECK(halted IN (0,1)));
        INSERT INTO state VALUES(1,{INITIAL},0,0);
        CREATE TABLE orders(mock_id TEXT PRIMARY KEY,requested INTEGER NOT NULL,filled INTEGER NOT NULL,
             status TEXT NOT NULL CHECK(status IN ('OPEN','PARTIAL','FILLED','CANCELLED')));
        CREATE TABLE events(seq INTEGER PRIMARY KEY,event_id TEXT NOT NULL UNIQUE,payload TEXT NOT NULL,
             payload_sha256 TEXT NOT NULL,receipt TEXT NOT NULL);
        CREATE TABLE ledger(event_id TEXT PRIMARY KEY REFERENCES events(event_id),
             mock_id TEXT NOT NULL REFERENCES orders(mock_id),cash_delta INTEGER NOT NULL,unit_delta INTEGER NOT NULL,
             synthetic_fee INTEGER NOT NULL);
        COMMIT;
        """)
    finally:db.close()
    return {"status":"MOCK_CREATED","scope":SCOPE,"real_orders":0}

def risk_decision(cash,units,halted,open_remaining,proposed):
    """Independent synthetic admission check; no access to a venue."""
    if halted:return "REFUSED_STOPPED"
    if (units+open_remaining+proposed)*FIXED_PRICE>MAX_EXPOSURE:
        return "REFUSED_FIXTURE_EXPOSURE"
    # Conservative 1 bookkeeping unit per remaining coupon as fee reserve.
    if (open_remaining+proposed)*(FIXED_PRICE+1)>cash:
        return "REFUSED_FIXTURE_CASH"
    return "ACCEPTED_MOCK"

def _receipt(event,status):
    return {"scope":SCOPE,"event_id":event["id"],"status":status,"real_orders":0}

# Independent fixed oracle: literal expected state and effects, not calculated by risk/ledger logic.
# (cash, units, halt, [mock order requested/filled/status], cumulative synthetic effects)
EXPECT=(
 (1000,0,0,[],[]),
 (1000,0,0,[("A",4,0,"OPEN")],[]),
 (974,1,0,[("A",4,1,"PARTIAL")],[("f02","A",-26,1,1)]),
 (974,1,0,[("A",4,1,"PARTIAL")],[("f02","A",-26,1,1)]),
 (974,1,0,[("A",4,1,"PARTIAL"),("B",2,0,"OPEN")],[("f02","A",-26,1,1)]),
 (898,4,0,[("A",4,4,"FILLED"),("B",2,0,"OPEN")],[("f02","A",-26,1,1),("f05","A",-76,3,1)]),
 (898,4,1,[("A",4,4,"FILLED"),("B",2,0,"OPEN")],[("f02","A",-26,1,1),("f05","A",-76,3,1)]),
 (898,4,1,[("A",4,4,"FILLED"),("B",2,0,"OPEN")],[("f02","A",-26,1,1),("f05","A",-76,3,1)]),
 (872,5,1,[("A",4,4,"FILLED"),("B",2,1,"PARTIAL")],[("f02","A",-26,1,1),("f05","A",-76,3,1),("f08","B",-26,1,1)]),
 (872,5,1,[("A",4,4,"FILLED"),("B",2,1,"CANCELLED")],[("f02","A",-26,1,1),("f05","A",-76,3,1),("f08","B",-26,1,1)]),
)
STATUSES=("ACCEPTED_MOCK","PARTIAL","REFUSED_FIXTURE_EXPOSURE","ACCEPTED_MOCK","FILLED","STOPPED","REFUSED_STOPPED","PARTIAL","CANCELLED")

def _audit(db):
    events=db.execute("SELECT seq,event_id,payload,payload_sha256,receipt FROM events ORDER BY seq").fetchall()
    if len(events)>len(STEPS):raise MockError("MOCK_RECONCILIATION_HOLD")
    for i,row in enumerate(events):
        expected=STEPS[i][1]
        if row!=(i+1,expected["id"],canonical(expected),sha(expected),canonical(_receipt(expected,STATUSES[i]))):
            raise MockError("MOCK_RECONCILIATION_HOLD")
    cash,units,halt,orders,ledger=EXPECT[len(events)]
    actualstate=db.execute("SELECT cash,units,halted FROM state ORDER BY id").fetchall()
    actualorders=db.execute("SELECT mock_id,requested,filled,status FROM orders ORDER BY mock_id").fetchall()
    actualledger=db.execute("SELECT event_id,mock_id,cash_delta,unit_delta,synthetic_fee FROM ledger ORDER BY event_id").fetchall()
    if actualstate!=[(cash,units,halt)] or actualorders!=orders or actualledger!=ledger:
        raise MockError("MOCK_RECONCILIATION_HOLD")
    if INITIAL+sum(v[2] for v in actualledger)!=cash or sum(v[3] for v in actualledger)!=units:
        raise MockError("MOCK_RECONCILIATION_HOLD")
    if db.execute("PRAGMA foreign_key_check").fetchone() is not None:
        raise MockError("MOCK_RECONCILIATION_HOLD")
    return {"status":"MOCK_RECONCILED_SCOPED","scope":SCOPE,"committed_events":len(events),
           "ledger_effects":len(ledger),"mock_cash_units":cash,"mock_coupon_units":units,
           "halted":bool(halt),"open_mock_orders":sum(o[3] in ("OPEN","PARTIAL") for o in orders),
           "synthetic_fee_units":sum(v[4] for v in ledger),"real_orders":0,"real_funds":False}

def reconcile(path):
    with opened(path,"ro") as db:
        db.execute("BEGIN")
        if db.execute("PRAGMA integrity_check").fetchone()!=("ok",):raise MockError("MOCK_RECONCILIATION_HOLD")
        result=_audit(db)
        db.commit()
        return result

def apply(path,step,fault="none"):
    """Only frozen fixture step names. Fault controls apply to local SQLite mock only."""
    if step=="conflict-fill-a-1":expected_step=None; event=CONFLICT
    else:
        expected_step=next((i for i,(name,_) in enumerate(STEPS,1) if name==step),None)
        if expected_step is None:raise MockError("UNKNOWN_FIXED_FIXTURE_STEP")
        event=STEPS[expected_step-1][1]
    if fault not in ("none","precommit","postcommit"):raise MockError("UNSUPPORTED_FIXTURE_FAULT")
    with opened(path,"rw") as db:
        db.execute("BEGIN IMMEDIATE")
        previous=_audit(db)
        old=db.execute("SELECT payload_sha256,receipt FROM events WHERE event_id=?",(event["id"],)).fetchone()
        if old:
            if old[0]!=sha(event):raise MockError("MOCK_EVENT_ID_CONFLICT")
            db.commit()
            return {"status":"REPLAY_NO_NEW_EFFECT","receipt":json.loads(old[1]),"scope":SCOPE,"real_orders":0}
        if expected_step!=previous["committed_events"]+1:raise MockError("MOCK_STEP_OUT_OF_ORDER")
        cash,units,halted=db.execute("SELECT cash,units,halted FROM state").fetchone()
        kind=event["kind"]
        effect=None
        if kind=="admit":
            remaining=db.execute("SELECT COALESCE(SUM(requested-filled),0) FROM orders WHERE status IN ('OPEN','PARTIAL')").fetchone()[0]
            status=risk_decision(cash,units,halted,remaining,event["quantity"])
            if status=="ACCEPTED_MOCK":
                db.execute("INSERT INTO orders VALUES(?,?,0,'OPEN')",(event["order"],event["quantity"]))
        elif kind=="fill":
            requested,filled,state=db.execute("SELECT requested,filled,status FROM orders WHERE mock_id=?",(event["order"],)).fetchone()
            q,fee=event["quantity"],event["fee"]
            cost=q*FIXED_PRICE+fee
            # Stop rejects new admissions. Existing predetermined mock facts still settle.
            if state not in ("OPEN","PARTIAL") or q>requested-filled or cost>cash:
                raise MockError("MOCK_FILL_STATE_CONFLICT")
            status="FILLED" if filled+q==requested else "PARTIAL"
            db.execute("UPDATE orders SET filled=?,status=? WHERE mock_id=?",(filled+q,status,event["order"]))
            db.execute("UPDATE state SET cash=?,units=? WHERE id=1",(cash-cost,units+q))
            effect=(event["id"],event["order"],-cost,q,fee)
        elif kind=="cancel":
            res=db.execute("UPDATE orders SET status='CANCELLED' WHERE mock_id=? AND status IN ('OPEN','PARTIAL')",(event["order"],))
            if res.rowcount!=1:raise MockError("MOCK_CANCEL_CONFLICT")
            status="CANCELLED"
        elif kind=="stop":
            db.execute("UPDATE state SET halted=1 WHERE id=1")
            status="STOPPED"  # no assertion that existing orders/positions are closed
        else:raise MockError("UNKNOWN_FIXED_FIXTURE_STEP")
        receipt=_receipt(event,status)
        db.execute("INSERT INTO events VALUES(?,?,?,?,?)",(expected_step,event["id"],canonical(event),sha(event),canonical(receipt)))
        if effect is not None:db.execute("INSERT INTO ledger VALUES(?,?,?,?,?)",effect)
        _audit(db)
        if fault=="precommit":os._exit(72)
        db.commit()
        if fault=="postcommit":os._exit(71)
        return receipt

def main():
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="action",required=True)
    for name in ("init","reconcile"):
        sub.add_parser(name).add_argument("database")
    a=sub.add_parser("step")
    a.add_argument("database")
    a.add_argument("fixture_step",choices=[name for name,_ in STEPS]+["conflict-fill-a-1"])
    a.add_argument("--fixture-fault",choices=("none","precommit","postcommit"),default="none")
    o=p.parse_args()
    try:
        result=init(o.database) if o.action=="init" else reconcile(o.database) if o.action=="reconcile" else apply(o.database,o.fixture_step,o.fixture_fault)
    except MockError as e:
        # Only the module's fixed error reason, no source path/records.
        print(str(e),file=sys.stderr);raise SystemExit(2)
    except (OSError,sqlite3.Error,ValueError,TypeError):
        print("MOCK_FIXTURE_REJECTED",file=sys.stderr);raise SystemExit(2)
    print(json.dumps(result,sort_keys=True))
if __name__=="__main__":main()

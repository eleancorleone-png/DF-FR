"""One fixed, artificial unresolved-receipt experiment; no external transmission.

Reuses the pinned original C mock's canonical hash, exact integer units, risk
check and single-host transaction/receipt discipline. The only source called
"confirmed" is a predetermined in-process synthetic fact. This tests neither
real external acknowledgement nor exchange semantics. No general order input.
"""
import argparse
from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import sys
import types

BASE_PIN="4ca5ce8fb8112dfebe53bd5b2f4da03e376c1dbb3ee54a68440fefa9c15c876e"
SCOPE="STAGE_C_FIXED_UNKNOWN_MOCK_NOT_EXTERNAL_EXECUTION"
APP_ID=0x4446554D
VERSION=1
class UnknownError(ValueError):pass

def base_module(path=None):
    path=Path(path) if path else Path(__file__).resolve().parent.parent/"mock/c_mock.py"
    source=path.read_bytes()
    if hashlib.sha256(source).hexdigest()!=BASE_PIN:raise UnknownError("BASE_PIN_MISMATCH")
    module=types.ModuleType("fixed_c_mock")
    exec(compile(source,"pinned_c_mock.py","exec"),module.__dict__)
    return module

# Every fact below is artificial and predeclared, not an exchange message.
STEPS=(
 ("record-unknown-intent",{"id":"u01","kind":"local_intent","fixture_id":"coupon-X","quantity":3,"source":"FIXED_AMBIGUOUS_OUTCOME"}),
 ("missing-evidence",{"id":"u02","kind":"missing","fixture_id":"coupon-X","source":"FIXED_ABSENCE"}),
 ("conflicting-evidence",{"id":"u03","kind":"conflict","fixture_id":"coupon-WRONG","quantity":9,"source":"FIXED_CONTRADICTORY_EVIDENCE"}),
 ("refuse-blind-reissue",{"id":"u04","kind":"blind_reissue","fixture_id":"coupon-X","source":"FIXED_CONTROL"}),
 ("refuse-new-risk",{"id":"u05","kind":"new_risk","quantity_cases":[1,4],"source":"FIXED_CONTROL"}),
 ("unknown-cancel-ack",{"id":"u06","kind":"cancel_unknown","fixture_id":"coupon-X","source":"FIXED_CANCEL_ACK_ABSENT"}),
 ("confirmed-late-partial",{"id":"u07","kind":"confirmed_partial","fixture_id":"coupon-X","quantity":2,"fee":1,"source":"FIXTURE_CONFIRMED_FACT"}),
 ("confirmed-cancel-remainder",{"id":"u08","kind":"confirmed_cancel","fixture_id":"coupon-X","quantity":1,"source":"FIXTURE_CONFIRMED_FACT"}),
)
CONFLICT={**STEPS[6][1],"quantity":1}
# Literal independent oracle; never calls admission or transaction-effect functions.
# cash, holding, unresolved remainder, conservative cash reserve, phase, ledger rows
EXPECT=(
 (1000,0,0,0,"EMPTY",[]),
 (1000,0,3,78,"UNKNOWN",[]),
 (1000,0,3,78,"UNKNOWN",[]),
 (1000,0,3,78,"UNKNOWN",[]),
 (1000,0,3,78,"UNKNOWN",[]),
 (1000,0,3,78,"UNKNOWN",[]),
 (1000,0,3,78,"UNKNOWN_CANCEL",[]),
 (949,2,1,26,"PARTIAL_UNKNOWN_REMAINDER",[("u07",-51,2,1)]),
 (949,2,0,0,"CONFIRMED_CANCELLED_REMAINDER",[("u07",-51,2,1)]),
)
STATUSES=("UNKNOWN_RECORDED","HOLD_MISSING_EVIDENCE","HOLD_CONFLICTING_EVIDENCE","REFUSED_BLIND_REISSUE",
          "REFUSED_NEW_RISK_UNKNOWN","HOLD_CANCEL_ACK_UNKNOWN","CONFIRMED_MOCK_PARTIAL",
          "CONFIRMED_MOCK_CANCEL_REMAINDER")
def receipt(event,status):
    r={"scope":SCOPE,"event_id":event["id"],"status":status,"external_dispatches":0,"real_orders":0}
    if status=="REFUSED_NEW_RISK_UNKNOWN":
        r["capacity_control"]={"quantity_1":"ACCEPTED_MOCK","quantity_4":"REFUSED_FIXTURE_EXPOSURE"}
    return r

@contextmanager
def opened(path,mode):
    try:db=sqlite3.connect(Path(path).resolve().as_uri()+"?mode="+mode,uri=True,isolation_level=None,timeout=5)
    except sqlite3.Error:raise UnknownError("DATABASE_UNAVAILABLE") from None
    try:
        if db.execute("PRAGMA application_id").fetchone()!=(APP_ID,) or db.execute("PRAGMA user_version").fetchone()!=(VERSION,):
            raise UnknownError("UNKNOWN_FIXTURE_DATABASE_IDENTITY_MISMATCH")
        db.execute("PRAGMA foreign_keys=ON")
        if mode=="rw":db.execute("PRAGMA synchronous=FULL")
        else:db.execute("PRAGMA query_only=ON")
        yield db
    except sqlite3.Error:raise UnknownError("DATABASE_ERROR") from None
    finally:db.close()

def init(path,base):
    fd=os.open(path,os.O_CREAT|os.O_EXCL|os.O_RDWR,0o600);os.close(fd)
    db=sqlite3.connect(path,isolation_level=None)
    try:
        db.execute("PRAGMA journal_mode=DELETE");db.execute("PRAGMA synchronous=FULL")
        db.executescript(f"""
          BEGIN IMMEDIATE;
          PRAGMA application_id={APP_ID};
          PRAGMA user_version={VERSION};
          CREATE TABLE state(id INTEGER PRIMARY KEY CHECK(id=1),cash INTEGER NOT NULL,holding INTEGER NOT NULL,
              remainder INTEGER NOT NULL,reserve INTEGER NOT NULL,phase TEXT NOT NULL);
          INSERT INTO state VALUES(1,{base.INITIAL},0,0,0,'EMPTY');
          CREATE TABLE events(seq INTEGER PRIMARY KEY,event_id TEXT NOT NULL UNIQUE,body TEXT NOT NULL,
               body_sha TEXT NOT NULL,receipt TEXT NOT NULL);
          CREATE TABLE ledger(event_id TEXT PRIMARY KEY REFERENCES events(event_id),cash_delta INTEGER NOT NULL,
               quantity_delta INTEGER NOT NULL,synthetic_fee INTEGER NOT NULL);
          COMMIT;
        """)
    finally:db.close()
    return {"status":"UNKNOWN_MOCK_CREATED","scope":SCOPE,"external_dispatches":0,"real_orders":0}

def audit(db,base):
    events=db.execute("SELECT seq,event_id,body,body_sha,receipt FROM events ORDER BY seq").fetchall()
    n=len(events)
    if n>len(STEPS):raise UnknownError("MOCK_RECONCILIATION_HOLD")
    for i,row in enumerate(events):
        expected=STEPS[i][1]
        if row!=(i+1,expected["id"],base.canonical(expected),base.sha(expected),base.canonical(receipt(expected,STATUSES[i]))):
            raise UnknownError("MOCK_RECONCILIATION_HOLD")
    cash,holding,remainder,reserve,phase,effects=EXPECT[n]
    st=db.execute("SELECT cash,holding,remainder,reserve,phase FROM state").fetchall()
    ledger=db.execute("SELECT event_id,cash_delta,quantity_delta,synthetic_fee FROM ledger ORDER BY event_id").fetchall()
    if st!=[(cash,holding,remainder,reserve,phase)] or ledger!=effects or db.execute("PRAGMA foreign_key_check").fetchone() is not None:
        raise UnknownError("MOCK_RECONCILIATION_HOLD")
    if base.INITIAL+sum(x[1] for x in ledger)!=cash or sum(x[2] for x in ledger)!=holding:
        raise UnknownError("MOCK_RECONCILIATION_HOLD")
    if reserve!=remainder*26 or reserve>cash:
        raise UnknownError("MOCK_RECONCILIATION_HOLD")
    unresolved=phase in {"UNKNOWN","UNKNOWN_CANCEL","PARTIAL_UNKNOWN_REMAINDER"}
    return {"scope":SCOPE,"status":"MOCK_UNKNOWN_HOLD" if unresolved else "MOCK_RECONCILED_SCOPED",
       "events":n,"phase":phase,"unknown":unresolved,"mock_cash_units":cash,"mock_holding_units":holding,
       "unresolved_quantity":remainder,"conservative_cash_reserve":reserve,
       "available_mock_cash":cash-reserve,"ledger_effects":len(ledger),"synthetic_fee_units":sum(x[3] for x in ledger),
       "external_dispatches":0,"real_orders":0,"real_funds":False}

def reconcile(path,base):
    with opened(path,"ro") as db:
        db.execute("BEGIN")
        if db.execute("PRAGMA integrity_check").fetchone()!=("ok",):raise UnknownError("MOCK_RECONCILIATION_HOLD")
        result=audit(db,base);db.commit();return result

def apply(path,base,name,fault="none"):
    """Only fixed fixture labels, no external effects or blind dispatch."""
    if name=="conflict-confirmed-id":seq=None;event=CONFLICT
    else:
        seq=next((i for i,(step,_) in enumerate(STEPS,1) if step==name),None)
        if seq is None:raise UnknownError("UNKNOWN_FIXTURE_STEP")
        event=STEPS[seq-1][1]
    if fault not in ("none","precommit","postcommit"):raise UnknownError("UNSUPPORTED_FIXTURE_FAULT")
    with opened(path,"rw") as db:
        db.execute("BEGIN IMMEDIATE");prior=audit(db,base)
        old=db.execute("SELECT body_sha,receipt FROM events WHERE event_id=?",(event["id"],)).fetchone()
        if old:
            if old[0]!=base.sha(event):raise UnknownError("MOCK_EVENT_ID_CONFLICT")
            db.commit();return {"status":"REPLAY_NO_NEW_EFFECT","receipt":json.loads(old[1]),"scope":SCOPE,
                               "external_dispatches":0,"real_orders":0}
        if seq!=prior["events"]+1:raise UnknownError("MOCK_STEP_OUT_OF_ORDER")
        cash,holding,remainder,reserve,phase=db.execute("SELECT cash,holding,remainder,reserve,phase FROM state").fetchone()
        kind=event["kind"];effect=None
        if kind=="local_intent":
            if phase!="EMPTY" or base.risk_decision(cash,holding,False,0,event["quantity"])!="ACCEPTED_MOCK":
                raise UnknownError("FIXTURE_INTENT_STATE_CONFLICT")
            remainder=event["quantity"];reserve=remainder*(base.FIXED_PRICE+1);phase="UNKNOWN"
            status="UNKNOWN_RECORDED"
        elif kind=="missing":
            status="HOLD_MISSING_EVIDENCE"
        elif kind=="conflict":
            status="HOLD_CONFLICTING_EVIDENCE"
        elif kind=="blind_reissue":
            status="REFUSED_BLIND_REISSUE"
        elif kind=="new_risk":
            # A smaller case fits the numerical exposure cap but is still denied
            # because unresolved state blocks additional risk. Larger case must
            # account for the full uncertain remaining quantity.
            cap=[base.risk_decision(cash,holding,False,remainder,q) for q in event["quantity_cases"]]
            if cap!=["ACCEPTED_MOCK","REFUSED_FIXTURE_EXPOSURE"] or not prior["unknown"]:
                raise UnknownError("RISK_CONTROL_MISMATCH")
            status="REFUSED_NEW_RISK_UNKNOWN"
        elif kind=="cancel_unknown":
            phase="UNKNOWN_CANCEL";status="HOLD_CANCEL_ACK_UNKNOWN"
        elif kind=="confirmed_partial":
            if event["source"]!="FIXTURE_CONFIRMED_FACT" or event["fixture_id"]!="coupon-X" or phase!="UNKNOWN_CANCEL":
                raise UnknownError("MOCK_EVIDENCE_IDENTITY_HOLD")
            q,fee=event["quantity"],event["fee"]
            if q<=0 or q>=remainder:raise UnknownError("MOCK_EVIDENCE_QUANTITY_HOLD")
            amt=q*base.FIXED_PRICE+fee
            cash-=amt;holding+=q;remainder-=q;reserve=remainder*(base.FIXED_PRICE+1)
            phase="PARTIAL_UNKNOWN_REMAINDER";effect=(event["id"],-amt,q,fee);status="CONFIRMED_MOCK_PARTIAL"
        elif kind=="confirmed_cancel":
            if event["source"]!="FIXTURE_CONFIRMED_FACT" or event["fixture_id"]!="coupon-X" or phase!="PARTIAL_UNKNOWN_REMAINDER" or event["quantity"]!=remainder:
                raise UnknownError("MOCK_EVIDENCE_IDENTITY_HOLD")
            phase="CONFIRMED_CANCELLED_REMAINDER";remainder=0;reserve=0;status="CONFIRMED_MOCK_CANCEL_REMAINDER"
        else:raise UnknownError("UNKNOWN_FIXTURE_STEP")
        db.execute("UPDATE state SET cash=?,holding=?,remainder=?,reserve=?,phase=? WHERE id=1",
                   (cash,holding,remainder,reserve,phase))
        rec=receipt(event,status)
        db.execute("INSERT INTO events VALUES(?,?,?,?,?)",(seq,event["id"],base.canonical(event),base.sha(event),base.canonical(rec)))
        if effect is not None:db.execute("INSERT INTO ledger VALUES(?,?,?,?)",effect)
        audit(db,base)
        if fault=="precommit":os._exit(72)
        db.commit()
        if fault=="postcommit":os._exit(71)
        return rec

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--base",type=Path,default=None,help="fixed original c_mock.py, exact source hash required")
    sub=p.add_subparsers(dest="action",required=True)
    for name in ("init","reconcile"):
        sub.add_parser(name).add_argument("db")
    a=sub.add_parser("step")
    a.add_argument("db");a.add_argument("fixture_step",choices=[x[0] for x in STEPS]+["conflict-confirmed-id"])
    a.add_argument("--fixture-fault",choices=("none","precommit","postcommit"),default="none")
    args=p.parse_args()
    try:
        b=base_module(args.base)
        out=init(args.db,b) if args.action=="init" else reconcile(args.db,b) if args.action=="reconcile" else apply(args.db,b,args.fixture_step,args.fixture_fault)
    except UnknownError as e:
        print(str(e),file=sys.stderr);raise SystemExit(2)
    except (OSError,sqlite3.Error,ValueError,TypeError):
        print("UNKNOWN_MOCK_REJECTED",file=sys.stderr);raise SystemExit(2)
    print(json.dumps(out,sort_keys=True))
if __name__=="__main__":main()

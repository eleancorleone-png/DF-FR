"""Small reusable Stage C MOCK-only evidence and SQLite transaction contract.

No execution state machine, transport, real quantity, account, or arbitrary
fixture entry. The two archived mock identities are READ-ONLY compatibility
references; only the explicit marker, ledger and bound-ledger fixture identities permit writes.
"""
from contextlib import contextmanager
from pathlib import Path
from hashlib import sha256
import json
import re
import sqlite3

class ContractError(ValueError):pass

NORMAL_APP=0x4446434D
UNKNOWN_APP=0x4446554D
MARKER_APP=0x44464343
LEDGER_APP=0x4446434C
BOUND_LEDGER_APP=0x44464342
EFFECT_LEDGER_APP=0x44464345
UNKNOWN_EFFECT_APP=0x44464355
DYNAMIC_APP=0x44464351
DYNAMIC_SCOPE="STAGE_C_ARTIFICIAL_ORDER_LIFECYCLE_R1R1_ONLY"
VERSION=1
NORMAL_SCOPE="STAGE_C_ISOLATED_FIXED_MOCK_NO_FUNDS"
UNKNOWN_SCOPE="STAGE_C_FIXED_UNKNOWN_MOCK_NOT_EXTERNAL_EXECUTION"
MARKER_SCOPE="STAGE_C_COMMON_CONTRACT_MARKER_ONLY"
LEDGER_SCOPE="STAGE_C_FIXED_ARTIFICIAL_LEDGER_ONLY"
BOUND_LEDGER_SCOPE="STAGE_C_FIXED_ARTIFICIAL_LEDGER_SOURCE_BINDING"
EFFECT_LEDGER_SCOPE="STAGE_C_FIXED_ARTIFICIAL_EXECUTION_EFFECT_PROFILE_ONLY"
UNKNOWN_EFFECT_SCOPE="STAGE_C_FIXED_ARTIFICIAL_UNKNOWN_EXACT_EFFECT_ONLY"
SCOPES={NORMAL_APP:NORMAL_SCOPE,UNKNOWN_APP:UNKNOWN_SCOPE,MARKER_APP:MARKER_SCOPE,LEDGER_APP:LEDGER_SCOPE,BOUND_LEDGER_APP:BOUND_LEDGER_SCOPE,EFFECT_LEDGER_APP:EFFECT_LEDGER_SCOPE,UNKNOWN_EFFECT_APP:UNKNOWN_EFFECT_SCOPE,DYNAMIC_APP:DYNAMIC_SCOPE}
# All existing numbers are artificial bookkeeping coupon values, not market rules.
INITIAL=1000
FIXED_PRICE=25
MAX_EXPOSURE=150
MAX_INT=2**63-1

def need(ok,reason):
    if not ok:raise ContractError(reason)

def unit(x,lo=0):
    need(type(x) is int and lo<=x<=MAX_INT,"MOCK_INTEGER_UNIT_INVALID")
    return x

def coupon_cost(quantity,fee):
    q=unit(quantity,1);f=unit(fee)
    return unit(q*FIXED_PRICE+f)

def coupon_reserve(quantity):
    q=unit(quantity)
    return unit(q*(FIXED_PRICE+1))

def risk_decision(cash,units,halted,open_remaining,proposed):
    """Original c_mock fixed synthetic coupon check, with strict unit guards."""
    cash,units,remaining,proposed=unit(cash),unit(units),unit(open_remaining),unit(proposed,1)
    need(type(halted) in (bool,int) and halted in (0,1),"MOCK_HALT_FLAG_INVALID")
    if halted:return "REFUSED_STOPPED"
    if unit((units+remaining+proposed)*FIXED_PRICE)>MAX_EXPOSURE:return "REFUSED_FIXTURE_EXPOSURE"
    if coupon_reserve(remaining+proposed)>cash:return "REFUSED_FIXTURE_CASH"
    return "ACCEPTED_MOCK"

def canonical(value):
    # Exact archived canonical JSON convention; do not change old bytes.
    return json.dumps(value,sort_keys=True,separators=(",",":"),allow_nan=False)

def sha(value):return sha256(canonical(value).encode()).hexdigest()

def event_row(seq,event,receipt,app):
    """Expected receipt row; does not itself admit or execute any event."""
    need(type(app) is int and app in SCOPES,"MOCK_SCOPE_NOT_SUPPORTED")
    unit(seq,1)
    need(type(event) is dict and type(event.get("id")) is str and
         re.fullmatch(r"[A-Za-z0-9_.-]{1,80}",event["id"]) is not None,"MOCK_EVENT_ID_INVALID")
    need(type(receipt) is dict and receipt.get("event_id")==event["id"] and
         receipt.get("scope")==SCOPES[app] and isinstance(receipt.get("status"),str) and
         type(receipt.get("real_orders")) is int and receipt["real_orders"]==0 and
         ("external_dispatches" not in receipt or
          type(receipt["external_dispatches"]) is int and receipt["external_dispatches"]==0) and
         ("real_funds" not in receipt or receipt["real_funds"] is False),"MOCK_RECEIPT_IDENTITY_OR_SCOPE")
    return (seq,event["id"],canonical(event),sha(event),canonical(receipt))

def audit_prefix(rows,expected):
    """Check already-stored events against fixture-specific literal expectations."""
    need(len(rows)<=len(expected) and rows==expected[:len(rows)],"MOCK_RECONCILIATION_HOLD")
    return len(rows)

def event_disposition(existing,expected_seq,prior_count,event,receipt,app):
    """Use only after audit_prefix; preserve duplicate identity and order rules."""
    wanted=event_row(expected_seq,event,receipt,app)
    if existing is not None:
        need(existing[1]==wanted[1] and existing[3]==wanted[3],"MOCK_EVENT_ID_CONFLICT")
        need(existing==wanted,"MOCK_RECONCILIATION_HOLD")
        return "REPLAY_NO_NEW_EFFECT"
    need(expected_seq==prior_count+1,"MOCK_STEP_OUT_OF_ORDER")
    return "NEW_FIXED_MARKER"

@contextmanager
def transaction(path,app,mode="ro"):
    """Common local transaction/reconcile boundary; archived identities never writable."""
    need(type(app) is int and app in SCOPES,"MOCK_SCOPE_NOT_SUPPORTED")
    need(mode in ("ro","rw"),"MOCK_MODE_NOT_SUPPORTED")
    need(mode=="ro" or app in (MARKER_APP,LEDGER_APP,BOUND_LEDGER_APP,EFFECT_LEDGER_APP,UNKNOWN_EFFECT_APP,DYNAMIC_APP),"ARCHIVED_MOCK_WRITE_REFUSED")
    try:
        db=sqlite3.connect(Path(path).resolve().as_uri()+"?mode="+mode,uri=True,isolation_level=None,timeout=5)
    except sqlite3.Error:
        raise ContractError("MOCK_DATABASE_UNAVAILABLE") from None
    try:
        need(db.execute("PRAGMA application_id").fetchone()==(app,) and
             db.execute("PRAGMA user_version").fetchone()==(VERSION,),"MOCK_DATABASE_IDENTITY_MISMATCH")
        db.execute("PRAGMA foreign_keys=ON")
        if mode=="ro":db.execute("PRAGMA query_only=ON")
        else:db.execute("PRAGMA synchronous=FULL")
        db.execute("BEGIN" if mode=="ro" else "BEGIN IMMEDIATE")
        try:
            yield db
            db.commit()
        except BaseException:
            if db.in_transaction:db.rollback()
            raise
    except sqlite3.Error:
        raise ContractError("MOCK_DATABASE_ERROR") from None
    finally:db.close()

def check_integrity(db):
    need(db.execute("PRAGMA integrity_check").fetchone()==("ok",) and
         db.execute("PRAGMA foreign_key_check").fetchone() is None,"MOCK_RECONCILIATION_HOLD")

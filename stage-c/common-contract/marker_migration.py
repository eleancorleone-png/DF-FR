"""A fixed marker-only persistence control, not a third financial state machine."""
from pathlib import Path
import os
import sqlite3
from mock_contract import (MARKER_APP,MARKER_SCOPE,VERSION,ContractError,transaction,
                           check_integrity,event_row,audit_prefix,event_disposition)

# No orders, assets, venue, account, market, cash balance, or trading decisions.
EVENT={"id":"c-marker-01","kind":"fixed_contract_marker","units":7}
RECEIPT={"scope":MARKER_SCOPE,"event_id":EVENT["id"],"status":"MARKER_COMMITTED",
         "external_dispatches":0,"real_orders":0,"real_funds":False}
SECOND={"id":"c-marker-02","kind":"fixed_contract_marker","units":2}
SECOND_RECEIPT={**RECEIPT,"event_id":SECOND["id"]}
EXPECTED=[event_row(1,EVENT,RECEIPT,MARKER_APP),event_row(2,SECOND,SECOND_RECEIPT,MARKER_APP)]
CONFLICT={**EVENT,"units":8}

def init(path):
    fd=os.open(Path(path),os.O_CREAT|os.O_EXCL|os.O_RDWR,0o600);os.close(fd)
    db=sqlite3.connect(path,isolation_level=None)
    try:
        db.execute("PRAGMA journal_mode=DELETE");db.execute("PRAGMA synchronous=FULL")
        db.executescript(f"""BEGIN IMMEDIATE;
           PRAGMA application_id={MARKER_APP};PRAGMA user_version={VERSION};
           CREATE TABLE events(seq INTEGER PRIMARY KEY,event_id TEXT UNIQUE NOT NULL,
             payload TEXT NOT NULL,payload_sha256 TEXT NOT NULL,receipt TEXT NOT NULL);
           CREATE TABLE markers(event_id TEXT PRIMARY KEY REFERENCES events(event_id),
             units INTEGER NOT NULL);
           COMMIT;""")
    finally:db.close()

def _audit(db):
    rows=db.execute("SELECT seq,event_id,payload,payload_sha256,receipt FROM events ORDER BY seq").fetchall()
    count=audit_prefix(rows,EXPECTED)
    expected_markers=[(EVENT["id"],7),(SECOND["id"],2)][:count]
    if db.execute("SELECT event_id,units FROM markers ORDER BY event_id").fetchall()!=expected_markers:
        raise ContractError("MOCK_RECONCILIATION_HOLD")
    check_integrity(db)
    return rows

def reconcile(path):
    with transaction(path,MARKER_APP) as db:
        rows=_audit(db);return len(rows),db.execute("SELECT COALESCE(SUM(units),0) FROM markers").fetchone()[0]

def apply(path,label,abort=False):
    fixes={"first":(1,EVENT,RECEIPT),"second":(2,SECOND,SECOND_RECEIPT),"conflict":(1,CONFLICT,RECEIPT)}
    if label not in fixes:raise ContractError("UNKNOWN_FIXED_MARKER")
    seq,event,receipt=fixes[label]
    with transaction(path,MARKER_APP,"rw") as db:
        rows=_audit(db)
        old=next((row for row in rows if row[1]==event["id"]),None)
        status=event_disposition(old,seq,len(rows),event,receipt,MARKER_APP)
        if status=="REPLAY_NO_NEW_EFFECT":return status
        if label=="conflict":raise ContractError("MOCK_EVENT_ID_CONFLICT")
        db.execute("INSERT INTO events VALUES(?,?,?,?,?)",event_row(seq,event,receipt,MARKER_APP))
        db.execute("INSERT INTO markers VALUES(?,?)",(event["id"],event["units"]))
        _audit(db)
        if abort:raise ContractError("SYNTHETIC_LOCAL_ABORT")
        return "MARKER_COMMITTED"

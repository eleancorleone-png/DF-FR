"""Metadata-only inspection. Never use with an unreviewed schema or source.
No discovery, database dumps, private state or economic output. Read-only.
"""
import json
from pathlib import Path
import sqlite3
import stat
import sys
import time

ROOT = Path.home()
HERE = Path(__file__).resolve().parent
SCOPES = {
    "spot-predecessor": ROOT / "df-fr-spot-recovery-stage-20270101-future-private",
    "spot-distinct-r2": ROOT / "df-fr-spot-distinct-recovery-20270102-future-private-r2",
    "spot-ancestor": ROOT / "df-fr-shared-arrival-journal-20261229-private" / "spot-service-r2",
    "synthetic": HERE / "synthetic",
}
STATES = ("ACTIVE", "CLOSED", "INTERRUPTED")
QUALITY = ("duplicate", "conflict", "gap", "capacity", "out_of_order",
           "invalid", "witness_missing", "consumer_hold")
REQ = {"conflict","invalid","out_of_order","witness_missing","consumer_hold","capacity"}
CATEGORIES = {"TRANSPORT_TIMEOUT", "TRANSPORT_RESET", "ESTABLISHED_EOF_NO_CLOSE_FRAME",
              "SOURCE_SHUTDOWN", "NORMAL_CONNECTION_ROTATION", "DURABILITY_UNKNOWN"}
COLS = {"observations": {"", "witness_mono", "received_mono"},
        "sessions":{"","state"}, "segments":{"","state"}, "quality":{"","name","n"}}
HOLD = {"status":"HOLD_METADATA_UNKNOWN", "raw_market_values_output":0,
        "economic_values_output":0}
def need(condition):
    if not condition:
        raise ValueError("HOLD")
def count(n):
    need(type(n) is int and 0 <= n <= (2**63 - 1))
    return n
def allowed_path(scope, p, suffixes):
    root = SCOPES.get(scope)
    need(root is not None and root.is_absolute() and root.resolve(strict=True) == root)
    need(p.is_absolute() and p.resolve(strict=True) == p and p.is_relative_to(root))
    need(p.suffix in suffixes and stat.S_ISREG(p.lstat().st_mode))
    return p
def authorizer(action, a, b, db, trigger):
    if trigger is not None:
        return sqlite3.SQLITE_DENY
    if action == sqlite3.SQLITE_READ:
        return sqlite3.SQLITE_OK if (db=="main" or (db is None and b=="")) and b in COLS.get(a, set()) else sqlite3.SQLITE_DENY
    if action == sqlite3.SQLITE_SELECT:
        return sqlite3.SQLITE_OK
    if action == sqlite3.SQLITE_FUNCTION:
        return sqlite3.SQLITE_OK if b in {"count","typeof"} else sqlite3.SQLITE_DENY
    return sqlite3.SQLITE_DENY
def exact_mapping(d, keys):
    need(type(d) is dict and set(d) == set(keys))
    for n in d.values():
        count(n)
def query_db(scope, p):
    allowed_path(scope, p, {".db",".sqlite",".sqlite3"})
    # No immutable=1 (would risk stale data); no SELECT *, arbitrary SQL or
    # raw/grouped names. Restrict columns as defense in depth.
    c = sqlite3.connect(p.as_uri()+"?mode=ro", uri=True, timeout=.1, isolation_level=None)
    end = time.monotonic()+1.0
    try:
        c.set_progress_handler(lambda: int(time.monotonic() > end), 1000)
        c.execute("PRAGMA trusted_schema=OFF")
        c.execute("PRAGMA query_only=ON")
        c.execute("BEGIN")
        c.set_authorizer(authorizer)
        def scalar(sql, args=()):
            need(time.monotonic() <= end)
            cur = c.execute(sql, args)
            row = cur.fetchone()
            need(type(row) is tuple and len(row)==1 and cur.fetchone() is None)
            return count(row[0])
        observation_count = scalar("SELECT count(*) FROM observations")
        witness_count = scalar("SELECT count(*) FROM observations WHERE witness_mono IS NOT NULL")
        ordered_count = scalar("SELECT count(*) FROM observations WHERE witness_mono IS NOT NULL AND witness_mono>=received_mono")
        def states(table):
            # Table names are two internal literals only; no user identifiers.
            need(table in {"sessions","segments"})
            total = scalar("SELECT count(*) FROM "+table)
            d = {s: scalar("SELECT count(*) FROM "+table+" WHERE typeof(state)='text' AND state COLLATE BINARY=?", (s,)) for s in STATES}
            need(sum(d.values()) == total)
            return d
        sessions, segments = states("sessions"), states("segments")
        q = {}
        for name in QUALITY:
            n = scalar("SELECT count(*) FROM quality WHERE typeof(name)='text' AND name COLLATE BINARY=?", (name,))
            need(n <= 1)
            if n:
                q[name] = scalar("SELECT CASE WHEN typeof(n)='integer' AND n>=0 THEN n ELSE NULL END FROM quality WHERE typeof(name)='text' AND name COLLATE BINARY=?", (name,))
        need(scalar("SELECT count(*) FROM quality")==len(q) and REQ <= set(q))
    finally:
        c.close()
    # Validation and subsequent aggregation outside the transaction.
    exact_mapping(sessions, STATES)
    exact_mapping(segments, STATES)
    need(0 <= ordered_count <= witness_count <= observation_count)
    need(set(q) <= set(QUALITY) and REQ <= set(q))
    for n in q.values(): count(n)
    return {"status":"OK_METADATA_ONLY", "observations": observation_count,
            "witnesses": witness_count, "ordered_witnesses": ordered_count,
            "sessions": sessions, "segments": segments, "quality": q,
            "raw_market_values_output":0, "economic_values_output":0}
def unique_pairs(pairs):
    d={}
    for k,v in pairs:
        need(k not in d)
        d[k]=v
    return d
def reject_const(s): raise ValueError("HOLD")
def query_terminal(scope,p):
    allowed_path(scope,p,{".json"})
    need(p.name=="terminal.json" or (p.name.startswith("attempt-") and p.name.endswith("-terminal.json") and p.name[8:-14].isdigit()))
    with p.open("rb") as f:
        data=f.read(65537)
    need(len(data)<=65536)
    d=json.loads(data,object_pairs_hook=unique_pairs,parse_constant=reject_const)
    need(type(d) is dict)
    n=count(d["attempt_count"])
    need(type(d["verified_101"]) is bool)
    need(type(d["category"]) is str and d["category"] in CATEGORIES)
    out={"attempt_count":n,"verified_101":d["verified_101"],"category":d["category"]}
    if "would_exit" in d:
        need(type(d["would_exit"]) is int and d["would_exit"] in {0,75,78})
        out["would_exit"]=d["would_exit"]
    return {"status":"OK_METADATA_ONLY",**out,"raw_market_values_output":0,"economic_values_output":0}
def report(args):
    try:
        need(len(args)==3)
        kind,scope,path=args
        need(kind in {"db","terminal"})
        if kind=="db": return query_db(scope,Path(path))
        return query_terminal(scope,Path(path))
    except Exception:
        # No traceback, repr, path, SQL or source-dependent free-form error.
        return HOLD.copy()
if __name__=="__main__":
    result=report(sys.argv[1:])
    print(json.dumps(result,sort_keys=True,allow_nan=False))
    sys.exit(0 if result["status"]=="OK_METADATA_ONLY" else 78)


# Bounded read-only source snapshot; no replay under a live-source read lock.
import contextlib,sqlite3,time
from pathlib import Path
def snapshot_rows(path,generation,segment,first,last,expected_count,budget_s=1.0):
    # SQLite timeout is shorter than writer busy timeout (5 seconds).
    if not (type(expected_count) is int and 1<=expected_count<=241 and
            type(first) is int and type(last) is int and last-first+1==expected_count and 0<budget_s<=1.0):
        raise ValueError('SNAPSHOT_BOUND')
    path=Path(path);start=time.monotonic();deadline=start+budget_s
    with contextlib.closing(sqlite3.connect(path.as_uri()+'?mode=ro',uri=True,timeout=.1)) as q:
        q.execute('PRAGMA query_only=ON')
        q.set_progress_handler(lambda:int(time.monotonic()>=deadline),1000)
        try:
            q.execute('BEGIN')
            raw=tuple(q.execute('SELECT seq,open_ms,event_ms,generation,segment,record_index,received_mono,bar,envelope,receipt,witness_mono FROM observations WHERE generation=? AND segment=? AND record_index BETWEEN ? AND ? ORDER BY record_index',(generation,segment,first,last)).fetchall())
        finally:
            q.set_progress_handler(None,0)
            q.rollback()
    if time.monotonic()>=deadline:raise ValueError('SOURCE_SNAPSHOT_BUDGET')
    if len(raw)!=expected_count:raise ValueError('SOURCE_SNAPSHOT_COUNT')
    return raw

def active_metadata(path,budget_s=1.0):
    if not 0<budget_s<=1.0:raise ValueError('SNAPSHOT_BOUND')
    start=time.monotonic();deadline=start+budget_s
    path=Path(path)
    with contextlib.closing(sqlite3.connect(path.as_uri()+'?mode=ro',uri=True,timeout=.1)) as q:
        q.execute('PRAGMA query_only=ON')
        q.set_progress_handler(lambda:int(time.monotonic()>=deadline),1000)
        try:
            rows=tuple(q.execute("SELECT s.generation,s.segment FROM segments s JOIN sessions t ON s.generation=t.generation WHERE s.state='ACTIVE' AND t.state='ACTIVE'").fetchall())
        finally:q.set_progress_handler(None,0)
    if time.monotonic()>=deadline:raise ValueError('SOURCE_SNAPSHOT_BUDGET')
    return rows

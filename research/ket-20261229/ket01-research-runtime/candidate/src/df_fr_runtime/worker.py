"""Bounded synthetic worker: compute outside commit transaction, fence receipt writes.
Uses same SQLite store; never coordinates across machines or external effects.
A claim is not an exclusive real-world execution right. For pure fixture only,
explicit interruption recovery can fence prior computation; commit is at most one.
No timed lease or auto takeover. Supports bounded pure synthetic integer and native observation adapters only, not financial execution.
"""
from .contract import canonical,digest,_id
from .task_store import _open,_load,TaskError
from .engine import run_adapter, receipt_matches

TABLE='fixture_worker_claims'
class WorkerError(ValueError):pass

def _exists(db):
    return db.execute('SELECT 1 FROM sqlite_master WHERE type=\'table\' AND name=?',(TABLE,)).fetchone() is not None

def init(path):
    with _open(path) as db:
        db.execute('BEGIN IMMEDIATE')
        if _exists(db):status='ALREADY_INITIALIZED'
        else:
            db.execute('''CREATE TABLE fixture_worker_claims(task_key TEXT PRIMARY KEY REFERENCES tasks(task_key),
                  generation INTEGER NOT NULL CHECK(generation>=1), worker_id TEXT NOT NULL,
                  claim_state TEXT NOT NULL CHECK(claim_state IN ('CLAIMED','FENCED','COMMITTED')))''')
            status='WORKER_INITIALIZED'
        db.commit()
    return {'status':status,'scope':'SYNTHETIC_PURE_FIXTURE','real_orders':0}

def _claim(db,key):
    if not _exists(db):raise WorkerError('WORKER_NOT_INITIALIZED')
    return db.execute('SELECT generation,worker_id,claim_state FROM fixture_worker_claims WHERE task_key=?',(key,)).fetchone()

def claim(path,key,worker):
    _id(worker,'INVALID_WORKER_ID')
    with _open(path) as db:
        db.execute('BEGIN IMMEDIATE');spec,state,result=_load(db,key);r=_claim(db,key)
        if state=='COMPLETED':
            if r and r[2]!='COMMITTED':raise WorkerError('CLAIM_STATE_CONFLICT')
            db.commit();return {'status':'ALREADY_COMPLETED','task_key':key,'receipt':result,'real_orders':0}
        from .typed_rank_batch_contract import BatchRankSpec,dependency as batch_rank_dependency
        if isinstance(spec,BatchRankSpec):
            blocked=batch_rank_dependency(spec)
            if blocked:raise WorkerError(blocked)
        from .typed_rank_contract import TypedRankSpec,dependency as typed_dependency
        if isinstance(spec,TypedRankSpec):
            blocked=typed_dependency(spec)
            if blocked:raise WorkerError(blocked)
        if r and r[2]=='CLAIMED':raise WorkerError('TASK_ALREADY_CLAIMED')
        if r and r[2]!='FENCED':raise WorkerError('CLAIM_STATE_CONFLICT')
        generation=1 if not r else r[0]+1
        if r: db.execute("UPDATE fixture_worker_claims SET generation=?,worker_id=?,claim_state='CLAIMED' WHERE task_key=?",(generation,worker,key))
        else:db.execute('INSERT INTO fixture_worker_claims VALUES(?,?,?,?)',(key,generation,worker,'CLAIMED'))
        db.commit()
    return {'status':'CLAIMED','task_key':key,'worker_id':worker,'generation':generation,'spec_sha256':spec.spec_sha256,'real_orders':0}

def fence_fixture(path,key,worker,generation):
    """Explicit pure-computation recovery only; no claim of external stop proof."""
    if type(generation) is not int or generation<1:raise WorkerError('INVALID_GENERATION')
    with _open(path) as db:
        db.execute('BEGIN IMMEDIATE');_,state,_=_load(db,key);r=_claim(db,key)
        if state!='PENDING' or not r or r!=(generation,worker,'CLAIMED'):
            raise WorkerError('CLAIM_NOT_CURRENT')
        db.execute("UPDATE fixture_worker_claims SET claim_state='FENCED' WHERE task_key=?",(key,));db.commit()
    return {'status':'PURE_FIXTURE_FENCED','task_key':key,'generation':generation,'real_orders':0}

def compute(path,key,worker,generation):
    if type(generation) is not int or generation<1:raise WorkerError('INVALID_GENERATION')
    # Separate read transaction ends before computation; no write-lock held.
    with _open(path,'ro') as db:
        db.execute('BEGIN');spec,state,_=_load(db,key);r=_claim(db,key)
        if state!='PENDING' or r!=(generation,worker,'CLAIMED'):raise WorkerError('CLAIM_NOT_CURRENT')
    return run_adapter(spec)

def commit(path,key,worker,generation,result):
    if type(generation) is not int or generation<1:raise WorkerError('INVALID_GENERATION')
    with _open(path) as db:
        db.execute('BEGIN IMMEDIATE');spec,state,old=_load(db,key);r=_claim(db,key)
        if state=='COMPLETED' and r==(generation,worker,'COMMITTED'):
            if canonical(old)!=canonical(result):raise WorkerError('RESULT_CONFLICT')
            db.commit();return {'status':'REPLAY','task_key':key,'receipt':old,'real_orders':0}
        if state!='PENDING' or r!=(generation,worker,'CLAIMED'):
            raise WorkerError('CLAIM_NOT_CURRENT')
        if not receipt_matches(spec,result):raise WorkerError('RESULT_ORACLE_MISMATCH')
        db.execute('INSERT INTO receipts VALUES(?,?,?)',(key,canonical(result),digest(result)))
        db.execute("UPDATE tasks SET state='COMPLETED' WHERE task_key=?",(key,))
        db.execute("UPDATE fixture_worker_claims SET claim_state='COMMITTED' WHERE task_key=?",(key,))
        db.commit()
    return {'status':'COMMITTED','task_key':key,'receipt':result,'real_orders':0}

def run_claimed(path,key,worker,generation):
    if type(generation) is not int or generation<1:raise WorkerError('INVALID_GENERATION')
    with _open(path,'ro') as db:
        db.execute('BEGIN');_,state,old=_load(db,key);r=_claim(db,key)
        if state=='COMPLETED' and r==(generation,worker,'COMMITTED'):
            return {'status':'REPLAY','task_key':key,'receipt':old,'real_orders':0}
    r=compute(path,key,worker,generation)
    return commit(path,key,worker,generation,r)

def status(path,key):
    with _open(path,'ro') as db:
        db.execute('BEGIN');_,state,_=_load(db,key);r=_claim(db,key)
        return {'status':'FOUND','task_key':key,'task_state':state,
                'claim':None if not r else {'generation':r[0],'worker_id':r[1],'state':r[2]},'real_orders':0}

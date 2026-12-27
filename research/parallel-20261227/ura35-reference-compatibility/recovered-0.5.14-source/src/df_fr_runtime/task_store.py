"""W1 single-host SQLite synthetic task receipt store.

Adapted from the verified P1-C-R1 *transaction pattern* (exclusive creation,
BEGIN IMMEDIATE, durable commit/replay), not the pinned old experimental runner.
No financial ledger, external effect or distributed execution; never share this
live database between hosts. Future workers must separately handle leases and
long-running work: the bounded pure fixture is evaluated within one transaction.
"""
from contextlib import contextmanager
from pathlib import Path
import json
import os
import sqlite3
from .contract import ContractError, canonical, digest, parse
from .engine import run_fixture, receipt_matches
from .native_contract import NativeSpec
from .virtual_contract import VirtualSpec
from .fast_contract import FastSpec
from .research_evidence import EvidenceSpec
from .research_experiment import ExperimentSpec
from .research_catalog import CatalogSpec,same_profile
from .catalog_feedback_child_protocol import FAMILY as FEEDBACK_CHILD_FAMILY

APP_ID = 0x44465231
VERSION = 1
class TaskError(ValueError):
    pass

def _connect(path, mode):
    uri = Path(path).resolve().as_uri() + '?mode=' + mode
    try:
        db = sqlite3.connect(uri,uri=True,isolation_level=None,timeout=5)
        db.execute('PRAGMA foreign_keys=ON')
        if mode == 'rw':
            db.execute('PRAGMA synchronous=FULL')
        return db
    except sqlite3.Error as exc:
        raise TaskError('DATABASE_UNAVAILABLE') from exc

@contextmanager
def _open(path, mode='rw'):
    db = _connect(path,mode)
    try:
        if db.execute('PRAGMA application_id').fetchone()[0]!=APP_ID or db.execute('PRAGMA user_version').fetchone()[0]!=VERSION:
            raise TaskError('DATABASE_IDENTITY_MISMATCH')
        if mode=='rw' and db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='fixture_snapshot_role'").fetchone() is not None:
            raise TaskError('SNAPSHOT_READ_ONLY')
        yield db
    except sqlite3.Error as exc:
        raise TaskError('DATABASE_ERROR') from exc
    finally:
        db.close()

def init(path):
    try:
        fd = os.open(path, os.O_CREAT|os.O_EXCL|os.O_RDWR,0o600)
    except FileExistsError as exc:
        raise TaskError('DATABASE_EXISTS') from exc
    except OSError as exc:
        raise TaskError('DATABASE_UNAVAILABLE') from exc
    os.close(fd)
    db = _connect(path,'rw')
    try:
        db.execute('PRAGMA journal_mode=DELETE')
        db.execute('BEGIN IMMEDIATE')
        db.execute(f'PRAGMA application_id={APP_ID}')
        db.execute(f'PRAGMA user_version={VERSION}')
        db.execute('''CREATE TABLE tasks (task_key TEXT PRIMARY KEY, spec_sha TEXT NOT NULL,
                       payload BLOB NOT NULL, state TEXT NOT NULL CHECK(state IN ('PENDING','COMPLETED')))''')
        db.execute('''CREATE TABLE receipts (task_key TEXT PRIMARY KEY REFERENCES tasks(task_key),
                       result BLOB NOT NULL, result_sha TEXT NOT NULL)''')
        db.commit()
    except sqlite3.Error as exc:
        raise TaskError('DATABASE_INIT_FAILED') from exc
    finally:
        db.close()
    return {'status':'STORE_CREATED','scope':'SYNTHETIC_W1','real_orders':0}

def task_key(spec):
    return digest([spec.experiment_id,spec.branch,spec.run_id])

def _load(db, key):
    row = db.execute('SELECT spec_sha,payload,state FROM tasks WHERE task_key=?',(key,)).fetchone()
    if row is None:
        raise TaskError('TASK_NOT_FOUND')
    sha,payload,state = row
    try:
        spec = parse(payload)
    except (ValueError,TypeError) as exc:
        raise TaskError('STORED_SPEC_INVALID') from exc
    if spec.spec_sha256!=sha or task_key(spec)!=key:
        raise TaskError('STORED_SPEC_MISMATCH')
    from .typed_rank_contract import TypedRankSpec,verify_parent as verify_typed_parent
    if isinstance(spec,TypedRankSpec):verify_typed_parent(db,spec)
    from .typed_rank_batch_contract import BatchRankSpec,verify_parent as verify_batch_rank_parent
    if isinstance(spec,BatchRankSpec):verify_batch_rank_parent(db,spec)
    if isinstance(spec,CatalogSpec) and spec.captured_profile()["family"]==FEEDBACK_CHILD_FAMILY:
        from .research_catalog import verify_family
        verify_family(FEEDBACK_CHILD_FAMILY)
        from .catalog_feedback_child_binding import verify_parent
        verify_parent(db,spec)
    r = db.execute('SELECT result,result_sha FROM receipts WHERE task_key=?',(key,)).fetchone()
    if state == 'PENDING' and r is not None or state == 'COMPLETED' and r is None:
        raise TaskError('TASK_RECEIPT_CONFLICT')
    if state not in ('PENDING','COMPLETED'):
        raise TaskError('TASK_STATE_INVALID')
    result = None
    if r is not None:
        try: result=json.loads(r[0])
        except (ValueError,TypeError,RecursionError) as exc: raise TaskError('RECEIPT_INVALID') from exc
        try:
            if type(result) is not dict or canonical(result)!=r[0] or digest(result)!=r[1]:
                raise TaskError('RECEIPT_MISMATCH')
            if any(result.get(k)!=v for k,v in spec.plan().items()):
                raise TaskError('RECEIPT_MISMATCH')
            if type(result.get('result')) is not dict or digest(result['result'])!=result.get('result_sha256'):
                raise TaskError('RECEIPT_MISMATCH')
            if not receipt_matches(spec,result):
                raise TaskError('RECEIPT_ORACLE_MISMATCH')
        except TaskError:
            raise
        except (ValueError,UnicodeError,TypeError,RecursionError) as exc:
            raise TaskError('RECEIPT_MISMATCH') from exc
    return spec,state,result

def submit(path, payload, *, _captured_native=False, _captured_virtual=False, _captured_fast=False, _captured_research=False, _captured_experiment=False):
    spec=parse(payload)
    if isinstance(spec,ExperimentSpec) and not _captured_experiment:raise TaskError("FIXED_EXPERIMENT_ADMISSION_REQUIRED")
    if isinstance(spec,EvidenceSpec) and not _captured_research:raise TaskError("FIXED_RESEARCH_CAPTURE_REQUIRED")
    if isinstance(spec,NativeSpec) and not _captured_native:raise TaskError('NATIVE_CATALOG_CAPTURE_REQUIRED')
    if isinstance(spec,VirtualSpec) and not _captured_virtual:raise TaskError('VIRTUAL_FIXED_CAPTURE_REQUIRED')
    if isinstance(spec,FastSpec) and not _captured_fast:raise TaskError('FAST_FIXED_CAPTURE_REQUIRED')
    key=task_key(spec)
    # Save canonical data rather than references to a caller's mutable file.
    normalized=canonical(json.loads(payload))
    with _open(path) as db:
        db.execute('BEGIN IMMEDIATE')
        from .typed_rank_contract import TypedRankSpec,verify_parent as verify_typed_parent
        if isinstance(spec,TypedRankSpec):verify_typed_parent(db,spec)
        from .typed_rank_batch_contract import BatchRankSpec,verify_parent as verify_batch_rank_parent
        if isinstance(spec,BatchRankSpec):verify_batch_rank_parent(db,spec)
        if isinstance(spec,CatalogSpec) and spec.captured_profile()["family"]==FEEDBACK_CHILD_FAMILY:
            from .research_catalog import verify_family
            verify_family(FEEDBACK_CHILD_FAMILY)
            from .catalog_feedback_child_binding import verify_parent
            verify_parent(db,spec)
        if db.execute('SELECT 1 FROM tasks WHERE task_key=?',(key,)).fetchone() is not None:
            old,state,_=_load(db,key)
            if old.spec_sha256!=spec.spec_sha256:
                if same_profile(old,spec):spec=old # retain original captured catalog identity/receipt
                else:raise TaskError("TASK_SPEC_CONFLICT")
            status='ALREADY_ADMITTED'
        else:
            db.execute('INSERT INTO tasks VALUES(?,?,?,?)',(key,spec.spec_sha256,normalized,'PENDING'))
            state='PENDING';status='ADMITTED'
        db.commit()
    return {'status':status,'task_key':key,'state':state,'spec_sha256':spec.spec_sha256,'real_orders':0}

def execute(path,key,*,_test_hook=None):
    with _open(path) as db:
        db.execute('BEGIN IMMEDIATE')
        spec,state,result=_load(db,key)
        if state=='PENDING' and isinstance(spec,(NativeSpec,VirtualSpec)):raise TaskError('NATIVE_WORKER_REQUIRED')
        if state=='PENDING' and isinstance(spec,FastSpec):raise TaskError('FAST_WORKER_REQUIRED')
        if state=='PENDING' and isinstance(spec,ExperimentSpec):raise TaskError('RESEARCH_EXPERIMENT_WORKER_REQUIRED')
        if state=='PENDING' and isinstance(spec,EvidenceSpec):raise TaskError('RESEARCH_WORKER_REQUIRED')
        if state=='PENDING' and db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='fixture_worker_claims'").fetchone() is not None:
            if db.execute('SELECT 1 FROM fixture_worker_claims WHERE task_key=?',(key,)).fetchone() is not None:
                raise TaskError('TASK_MANAGED_BY_WORKER')
        if state=='COMPLETED':
            db.commit()
            return {'status':'REPLAY','task_key':key,'receipt':result,'real_orders':0}
        result=run_fixture(spec)
        db.execute('INSERT INTO receipts VALUES(?,?,?)',(key,canonical(result),digest(result)))
        db.execute("UPDATE tasks SET state='COMPLETED' WHERE task_key=?",(key,))
        if _test_hook is not None: _test_hook('before_commit')
        db.commit()
        if _test_hook is not None: _test_hook('after_commit')
        return {'status':'COMMITTED','task_key':key,'receipt':result,'real_orders':0}

def inspect(path,key):
    with _open(path,'ro') as db:
        db.execute('BEGIN')
        spec,state,result=_load(db,key)
    return {'status':'FOUND','task_key':key,'state':state,'spec_sha256':spec.spec_sha256,
            'receipt':result,'real_orders':0}

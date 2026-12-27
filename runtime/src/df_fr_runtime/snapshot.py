"""W4-1 local synthetic verification snapshots, not a node failover protocol.
SQLite online backup, content manifest, no-overwrite recovery to verification-only
copy. Restored copies cannot be mutated by supported runtime APIs; actual
authority transfer/fencing across machines is NOT implemented or implied.
"""
from datetime import datetime,timezone
from hashlib import sha256
from pathlib import Path
import json,os,sqlite3,re
from .contract import canonical,digest,_pairs,_fields,ContractError
from .task_store import _open,_connect,TaskError,APP_ID,VERSION

class SnapshotError(ValueError):pass
ROLE='fixture_snapshot_role'
MAX_BYTES=64*1024*1024

def _hash(path):
    h=sha256();size=0
    with Path(path).open('rb') as f:
        while True:
            b=f.read(1024*1024)
            if not b:break
            size+=len(b)
            if size>MAX_BYTES:raise SnapshotError('SNAPSHOT_TOO_LARGE')
            h.update(b)
    return size,h.hexdigest()

def _has_role(db):return db.execute('SELECT 1 FROM sqlite_master WHERE type=\'table\' AND name=?',(ROLE,)).fetchone() is not None

def _summary(path,require_role=True):
    with _open(path,'ro') as db:
        db.execute('BEGIN')
        if db.execute('PRAGMA integrity_check').fetchall()!=[('ok',)] or db.execute('PRAGMA foreign_key_check').fetchall():raise SnapshotError('SNAPSHOT_INTEGRITY_FAILED')
        if require_role and (not _has_role(db) or db.execute('SELECT role FROM fixture_snapshot_role').fetchall()!=[('VERIFICATION_ONLY',)]):raise SnapshotError('SNAPSHOT_ROLE_MISMATCH')
        tables={r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        # Allowlist tables of this synthetic runtime; private data or extra tables are not supported.
        allowed={'tasks','receipts','research_registry_meta','research_assets','research_revocations','fixture_worker_claims','fixture_catalog_meta','fixture_sources','fixture_bars','fixture_observations',ROLE}
        if not {'tasks','receipts'}<=tables or tables-allowed:raise SnapshotError('UNSUPPORTED_SNAPSHOT_SCHEMA')
        counts={t:db.execute('SELECT COUNT(*) FROM '+t).fetchone()[0] for t in sorted(tables)}
        return counts

def _reserve(path):
    try:fd=os.open(path,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600);os.close(fd)
    except FileExistsError as exc:raise SnapshotError('DESTINATION_EXISTS') from exc
    except OSError as exc:raise SnapshotError('DESTINATION_UNAVAILABLE') from exc

def create(path,bundle):
    bundle=Path(bundle)
    with _open(path,'ro') as source:
        if _has_role(source):raise SnapshotError('SNAPSHOT_CANNOT_BE_AUTHORITY')
        # schema validated before allocating output. Snapshot is a private local synthetic fixture.
        _summary(path,require_role=False)
        try:bundle.mkdir(mode=0o700)
        except FileExistsError as exc:raise SnapshotError('DESTINATION_EXISTS') from exc
        except OSError as exc:raise SnapshotError('DESTINATION_UNAVAILABLE') from exc
        dest=bundle/'snapshot.sqlite';_reserve(dest)
        target=_connect(dest,'rw')
        try:
            source.backup(target)
            target.execute('BEGIN IMMEDIATE')
            target.execute('CREATE TABLE fixture_snapshot_role(role TEXT PRIMARY KEY CHECK(role=\'VERIFICATION_ONLY\'))')
            target.execute("INSERT INTO fixture_snapshot_role VALUES('VERIFICATION_ONLY')")
            target.commit()
        except sqlite3.Error as exc:raise SnapshotError('SNAPSHOT_COPY_FAILED') from exc
        finally:target.close()
    counts=_summary(dest);size,h=_hash(dest)
    m={'schema':'df-fr/synthetic-verification-snapshot/v0.1','role':'VERIFICATION_ONLY','created_at':datetime.now(timezone.utc).isoformat().replace('+00:00','Z'),
       'file':'snapshot.sqlite','bytes':size,'sha256':h,'application_id':APP_ID,'user_version':VERSION,'table_counts':counts,'real_orders':0}
    # Manifest written last; absence denotes incomplete/unverified backup, never auto-promote.
    with (bundle/'manifest.json').open('xb') as f:f.write(canonical(m)+b'\n');f.flush();os.fsync(f.fileno())
    return {'status':'VERIFICATION_SNAPSHOT_CREATED','manifest':m,'real_orders':0}

def _verify(bundle):
    bundle=Path(bundle);p=bundle/'manifest.json'
    try:
        with p.open('rb') as f:raw=f.read(65537)
    except OSError as exc:raise SnapshotError('MANIFEST_UNAVAILABLE') from exc
    if len(raw)>65536:raise SnapshotError('MANIFEST_TOO_LARGE')
    try:m=json.loads(raw.decode('utf-8'),object_pairs_hook=_pairs)
    except (ValueError,UnicodeError,RecursionError) as exc:raise SnapshotError('MANIFEST_INVALID') from exc
    _fields(m,('schema','role','created_at','file','bytes','sha256','application_id','user_version','table_counts','real_orders'),'MANIFEST_FIELDS')
    if m['schema']!='df-fr/synthetic-verification-snapshot/v0.1' or m['role']!='VERIFICATION_ONLY' or m['file']!='snapshot.sqlite' or type(m['bytes']) is not int or m['application_id']!=APP_ID or m['user_version']!=VERSION or m['real_orders']!=0 or not isinstance(m['sha256'],str) or not re.fullmatch('[a-f0-9]{64}',m['sha256']):raise SnapshotError('MANIFEST_INVALID')
    path=bundle/'snapshot.sqlite'
    try:size,h=_hash(path)
    except OSError as exc:raise SnapshotError('SNAPSHOT_UNAVAILABLE') from exc
    if (size,h)!=(m['bytes'],m['sha256']):raise SnapshotError('SNAPSHOT_HASH_MISMATCH')
    if _summary(path)!=m['table_counts']:raise SnapshotError('SNAPSHOT_COUNTS_MISMATCH')
    return m,path

def verify(bundle):
    m,_=_verify(bundle);return {'status':'VERIFICATION_SNAPSHOT_VERIFIED','manifest':m,'real_orders':0}

def restore(bundle,destination):
    m,source=_verify(bundle);destination=Path(destination);_reserve(destination)
    # Path is exclusively reserved; never overwrite an existing application DB.
    try:
        with source.open('rb') as a,destination.open('r+b') as b:
            total=0
            while True:
                chunk=a.read(1024*1024)
                if not chunk:break
                total+=len(chunk)
                if total>MAX_BYTES:raise SnapshotError('SNAPSHOT_TOO_LARGE')
                b.write(chunk)
            b.flush();os.fsync(b.fileno())
    except OSError as exc:raise SnapshotError('RESTORE_COPY_FAILED') from exc
    if _hash(destination)!=(m['bytes'],m['sha256']) or _summary(destination)!=m['table_counts']:raise SnapshotError('RESTORE_VERIFICATION_FAILED')
    return {'status':'RESTORED_VERIFICATION_ONLY','manifest':m,'real_orders':0}

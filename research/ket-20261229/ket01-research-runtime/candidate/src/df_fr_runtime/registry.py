"""W1-2 synthetic research evidence registry on the same single-host task store.
A projection subset of the existing v0.1 research-asset concepts, not a complete
schema implementation, trusted wall clock, authority or executable ESA registry.
Epochs are explicitly synthetic logical fixtures. No market or strategy access.
"""
from .contract import canonical, digest, _id, _integer, ContractError
from .task_store import _open, _load, TaskError
import json

CONTRACT_REF='research-asset-contract-v0.1.json@012f1188bc3aadd678b99bee7fa14713403fef1c'
TABLES={'research_registry_meta','research_assets','research_revocations'}

class RegistryError(ValueError): pass

def _ep(x): return _integer(x,0,2**31-1,'INVALID_LOGICAL_EPOCH')

def _identity(asset_id,version):
    return _id(asset_id,'INVALID_ASSET_ID'),_integer(version,1,2**31-1,'INVALID_ASSET_VERSION')

def _registry_tables(db):
    return {r[0] for r in db.execute('SELECT name FROM sqlite_master WHERE type=\'table\'')} & TABLES

def _check_registry(db):
    if _registry_tables(db)!=TABLES:
        raise RegistryError('REGISTRY_NOT_INITIALIZED_OR_INCOMPLETE')
    if db.execute('SELECT version FROM research_registry_meta').fetchall()!=[(1,)]:
        raise RegistryError('REGISTRY_VERSION_MISMATCH')

def init(path):
    with _open(path) as db:
        db.execute('BEGIN IMMEDIATE')
        found=_registry_tables(db)
        if found:
            _check_registry(db)
            status='ALREADY_INITIALIZED'
        else:
            db.execute('CREATE TABLE research_registry_meta(version INTEGER PRIMARY KEY CHECK(version=1))')
            db.execute('INSERT INTO research_registry_meta VALUES(1)')
            db.execute('''CREATE TABLE research_assets(asset_id TEXT,version INTEGER, task_key TEXT NOT NULL REFERENCES tasks(task_key),
                        body BLOB NOT NULL, body_sha TEXT NOT NULL, PRIMARY KEY(asset_id,version))''')
            db.execute('''CREATE TABLE research_revocations(asset_id TEXT,version INTEGER, known_epoch INTEGER NOT NULL,
                        effective_epoch INTEGER NOT NULL, body_sha TEXT NOT NULL, PRIMARY KEY(asset_id,version),
                        FOREIGN KEY(asset_id,version) REFERENCES research_assets(asset_id,version))''')
            status='REGISTRY_INITIALIZED'
        db.commit()
    return {'status':status,'scope':'SYNTHETIC_LOGICAL_EPOCHS','real_orders':0}

def _data(asset_id,version,task_key,spec,receipt,known,effective,until):
    from .research_evidence import EvidenceSpec
    from .research_experiment import ExperimentSpec
    if isinstance(spec,ExperimentSpec):raise RegistryError("RESEARCH_EXPERIMENT_NOT_ASSET_ADMISSION")
    if isinstance(spec,EvidenceSpec):raise RegistryError("RESEARCH_CHECK_NOT_ASSET_ADMISSION")
    return {'schema':'df-fr/synthetic-rka-reference/v0.1','contract_ref':CONTRACT_REF,
            'asset_id':asset_id,'asset_version':version,'asset_type':'experiment_result',
            'project_scope':'DF-FR','epistemic_status':'observation','lifecycle_status':'evidenced',
            'scope':'SYNTHETIC_LOGICAL_EPOCHS','known_epoch':known,'effective_epoch':effective,
            'valid_until_epoch':until,'task_key':task_key,'spec_sha256':spec.spec_sha256,
            'receipt_sha256':digest(receipt),'source_sha256':spec.source_sha256,
            'branch':spec.branch,'market_id':spec.market_id,'qualification':'RESEARCH_ONLY',
            'real_execution_authorized':False}

def _window(known,effective,until):
    known,effective,until=_ep(known),_ep(effective),_ep(until)
    if not effective < until or known >= until:
        raise RegistryError('INVALID_EVIDENCE_WINDOW')
    return known,effective,until

def _load_asset(db,asset_id,version):
    row=db.execute('SELECT task_key,body,body_sha FROM research_assets WHERE asset_id=? AND version=?',(asset_id,version)).fetchone()
    if row is None: raise RegistryError('ASSET_NOT_FOUND')
    key,raw,h=row
    try:
        asset=json.loads(raw)
        known,effective,until=_window(asset['known_epoch'],asset['effective_epoch'],asset['valid_until_epoch'])
        spec,state,receipt=_load(db,key)
        if state!='COMPLETED' or receipt is None:raise RegistryError('EVIDENCE_NOT_COMPLETED')
        expected=_data(asset_id,version,key,spec,receipt,known,effective,until)
        if canonical(expected)!=raw or digest(expected)!=h:raise RegistryError('ASSET_EVIDENCE_MISMATCH')
    except RegistryError: raise
    except (KeyError,TypeError,ValueError,RecursionError) as exc: raise RegistryError('ASSET_EVIDENCE_MISMATCH') from exc
    return asset,h

def register(path,asset_id,version,key,known,effective,until):
    asset_id,version=_identity(asset_id,version)
    known,effective,until=_window(known,effective,until)
    with _open(path) as db:
        db.execute('BEGIN IMMEDIATE');_check_registry(db)
        spec,state,receipt=_load(db,key)
        if state!='COMPLETED' or receipt is None:raise RegistryError('EVIDENCE_NOT_COMPLETED')
        asset=_data(asset_id,version,key,spec,receipt,known,effective,until)
        h=digest(asset)
        if db.execute('SELECT 1 FROM research_assets WHERE asset_id=? AND version=?',(asset_id,version)).fetchone():
            old,old_h=_load_asset(db,asset_id,version)
            if old_h!=h:raise RegistryError('ASSET_VERSION_CONFLICT')
            status='ALREADY_REGISTERED'
        else:
            db.execute('INSERT INTO research_assets VALUES(?,?,?,?,?)',(asset_id,version,key,canonical(asset),h))
            status='REGISTERED_RESEARCH_ONLY'
        db.commit()
    return {'status':status,'asset':asset,'content_hash':h,'real_orders':0}

def _revocation(db,asset,h):
    row=db.execute('SELECT known_epoch,effective_epoch,body_sha FROM research_revocations WHERE asset_id=? AND version=?',(asset['asset_id'],asset['asset_version'])).fetchone()
    if row is None:return None
    k,e,rh=row
    _ep(k);_ep(e)
    if k<asset['known_epoch'] or e<asset['effective_epoch'] or digest([h,k,e])!=rh:
        raise RegistryError('REVOCATION_MISMATCH')
    return k,e,rh

def revoke(path,asset_id,version,known,effective):
    asset_id,version=_identity(asset_id,version);known,effective=_ep(known),_ep(effective)
    with _open(path) as db:
        db.execute('BEGIN IMMEDIATE');_check_registry(db)
        asset,h=_load_asset(db,asset_id,version)
        if known<asset['known_epoch'] or effective<asset['effective_epoch']:
            raise RegistryError('REVOCATION_BEFORE_EVIDENCE')
        rh=digest([h,known,effective]);old=_revocation(db,asset,h)
        if old:
            if old!=(known,effective,rh):raise RegistryError('REVOCATION_CONFLICT')
            status='ALREADY_REVOKED_EVENT'
        else:
            db.execute('INSERT INTO research_revocations VALUES(?,?,?,?,?)',(asset_id,version,known,effective,rh))
            status='REVOCATION_RECORDED'
        db.commit()
    return {'status':status,'asset_id':asset_id,'asset_version':version,'event_sha256':rh,'real_orders':0}

def match(path,asset_id,version,as_of,requested_use):
    asset_id,version=_identity(asset_id,version);as_of=_ep(as_of)
    if requested_use not in ('research','esa'):raise RegistryError('USE_NOT_ENABLED')
    with _open(path,'ro') as db:
        db.execute('BEGIN');_check_registry(db)
        asset,h=_load_asset(db,asset_id,version)
        rev=_revocation(db,asset,h)
        if max(asset['known_epoch'],asset['effective_epoch'])>as_of:state='NOT_AVAILABLE'
        elif rev and max(rev[0],rev[1])<=as_of:state='REVOKED'
        elif as_of>=asset['valid_until_epoch']:state='EXPIRED'
        else:state='AVAILABLE_RESEARCH_ONLY'
        status=('REFUSED_NO_EXECUTABLE_ESA' if requested_use=='esa' else state)
        # No reclassification or execution; historical query does not expose future revocation.
        return {'status':status,'evidence_state':state,'asset_id':asset_id,'asset_version':version,
                'as_of_logical_epoch':as_of,'visible_content_hash':h if state not in ('NOT_AVAILABLE',) else None,
                'requested_use':requested_use,'eligible_strategy_count':0,'real_orders':0}

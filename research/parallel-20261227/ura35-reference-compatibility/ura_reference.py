"""Read-only URA reference query for the fixed research package and additive deltas.
No live registry, no task admission, no network, no execution/ESA permissions.
Use original schema/content validation receipt for the base; check current bytes,
asset integrity and reference identities on each bounded query.
"""
import json,hashlib,re
from pathlib import Path

# Reviewed current manifest receipt; activation of later explicitly pinned
# manifests still anchors to the same immutable base. A pin is NOT authority.
REVIEWED_MANIFEST_SHA256='d65003a8fe9f47f1d9b10e90997c7695f9c0bdb10edd65dc5a016fcecd318024'
SOURCE_LOOKUP_SHA256='db0d5b5fc00d4e4e76d535733bf9b00cad9c38b93c3566c1292a95275694ec94'
MANIFEST_NAME='URA-LIVE-REFERENCE.json'
MAX_REFERENCE_BYTES=1024*1024
MAX_MANIFEST_BYTES=65536
MAX_DELTAS=64
BASE_DELIVERY_COMMIT='e9d8e498b9ec8b475939133625c984c5f768c303'
BASE_FILES={'URA-ASSETS.jsonl': '136f406672e57b3d7943f63782d916b92ce0fc1002d4dcd764c0b8d8d3803b41', 'URA-EVIDENCE-MATRIX.json': '0e5940fffa713467e25526a1bc6d0ff04a770b55c0d0acbb4a611d9312739605', 'URA-EXPERIMENT-POOL.json': '8562862f799c599b29d5e958ffb824213a599271c4cc564cd031e417130f70af', 'URA-INDEX.json': '6bf97fbff7424225dd8d3db0a33b80d782340836a31325bf264cb0fcbfa0031d', 'URA-TRANSFER.md': 'dde7bc8e5fc402fcf4fae7c3eb4c1566f9af7102062d23e85c0893d58bbde471'}
class UraReferenceError(ValueError):pass


def enc(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode('utf-8')
def sha(b):return hashlib.sha256(b).hexdigest()
def need(ok,why):
    if not ok:raise UraReferenceError(why)
def _pairs(pairs):
    result={}
    for key,value in pairs:
        need(key not in result,'REFERENCE_DUPLICATE_KEY');result[key]=value
    return result

def _decode(raw):
    def nonfinite(_):raise UraReferenceError('REFERENCE_NONFINITE_JSON')
    return json.loads(raw,object_pairs_hook=_pairs,parse_constant=nonfinite)

def read(root,name,h,limit=MAX_REFERENCE_BYTES):
    need(type(h) is str and re.fullmatch('[a-f0-9]{64}',h) is not None,'REFERENCE_HASH_FORMAT')
    f=(root/name).resolve();need(root in f.parents and f.is_file(),'REFERENCE_PATH')
    with f.open('rb') as stream:b=stream.read(limit+1)
    need(len(b)<=limit,'REFERENCE_TOO_LARGE')
    need(sha(b)==h,'REFERENCE_HASH_MISMATCH');return b

def asset_map(records):
    out={}
    for x in records:
        k=x['asset_id'];h=x['content_hash'];need(k not in out,'DUPLICATE_ASSET')
        need(sha(enc({k:v for k,v in x.items() if k!='content_hash'}))==h,'ASSET_HASH_MISMATCH')
        need(x['real_execution_authorized'] is False and x['reuse_scope']==['research'] and x['asset_type']!='executable_strategy','ASSET_SCOPE')
        out[k]=x
    return out

def _load(root,pin):
    root=Path(root).resolve()
    need(type(pin) is str and re.fullmatch('[a-f0-9]{64}',pin) is not None,'MANIFEST_PIN_REQUIRED')
    try:
        raw=read(root,MANIFEST_NAME,pin,MAX_MANIFEST_BYTES)
    except (OSError,UraReferenceError) as ex:raise UraReferenceError('MANIFEST_HASH_OR_PATH_MISMATCH') from ex
    manifest=_decode(raw)
    need(manifest['schema']=='DF_FR_URA_LIVE_REFERENCE_V1' and manifest['scope']=='RESEARCH_ONLY_NO_ESA','MANIFEST_SCOPE')
    need(manifest['delivery_commit']==BASE_DELIVERY_COMMIT and manifest['base_files']==BASE_FILES,'BASE_ANCHOR_MISMATCH')
    need(type(manifest['additive_deltas']) is list and len(manifest['additive_deltas'])<=MAX_DELTAS,'DELTA_LIMIT')
    files={n:read(root,n,h) for n,h in BASE_FILES.items()}
    assets=asset_map([_decode(x) for x in files['URA-ASSETS.jsonl'].splitlines() if x.strip()]);matrix=_decode(files['URA-EVIDENCE-MATRIX.json']);pool={x['id']:x for x in _decode(files['URA-EXPERIMENT-POOL.json'])};index=_decode(files['URA-INDEX.json']);rows={x['asset']:x for x in matrix['rows']}
    need(set(assets)==set(rows),'MATRIX_ASSET_MISMATCH');need(len(assets)==118 and len(pool)==10,'BASE_COUNT_MISMATCH')
    deltas={};updates={};seen=set()
    for d in manifest['additive_deltas']:
        need(type(d) is dict and set(d)=={'asset_file','asset_sha256','evidence_file','evidence_sha256','result_commit'},'DELTA_MANIFEST_FIELDS')
        path=d['asset_file']
        need(type(path) is str and re.fullmatch(r'experiments/[a-zA-Z0-9_.-]{1,128}/asset-delta\.jsonl',path) is not None,'DELTA_PATH')
        path_parent=Path(path).parent.as_posix()
        need(Path(path_parent).name not in ('.','..'),'DELTA_PATH')
        need(path_parent not in seen and d['evidence_file']==path_parent+'/evidence-delta.json' and type(d['result_commit']) is str and re.fullmatch('[a-f0-9]{40}',d['result_commit']) is not None,'DELTA_PATH_OR_ID')
        seen.add(path_parent)
        asset_docs=asset_map([_decode(x) for x in read(root,d['asset_file'],d['asset_sha256']).splitlines() if x.strip()]);e=_decode(read(root,d['evidence_file'],d['evidence_sha256']))
        need(e['schema']=='DF_FR_URA_EVIDENCE_DELTA_V1' and e['parent_ura_commit']==BASE_DELIVERY_COMMIT and e['experiment_id'] in pool and set(asset_docs)=={e['new_asset_id']},'DELTA_BINDING')
        need(e['new_asset_content_hash']==asset_docs[e['new_asset_id']]['content_hash'] and e['real_execution_authorized'] is False and e['esa_granted'] is False,'DELTA_SCOPE')
        # An evidence delta has one primary experiment group. Its source
        # references may span existing base groups; that is not group admission.
        parents=e['base_assets']
        need(type(parents) is list and bool(parents) and all(type(x) is str for x in parents),'DELTA_MISSING_PARENT')
        parent_set=set(parents); primary=set(pool[e['experiment_id']]['assets'])
        need(len(parent_set)==len(parents) and parent_set<=set(assets) and primary<=set(assets) and bool(parent_set & primary),'DELTA_MISSING_PARENT')
        for k,v in asset_docs.items():need(k not in assets and k not in deltas,'DELTA_ASSET_CONFLICT');deltas[k]=v
        updates.setdefault(e['experiment_id'],[]).append(e)
    need(len(deltas)==len(manifest['additive_deltas']),'DELTA_COUNT_MISMATCH')
    # Re-read all referenced files and the manifest before returning, so
    # this query cannot silently mix two mutable directory revisions.
    for name,h in manifest['base_files'].items():read(root,name,h)
    for d in manifest['additive_deltas']:
        read(root,d['asset_file'],d['asset_sha256']);read(root,d['evidence_file'],d['evidence_sha256'])
    need(read(root,MANIFEST_NAME,pin,MAX_MANIFEST_BYTES)==raw,'MANIFEST_CHANGED_DURING_READ')
    return manifest,assets,rows,pool,index,matrix,deltas,updates

def load(root,pin):
    try:return _load(root,pin)
    except UraReferenceError:raise
    except (OSError,ValueError,KeyError,TypeError,AttributeError,RecursionError) as ex:
        raise UraReferenceError('REFERENCE_FORMAT_OR_PATH_MISMATCH') from ex

def _summary(m,a,p,d,pin):
    return {'scope':'RESEARCH_ONLY_NO_ESA','delivery_commit':m['delivery_commit'],
            'manifest_sha256':pin,'base_asset_count':len(a),'additive_asset_count':len(d),
            'experiment_count':len(p),'esa_granted':False,'real_execution_authorized':False,
            'real_orders':0,'registry_admission':False,'task_admission':False}

def summary(root,pin):
    m,a,r,p,i,e,d,u=load(root,pin)
    return _summary(m,a,p,d,pin)

def lookup(root,selector,pin):
    m,a,r,p,i,e,d,u=load(root,pin);out=_summary(m,a,p,d,pin)
    if selector in p:
        experiment=p[selector];ids=experiment['assets'];need(set(ids)<=set(a),'EXPERIMENT_ASSET_MISMATCH');records=[r[k] for k in ids]
        components=sorted({z for rec in records for z in rec['components']});evidence=sorted({z for rec in records for z in rec['engineering_context']})
        return {**out,'experiment':experiment,'assets':[a[k] for k in ids],'matrix_rows':records,'component_sources':{k:i['sources'][k] for k in components},'engineering_evidence':{k:e['evidence'][k] for k in evidence},'additive_updates':u.get(selector,[]),'additive_assets':[d[x['new_asset_id']] for x in u.get(selector,[])]}
    if selector in a:return {**out,'asset':a[selector],'matrix_row':r[selector],'linked_experiments':[x for x,v in p.items() if selector in v['assets']]}
    if selector in d:return {**out,'asset':d[selector],'additive_parent_experiments':[k for k,v in u.items() if any(x['new_asset_id']==selector for x in v)]}
    raise UraReferenceError('REFERENCE_NOT_FOUND')

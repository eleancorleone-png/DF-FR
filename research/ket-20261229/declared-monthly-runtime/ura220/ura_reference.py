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
# Extended deltas require explicit reviewed catalog+manifest membership below; legacy limit unchanged.
MAX_REVIEWED_DELTAS=128
BASE_DELIVERY_COMMIT='e9d8e498b9ec8b475939133625c984c5f768c303'
BASE_FILES={'URA-ASSETS.jsonl': '136f406672e57b3d7943f63782d916b92ce0fc1002d4dcd764c0b8d8d3803b41', 'URA-EVIDENCE-MATRIX.json': '0e5940fffa713467e25526a1bc6d0ff04a770b55c0d0acbb4a611d9312739605', 'URA-EXPERIMENT-POOL.json': '8562862f799c599b29d5e958ffb824213a599271c4cc564cd031e417130f70af', 'URA-INDEX.json': '6bf97fbff7424225dd8d3db0a33b80d782340836a31325bf264cb0fcbfa0031d', 'URA-TRANSFER.md': 'dde7bc8e5fc402fcf4fae7c3eb4c1566f9af7102062d23e85c0893d58bbde471'}
# Finite, independently verified topic evidence catalog. Reference only; not the experiment pool.
# Each entry pins immutable public source-result bytes verified at its stated Git commit.
TOPIC_CATALOG_NAME='reviewed-topic-catalog.json'
MAX_TOPIC_CATALOG_BYTES=MAX_REFERENCE_BYTES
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

def _topic_catalog(pin):
    # Fixed package-local reviewed data only; the caller cannot select a path.
    # Pin integrity is not authority: candidate package provenance must be reviewed independently.
    package_root=Path(__file__).resolve().parent
    f=package_root/TOPIC_CATALOG_NAME
    need(f.is_file() and not f.is_symlink(),'TOPIC_CATALOG_PATH')
    if pin is None:
        # Read the reviewed package data for deny-only identity protection; never admit a topic without an explicit pin.
        with f.open('rb') as stream:raw=stream.read(MAX_TOPIC_CATALOG_BYTES+1)
        need(len(raw)<=MAX_TOPIC_CATALOG_BYTES,'TOPIC_CATALOG_LIMIT')
    else:
        try:raw=read(package_root,TOPIC_CATALOG_NAME,pin,MAX_TOPIC_CATALOG_BYTES)
        except (OSError,UraReferenceError) as ex:raise UraReferenceError('TOPIC_CATALOG_HASH_OR_PATH_MISMATCH') from ex
    c=_decode(raw)
    need(type(c) is dict and set(c)=={'schema','scope','base_delivery_commit','reviewed_manifests','topics'} and c['schema']=='DF_FR_URA_REVIEWED_TOPIC_CATALOG_V1' and c['scope']=='RESEARCH_ONLY_NOT_EXPERIMENT_POOL' and c['base_delivery_commit']==BASE_DELIVERY_COMMIT,'TOPIC_CATALOG_SCOPE')
    topics=c['topics'];manifests=c['reviewed_manifests']
    need(type(topics) is dict and 0<len(topics)<=MAX_REVIEWED_DELTAS and type(manifests) is dict and 0<len(manifests)<=MAX_DELTAS,'TOPIC_CATALOG_LIMIT')
    need(all(type(k) is str and re.fullmatch('[a-f0-9]{64}',k) and type(v) is list and len(set(v))==len(v) and set(v)<=set(topics) for k,v in manifests.items()),'TOPIC_CATALOG_MANIFESTS')
    for path,t in topics.items():
        need(type(path) is str and re.fullmatch(r'experiments/[a-zA-Z0-9_.-]{1,128}/asset-delta\.jsonl',path) and type(t) is dict and set(t)-{'reviewed_parent'}=={'manifest_entry','experiment_id','parent_assets','asset_id','asset_content_hash','result_ref','result_sha256','result_path'} and t['manifest_entry']['asset_file']==path,'TOPIC_CATALOG_ENTRY')
        if 'reviewed_parent' in t:
            q=t['reviewed_parent']
            need(type(q) is dict and set(q)=={'commit','prefix_count','prefix_sha256','manifest_sha256','base_files_sha256'} and type(q['commit']) is str and re.fullmatch('[a-f0-9]{40}',q['commit']) and q['commit']!=BASE_DELIVERY_COMMIT and type(q['prefix_count']) is int and 0<q['prefix_count']<MAX_REVIEWED_DELTAS and all(type(q[k]) is str and re.fullmatch('[a-f0-9]{64}',q[k]) for k in ('prefix_sha256','manifest_sha256','base_files_sha256')),'TOPIC_REVIEWED_PARENT')
        need(type(t['result_ref']) is str and re.fullmatch('git:blob:[a-f0-9]{40}',t['result_ref']) and type(t['result_sha256']) is str and re.fullmatch('[a-f0-9]{64}',t['result_sha256']) and type(t['result_path']) is str and t['result_path'].startswith('research/'),'TOPIC_CATALOG_RESULT')
    return c,topics

def _load(root,pin,topic_catalog_pin=None):
    root=Path(root).resolve()
    need(type(pin) is str and re.fullmatch('[a-f0-9]{64}',pin) is not None,'MANIFEST_PIN_REQUIRED')
    try:
        raw=read(root,MANIFEST_NAME,pin,MAX_MANIFEST_BYTES)
    except (OSError,UraReferenceError) as ex:raise UraReferenceError('MANIFEST_HASH_OR_PATH_MISMATCH') from ex
    manifest=_decode(raw)
    need(manifest['schema']=='DF_FR_URA_LIVE_REFERENCE_V1' and manifest['scope']=='RESEARCH_ONLY_NO_ESA','MANIFEST_SCOPE')
    need(manifest['delivery_commit']==BASE_DELIVERY_COMMIT and manifest['base_files']==BASE_FILES,'BASE_ANCHOR_MISMATCH')
    need(type(manifest['additive_deltas']) is list and len(manifest['additive_deltas'])<=(MAX_REVIEWED_DELTAS if topic_catalog_pin is not None else MAX_DELTAS),'DELTA_LIMIT')
    files={n:read(root,n,h) for n,h in BASE_FILES.items()}
    assets=asset_map([_decode(x) for x in files['URA-ASSETS.jsonl'].splitlines() if x.strip()]);matrix=_decode(files['URA-EVIDENCE-MATRIX.json']);pool={x['id']:x for x in _decode(files['URA-EXPERIMENT-POOL.json'])};index=_decode(files['URA-INDEX.json']);rows={x['asset']:x for x in matrix['rows']}
    need(set(assets)==set(rows),'MATRIX_ASSET_MISMATCH');need(len(assets)==118 and len(pool)==10,'BASE_COUNT_MISMATCH')
    catalog,reviewed_topics=_topic_catalog(topic_catalog_pin)
    if topic_catalog_pin is not None:
        need(pin in catalog['reviewed_manifests'],'TOPIC_MANIFEST_UNREVIEWED')
        need([d['asset_file'] for d in manifest['additive_deltas'] if d['asset_file'] in reviewed_topics]==catalog['reviewed_manifests'][pin],'TOPIC_MANIFEST_SEQUENCE')
    topic_ids={v['asset_id']:k for k,v in reviewed_topics.items()}
    need(len(topic_ids)==len(reviewed_topics),'TOPIC_CATALOG_DUPLICATE')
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
        need(e['schema']=='DF_FR_URA_EVIDENCE_DELTA_V1' and set(asset_docs)=={e['new_asset_id']},'DELTA_BINDING')
        need(e['new_asset_content_hash']==asset_docs[e['new_asset_id']]['content_hash'] and e['real_execution_authorized'] is False and e['esa_granted'] is False,'DELTA_SCOPE')
        # An evidence delta has one primary experiment group. Its source
        # references may span existing base groups; that is not group admission.
        parents=e['base_assets']
        need(type(parents) is list and all(type(x) is str for x in parents),'DELTA_MISSING_PARENT')
        parent_set=set(parents)
        primary_group=e['experiment_id'] in pool
        topic=reviewed_topics.get(path)
        # The immutable original anchor is the default. Explicit reviewed
        # successor records must bind the exact audited prior prefix.
        if e['parent_ura_commit']!=BASE_DELIVERY_COMMIT:
            need(topic is not None and topic_catalog_pin is not None and not primary_group and d==topic['manifest_entry'] and 'reviewed_parent' in topic,'DELTA_BINDING')
            q=topic['reviewed_parent'];count=len(seen)-1
            need(e['parent_ura_commit']==q['commit'] and count==q['prefix_count'] and sha(enc(manifest['additive_deltas'][:count]))==q['prefix_sha256'] and sha(enc(manifest['base_files']))==q['base_files_sha256'],'TOPIC_REVIEWED_PARENT_MISMATCH')
        elif topic is not None:need('reviewed_parent' not in topic,'TOPIC_REVIEWED_PARENT_MISMATCH')
        # Research topic roots may have no predecessor only in an explicitly
        # reviewed package-local catalog entry; old experiment groups still require parents.
        if not parents:need(topic is not None and topic_catalog_pin is not None and not primary_group and topic['parent_assets']==[],'DELTA_MISSING_PARENT')
        if e['new_asset_id'] in topic_ids:need(topic_ids[e['new_asset_id']]==path,'TOPIC_ASSET_PATH_MISMATCH')
        if topic is not None:
            need(topic_catalog_pin is not None,'TOPIC_CATALOG_PIN_REQUIRED')
            need(not primary_group,'TOPIC_NOT_EXPERIMENT_POOL')
            need(d==topic['manifest_entry'] and e['experiment_id']==topic['experiment_id'] and e['new_asset_id']==topic['asset_id'] and e['new_asset_content_hash']==topic['asset_content_hash'] and e['result_commit']==d['result_commit'] and e['new_source_result_ref']==topic['result_ref'] and e['raw_result_sha256']==topic['result_sha256'] and parents==topic['parent_assets'],'TOPIC_CATALOG_MISMATCH')
            need(all(e[k] is True for k in ('prior_assets_preserved','prior_experiment_pool_preserved','no_OOS_read','no_new_fees')),'TOPIC_SCOPE')
            linked=[r for r in asset_docs[e['new_asset_id']]['evidence_refs'] if r['ref']==topic['result_ref'] and r['sha256']==topic['result_sha256']]
            need(len(linked)==1,'TOPIC_RESULT_LINK')
            need(len(parent_set)==len(parents) and parent_set<=set(assets)|set(deltas),'TOPIC_PARENT_NOT_PREVIOUS')
        elif primary_group:
            primary=set(pool[e['experiment_id']]['assets'])
            need(len(parent_set)==len(parents) and parent_set<=set(assets) and primary<=set(assets) and bool(parent_set & primary),'DELTA_MISSING_PARENT')
        else:
            need(False,'TOPIC_CATALOG_PIN_REQUIRED' if topic_catalog_pin is None else 'TOPIC_UNREVIEWED')
        for k,v in asset_docs.items():need(k not in assets and k not in deltas,'DELTA_ASSET_CONFLICT');deltas[k]=v
        if primary_group:updates.setdefault(e['experiment_id'],[]).append(e)
    need(len(deltas)==len(manifest['additive_deltas']),'DELTA_COUNT_MISMATCH')
    # Re-read all referenced files and the manifest before returning, so
    # this query cannot silently mix two mutable directory revisions.
    for name,h in manifest['base_files'].items():read(root,name,h)
    for d in manifest['additive_deltas']:
        read(root,d['asset_file'],d['asset_sha256']);read(root,d['evidence_file'],d['evidence_sha256'])
    need(read(root,MANIFEST_NAME,pin,MAX_MANIFEST_BYTES)==raw,'MANIFEST_CHANGED_DURING_READ')
    if catalog is not None:need(_topic_catalog(topic_catalog_pin)[0]==catalog,'TOPIC_CATALOG_CHANGED_DURING_READ')
    return manifest,assets,rows,pool,index,matrix,deltas,updates

def load(root,pin,topic_catalog_pin=None):
    try:return _load(root,pin,topic_catalog_pin)
    except UraReferenceError:raise
    except (OSError,ValueError,KeyError,TypeError,AttributeError,RecursionError) as ex:
        raise UraReferenceError('REFERENCE_FORMAT_OR_PATH_MISMATCH') from ex

def _summary(m,a,p,d,pin):
    return {'scope':'RESEARCH_ONLY_NO_ESA','delivery_commit':m['delivery_commit'],
            'manifest_sha256':pin,'base_asset_count':len(a),'additive_asset_count':len(d),
            'experiment_count':len(p),'esa_granted':False,'real_execution_authorized':False,
            'real_orders':0,'registry_admission':False,'task_admission':False}

def summary(root,pin,topic_catalog_pin=None):
    m,a,r,p,i,e,d,u=load(root,pin,topic_catalog_pin)
    return _summary(m,a,p,d,pin)

def lookup(root,selector,pin,topic_catalog_pin=None):
    m,a,r,p,i,e,d,u=load(root,pin,topic_catalog_pin);out=_summary(m,a,p,d,pin)
    if selector in p:
        experiment=p[selector];ids=experiment['assets'];need(set(ids)<=set(a),'EXPERIMENT_ASSET_MISMATCH');records=[r[k] for k in ids]
        components=sorted({z for rec in records for z in rec['components']});evidence=sorted({z for rec in records for z in rec['engineering_context']})
        return {**out,'experiment':experiment,'assets':[a[k] for k in ids],'matrix_rows':records,'component_sources':{k:i['sources'][k] for k in components},'engineering_evidence':{k:e['evidence'][k] for k in evidence},'additive_updates':u.get(selector,[]),'additive_assets':[d[x['new_asset_id']] for x in u.get(selector,[])]}
    if selector in a:return {**out,'asset':a[selector],'matrix_row':r[selector],'linked_experiments':[x for x,v in p.items() if selector in v['assets']]}
    if selector in d:
        found={**out,'asset':d[selector],'additive_parent_experiments':[k for k,v in u.items() if any(x['new_asset_id']==selector for x in v)]}
        for topic in _topic_catalog(topic_catalog_pin)[1].values():
            if topic['asset_id']==selector:
                found['research_topic_reference']={'topic_id':topic['experiment_id'],'parent_asset_ids':topic['parent_assets'],'result_commit':topic['manifest_entry']['result_commit'],'result_ref':topic['result_ref'],'result_sha256':topic['result_sha256'],'catalog_sha256':topic_catalog_pin,'scope':'REFERENCE_ONLY_NOT_EXPERIMENT_POOL','task_admission':False,'real_execution_authorized':False,'esa_granted':False}
                break
        return found
    raise UraReferenceError('REFERENCE_NOT_FOUND')

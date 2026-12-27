"""Read-only URA reference query for the fixed research package and additive deltas.
No live registry, no task admission, no network, no execution/ESA permissions.
Use original schema/content validation receipt for the base; check current bytes,
asset integrity and reference identities on each bounded query.
"""
import argparse,json,hashlib,sys
from pathlib import Path

def enc(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode('utf-8')
def sha(b):return hashlib.sha256(b).hexdigest()
def need(ok,why):
    if not ok:raise ValueError(why)
def read(root,name,h):
    f=(root/name).resolve();need(root in f.parents,'REFERENCE_PATH');b=f.read_bytes();need(sha(b)==h,'REFERENCE_HASH_MISMATCH');return b

def asset_map(records):
    out={}
    for x in records:
        k=x['asset_id'];h=x['content_hash'];need(k not in out,'DUPLICATE_ASSET')
        need(sha(enc({k:v for k,v in x.items() if k!='content_hash'}))==h,'ASSET_HASH_MISMATCH')
        need(x['real_execution_authorized'] is False and 'research' in x['reuse_scope'],'ASSET_SCOPE')
        out[k]=x
    return out

def load(root):
    manifest=json.loads((root/'URA-LIVE-REFERENCE.json').read_text());need(manifest['scope']=='RESEARCH_ONLY_NO_ESA','MANIFEST_SCOPE')
    files={n:read(root,n,h) for n,h in manifest['base_files'].items()}
    assets=asset_map([json.loads(x) for x in files['URA-ASSETS.jsonl'].splitlines() if x.strip()]);matrix=json.loads(files['URA-EVIDENCE-MATRIX.json']);pool={x['id']:x for x in json.loads(files['URA-EXPERIMENT-POOL.json'])};index=json.loads(files['URA-INDEX.json']);rows={x['asset']:x for x in matrix['rows']}
    need(set(assets)==set(rows),'MATRIX_ASSET_MISMATCH');need(len(assets)==118 and len(pool)==10,'BASE_COUNT_MISMATCH')
    deltas={};updates={}
    for d in manifest['additive_deltas']:
        asset_docs=asset_map([json.loads(x) for x in read(root,d['asset_file'],d['asset_sha256']).splitlines() if x.strip()]);e=json.loads(read(root,d['evidence_file'],d['evidence_sha256']))
        need(e['experiment_id'] in pool and e['new_asset_id'] in asset_docs,'DELTA_BINDING')
        need(e['new_asset_content_hash']==asset_docs[e['new_asset_id']]['content_hash'] and e['real_execution_authorized'] is False and e['esa_granted'] is False,'DELTA_SCOPE')
        need(set(e['base_assets'])<=set(assets),'DELTA_MISSING_PARENT')
        for k,v in asset_docs.items():need(k not in assets and k not in deltas,'DELTA_ASSET_CONFLICT');deltas[k]=v
        updates.setdefault(e['experiment_id'],[]).append(e)
    return manifest,assets,rows,pool,index,matrix,deltas,updates

def lookup(root,selector):
    m,a,r,p,i,e,d,u=load(root);out={'scope':'RESEARCH_ONLY_NO_ESA','delivery_commit':m['delivery_commit'],'base_asset_count':len(a),'additive_asset_count':len(d)}
    if selector in p:
        experiment=p[selector];ids=experiment['assets'];need(set(ids)<=set(a),'EXPERIMENT_ASSET_MISMATCH');records=[r[k] for k in ids]
        components=sorted({z for rec in records for z in rec['components']});evidence=sorted({z for rec in records for z in rec['engineering_context']})
        return {**out,'experiment':experiment,'assets':[a[k] for k in ids],'matrix_rows':records,'component_sources':{k:i['sources'][k] for k in components},'engineering_evidence':{k:e['evidence'][k] for k in evidence},'additive_updates':u.get(selector,[]),'additive_assets':[d[x['new_asset_id']] for x in u.get(selector,[])]}
    if selector in a:return {**out,'asset':a[selector],'matrix_row':r[selector],'linked_experiments':[x for x,v in p.items() if selector in v['assets']]}
    if selector in d:return {**out,'asset':d[selector],'additive_parent_experiments':[k for k,v in u.items() if any(x['new_asset_id']==selector for x in v)]}
    raise ValueError('REFERENCE_NOT_FOUND')

def main():
    ap=argparse.ArgumentParser();ap.add_argument('selector');args=ap.parse_args();root=Path(__file__).resolve().parent
    try:print(json.dumps(lookup(root,args.selector),ensure_ascii=False,sort_keys=True));return 0
    except (OSError,ValueError,KeyError,TypeError) as ex:print(json.dumps({'status':'REFUSED','reason':str(ex)}),file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())

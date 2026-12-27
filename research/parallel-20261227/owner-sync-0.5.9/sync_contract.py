"""Local proof contract for Owner display only. No HTTP, credentials, control or live producer."""
import datetime as dt
import hashlib
import json
import re
import sqlite3

VERSION = 'df-fr/owner-research-display-sync/v0.1'
SOURCE_VERSION = 'df-fr/runtime-seven-domain/v0.1'
RUNTIME_VERSION = '0.5.6'
SOURCE_COMPONENTS = ('76f437453c0817db9e0f2e7c523c7de1ba801991155607d2d64f066572c6d18c','d20aed149746d095b21bac53314c13706a1055dd2d3bb02821a4a82e85d5747a')
SOURCE_PIN = hashlib.sha256(':'.join(SOURCE_COMPONENTS).encode()).hexdigest()
# A separate, fixed archived 0.5.9 projection contract, not a live producer.
VERSION_059='df-fr/owner-research-display-sync/v0.2'
RUNTIME_VERSION_059='0.5.9'
ARCHIVE_REF_059='0d63be3131612a20e2106933b7131406edbcc89c'
ARCHIVE_BLOB_059='1e9dd4f5c274db1a2657df970b3fc0bd6737318c'
SOURCE_COMPONENTS_059=('a5963dc634a3707039eae9432987d62ecc1b54bb6120a8575379355508f2b7d3','4189beaa2921bbe1441509b973fc2418681650c97774baac9a591db215517b66')
PROJECTION_SHA_059='215dfc347ab33c9a94318296a901afeaf0b990e2b90a3009d3a50d4387c608db'
ENGINEERING_RECEIPT_SHA_059='e25314667538d6539b391b1e24f3d3803ec409662075051642eb52db776e57c9'
SOURCE_READ_AT_059='2026-12-27T07:36:23.060521Z'
SOURCE_PIN_059=hashlib.sha256(':'.join((*SOURCE_COMPONENTS_059,PROJECTION_SHA_059,ENGINEERING_RECEIPT_SHA_059,ARCHIVE_REF_059,ARCHIVE_BLOB_059)).encode()).hexdigest()
CONTENT_SHA_059='e1540007e05b0e270a1bb1344f7921f52f63a7a94d9a70d98dcce63586ce6e26'

DOMAINS = {
 'arena': {'qualified','arena-status'},
 'attention': {'authorization','registry-state','catalog-state','worker-state','ura-execution','research-receipt-qualification'},
 'controls': {'claimed','fenced','committed','control-interface'},
 'market': {'bars','observation-count','real-orders','virtual-control-receipts','virtual-ledger'},
 'overview': {'run-scope','task-count','completed','pending'},
 'research': {'rka','revocations','receipt-count','fixed-research-evidence-checks','fixed-research-experiment-receipts','catalog-contract-fixture-receipts','catalog-scale-family-engineering-receipts','ura-base-assets','ura-additive-assets','ura-experiments','current-page-research-details','current-page-exact-ura-links'},
 'resources': {'source-count','cpu','fees'},
}
STATUSES = {'NOT_ENABLED','NOT_INITIALIZED','OBSERVED_SCOPED','READ_ONLY','NOT_INTEGRATED','SCOPED','UNKNOWN'}
STRINGS = {'NOT_ENABLED','NOT_AUTHORIZED','NOT_INITIALIZED','PRESENT','RESEARCH_ONLY_NO_ESA','READ_ONLY','NOT_INTEGRATED','ENGINEERING_AND_FIXED_RESEARCH_EVIDENCE_ONLY','ENGINEERING_AND_FIXED_SYNTHETIC_RESEARCH_EXPERIMENT_ONLY','MIXED_LOCAL_RESEARCH_AND_ENGINEERING_SCOPES'}
KINDS = {
 'SYNTHETIC_ARCHIVED_AGGREGATES':'FIXED_RESEARCH_EVIDENCE_CHECK_ONLY',
 'EXPOSED_HISTORICAL_ARCHIVED_AGGREGATES':'FIXED_RESEARCH_EVIDENCE_CHECK_ONLY',
 'SYNTHETIC_FIXED_RESEARCH_ONLY':'FIXED_SYNTHETIC_RESEARCH_EXPERIMENT_ONLY',
 'SYNTHETIC_SCALE_FAMILY_ENGINEERING_ONLY':'FIXED_DECLARATIVE_SCALE_PRIOR_ENGINEERING_CHECK',
 'SYNTHETIC_INTEGER_CONTRACT_FIXTURE_ONLY':'FIXED_DECLARATIVE_RESEARCH_CONTRACT_FIXTURE',
}
SCOPE_PREFIX = 'LOCAL_SYNTHETIC_RUNTIME_READ_MODEL_PLUS_'
SCOPES = {SCOPE_PREFIX+s+'_PLUS_SEPARATE_URA_REFERENCE_STATUS' for s in ('FIXED_RESEARCH_EVIDENCE','FIXED_SYNTHETIC_RESEARCH_EXPERIMENT','FIXED_CATALOG_SCALE_PRIOR_ENGINEERING_CHECK_PLUS_FIXED_CATALOG_CONTRACT_FIXTURE')}
DOMAINS_059={**DOMAINS,'research':DOMAINS['research']|{'catalog-mature-feedback-engineering-receipts','catalog-mature-feedback-child-engineering-receipts'}}
KINDS_059={**KINDS,'SYNTHETIC_MATURE_FEEDBACK_ENGINEERING_ONLY':'FIXED_DECLARATIVE_MATURE_FEEDBACK_ENGINEERING_CHECK','SYNTHETIC_MATURE_FEEDBACK_CHILD_ENGINEERING_ONLY':'FIXED_DECLARATIVE_MATURE_FEEDBACK_CHILD_ENGINEERING_CHECK'}
SCOPE_059=SCOPE_PREFIX+'FIXED_CATALOG_MATURE_FEEDBACK_CHILD_ENGINEERING_CHECK_PLUS_FIXED_CATALOG_MATURE_FEEDBACK_ENGINEERING_CHECK_PLUS_FIXED_CATALOG_SCALE_PRIOR_ENGINEERING_CHECK_PLUS_FIXED_CATALOG_CONTRACT_FIXTURE_PLUS_SEPARATE_URA_REFERENCE_STATUS'
TASK_STATES = {'COMPLETED','PENDING'}  # exact current task_store schema
ORIGINS = {'ARCHIVE_ONLY','LOCAL_FIXTURE_ONLY'}
# Claims and task/receipt state in current runtime are separate, with explicit unknown / absent claims.
WORKER_BY_TASK = {
    'PENDING': ({'CLAIMED','FENCED'}, {'UNCLAIMED','NOT_INITIALIZED','UNKNOWN'}),
    'COMPLETED': ({'COMMITTED'}, {'COMPLETED_NO_WORKER_CLAIM','NOT_INITIALIZED','UNKNOWN'}),
}
HEX = re.compile(r'[0-9a-f]{64}\Z')
ID = re.compile(r'[A-Za-z0-9_-]{1,80}\Z')
TTL_MS = 60000  # local fixture threshold only; production SLA and clock trust UNKNOWN

def require(ok):
    if not ok: raise ValueError('INVALID_NO_CHANGE')
def digest(x):
    return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode()).hexdigest()
def sha(b): return hashlib.sha256(b).hexdigest()
def hex64(x): return isinstance(x,str) and HEX.fullmatch(x) is not None
def integer(x,lo,hi): return type(x) is int and lo<=x<=hi
def stamp(s):
    require(isinstance(s,str) and len(s)<=32 and s.endswith('Z'))
    try: t=dt.datetime.fromisoformat(s[:-1]+'+00:00')
    except ValueError: raise ValueError('INVALID_NO_CHANGE') from None
    return int(t.timestamp()*1000)
def exact(x,keys): return isinstance(x,dict) and set(x)==set(keys)

def validate_content(c,runtime_version=RUNTIME_VERSION):
    require(runtime_version in (RUNTIME_VERSION,RUNTIME_VERSION_059))
    new=runtime_version==RUNTIME_VERSION_059
    domains=DOMAINS_059 if new else DOMAINS
    kinds=KINDS_059 if new else KINDS
    scopes={SCOPE_059} if new else SCOPES
    require(exact(c,{'scope','domains','receipts','child_evidence'} if new else {'scope','domains','receipts'}) and c['scope'] in scopes and exact(c['domains'],domains))
    for k,rows in c['domains'].items():
        require(isinstance(rows,dict) and set(rows)<=domains[k] and 0<len(rows)<=16)
        for key,row in rows.items():
            require(exact(row,{'status','value'}) and row['status'] in STATUSES)
            v=row['value']; require(v is None or integer(v,0,10**9) or isinstance(v,str) and v in STRINGS)
    require(c['domains']['arena'].get('qualified',{}).get('value')==0 and c['domains']['market'].get('real-orders',{}).get('value')==0 and c['domains']['controls'].get('control-interface',{}).get('value')=='READ_ONLY')
    require(isinstance(c['receipts'],list) and len(c['receipts'])<=16)
    seen=set()
    for r in c['receipts']:
        require(exact(r,{'task_key','spec_sha256','result_sha256','source_sha256','classification','scope','state','receipt_status','worker_state','generation','ura_asset_id','ura_manifest_sha256','ura_asset_content_sha256'}))
        require(hex64(r['task_key']) and r['task_key'] not in seen and hex64(r['spec_sha256']))
        seen.add(r['task_key'])
        require(r['classification'] in kinds and kinds[r['classification']]==r['scope'] and r['state'] in TASK_STATES)
        with_generation,without_generation=WORKER_BY_TASK[r['state']]
        require((r['worker_state'] in with_generation and integer(r['generation'],1,10**9)) or
                (r['worker_state'] in without_generation and r['generation'] is None))
        require(hex64(r['source_sha256']))
        if r['state']=='COMPLETED': require(r['receipt_status']=='VERIFIED_LOCAL_RECEIPT' and hex64(r['result_sha256']))
        else: require(r['receipt_status']=='PENDING_NO_RECEIPT' and r['result_sha256'] is None)
        a=r['ura_asset_id']
        if a is None: require(r['ura_manifest_sha256'] is None and r['ura_asset_content_sha256'] is None)
        else:
            binding={'SYNTHETIC_ARCHIVED_AGGREGATES':'URA-X06A-20261227-1','EXPOSED_HISTORICAL_ARCHIVED_AGGREGATES':'URA-X01A-20261227-1','SYNTHETIC_FIXED_RESEARCH_ONLY':'URA-X06-KNOWLEDGE-20261227-1'}
            require(a==binding.get(r['classification']) and r['receipt_status']=='VERIFIED_LOCAL_RECEIPT' and hex64(r['ura_manifest_sha256']) and hex64(r['ura_asset_content_sha256']))
    require([r['task_key'] for r in c['receipts']]==sorted(seen))
    require(c['domains']['research'].get('current-page-research-details',{}).get('value')==len(c['receipts']))
    require(c['domains']['research'].get('current-page-exact-ura-links',{}).get('value')==sum(r['ura_asset_id'] is not None for r in c['receipts']))
    if new:
        child=c['child_evidence']
        require(exact(child,{'task_key','parent','resource_counters','clock_scope','scientific_result','financial_inference','state_fingerprint_sha256','unobserved_status'}))
        require(child['clock_scope']=='LOGICAL_SYNTHETIC_STEPS_ONLY' and child['scientific_result'] is False and child['financial_inference'] is False and child['unobserved_status']=='UNKNOWN_NOT_OBSERVED')
        require(hex64(child['task_key']) and hex64(child['state_fingerprint_sha256']))
        par=child['parent'];require(exact(par,{'task_key','result_sha256','spec_sha256','receipt_sha256','profile_sha256','implementation_sha256','worker_generation','worker_state'}))
        require(all(hex64(par[k]) for k in ('task_key','result_sha256','spec_sha256','receipt_sha256','profile_sha256','implementation_sha256')))
        related={r['task_key']:r for r in c['receipts']}
        require(child['task_key'] in related and par['task_key'] in related and child['task_key']!=par['task_key'])
        require(related[child['task_key']]['classification']=='SYNTHETIC_MATURE_FEEDBACK_CHILD_ENGINEERING_ONLY' and related[par['task_key']]['classification']=='SYNTHETIC_MATURE_FEEDBACK_ENGINEERING_ONLY')
        require(all(related[par['task_key']][k]==par[k] for k in ('task_key','result_sha256','spec_sha256','worker_state')) and related[par['task_key']]['generation']==par['worker_generation'])
        counts=child['resource_counters']
        require(exact(counts,{'arm_count','candidate_scoring_calls','dev_rows_scored_candidates','logical_step','mature_feedback_events','mature_parent_origin','new_proposal_scoring_calls','new_proposal_slots','prior_feedback_reapplied','remaining_unobserved_events','unique_new_synthetic_dev_panels'}))
        require(all(integer(v,0,10**9) for v in counts.values()))
    return c

def from_projection(raw,lineage,epoch,revision):
    """Extract a deliberately small, read-only display slice; no new statistics."""
    require(isinstance(raw,bytes) and len(raw)<=250000)
    p=json.loads(raw)
    runtime=p['runtime_version'];new=runtime==RUNTIME_VERSION_059
    require(runtime in (RUNTIME_VERSION,RUNTIME_VERSION_059) and p['version']==SOURCE_VERSION and p['scope'] in ({SCOPE_059} if new else SCOPES) and p['next_cursor'] is None)
    if new:require(sha(raw)==PROJECTION_SHA_059)
    require(exact(p['domains'],DOMAINS_059 if new else DOMAINS) and len(p['task_history'])==len(p['research_task_details'])<=16)
    history={}
    history_keys={'task_key','spec_sha256','result_sha256','scope','state','branch','experiment_id','run_id'}
    for h in p['task_history']:
        require(exact(h,history_keys) and hex64(h['task_key']) and h['task_key'] not in history)
        history[h['task_key']]=h
    rows={}
    for k,items in p['domains'].items():
        require(len(items)==len({i['key'] for i in items}))
        rows[k]={i['key']:{'status':i['status'],'value':i['value']} for i in items}
    receipts=[]
    for d in p['research_task_details']:
        require(isinstance(d,dict) and hex64(d.get('task_key')) and d['task_key'] in history)
        h=history.pop(d['task_key'])
        require(all(key in d and d[key]==h[key] for key in history_keys))
        require(d['qualification']=='NOT_EVALUATED' and d['formal_acceptance']=='NOT_ESTABLISHED' and d['esa_granted'] is False and d['decision_eligible'] is False and d['real_execution_authorized'] is False and d['real_orders']==0)
        s=p['sources'][d['source']]
        for key in ('task_key','spec_sha256','result_sha256','source_sha256','scope','classification','receipt_status'):
            require(s.get(key)==d.get(key))
        require(s['real_execution_authorized'] is False)
        b=d['ura_binding']; require(b.get('esa_granted',False) is False and b.get('registry_admission',False) is False)
        a=b.get('asset_id') if b['status']=='EXACT_RESEARCH_ONLY_EVIDENCE_REFERENCE' else None
        if a: require(b.get('manifest_sha256')==p['sources']['ura-reference']['manifest_sha256'])
        receipts.append({k:d[k] for k in ('task_key','spec_sha256','result_sha256','source_sha256','classification','scope','state','receipt_status')} | {'worker_state':d['worker']['state'],'generation':d['worker']['generation'],'ura_asset_id':a,'ura_manifest_sha256':b.get('manifest_sha256') if a else None,'ura_asset_content_sha256':b.get('asset_content_hash') if a else None})
    require(not history)
    content={'scope':p['scope'],'domains':rows,'receipts':sorted(receipts,key=lambda x:x['task_key'])}
    if new:
        children=[x for x in p['research_task_details'] if x['classification']=='SYNTHETIC_MATURE_FEEDBACK_CHILD_ENGINEERING_ONLY']
        require(len(children)==1)
        child=children[0];summary=child['result_summary']
        content['child_evidence']={'task_key':child['task_key'],**{k:summary[k] for k in ('parent','resource_counters','clock_scope','scientific_result','financial_inference','state_fingerprint_sha256')},'unobserved_status':'UNKNOWN_NOT_OBSERVED'}
    content=validate_content(content,runtime)
    # Earliest observed source timestamp, not latest receipt processing time, not market event time.
    source_at=min([p['read_at']]+[x['read_at'] for x in p['sources'].values()],key=stamp)
    return {'contract':VERSION_059 if new else VERSION,'source_version':SOURCE_VERSION,'runtime_version':runtime,'source_pin':SOURCE_PIN_059 if new else SOURCE_PIN,'lineage':lineage,'epoch':epoch,'revision':revision,'source_read_at':source_at,'projection_sha256':sha(raw),'content_sha256':digest(content),'content':content}

def initialize(db,lineage,epoch,origin='ARCHIVE_ONLY'):
    # One expected lineage+epoch per display store. Config is external to envelope, not authentication.
    require(hex64(lineage) and integer(epoch,1,10**6) and origin in ORIGINS)
    db.executescript('''CREATE TABLE IF NOT EXISTS display_binding(singleton INTEGER PRIMARY KEY CHECK(singleton=1),lineage TEXT NOT NULL,epoch INTEGER NOT NULL,origin TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS display_snapshots(revision INTEGER PRIMARY KEY, envelope TEXT NOT NULL, envelope_sha TEXT NOT NULL, content_sha TEXT NOT NULL UNIQUE,source_ms INTEGER NOT NULL,received_ms INTEGER NOT NULL);''')
    with db:
        db.execute('INSERT OR IGNORE INTO display_binding VALUES(1,?,?,?)',(lineage,epoch,origin))
        require(db.execute('SELECT lineage,epoch,origin FROM display_binding').fetchone()==(lineage,epoch,origin))

def _check_envelope(e):
    require(exact(e,{'contract','source_version','runtime_version','source_pin','lineage','epoch','revision','source_read_at','projection_sha256','content_sha256','content'}))
    runtime=e['runtime_version'];new=runtime==RUNTIME_VERSION_059
    require(runtime in (RUNTIME_VERSION,RUNTIME_VERSION_059) and
            e['contract']==(VERSION_059 if new else VERSION) and e['source_version']==SOURCE_VERSION and
            e['source_pin']==(SOURCE_PIN_059 if new else SOURCE_PIN) and hex64(e['lineage']) and integer(e['epoch'],1,10**6) and integer(e['revision'],1,10**9))
    require(hex64(e['projection_sha256']) and e['content_sha256']==digest(validate_content(e['content'],runtime)))
    if new:require(e['projection_sha256']==PROJECTION_SHA_059 and e['content_sha256']==CONTENT_SHA_059 and e['source_read_at']==SOURCE_READ_AT_059)
    return runtime

def put(db,e,received_ms):
    """Insert-only sequential receiver; test caller-supplied timestamp is not a production clock."""
    runtime=_check_envelope(e)
    source_ms=stamp(e['source_read_at']); require(integer(received_ms,0,10**14) and 0<=source_ms<=received_ms)
    body=json.dumps(e,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False); h=digest(e)
    db.execute('BEGIN IMMEDIATE')
    try:
        lineage,epoch,origin=db.execute('SELECT lineage,epoch,origin FROM display_binding').fetchone()
        require(origin in ORIGINS and (e['lineage'],e['epoch'])==(lineage,epoch))
        if runtime==RUNTIME_VERSION_059:require(origin=='ARCHIVE_ONLY')
        prior_runtime=db.execute('SELECT envelope FROM display_snapshots ORDER BY revision DESC LIMIT 1').fetchone()
        if prior_runtime:require(json.loads(prior_runtime[0])['runtime_version']==runtime)
        prior=db.execute('SELECT envelope_sha,received_ms FROM display_snapshots WHERE revision=?',(e['revision'],)).fetchone()
        if prior: return 'ALREADY_RECORDED' if prior[0]==h else 'VERSION_CONFLICT_NO_CHANGE'
        if db.execute('SELECT 1 FROM display_snapshots WHERE content_sha=?',(e['content_sha256'],)).fetchone(): return 'REPLAY_CONTENT_NO_CHANGE'
        current=db.execute('SELECT revision,source_ms,received_ms FROM display_snapshots ORDER BY revision DESC LIMIT 1').fetchone()
        if (current and (e['revision']!=current[0]+1 or source_ms<=current[1] or received_ms<current[2])) or (not current and e['revision']!=1): return 'STALE_OR_GAP_NO_CHANGE'
        db.execute('INSERT INTO display_snapshots VALUES(?,?,?,?,?,?)',(e['revision'],body,h,e['content_sha256'],source_ms,received_ms)); db.commit()
        return 'RECORDED_READ_ONLY'
    finally:
        if db.in_transaction: db.rollback()

def view(db,displayed_ms,connected=True):
    """Never claim current market state; fixture freshness is not verified live provenance."""
    unknown=lambda reason:{'status':'UNKNOWN','reason':reason,'snapshot':None,'displayed_ms':displayed_ms}
    if not connected: return unknown('DISCONNECTED')
    try:
        lineage,epoch,origin=db.execute('SELECT lineage,epoch,origin FROM display_binding').fetchone()
        if origin not in ORIGINS: return unknown('ORIGIN_UNKNOWN')
        r=db.execute('SELECT envelope,envelope_sha,source_ms,received_ms FROM display_snapshots ORDER BY revision DESC LIMIT 1').fetchone()
        if not r: return unknown('NOT_RECORDED')
        body,h,source,received=r; e=json.loads(body)
        runtime=_check_envelope(e)
        if runtime==RUNTIME_VERSION_059:require(origin=='ARCHIVE_ONLY')
        require(digest(e)==h and e['lineage']==lineage and e['epoch']==epoch and stamp(e['source_read_at'])==source and 0<=source<=received)
        if not integer(displayed_ms,0,10**14) or displayed_ms<received: return unknown('CLOCK_UNKNOWN')
        if origin=='ARCHIVE_ONLY': status='ARCHIVED_OBSERVATION_NOT_CURRENT'
        elif displayed_ms-source>TTL_MS or displayed_ms-received>TTL_MS: return unknown('EXPIRED')
        else: status='RECENT_LOCAL_FIXTURE_NOT_LIVE'
        return {'status':status,'source_read_ms':source,'received_ms':received,'displayed_ms':displayed_ms,'snapshot':e,'real_execution_authorized':False,'controls':'READ_ONLY'}
    except (sqlite3.Error,ValueError,TypeError,KeyError):
        return unknown('BACKEND_OR_INTEGRITY_UNKNOWN')

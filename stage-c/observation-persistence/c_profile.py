"""Fixed C0 closed synthetic observation receipt; not a source event or authorization."""
import copy,datetime as dt,json,math,hashlib
import sync_contract as sync
VERSION_C='df-fr/owner-c-closed-observation-sync/v0.1'
SOURCE_VERSION='STAGE_C_READ_ONLY_FIXED_SYNTHETIC_PARTITIONS_WITH_C0'
RUNTIME_VERSION='0.1.1'
SOURCE_REF='fdb944e1f1dcdf5fcc0dbb8572e102baf3241d88'
WHEEL_PIN='507439289f59d9f101ea51aa862fbd64e771320c4a38811d1ec69a7f598b352b'
REPORT_PIN='2c2a58d67738bfe7399ab4d5016cd57ebb2e0f73e4ee149b685caa88fcfcc52a'
SOURCE_PIN=sync.digest([SOURCE_REF,WHEEL_PIN,REPORT_PIN])
LINEAGE=sync.digest(['C_LOCAL_CLOSED_OBSERVATION_ONLY',SOURCE_PIN])
EPOCH=1
ORIGIN='C_LOCAL_OBSERVATION_ONLY'
VOLATILE=('observer_read_at','observer_elapsed_ms','sample_age_seconds')
def need(ok):sync.require(ok)
def observer_stamp(v):
    need(type(v) is str and v.endswith('+00:00'))
    t=v[:-6]+'Z'
    sync.stamp(t)
    return t
def content(raw):
    need(type(raw) is bytes and 0<len(raw)<=250000)
    r=json.loads(raw);stable=copy.deepcopy(r);effect=stable['partitions']['fixed_c0_effect']
    receipt={k:effect.pop(k) for k in VOLATILE}
    need(sync.digest(stable)==REPORT_PIN)
    observer_stamp(receipt['observer_read_at'])
    need(sync.integer(receipt['observer_elapsed_ms'],0,15000) and
         type(receipt['sample_age_seconds']) in (int,float) and math.isfinite(receipt['sample_age_seconds']) and 0<=receipt['sample_age_seconds']<=60)
    need(json.dumps(r,sort_keys=True).encode()+b'\n'==raw)
    return {'profile':ORIGIN,'source_snapshot_sha256':REPORT_PIN,'source_fact_time':'UNKNOWN',
            'source_currentness':'UNKNOWN','report':stable,'observer_receipt':receipt}
def from_sample(raw,revision):
    c=content(raw)
    e={'contract':VERSION_C,'source_version':SOURCE_VERSION,'runtime_version':RUNTIME_VERSION,
       'source_pin':SOURCE_PIN,'lineage':LINEAGE,'epoch':EPOCH,'revision':revision,
       'source_read_at':observer_stamp(c['observer_receipt']['observer_read_at']),
       'projection_sha256':sync.sha(raw),'content_sha256':sync.digest(c),'content':c}
    check_envelope(e)
    return e
def check_envelope(e):
    need(sync.exact(e,{'contract','source_version','runtime_version','source_pin','lineage','epoch','revision','source_read_at','projection_sha256','content_sha256','content'}))
    need((e['contract'],e['source_version'],e['runtime_version'],e['source_pin'],e['lineage'],e['epoch'])==(VERSION_C,SOURCE_VERSION,RUNTIME_VERSION,SOURCE_PIN,LINEAGE,EPOCH) and sync.integer(e['revision'],1,2))
    c=e['content'];need(sync.exact(c,{'profile','source_snapshot_sha256','source_fact_time','source_currentness','report','observer_receipt'}))
    need(c['profile']==ORIGIN and c['source_snapshot_sha256']==REPORT_PIN and c['source_fact_time']==c['source_currentness']=='UNKNOWN')
    report=copy.deepcopy(c['report']);receipt=c['observer_receipt'];need(sync.exact(receipt,VOLATILE))
    report['partitions']['fixed_c0_effect'].update(receipt)
    raw=json.dumps(report,sort_keys=True).encode()+b'\n'
    need(content(raw)==c and sync.sha(raw)==e['projection_sha256'] and sync.digest(c)==e['content_sha256'])
    need(observer_stamp(receipt['observer_read_at'])==e['source_read_at'])

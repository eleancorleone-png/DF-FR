"""Isolated fixed historical ECB reference-data status projection; not a market catalog.
Read public aggregate evidence only, no raw CSV, DB, network, strategy or trading.
"""
from datetime import datetime,timezone
from pathlib import Path
import argparse,hashlib,json,sys
from df_fr_runtime import __version__
from df_fr_runtime.projection import row

REF='ba33ba07574800ae01fe92b8a7938de3bad716b3'
PREFIX='research/parallel-20261227/ecb-clock-description/'
PINS={
 'freeze.json':('06b40bb62e95dca8d3ff63966100fb1a31279771b43c34c828d4c782ac5f1185','29c5d92e361ed6712e448d000d6ce147ae627ce1'),
 'result.json':('8edd1e824313cb67c7f5a66db212b8649dec43b5d7e2c81eb3fdaa92d8674351','497970f661e0baaec7707653cd7f5af298c8234d'),
 'acquisition-receipt.json':('bf04a5bc6bb6018e81a47f8e4685a3a060ba21ec455bca3095e0a84e62b852b4','77cc075d0abbdfb6db6443d0cc0db101c319d90b'),
}
RAW_SHA='6ebf37467dd7c62846c361f7efbac7e0ca3d0b6afdf96fb42d59f1b47a0d801c'
CURRENCIES=('GBP','JPY','USD')
class ReferenceError(ValueError):pass

def need(ok,why):
    if not ok:raise ReferenceError(why)

def sha(b):return hashlib.sha256(b).hexdigest()

def load(root):
    # Only these three small already-public metadata packets, no raw archive path.
    files={}
    for n,(pin,blob) in PINS.items():
        p=root/n
        need(p.is_file() and p.stat().st_size<32*1024,'REFERENCE_METADATA_UNAVAILABLE')
        body=p.read_bytes()
        need(sha(body)==pin,'REFERENCE_METADATA_PIN_MISMATCH')
        files[n]=json.loads(body)
    f,r,a=(files[n] for n in ('freeze.json','result.json','acquisition-receipt.json'))
    need(f['status']=='FROZEN_BEFORE_ACQUISITION' and f['source_request']==a['request'] and
         a['status']=='HTTP_200_BOUND_OFFICIAL_SOURCE' and a['raw_sha256']==RAW_SHA and
         r['input_sha256']==RAW_SHA and r['freeze_sha256']==PINS['freeze.json'][0] and
         r['source_scope']=='ECB_DAILY_REFERENCE_DESCRIPTIVE_CLOCK_ONLY' and
         r['historical_first_available_time']==r['original_vintage']==r['prior_exposure']=='UNKNOWN' and
         a['first_vintage']==a['prior_exposure']=='UNKNOWN' and
         r['real_orders']==0 and r['esa_granted'] is False and r['strategy_generation'] is False and
         r['model_training'] is False and r['raw_rows_public']==0 and r['no_frozen_OOS_read'] is True and
         a['no_frozen_OOS_read'] is True,'REFERENCE_SCOPE_MISMATCH')
    need(set(a['row_count_by_currency'])==set(r['currency_summaries'])==set(CURRENCIES) and
         set(a['units_titles'])=={'EXR.D.'+c+'.EUR.SP00.A' for c in CURRENCIES},'REFERENCE_SERIES_MISMATCH')
    for c in CURRENCIES:
        need(type(a['row_count_by_currency'][c]) is int and
             a['row_count_by_currency'][c]==r['currency_summaries'][c]['obs_count']==1537,'REFERENCE_COUNT_MISMATCH')
    # Read back pins again, not a signature or proof of first publication.
    for n,(pin,_) in PINS.items():need(sha((root/n).read_bytes())==pin,'REFERENCE_METADATA_CHANGED')
    return f,r,a

def inventory(root):
    f,r,a=load(root)
    stamp=datetime.now(timezone.utc).isoformat().replace('+00:00','Z')
    sources={};domains={'resources':[],'market':[],'attention':[]}
    for c in CURRENCIES:
        sid='ecb-exr-d-'+c.lower()+'-eur-sp00-a'
        sources[sid]={
            'source_type':'OFFICIAL_HISTORICAL_REFERENCE_METADATA_ONLY',
            'source_authority':'ECB statistics',
            'series_id':'EXR.D.'+c+'.EUR.SP00.A',
            'measurement_role':'DAILY_INFORMATION_ONLY_REFERENCE_RATE',
            'unit':c+' per EUR',
            'requested_observation_date_window':'2017-01-01/2023-01-01 half-open',
            'observation_time_precision':'DATE_LABEL_ONLY',
            'observed_date_bounds':None,
            'first_published_at':None,
            'original_vintage':'UNKNOWN',
            'prior_exposure':'UNKNOWN',
            'retrieval_date_utc':a['retrieval_date_utc'],
            'retrieval_time_precision':'DATE_ONLY',
            'retrieval_timestamp_utc':None,
            'read_at':stamp,
            'raw_sha256':RAW_SHA,
            'raw_hash_verification':'ATTESTED_BY_PRIOR_ACQUISITION_AND_COLD_REVIEW_NOT_RAW_READ_HERE',
            'archive_commit':REF,
            'archive_paths':{k:{'path':PREFIX+k,'sha256':p,'blob':b} for k,(p,b) in PINS.items()},
            'decision_eligible':False,
            'venue':None,'tradable':False,'execution_eligible':False,
            'source_attribution':'ECB statistics; DF-FR derived aggregates, no original rates or benchmark use',
        }
        domains['resources'].append(row(sid+'-rows',c+' / EUR 参考观测（非交易）',a['row_count_by_currency'][c],sid,'条','OBSERVED_HISTORICAL_SCOPED'))
        domains['market'].append(row(sid+'-availability',c+' 参考率历史首发时间','UNKNOWN',sid,status='UNKNOWN'))
        domains['attention'].append(row(sid+'-decision',c+' 参考率决策/执行资格','REFUSED_REFERENCE_ONLY_UNKNOWN_FIRST_AVAILABILITY',sid,status='HOLD'))
    return {'status':'READ_ONLY_REFERENCE_METADATA_SCOPED','scope':'OFFICIAL_ECB_REFERENCE_NONEXECUTABLE_METADATA_ONLY',
            'runtime_row_contract_version':__version__,'read_at':stamp,'sources':sources,'domains':domains,
            'source_series_count':len(sources),'total_reference_observations':sum(a['row_count_by_currency'].values()),
            'not_independent_markets':True,'as_of_eligible':False,'decision_eligible':False,'real_orders':0,
            'raw_rows_read':0,'raw_rows_public':0}

def decision_view():
    # Presence/retrospective retrieval is not causal availability. Never expose unavailable count or values.
    raise ReferenceError('REFUSED_REFERENCE_ONLY_UNKNOWN_FIRST_AVAILABILITY')

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('operation',choices=('inventory','decision-view'))
    p.add_argument('metadata_root',type=Path)
    a=p.parse_args()
    try:
        out=inventory(a.metadata_root) if a.operation=='inventory' else decision_view()
    except (ReferenceError,OSError,ValueError,TypeError,KeyError) as exc:
        reason=str(exc) if isinstance(exc,ReferenceError) else 'REFERENCE_METADATA_REJECTED'
        print(json.dumps({'status':'REFUSED','reason':reason,'real_orders':0}),file=sys.stderr);return 2
    print(json.dumps(out,ensure_ascii=False,sort_keys=True));return 0

if __name__=='__main__':raise SystemExit(main())

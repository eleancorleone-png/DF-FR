from pathlib import Path
import hashlib,json
def h(x):return hashlib.sha256(x).hexdigest()
baseline=Path('first/result.json').read_bytes();assert h(baseline)=='39cd5e10d738763df4e1f8d1e6cd1da421c4b479c8dcaabed487cd9c22872761'
b=json.loads(baseline);raw=Path('replay2/result.json').read_bytes();a=json.loads(raw)
receipt=json.loads(Path('replay2/receipt.json').read_bytes());assert receipt['result_sha']==h(raw)
excluded={'cache_state','hardware','kernel_and_checkpoint_ns','peak_rss_kib','prep_ns'}
assert set(a)==set(b)
common=set(a)-excluded
differences=sorted(k for k in common if a[k]!=b[k])
assert len(a['cases'])==len(b['cases'])==1000 and len(a['blocks'])==len(b['blocks'])==782
case_mismatch=[i for i,(x,y) in enumerate(zip(a['cases'],b['cases'])) if x!=y]
block_mismatch=[i for i,(x,y) in enumerate(zip(a['blocks'],b['blocks'])) if x!=y]
result={'status':'PASS_SCOPED_FULL_SCALE_EXACT_REPLAY' if not differences and receipt['status']=='PASS_ONE_CAPACITY_OBSERVATION' else 'HOLD','baseline_sha':h(baseline),'actual_result_sha':h(raw),'all_nontiming_fields_equal':not differences,'excluded_timing_hardware':sorted(excluded),'differences':differences,'case_mismatch_indexes':case_mismatch,'block_mismatch_indexes':block_mismatch,'case_count':len(a['cases']),'block_count':len(a['blocks']),'valid_events':a['valid_events_observed'],'warmup_events':a['warmup_events_observed'],'totals':a['total'],'actual_elapsed_ns':receipt['elapsed_ns_including_generation_kernel_write_readback_verify'],'actual_peak_rss_kib':receipt['peak_rss_kib'],'hardware':a['hardware'],'real_data':a['actual_market_data'],'formal_m7_m8':'HOLD'}
print(json.dumps(result,sort_keys=True))
if result['status']=='HOLD':raise SystemExit(2)

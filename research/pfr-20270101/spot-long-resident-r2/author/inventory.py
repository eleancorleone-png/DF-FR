from pathlib import Path
import json,os
import combined as c
R=Path(__file__).resolve().parent
p,*_=c.modules()
ex=c.prior_exclusion(p)
old=c.private(c.OLD/'batch-prelock.private.json')
prior=c.private(c.PRIOR_PASS/'batch-prelock.private.json')
a={x[:-4] for x in old['symbols']};b={x[:-4] for x in prior['symbols']}
assert len(a)==len(b)==30 and not a&b and a<=ex and b<=ex
def bytes_in(d):return sum(x.stat().st_size for x in d.glob('lane-*/live.sqlite'))
v={'status':'STAGED_NO_FRESH_DIRECTORY_OR_RUN','old_hold_cohort_count':len(a),'prior_pass_cohort_count':len(b),'overlap':len(a&b),'both_cohorts_excluded':a|b<=ex,'all_excluded_count':len(ex),'physical_d_free_bytes':c.shutil.disk_usage('/mnt/d').free,'synthetic_900_witness_sqlite_bytes':bytes_in(R/'resident-load'),'actual_market_requests':0,'actual_socket_connections':0,'actual_deployment':False}
assert all(not (R/x).exists() for x in ['directory-authorized.json','directory-attempt.json','metadata.private.json','batch-prelock.private.json','run-authorized.json','run-attempt.json'])
c.save(R/'staged-technical.json',v)
print(json.dumps(v,sort_keys=True))


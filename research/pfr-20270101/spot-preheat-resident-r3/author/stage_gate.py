"""Read-only gate for PFR fresh Spot candidate. Never authorizes or starts it.
Only safe technical counts/status emitted; private identities never printed.
"""
import json
from pathlib import Path
import combined as c
R=Path(__file__).resolve().parent
def gate():
 if not (c.LONG_PRIOR/'run-technical.json').exists():return {'status':'WAIT_PREVIOUS_DISTINCT_SCOPE_TERMINAL','market_requests':0,'actual_connections':0,'real_orders':0}
 if not c.PREVIOUS_APPROVAL.exists() or not c.PREVIOUS_COLD.exists():return {'status':'WAIT_PREVIOUS_INDEPENDENT_COLD_ROOT_APPROVAL','market_requests':0,'actual_connections':0,'real_orders':0}
 c.host_guard();p,*_=c.modules()
 excluded=c.prior_exclusion(p)
 old=c.private(c.OLD/'batch-prelock.private.json')
 prior=set(q[:-4] for q in old['symbols'])
 c.need(len(prior)==30 and prior<=excluded,'OLD_COHORT_NOT_EXCLUDED')
 base={'prior_exclusion_count':len(excluded),'prior_terminal_cohort_excluded':len(prior),'market_requests':0,'actual_connections':0,'real_orders':0,'scope':'SOURCE_ONLY','authorization_created':False}
 names=('directory-authorized.json','directory-attempt.json','metadata.private.json','batch-prelock.private.json','directory-technical.json')
 existing=[(R/n).exists() for n in names]
 if not any(existing):return {**base,'status':'HOLD_FRESH_DIRECTORY_REQUIRED','fresh_metadata':False}
 c.need(all(existing),'DIRECTORY_MISSING_OR_INCOMPLETE')
 mods,cfg=c.config() # actual run and advisory gate share directory_proof()
 c.need(not (R/'run-attempt.json').exists(),'RUN_ALREADY_RESERVED')
 c.need(not set(q[:-4] for q in cfg['symbols'])&prior,'COHORT_BINDING')
 return {**base,'status':'GO_PREFLIGHT_SOURCE_ONLY_NOT_AUTHORIZED_NOT_LAUNCHED','fresh_metadata':True,'selected_count':len(cfg['symbols']),'lease_seconds_floor':int(c.remaining(cfg)/10**9),'run_auth_present':(R/'run-authorized.json').exists()}
if __name__=='__main__':
 try: print(json.dumps(gate(),sort_keys=True))
 except Exception:print(json.dumps({'status':'HOLD_READONLY_PRECHECK','market_requests':0,'actual_connections':0,'real_orders':0}))

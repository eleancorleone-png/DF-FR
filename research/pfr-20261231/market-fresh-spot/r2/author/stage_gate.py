"""Read-only gate for PFR fresh Spot candidate. Never authorizes or starts it.
Only safe technical counts/status emitted; private identities never printed.
"""
import json
from pathlib import Path
import combined as c
R=Path(__file__).resolve().parent
def gate():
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
 z=c.private(R/'directory-technical.json')
 c.need(z.get('status')=='PASS_BATCH_DIRECTORY_PRELOCK_ONLY' and z.get('requests')==1 and z.get('connections')==0 and z.get('real_orders')==0,'DIRECTORY_NOT_PASS')
 c.need(c.private(R/'directory-authorized.json')==c.auth(c.DIRECTORY_SCOPE),'DIRECTORY_AUTH_BINDING')
 c.need(c.private(R/'directory-attempt.json')=={'requests_reserved':1,'scope':c.DIRECTORY_SCOPE},'DIRECTORY_ATTEMPT_BINDING')
 mods,cfg=c.config()
 c.need(not (R/'run-attempt.json').exists(),'RUN_ALREADY_RESERVED')
 c.need(z['selected']==len(cfg['symbols']) and not set(q[:-4] for q in cfg['symbols'])&prior,'COHORT_BINDING')
 return {**base,'status':'GO_PREFLIGHT_SOURCE_ONLY_NOT_AUTHORIZED_NOT_LAUNCHED','fresh_metadata':True,'selected_count':len(cfg['symbols']),'lease_seconds_floor':int(c.remaining(cfg)/10**9),'run_auth_present':(R/'run-authorized.json').exists()}
if __name__=='__main__':
 try: print(json.dumps(gate(),sort_keys=True))
 except Exception:print(json.dumps({'status':'HOLD_READONLY_PRECHECK','market_requests':0,'actual_connections':0,'real_orders':0}))

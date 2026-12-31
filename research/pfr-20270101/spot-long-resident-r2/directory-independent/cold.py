import os,sys,json,stat,hashlib,time,subprocess
from pathlib import Path
R=Path.home()/'df-fr-pfr-spot-long-resident-20270101-private-r2'
sys.path.insert(0,str(R));import combined as C
n=0;stage='pins'
def ck(v):
 global n
 assert v;n+=1
def read(p):
 ck(p.is_file() and not p.is_symlink() and stat.S_IMODE(p.stat().st_mode)==0o600);return json.loads(p.read_bytes())
try:
 ck(os.getuid()==1000 and C.sha(R/'combined.py')=='9fad6f73a7ab0a56f3ff11a4e8668594a45fe4a1acd4344ac3ba1df3c310b919')
 ck(all(p.is_file() and not p.is_symlink() and C.sha(p)==h for p,h in C.PIN.items()))
 C.host_guard();p,t,s,j,b,m=C.modules()
 ck(C.DURATION==1800 and C.EPOCH_MARGIN==20 and C.CAP==30 and C.MIN_D_FREE==10*1024**3)
 stage='directory'
 cfg=read(R/'batch-prelock.private.json');syms=cfg['symbols']
 old=read(C.OLD/'batch-prelock.private.json')['symbols'];prior=read(C.PRIOR_PASS/'batch-prelock.private.json')['symbols']
 ck(len(old)==len(set(old))==len(prior)==len(set(prior))==30 and not set(old)&set(prior))
 ck(len(syms)==len(set(syms))==30 and all(C.VALID.fullmatch(x) for x in syms))
 ck(cfg['source_code_pins']==C.source_pins() and cfg['author_code_sha256']==C.sha(R/'combined.py'))
 ck(cfg['schema']=='LOCAL_BATCH_PRELOCK_V1' and cfg['boot']==C.boot() and cfg['rank']=='UNKNOWN')
 ck(read(R/'directory-authorized.json')==C.auth(C.DIRECTORY_SCOPE))
 ck(read(R/'directory-attempt.json')=={'requests_reserved':1,'scope':C.DIRECTORY_SCOPE})
 z=read(R/'directory-technical.json')
 ck(z=={'status':'PASS_BATCH_DIRECTORY_PRELOCK_ONLY','requests':1,'eligible_metadata':469,'selected':30,'rank':'UNKNOWN','market_values_output':0,'connections':0,'real_orders':0})
 ck(cfg['eligible_metadata']==469)
 raw=C.private_bytes(R/'metadata.private.json');ck(hashlib.sha256(raw).hexdigest()==cfg['private_catalog_sha'])
 excluded=set(cfg['excluded']);ck(len(excluded)==len(cfg['excluded'])==81)
 ck(C.FROZEN<=excluded and {x[:-4] for x in old+prior}<=excluded and not set(syms)&set(old+prior) and not {x[:-4] for x in syms}&excluded)
 current=C.prior_exclusion(p);ck(current==excluded)
 selected,eligible=C.choose(m.parse(raw),s,p,excluded);ck(selected==syms and eligible==cfg['eligible_metadata'])
 stage='readiness'
 lease=C.remaining(cfg);ck(lease>=1820*10**9)
 ck(C.directory_proof(cfg)==raw)
 mods,cfg2=C.config();ck(cfg2==cfg)
 ck(not any((R/x).exists() or (R/x).is_symlink() for x in ('run-authorized.json','run-attempt.json','run-technical.json')) and not list(R.glob('lane-*/live.sqlite')))
 ck(not C.urllib.request.getproxies())
 r=subprocess.run([sys.executable,'-B',str(R/'stage_gate.py')],capture_output=True,text=True,check=True);g=json.loads(r.stdout)
 ck(g['status']=='GO_PREFLIGHT_SOURCE_ONLY_NOT_AUTHORIZED_NOT_LAUNCHED' and g['fresh_metadata'] is True and g['selected_count']==30 and g['prior_exclusion_count']==81 and g['run_auth_present'] is False and g['lease_seconds_floor']>=1820)
 ck(g['market_requests']==g['actual_connections']==g['real_orders']==0)
 C.disk_guard()
 print(json.dumps({'status':'GO_ACTUAL_FRESH_DIRECTORY_COLD_ONE_BOUNDED_SOURCE_ONLY','checks':n,'eligible':eligible,'selected':30,'prior_excluded':81,'old_hold_cohort_excluded':30,'prior_pass_cohort_excluded':30,'lease_seconds_floor':int(C.remaining(cfg)/10**9),'metadata_requests_reserved':1,'run_authorization_present':False,'run_attempt_present':False,'actual_lanes':0,'new_market_requests':0,'actual_connections':0,'real_orders':0,'raw_market_values_output':0,'data_hashes_output':0,'economic_values_output':0},sort_keys=True))
except Exception as e:
 print('HOLD_COLD_STAGE',stage,'TYPE',type(e).__name__,'CHECKS',n);sys.exit(1)

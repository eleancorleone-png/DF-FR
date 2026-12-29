import json,hashlib,sqlite3,subprocess
from pathlib import Path
S=Path('/home/northstarlab/df-fr-shared-arrival-journal-20261229-private/spot-service-r2')
M=Path('/home/northstarlab/df-fr-usdm-mark-field-service-r2-20261229-private')
T=Path('/home/northstarlab/df-fr-shared-transport-r2-20261229-private/transport_r2.py')
def ck(x):
 if not x:raise AssertionError('TECH_CHECK')
def load(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
ck(sha(T)=='d345c7dab19f90685f274426e3f5be8264357b13c8cfd4e375854c43c2daedc3')
ck(sha(S/'service.py')=='383327c789985ba56f7a1da5c858e4fadbb0e857c77ae156b460f50cfbd0b9eb')
ck(sha(M/'service.py')=='54ddd04675f5a583ec161684d0d30d1fbf0fd2abe0f2f7e9125cad8d29d3089c')
ck(not Path('/proc/367').exists())
ck(not (S.parent/'spot-service-r1'/'live.sqlite').exists() and not (S.parent/'spot-service-r1'/'cutover-authorized.json').exists())
ck(load(S.parent/'bounded-spot-r2'/'run-technical.json')['status']=='HOLD_SOURCE_FAILURE_NO_RETRY')
ck(load(M.parent/'df-fr-usdm-mark-field-service-20261229-private'/'permanent-hold.json')['reason']=='UNKNOWN_TRANSPORT')
ck(subprocess.check_output(['systemctl','--user','show','df-fr-usdm-mark-source.service','-p','MainPID','--value'],text=True).strip()=='0')
for root,p,n in ((S,S/'synthetic-recovery'/'live.sqlite',9),(M,M/'synthetic-r2'/'events.sqlite',3)):
 ck(not (root/'start-authorized.json').exists() and not (root/p.name).exists())
 with sqlite3.connect(p.as_uri()+'?mode=ro&immutable=1',uri=True) as db:
  ck(db.execute('pragma integrity_check').fetchone()==('ok',))
  ck(db.execute('select count(*),count(witness_mono) from observations').fetchone()==(n,n))
  ck(db.execute('select count(*) from sessions').fetchone()==(2,))
 ck(load(p.parent/'permanent-hold.json')['reason']=='EXPLICIT_CLOSE_HOLD')
 u=next(root.glob('*.service')).read_text();ck(all(x in u for x in ['Restart=no','RestartForceExitStatus=75','RestartPreventExitStatus=78','RestartSec=60s','StartLimitBurst=3','StartLimitIntervalSec=900']))
out=dict(status='PASS_INDEPENDENT_RECOVERY_GENERATION_PRECHECK',spot_synthetic_witnesses=9,mark_synthetic_witnesses=3,prior_spot_hold_preserved=True,prior_mark_hold_preserved=True,actual_authorization_absent=True,actual_db_absent=True,market_requests=0)
(S/'independent-recovery-receipt.json').write_text(json.dumps(out,sort_keys=True)+'\n')
print(json.dumps(out,sort_keys=True))

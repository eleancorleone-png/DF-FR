import subprocess,json,sqlite3,os
from pathlib import Path
R=Path(__file__).resolve().parent
os.umask(0o077)
out=[]
for mode,u,old in [('sol','df-fr-usdm-source.service',Path('/home/northstarlab/df-fr-usdm-arrival-synthetic-20261229-private/usdm-service-r1')),('lane-002','df-fr-usdm-source@lane-002.service',Path('/home/northstarlab/df-fr-usdm-parameterized-source-20261229-private/lane-002'))]:
 p=R/(mode+'-g2')
 q=dict(v.split('=',1) for v in subprocess.check_output(['systemctl','--user','show',u,'-p','LoadState','-p','ActiveState','-p','SubState','-p','MainPID','-p','Result','-p','NRestarts'],text=True).splitlines())
 old_hold=json.loads((old/'permanent-hold.json').read_bytes())['reason']=='UNKNOWN_TRANSPORT'
 v={'mode':mode,'unit':u,'systemd':q,'old_unknown_hold_preserved':old_hold,'old_db_present':(old/'live.sqlite').is_file(),'new_db_present':(p/'live.sqlite').is_file(),'new_permanent_hold_present':(p/'permanent-hold.json').exists()}
 if v['new_db_present']:
  d=sqlite3.connect((p/'live.sqlite').as_uri()+'?mode=ro',uri=True);d.execute('BEGIN')
  n,w=d.execute('SELECT COUNT(*),COUNT(witness_mono) FROM observations').fetchone()
  v.update(sessions=d.execute('SELECT COUNT(*) FROM sessions').fetchone()[0],active_sessions=d.execute("SELECT COUNT(*) FROM sessions WHERE state='ACTIVE'").fetchone()[0],closed_unique_records=n,commit_witnesses=w,capacity=d.execute('SELECT capacity FROM meta').fetchone()[0]);d.close()
 out.append(v)
z={'lanes':out,'metadata_requests':0,'raw_market_values_output':0,'source_time_values_output':0,'data_hashes_output':0,'economic_calculations':0,'real_orders':0}
with (R/'activation-technical.json').open('x') as f:json.dump(z,f,sort_keys=True);f.write('\n');f.flush();os.fsync(f.fileno())
print(json.dumps(z))


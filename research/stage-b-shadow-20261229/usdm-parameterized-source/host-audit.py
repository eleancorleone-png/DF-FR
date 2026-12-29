import json,sqlite3,subprocess,os,sys,hashlib
from pathlib import Path
R=Path(__file__).resolve().parent;p=R/'lane-002';mode=sys.argv[1]
os.umask(0o077)
assert mode in ('before','after')
u='df-fr-usdm-source@lane-002.service'
o=dict(q.split('=',1) for q in subprocess.check_output(['systemctl','--user','show',u,'-p','ActiveState','-p','SubState','-p','MainPID','-p','NRestarts'],text=True).splitlines())
assert o['ActiveState']=='active' and o['SubState']=='running'
d=sqlite3.connect((p/'live.sqlite').as_uri()+'?mode=ro',uri=True)
d.execute('BEGIN');n,w=d.execute('SELECT COUNT(*),COUNT(witness_mono) FROM observations').fetchone()
q={'systemd':o,'sessions':d.execute('SELECT COUNT(*) FROM sessions').fetchone()[0],'active_sessions':d.execute("SELECT COUNT(*) FROM sessions WHERE state='ACTIVE'").fetchone()[0],'closed_unique_records':n,'commit_witnesses':w,'capacity':d.execute('SELECT capacity FROM meta').fetchone()[0],'stage':mode,'market_values_output':0,'source_time_values_output':0,'data_hashes_output':0,'economic_calculations':0,'real_orders':0}
d.close()
if mode=='after':
 b=json.loads((p/'host-before-technical.json').read_bytes())
 q.update(same_main_pid=(b['systemd']['MainPID']==o['MainPID']),same_session_count=(b['sessions']==q['sessions']),closed_not_decreased=b['closed_unique_records']<=n,witness_not_decreased=b['commit_witnesses']<=w)
with (p/f'host-{mode}-technical.json').open('x') as f:json.dump(q,f,sort_keys=True);f.write('\n');f.flush();os.fsync(f.fileno())
print(json.dumps(q))


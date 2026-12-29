import json,hashlib,os,sqlite3,subprocess,sys,stat
from pathlib import Path
R=Path('/home/northstarlab/df-fr-usdm-arrival-synthetic-20261229-private/usdm-service-r1')
SRC=Path('/home/northstarlab/df-fr-shared-arrival-journal-20261229-private/spot-service-r1/foreground-host.sh')
HOST=R/'foreground-host.sh'
UNIT='df-fr-usdm-source.service'
SOURCE='wss://fstream.binance.com/market/ws/solusdt@kline_1m'
SERV_SHA='e71aea697d4e575a37273b9abf8add0389e4c28e720659a56dbf0bb5efcd4f47'
UNIT_SHA='45798c57d05547111ef174beea769817ea8a84cb1d10b3f9bae7d994f1b6f6e7'
def h(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def save(p,obj):
 with p.open('x') as f:json.dump(obj,f,sort_keys=True);f.write('\n');f.flush();os.fsync(f.fileno())
 fd=os.open(R,os.O_RDONLY|os.O_DIRECTORY);os.fsync(fd);os.close(fd)
os.umask(0o077);mode=sys.argv[1]
assert mode in ('before','after') 
assert h(SRC)=='faf100b9000ee2ea8461f387c293c195bfebda598ac4ac8c70531a0cd0fc97be'
assert h(R/'service.py')==SERV_SHA and h(R/UNIT)==UNIT_SHA
marker=json.loads((R/'cutover-authorized.json').read_bytes())
assert marker=={'status':'OWNER_AUTHORIZED_USDM_SOURCE_ONLY_CUTOVER','source':SOURCE,'service_code_sha256':SERV_SHA,'prior_bounded_process_ended':True}
assert stat.S_IMODE((R/'cutover-authorized.json').stat().st_mode)==0o600
raw=SRC.read_text()
host=raw.replace(str(SRC.parent),str(R)).replace('df-fr-spot-research.service',UNIT).replace('foreground-host.lock','foreground-usdm-host.lock')
if mode=='before':
 with HOST.open('x') as f:f.write(host);f.flush();os.fsync(f.fileno())
else:assert HOST.read_text()==host
q=subprocess.check_output(['systemctl','--user','show',UNIT,'-p','ActiveState','-p','SubState','-p','MainPID','-p','NRestarts','-p','Result'],text=True)
state=dict(x.split('=',1) for x in q.splitlines())
assert state['MainPID']=='2802' and state['ActiveState']=='active' and state['SubState']=='running'
p=R/'live.sqlite';d=sqlite3.connect(p.as_uri()+'?mode=ro',uri=True)
d.execute('BEGIN')
n,w=d.execute('SELECT COUNT(*),COUNT(witness_mono) FROM observations').fetchone()
counts={'sessions':d.execute('SELECT COUNT(*) FROM sessions').fetchone()[0],'active_sessions':d.execute("SELECT COUNT(*) FROM sessions WHERE state='ACTIVE'").fetchone()[0],'closed_unique_records':n,'witnesses':w,'capacity':d.execute('SELECT capacity FROM meta').fetchone()[0]}
d.close()
assert counts['active_sessions']==1
o={'stage':mode,'systemd':state,'technical_counts':counts,'source_lock_marker_exact':True,'host_script_sha256':h(HOST),'raw_market_values_output':0,'economic_values_output':0,'real_orders':0}
if mode=='after':
 b=json.loads((R/'host-before-technical.json').read_bytes())
 o['same_main_pid']=b['systemd']['MainPID']==state['MainPID']
 o['same_session_count']=b['technical_counts']['sessions']==counts['sessions']
 o['closed_not_decreased']=b['technical_counts']['closed_unique_records']<=counts['closed_unique_records']
 o['witness_not_decreased']=b['technical_counts']['witnesses']<=counts['witnesses']
save(R/f'host-{mode}-technical.json',o);print(json.dumps(o,sort_keys=True))


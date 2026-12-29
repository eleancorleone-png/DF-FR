"""Read-only actual lane technical status; no market values or identifiers output."""
import json,subprocess,os
from pathlib import Path
import service as S
r=S.lane_path('lane-01');cfg=S.private(r/'binding.private.json');S.configure(cfg['identity']['symbol'])
d=r/'live.sqlite'
p=subprocess.run(['systemctl','--user','show','df-fr-spot-reference@lane-01.service','-p','ActiveState','-p','SubState','-p','MainPID','-p','NRestarts','-p','ExecMainStatus'],text=True,capture_output=True,timeout=5,check=True)
unit=dict(x.split('=',1) for x in p.stdout.splitlines() if '=' in x)
out={'status':'ACTUAL_SPOT_REFERENCE_LANE_TECHNICAL_ONLY','unit':unit,'db_present':d.exists(),'hold_present':(r/'permanent-hold.json').exists(),'symbol_values_output':0,'market_values_output':0,'economic_values_output':0,'data_hashes_output':0,'real_orders':0,'virtual_fills':0,'formal_qualification':'NOT_EVALUATED','absolute_cross_clock_qualification':'HOLD'}
if d.exists():
 q=S.J.status(d);out['journal']={k:q[k] for k in ('closed_unique_records','persisted_commit_witnesses','sessions','active_sessions','segments','hold_segments','sqlite_integrity_pass','absolute_cross_clock_qualification','source_delay_qualification')}
 out['handshake_observed_by_session']=q['sessions']>0
if out['hold_present']:out['hold_reason']=S.private(r/'permanent-hold.json')['reason']
os.umask(0o077)
S.G.marker(S.ROOT,'activation-technical.json',out)
print(json.dumps(out,sort_keys=True))

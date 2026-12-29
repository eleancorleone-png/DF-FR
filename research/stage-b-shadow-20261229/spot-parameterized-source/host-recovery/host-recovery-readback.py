import os,json,subprocess,time
from pathlib import Path
import service as S
os.umask(0o077)
r=S.lane_path('lane-01');cfg=S.private(r/'binding.private.json');S.configure(cfg['identity']['symbol'])
p=r/'live.sqlite'
deadline=time.monotonic()+75
while True:
 q=S.J.status(p)
 if q['closed_unique_records']>7 or (r/'permanent-hold.json').exists() or time.monotonic()>=deadline:break
 time.sleep(3)
with S.J.opened(p,'ro') as d:
 a=d.execute('SELECT state,last_index,consumer_state FROM segments ORDER BY segment').fetchall()
 old_ok=bool(a and a[0][0]=='INTERRUPTED' and a[0][1]==7)
 new_warmup=False
 if len(a)>1:
  z=S.J.dec(a[1][2]);new_warmup=(z['received']==a[1][1] and z['session_id'].startswith('GEN-2-') and z['received']<8 and z['reference_intervals']==0)
 unit=dict(x.split('=',1) for x in subprocess.run(['systemctl','--user','show','df-fr-spot-reference@lane-01.service','-p','ActiveState','-p','SubState','-p','MainPID'],text=True,capture_output=True,timeout=5,check=True).stdout.splitlines() if '=' in x)
out={'status':'ACTUAL_LANE01_HOST_RECOVERY_READBACK','unit':unit,'old_segment_interrupted':old_ok,'new_segment_rewarm_observed':new_warmup,'journal':{k:q[k] for k in ('closed_unique_records','persisted_commit_witnesses','sessions','active_sessions','segments','interrupted_segments','hold_segments','sqlite_integrity_pass','absolute_cross_clock_qualification')},'hold_marker_present':(r/'permanent-hold.json').exists(),'market_values_output':0,'economic_values_output':0,'source_values_output':0,'data_hashes_output':0,'real_orders':0}
S.G.marker(S.ROOT,'host-recovery-technical.json',out)
print(json.dumps(out,sort_keys=True))

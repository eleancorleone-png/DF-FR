import os,json,subprocess
import service as S
os.umask(0o077)
r=S.R;p=r/'live.sqlite'
unit=dict(x.split('=',1) for x in subprocess.run(['systemctl','--user','show','df-fr-spot-research.service','-p','ActiveState','-p','SubState','-p','MainPID','-p','NRestarts','-p','ExecMainStatus'],text=True,capture_output=True,timeout=5,check=True).stdout.splitlines() if '=' in x)
out={'status':'ACTUAL_SOL_SPOT_G2_TECHNICAL_ONLY','unit':unit,'db_present':p.exists(),'hold_present':(r/'permanent-hold.json').exists(),'prior':S.prior_check(),'raw_market_values_output':0,'economic_values_output':0,'data_hashes_output':0,'real_orders':0,'virtual_fills':0,'formal_qualification':'NOT_EVALUATED','absolute_cross_clock_qualification':'HOLD'}
if p.exists():
 q=S.J.status(p);out['journal']={k:q[k] for k in ('closed_unique_records','persisted_commit_witnesses','sessions','active_sessions','segments','hold_segments','sqlite_integrity_pass','absolute_cross_clock_qualification','source_delay_qualification')}
 out['handshake_observed_by_session']=q['sessions']>0
if out['hold_present']:out['hold_reason']=S.private(r/'permanent-hold.json')['reason']
S.G.marker(r,'activation-technical.json',out)
print(json.dumps(out,sort_keys=True))

"""Read-only PFR technical inventory, restricted data remains local. No requests."""
from pathlib import Path
import json,os,sqlite3,subprocess,time,shutil
H=Path('/home/northstarlab');R=Path(__file__).resolve().parent
os.umask(0o077)
def unit(n):
 raw=subprocess.check_output(['systemctl','--user','show',n,'-p','ActiveState','-p','SubState','-p','Result','-p','NRestarts','-p','ExecMainStatus','-p','MemoryCurrent','-p','CPUUsageNSec'],text=True)
 return dict(row.split('=',1) for row in raw.splitlines())
paths=[
 ('SPOT_base',H/'df-fr-shared-arrival-journal-20261229-private/spot-service-r2/live.sqlite','df-fr-spot-research.service'),
 ('UM_primary',H/'df-fr-usdm-transport-recovery-r2-20261229-private/sol-g2/live.sqlite','df-fr-usdm-source.service'),
 ('UM_secondary',H/'df-fr-usdm-transport-recovery-r2-20261229-private/lane-002-g2/live.sqlite','df-fr-usdm-source@lane-002.service')]
out=[];now=time.monotonic_ns()
for name,path,u in paths:
 db=sqlite3.connect(path.as_uri()+'?mode=ro',uri=True);db.execute('PRAGMA query_only=ON')
 active=db.execute('SELECT count(*) FROM sessions WHERE state=?',('ACTIVE',)).fetchone()[0]
 n,w,last=db.execute('SELECT count(*),count(o.witness_mono),max(o.witness_mono) FROM observations o JOIN sessions s ON o.generation=s.generation WHERE s.state=?',('ACTIVE',)).fetchone()
 hist=db.execute('SELECT count(*) FROM observations').fetchone()[0]; db.close()
 state=unit(u);valid=state['ActiveState']=='active' and active==1 and n==w and w>0 and last is not None and 0<=now-last<=120*10**9
 out.append({'source_lane_class':name,'systemd':state,'active_sessions':active,'active_generation_rows':n,'active_generation_witnesses':w,'historical_rows_not_markets':hist,'online_fresh_witnessed':valid})
obs=H/'df-fr-base-spot-observer-long-r1r2-20261231-private/native-run-private/native.sqlite'
with sqlite3.connect(obs.as_uri()+'?mode=ro',uri=True) as db:
 db.execute('PRAGMA query_only=ON');a,b=db.execute('select count(*),count(witness_done) from commits').fetchone()
old=H/'df-fr-market-scale-combined-spot-r1-20261230-private'
meta=json.loads((old/'metadata.private.json').read_bytes())['symbols']; prior=json.loads((old/'directory-technical.json').read_bytes())
um=json.loads((H/'df-fr-market-scale-um-directory-r2-actual-cold-20261230-synthetic/actual-cold-technical.json').read_bytes())
hist=json.loads((H/'df-fr-resident-spot-r3r1-reboot-actual-cold-20261231/actual-cold-technical.json').read_bytes())
fail=H/'df-fr-usdm-transport-recovery-r2-20261229-private/lane-002-g2'
hold=json.loads((fail/'permanent-hold.json').read_bytes());failures=[json.loads(x) for x in (fail/'transport-failures.jsonl').read_text().splitlines()]
m={}
for line in Path('/proc/meminfo').read_text().splitlines():
 key,val=line.split(':',1)
 if key in ('MemTotal','MemAvailable'):m[key+'_bytes']=int(val.split()[0])*1024
d=shutil.disk_usage('/mnt/d')
result={'captured_utc':time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()),'source_lanes':out,'currently_online_fresh_source_lane_count':sum(q['online_fresh_witnessed'] for q in out),
 'observer':{'systemd':unit('df-fr-resident-observer-base-spot-r1r2-20261231.service'),'commits':a,'witness_done':b,'source_lane_count':1,'financial_qualification':'NOT_EVALUATED'},
 'historical_catalog':{'spot_TRADING_filtered_rows':len(meta),'spot_distinct_rows':len(set(x['symbol'] for x in meta)),'spot_allowed_rows':sum(x.get('isSpotTradingAllowed') is True for x in meta),'spot_pilot_eligible_after_exclusions':prior['eligible_metadata'],'spot_pilot_selected':prior['selected'],'UM_catalog':um['um_symbols'],'UM_pilot_eligible':um['eligible'],'UM_pilot_selected':um['selected'],'CM_catalog':um['cm_symbols'],'CM_pilot_eligible':'UNKNOWN','catalog_not_current':True},
 'historical_30_lane_terminal':{'attempts':hist['actual_attempts'],'lane_databases_not_unique_instruments':hist['actual_lane_databases'],'status':hist['status'],'restart':hist['restart'],'hold_category':hist['last_hold']['transport_category']},
 'secondary_UM_technical_failure':{'hold_status':hold['status'],'reason':hold['reason'],'recorded_types':[{k:q[k] for k in ('category','exception_class') if k in q} for q in failures],'underlying_cause':'UNKNOWN'},
 'resources':{'wsl_cpus':os.cpu_count(),**m,'physical_D_total_bytes':d.total,'physical_D_free_bytes':d.free,'virtual_ext4_capacity_not_a_physical_limit':True},
 'actual_requests':0,'actual_socket_connections':0,'raw_values_output':0,'economic_values_output':0,'private_identity_or_hash_output':0,'real_orders':0}
with (R/'inventory-technical.json').open('x') as f:json.dump(result,f,indent=2,sort_keys=True);f.flush();os.fsync(f.fileno())
print(json.dumps(result,sort_keys=True))

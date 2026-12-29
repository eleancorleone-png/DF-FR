"""Future one-shot read-only technical consumer. Not executed during synthetic qualification."""
import json,os,time,subprocess
from pathlib import Path
import readside as A
K=Path('/home/northstarlab/df-fr-usdm-transport-recovery-r2-20261229-private/sol-g2/live.sqlite')
M=Path('/home/northstarlab/df-fr-usdm-mark-field-service-r2-20261229-private/events.sqlite')
UNITS=[('df-fr-usdm-source.service','KLINE',K.parent.parent/'df-fr-usdm-source.service'),('df-fr-usdm-mark-source-r2.service','MARK',M.parent/'df-fr-usdm-mark-source-r2.service')]
ROOT=Path(__file__).resolve().parent
def snapshot():
 boot=Path('/proc/sys/kernel/random/boot_id').read_text().strip()
 A.need(bool(boot),'BOOT_OR_INVOCATION')
 out=[]
 for unit,scope,fragment in UNITS:
  s=subprocess.check_output(['systemctl','--user','show',unit,'-p','ActiveState','-p','SubState','-p','MainPID','-p','InvocationID','-p','ExecMainStartTimestampMonotonic','-p','FragmentPath'],text=True)
  q=dict(x.split('=',1) for x in s.splitlines())
  A.need(q['ActiveState']=='active' and q['SubState']=='running' and int(q['MainPID'])>0 and Path('/proc',q['MainPID']).exists(),'SERVICE_NOT_ACTIVE')
  A.need(Path(q['FragmentPath']).resolve()==fragment.resolve(),'SERVICE_FRAGMENT')
  A.need(bool(q['InvocationID']) and q['InvocationID']!='0'*32 and int(q['ExecMainStartTimestampMonotonic'])>0,'SESSION_EPOCH')
  out.append({'pid':q['MainPID'],'epoch':{'boot':boot,'invocation':q['InvocationID'],'start_mono_ns':int(q['ExecMainStartTimestampMonotonic'])*1000,'scope':scope}})
 return out
SAFE={'SOURCE_PIN','PRIVATE_DB','EPOCH_SCOPE','SESSION_EPOCH','K_DB_SCHEMA','K_SOURCE','K_ACTIVE','K_MISSING_WITNESS','K_SEGMENT','K_WINDOW_INSUFFICIENT','K_CAUSALITY','K_CONTINUITY','K_WIRE_BINDING','M_DB_SCHEMA','M_SOURCE','M_ACTIVE','M_MISSING_WITNESS','M_SEGMENT','M_CAUSALITY','M_CONTINUITY','M_WIRE_BINDING','BOOT_OR_INVOCATION','M_ASOF_FRESHNESS','SERVICE_NOT_ACTIVE','SERVICE_FRAGMENT','EPOCH_CHANGED','HOLD_LOCAL_OR_SCHEMA'}
def run():
 os.umask(0o077)
 # A fresh exact explicit authorization file is necessary; absent during controls.
 marker=ROOT/'actual-read-authorized.json'
 A.need(marker.is_file() and not marker.is_symlink(),'NO_AUTHORIZATION')
 q=json.loads(marker.read_bytes());A.need(q=={'scope':'ONE_READ_ONLY_60_CLOSED_CROSS_SOURCE_TECHNICAL','readside_sha256':A.h(ROOT/'readside.py'),'entry_sha256':A.h(Path(__file__))},'NO_AUTHORIZATION')
 # Unique attempt reservation; no repeated polling or re-execution.
 with (ROOT/'actual-read-reservation.json').open('x') as f:json.dump({'status':'ONE_READ_RESERVED'},f);f.write('\n');f.flush();os.fsync(f.fileno())
 result={'status':'HOLD','raw_market_values_output':0,'source_time_values_output':0,'data_hashes_output':0,'economic_calculations':0,'real_orders':0,'network_requests':0}
 try:
  S,B=A.adapters(ROOT)
  before=snapshot();cut=time.monotonic_ns()
  # Do not emit private pairs, identity, boot, InvocationID, timestamps or marks.
  x,pairs=A.bind(K,M,S,B,before[0]['epoch'],before[1]['epoch'],cut,S.SCOPE,B.LIVE)
  A.need(before==snapshot(),'EPOCH_CHANGED')
  result.update(x);result['same_running_epoch_before_after']=True
 except Exception as e:
  tag=str(e)
  result['reason']=tag if tag in SAFE else 'HOLD_LOCAL_OR_SCHEMA'
 with (ROOT/'actual-read-technical.json').open('x') as f:json.dump(result,f,sort_keys=True);f.write('\n');f.flush();os.fsync(f.fileno())
 print(json.dumps(result,sort_keys=True))
if __name__=='__main__':
 try:run()
 except Exception:print(json.dumps({'status':'HOLD_NO_AUTH_OR_RESERVATION','market_values_output':0,'source_time_values_output':0,'data_hashes_output':0,'real_orders':0}))


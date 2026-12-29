"""Synthetic user-service durable restart control. No sockets."""
import os,sys,json,time
from pathlib import Path
R=Path('/home/northstarlab/df-fr-shared-arrival-journal-20261229-private/systemd-control-r1')
sys.path.insert(0,str(R.parent))
import journal as J
sys.path.insert(0,'/home/northstarlab/df-fr-shared-arrival-decimal-r1-20261229-private')
import consumer_decimal as C
def wire(i,changed=False):
 t=1700000040000+i*60000;c=101+int(changed)
 return json.dumps({'e':'kline','s':'SOLUSDT','E':t+60000,'k':{'s':'SOLUSDT','i':'1m','x':True,'t':t,'T':t+59999,'o':'100','c':str(c),'h':str(c+1),'l':'99','v':'1','q':'100'}})
def emit(name,value):
 p=R/name
 with p.open('x') as f:
  json.dump(value,f,sort_keys=True);f.write('\n');f.flush();os.fsync(f.fileno())
 fd=os.open(R,os.O_RDONLY|os.O_DIRECTORY)
 try:os.fsync(fd)
 finally:os.close(fd)
def run():
 os.umask(0o077)
 p=R/'restart.sqlite'
 if not p.exists():
  J.init(p,'SYNTHETIC_CONTROL',100)
  with J.Writer(p,time.monotonic_ns(),time.time_ns(),time.time_ns()) as w:
   for i in range(8):assert w.observe(wire(i),time.time_ns(),time.monotonic_ns(),C.advance)['status']=='COMMITTED_SHARED_OBSERVATION_AND_CONSUMER'
   emit('first-process-technical.json',{'status':'SYNTHETIC_FIRST_PROCESS_COMMITTED','closed':8})
   os._exit(42)
 q=J.status(p)
 assert q['closed_unique_records']==q['persisted_commit_witnesses']==8 and q['active_sessions']==1
 with J.Writer(p,time.monotonic_ns(),time.time_ns(),time.time_ns()) as w:
  assert w.observe(wire(7),time.time_ns(),time.monotonic_ns(),C.advance)['status']=='REPLAY_NO_RECOMPUTE'
  assert w.observe(wire(8),time.time_ns(),time.monotonic_ns(),C.advance)['segment_started']
  with J.opened(p,'ro') as db:
   a,b=[J.dec(x[0]) for x in db.execute('SELECT consumer_state FROM segments ORDER BY segment')]
   assert a['reference_intervals']==1 and b['reference_intervals']==0 and b['received']==1
  assert w.observe(wire(7,True),time.time_ns(),time.monotonic_ns(),C.advance)['status']=='HOLD_SOURCE_LABEL_CONFLICT'
 q=J.status(p)
 assert q['closed_unique_records']==q['persisted_commit_witnesses']==9 and q['sessions']==2 and q['interrupted_segments']==1 and q['hold_segments']==1
 emit('restart-technical.json',{'status':'PASS_SYNTHETIC_SYSTEMD_RESTART_AND_PERMANENT_HOLD','committed_closed':9,'commit_witnesses':9,'sessions':2,'interrupted_segments':1,'hold_segments':1,'duplicate_no_recompute':True,'new_segment_rewarm':True,'permanent_exit':78,'market_connections':0,'real_orders':0,'virtual_fills':0,'economic_values_output':0,'raw_market_values_output':0,'derived_economic_hashes_output':0})
 sys.exit(78)
if __name__=='__main__':run()

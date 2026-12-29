"""Synthetic-only durable shared-stream and consumer fault controls."""
import os,sys,json,time,stat,subprocess,sqlite3
from pathlib import Path
import journal as J
import consumer as C
R=Path(__file__).resolve().parent
TEST=R/'synthetic-controls-private'
T=1700000040000
CHECKS=0
def check(x):
 global CHECKS
 if not x:raise AssertionError('CONTROL')
 CHECKS+=1
def wire(n,closed=True,changed=False,event_extra=0):
 t=T+n*60000;o=100+n;c=o+(1 if n%2==0 else -1)
 if changed:c+=1
 return json.dumps({'e':'kline','s':'SOLUSDT','E':t+60000+event_extra,'k':{'s':'SOLUSDT','i':'1m','x':closed,'t':t,'T':t+59999,'o':str(o),'c':str(c),'h':str(max(o,c)+1),'l':str(min(o,c)-1),'v':'1','q':'100'}},sort_keys=True)
def w(path):return J.Writer(path,time.monotonic_ns(),time.time_ns(),time.time_ns())
def recv(writer,n,advance,**kw):return writer.observe(wire(n,kw.get('closed',True),kw.get('changed',False),kw.get('event_extra',0)),time.time_ns(),time.monotonic_ns(),advance,kw.get('hook'))
class Stub:
 def __init__(self):self.calls=0
 def __call__(self,state,event):
  self.calls+=1
  assert set(event)=={'session_id','record_index','received_mono_ns','open_ms','event_ms','open','close'}
  i=event['record_index']
  if state is None:assert i==1
  else:assert state['session']==event['session_id'] and state['count']==i-1 and state['last']<event['received_mono_ns']
  return {'state':{'session':event['session_id'],'count':i,'last':event['received_mono_ns']},'receipt':{'record_index':i,'scope':'SYNTHETIC_STUB_ONLY','no_orders':True}}
def dbname(name,cap=30):
 p=TEST/(name+'.sqlite');J.init(p,'SYNTHETIC_CONTROL',cap);return p
def state_rows(path):
 with J.opened(path,'ro') as db:
  return [(r[0],r[1],J.dec(r[2]) if r[2] else None) for r in db.execute('SELECT state,last_index,consumer_state FROM segments ORDER BY segment')]
def actual_rows(path):
 with J.opened(path,'ro') as db:
  return db.execute('SELECT open_ms,event_ms,generation,segment,record_index,received_mono,bar,envelope,receipt,witness_mono FROM observations ORDER BY seq').fetchall()
def child(path,stage):
 stub=Stub()
 def hook(s):
  if s==stage:os._exit(41)
 with w(path) as a:recv(a,0,stub,hook=hook)
 raise AssertionError('CHILD_FAULT_NOT_REACHED')
def crash(path,stage):
 p=subprocess.run([sys.executable,str(Path(__file__).resolve()),'child',str(path),stage],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=20)
 check(p.returncode==41)
def main():
 os.umask(0o077);TEST.mkdir(mode=0o700,exist_ok=False)
 # Source identity, atomic consume, duplicate exact semantics, independent writer lock.
 p=dbname('dedup');s=Stub()
 with w(p) as a:
  check(recv(a,0,s,closed=False)['status']=='UNCLOSED_NOT_STORED' and s.calls==0)
  check(recv(a,0,s)['status']=='COMMITTED_SHARED_OBSERVATION_AND_CONSUMER' and s.calls==1)
  before=actual_rows(p);oldstate=state_rows(p)
  check(recv(a,0,s,event_extra=1)['status']=='REPLAY_NO_RECOMPUTE' and s.calls==1)
  check(actual_rows(p)==before and state_rows(p)==oldstate)
  try:
   with w(p):raise AssertionError('SECOND_WRITER_ACCEPTED')
  except J.JournalError as e:check(str(e)=='WRITER_BUSY')
  check(recv(a,1,s)['status']=='COMMITTED_SHARED_OBSERVATION_AND_CONSUMER' and s.calls==2)
  before=actual_rows(p)
  check(recv(a,0,s,changed=True)['status']=='HOLD_SOURCE_LABEL_CONFLICT' and s.calls==2)
  check(actual_rows(p)==before)
 q=J.status(p);check(q['closed_unique_records']==q['persisted_commit_witnesses']==2 and q['quality_counts']['duplicate']==q['quality_counts']['conflict']==1 and q['hold_segments']==1)
 # Graceful restart replays old source identity without recomputing; new segment.
 p=dbname('restart');a1=Stub()
 with w(p) as a:
  check(recv(a,0,a1)['status']=='COMMITTED_SHARED_OBSERVATION_AND_CONSUMER')
  check(recv(a,1,a1)['status']=='COMMITTED_SHARED_OBSERVATION_AND_CONSUMER')
 a2=Stub()
 with w(p) as a:
  before=actual_rows(p)
  check(recv(a,1,a2)['status']=='REPLAY_NO_RECOMPUTE' and a2.calls==0 and actual_rows(p)==before)
  x=recv(a,2,a2);check(x['status']=='COMMITTED_SHARED_OBSERVATION_AND_CONSUMER' and x['segment_started'] and a2.calls==1)
  check([x[1] for x in state_rows(p)]==[2,1])
 check(J.status(p)['segments']==2 and J.status(p)['active_sessions']==0)
 # Source gap creates fresh warmup; source out-of-order cannot backfill.
 p=dbname('gap');s=Stub()
 with w(p) as a:
  check(recv(a,0,s)['segment_started'])
  x=recv(a,2,s);check(x['segment_started'] and s.calls==2)
  check([x[0] for x in state_rows(p)]==['GAP','ACTIVE'] and [x[1] for x in state_rows(p)]==[1,1])
  check(recv(a,1,s)['status']=='HOLD_SOURCE_ORDER' and s.calls==2)
 q=J.status(p);check(q['gap_segments']==1 and q['quality_counts']['gap']==1 and q['closed_unique_records']==2)
 # Capacity fail-closed, no prune.
 p=dbname('capacity',1);s=Stub()
 with w(p) as a:
  check(recv(a,0,s)['status']=='COMMITTED_SHARED_OBSERVATION_AND_CONSUMER')
  before=actual_rows(p)
  check(recv(a,1,s)['status']=='HOLD_CAPACITY_NO_PRUNE' and actual_rows(p)==before and s.calls==1)
 check(J.status(p)['quality_counts']['capacity']==1)
 # Future receive before durable predecessor witness must be refused.
 p=dbname('witness_order');s=Stub()
 with w(p) as a:
  check(recv(a,0,s)['status']=='COMMITTED_SHARED_OBSERVATION_AND_CONSUMER')
  v=actual_rows(p)[0];check(v[9]>v[5])
  x=a.observe(wire(1),time.time_ns(),v[9],s)
  check(x['status']=='HOLD_PRIOR_COMMIT_WITNESS' and s.calls==1)
 # Actual process death before commit: no half observation or cursor.
 p=dbname('crash_before');crash(p,'before_commit')
 check(J.status(p)['closed_unique_records']==0 and J.status(p)['segments']==0)
 s=Stub()
 with w(p) as a:check(recv(a,0,s)['status']=='COMMITTED_SHARED_OBSERVATION_AND_CONSUMER' and s.calls==1)
 q=J.status(p);check(q['closed_unique_records']==q['persisted_commit_witnesses']==1 and q['sessions']==2 and q['sqlite_integrity_pass'])
 # Actual process death after atomic commit, before or during witness: durable
 # observation/state/receipt retained; recovery never fabricates missing witness.
 for stage in ('after_commit','before_witness_commit'):
  p=dbname('crash_'+stage);crash(p,stage)
  q=J.status(p);check(q['closed_unique_records']==q['committed_consumer_receipts']==1 and q['persisted_commit_witnesses']==0)
  old=actual_rows(p);ss=state_rows(p);check(old[0][9] is None and ss[0][1]==1)
  s=Stub()
  with w(p) as a:
   check(recv(a,0,s)['status']=='REPLAY_NO_RECOMPUTE' and s.calls==0 and actual_rows(p)==old)
   x=recv(a,1,s);check(x['segment_started'] and s.calls==1)
   st=state_rows(p);check(st[0][0]=='INTERRUPTED' and st[0][2]==ss[0][2] and st[1][1]==1)
  q=J.status(p);check(q['closed_unique_records']==2 and q['persisted_commit_witnesses']==1 and q['interrupted_segments']==1 and q['sqlite_integrity_pass'])
 # Same-transaction actual consumer failure: no source/receipt/state half-write.
 p=dbname('consumer_fail');s=Stub()
 def fail(*_):raise RuntimeError('SYNTHETIC_CONSUMER_FAILURE')
 with w(p) as a:
  check(recv(a,0,s)['status']=='COMMITTED_SHARED_OBSERVATION_AND_CONSUMER')
  before=actual_rows(p);st=state_rows(p)
  x=recv(a,1,fail);check(x['status']=='HOLD_UNCOMMITTED_ATOMIC_ROLLBACK' and actual_rows(p)==before)
  check(state_rows(p)[0][2]==st[0][2] and state_rows(p)[0][1]==1 and state_rows(p)[0][0]=='HOLD')
 # Actual already-locked typed sign-only consumer in same journal (synthetic wire).
 p=dbname('actual_consumer');calls=[0]
 def actual(state,event):
  calls[0]+=1;return C.advance(state,event)
 with w(p) as a:
  for n in range(12):
   x=recv(a,n,actual);check(x['status']=='COMMITTED_SHARED_OBSERVATION_AND_CONSUMER')
   if n==7:
    before=actual_rows(p);st=state_rows(p)
    check(recv(a,n,actual,event_extra=1)['status']=='REPLAY_NO_RECOMPUTE' and calls[0]==8)
    check(actual_rows(p)==before and state_rows(p)==st)
  s=state_rows(p)[0][2]
  check(calls[0]==12 and s['received']==12 and s['reference_intervals']==5 and len(s['book'])==12)
  check(all(v['updates']==5 for a in s['book'].values() for v in a.values()))
  rows=actual_rows(p);receipts=[J.dec(r[8]) for r in rows]
  check(sum(x['arithmetic_checks'] for x in receipts)==720 and all(x['real_orders']==0 and x['virtual_fills'] is False and x['formal_qualification']=='NOT_EVALUATED' for x in receipts))
  check(all(r[9]>r[5] for r in rows) and all(rows[i][9]<rows[i+1][5] for i in range(len(rows)-1)))
 old=state_rows(p)[0][2]
 with w(p) as a:
  check(recv(a,12,actual)['segment_started'])
  ss=state_rows(p);check(ss[0][2]==old and ss[1][2]['received']==1 and ss[1][2]['reference_intervals']==0 and all(v['updates']==0 for a in ss[1][2]['book'].values() for v in a.values()))
 q=J.status(p);check(q['closed_unique_records']==13 and q['persisted_commit_witnesses']==13 and q['segments']==2 and calls[0]==13 and q['sqlite_integrity_pass'])
 # All retained databases have correct private modes and declared schema/integrity.
 for p in TEST.glob('*.sqlite'):
  check(stat.S_IMODE(p.stat().st_mode)==0o600 and J.status(p)['scope']=='SYNTHETIC_CONTROL' and J.status(p)['sqlite_integrity_pass'])
 out={'status':'PASS_SYNTHETIC_SHARED_JOURNAL_RECOVERY_ONLY','checks':CHECKS,'actual_consumer_candidates':12,'actual_consumer_fee_arms':2,'actual_consumer_reference_intervals':5,'actual_consumer_arithmetic_checks':720,'actual_crash_boundaries':3,'writer_exclusivity_checked':True,'duplicate_no_recompute_checked':True,'atomic_source_consumer_state_checked':True,'commit_witness_and_gap_reset_checked':True,'capacity_and_conflict_fail_closed_checked':True,'market_requests':0,'real_orders':0,'virtual_fills':0,'raw_market_values_output':0,'economic_values_output':0,'derived_economic_hashes_output':0,'absolute_cross_clock_qualification':'HOLD','formal_qualification':'NOT_EVALUATED'}
 with (R/'journal-controls-technical.json').open('x') as f:json.dump(out,f,sort_keys=True);f.write('\n');f.flush();os.fsync(f.fileno())
 print(json.dumps(out,sort_keys=True))
if __name__=='__main__':
 try:
  if len(sys.argv)>1 and sys.argv[1]=='child':child(Path(sys.argv[2]),sys.argv[3])
  else:main()
 except Exception:
  print(json.dumps({'status':'HOLD_SHARED_JOURNAL_SYNTHETIC_CONTROL','checks_before_hold':CHECKS,'market_requests':0,'real_orders':0,'economic_values_output':0}));raise SystemExit(1) from None

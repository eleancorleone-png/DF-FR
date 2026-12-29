"""No market network. Private identity checks and synthetic generalized parser/consumer."""
import os,json,time
from pathlib import Path
import service as S
N=0
def ck(x):
 global N
 if not x:raise AssertionError('CONTROL')
 N+=1
def wire(sym,i,closed=True,change=False):
 t=1700000040000+i*60000;o=100+i%5;c=o+1+int(change)
 return json.dumps({'e':'kline','s':sym,'E':t+60000,'k':{'s':sym,'i':'1m','x':closed,'t':t,'T':t+59999,'o':str(o),'c':str(c),'h':str(c+1),'l':str(o-1),'v':'1','q':'100'}})
def main():
 os.umask(0o077)
 r=S.lane_path('lane-01');cfg=S.private(r/'binding.private.json');ck(cfg==S.bind_proposal() and len(cfg['candidate_ids'])==12 and cfg['interval_seconds']==60)
 ck(not (r/'start-authorized.private.json').exists() and not (r/'live.sqlite').exists())
 # Same original parser output for SOL synthetic fixture; generic fake source
 # compares without any market input and rejects wrong identity.
 t=1700000040000;args=((t+60001)*1000000,200,(t-1000)*1000000,100,1,(t-2000)*1000000)
 for i in (0,1):
  for closed in (False,True):
   w=wire('SOLUSDT',i,closed);ck(S.validate('SOLUSDT',w,*args)==S.P.validate(w,*args))
 sym='SYNTHZUSDT'
 for wrong in ('SOLUSDT','SYNTHYUSDT'):
  try:S.validate(sym,wire(wrong,0),*args)
  except S.P.ContractError:ck(True)
  else:raise AssertionError('CROSS_SOURCE_ACCEPTED')
 S.configure(sym);d=S.ROOT/'synthetic-new-lane';d.mkdir(mode=0o700);db=d/'data.sqlite';S.J.init(db,'SYNTHETIC_CONTROL',100)
 prev=S.J.SOURCE
 with S.J.Writer(db,time.monotonic_ns(),time.time_ns(),time.time_ns()) as w:
  for i in range(12):
   q=w.observe(wire(sym,i),time.time_ns(),time.monotonic_ns(),S.C.advance)
   ck(q['status']=='COMMITTED_SHARED_OBSERVATION_AND_CONSUMER' and q['witness_persisted'])
  ck(w.observe(wire(sym,11),time.time_ns(),time.monotonic_ns(),S.C.advance)['status']=='REPLAY_NO_RECOMPUTE')
  ck(w.observe(wire(sym,13),time.time_ns(),time.monotonic_ns(),S.C.advance)['segment_started'])
 q=S.J.status(db);ck(q['closed_unique_records']==q['persisted_commit_witnesses']==13 and q['gap_segments']==1 and q['segments']==2)
 with S.J.opened(db,'ro') as h:
  a,b=[S.J.dec(v[0]) for v in h.execute('SELECT consumer_state FROM segments ORDER BY segment')]
  ck(a['reference_intervals']==5 and b['reference_intervals']==0 and b['received']==1)
  ck(len(a['book'])==12 and all(v['updates']==5 for z in a['book'].values() for v in z.values()))
 S.configure('SYNTHYUSDT')
 try:S.J.status(db)
 except S.J.JournalError:ck(True)
 else:raise AssertionError('WRONG_DB_SOURCE_ACCEPTED')
 S.configure(sym);ck(S.J.SOURCE==prev)
 fd=S.shared_fence(sym)
 try:
  try:S.shared_fence(sym)
  except BlockingIOError:ck(True)
  else:raise AssertionError('DUP_SOURCE_FENCE')
 finally:os.close(fd)
 with S.J.Writer(db,time.monotonic_ns(),time.time_ns(),time.time_ns()) as w:
  ck(w.observe(wire(sym,13,change=True),time.time_ns(),time.monotonic_ns(),S.C.advance)['status']=='HOLD_SOURCE_LABEL_CONFLICT')
 ck(not S.G.guarded(d,db,'SYNTHETIC_CONTROL'))
 ck(S.G.persist_permanent(d,'JOURNAL_HOLD')==78 and not S.G.guarded(d,db,'SYNTHETIC_CONTROL'))
 try:S.bind('lane-02')
 except ValueError:ck(True)
 else:raise AssertionError('DUPLICATE_BINDING')
 ck(not (S.ROOT/'lane-02').exists())
 out={'status':'PASS_SYNTHETIC_PARAMETERIZED_SPOT_REFERENCE_LANE_ONLY','checks':N,'private_binding_verified':True,'common_synthetic_closed':13,'independent_reference_intervals':5,'candidate_structures':12,'fee_assumptions':2,'actual_source_connections':0,'raw_market_values_output':0,'economic_values_output':0,'symbol_values_output':0,'data_hashes_output':0,'real_orders':0,'virtual_fills':0,'absolute_cross_clock_qualification':'HOLD','formal_qualification':'NOT_EVALUATED','start_authorization_present':False}
 S.G.marker(S.ROOT,'controls-technical.json',out);print(json.dumps(out,sort_keys=True))
if __name__=='__main__':
 try:main()
 except Exception:print(json.dumps({'status':'HOLD_CONTROL','checks':N,'market_values_output':0}));raise SystemExit(1) from None

import os,sys,time,json
from pathlib import Path
import driver as D
import journal as J
sys.path.insert(0,'/home/northstarlab/df-fr-shared-arrival-decimal-r1-20261229-private')
import consumer_decimal as C
R=Path(__file__).resolve().parent
T=1700000040000
N=0
def check(x):
 global N
 if not x:raise AssertionError('CONTROL')
 N+=1
def wire(n):
 t=T+n*60000;o=100+n%3;c=o+1
 return json.dumps({'e':'kline','s':'SOLUSDT','E':t+60000,'k':{'s':'SOLUSDT','i':'1m','x':True,'t':t,'T':t+59999,'o':str(o),'c':str(c),'h':str(c+1),'l':str(o-1),'v':'1','q':'100'}})
class Source:
 def __init__(self,path,indices):self.path=path;self.i=iter(indices);self.calls=0
 def recv(self,remaining):
  with J.opened(self.path,'ro') as db:
   n,w=db.execute('SELECT count(*),count(witness_mono) FROM observations').fetchone()
   check(n==w)
  self.calls+=1
  return wire(next(self.i))
 def close(self):pass
def main():
 os.umask(0o077)
 p=R/'r2-synthetic.sqlite';J.init(p,'SYNTHETIC_CONTROL',60)
 f=Source(p,[0,0,*range(1,60),60]);r=D.run(p,f,C.advance,60,60)
 check(r['status']=='PASS_BOUNDED_SHARED_REFERENCE_ONLY' and r['committed_closed']==60 and r['duplicate_frames']==1 and f.calls==61)
 check(r['durable_closed_count_matches'] and r['durable_witness_count_matches'] and r['journal']['sqlite_integrity_pass'])
 with J.opened(p,'ro') as db:
  st=J.dec(db.execute('SELECT consumer_state FROM segments').fetchone()[0]);check(st['schema']=='df-fr/incremental-arrival-reference-decimal-state/v2-context-r1')
  check(st['received']==60 and st['reference_intervals']==53 and len(st['book'])==12)
  check(all(v['updates']==53 for a in st['book'].values() for v in a.values()))
  q=[J.dec(x[0]) for x in db.execute('SELECT receipt FROM observations ORDER BY seq')]
  check(sum(x['arithmetic_checks'] for x in q)==53*24*6)
  check(all(x['schema']=='df-fr/incremental-arrival-reference-decimal-receipt/v2-context-r1' for x in q))
 try:D.run(p,Source(p,[]),C.advance)
 except ValueError:check(True)
 else:raise AssertionError('RESTART')
 # Explicit new writer segment on a separate synthetic DB after process reopen:
 p=R/'restart-synthetic.sqlite';J.init(p,'SYNTHETIC_CONTROL',60)
 with J.Writer(p,time.monotonic_ns(),time.time_ns(),time.time_ns()) as w:
  for i in range(8):check(w.observe(wire(i),time.time_ns(),time.monotonic_ns(),C.advance)['status']=='COMMITTED_SHARED_OBSERVATION_AND_CONSUMER')
 with J.Writer(p,time.monotonic_ns(),time.time_ns(),time.time_ns()) as w:
  check(w.observe(wire(7),time.time_ns(),time.monotonic_ns(),C.advance)['status']=='REPLAY_NO_RECOMPUTE')
  check(w.observe(wire(8),time.time_ns(),time.monotonic_ns(),C.advance)['segment_started'])
 with J.opened(p,'ro') as db:
  a,b=[J.dec(x[0]) for x in db.execute('SELECT consumer_state FROM segments ORDER BY segment')]
  check(a['reference_intervals']==1 and b['reference_intervals']==0 and b['received']==1)
 out={'status':'PASS_SYNTHETIC_DECIMAL_R1_BOUNDED_INTEGRATION_ONLY','checks':N,'common_closed':60,'reference_intervals':53,'candidate_structures':12,'fee_assumptions':2,'candidate_fee_interval_paths':1272,'arithmetic_checks':7632,'market_connections':0,'raw_market_values_output':0,'economic_values_output':0,'derived_economic_hashes_output':0,'real_orders':0,'virtual_fills':0,'absolute_cross_clock_qualification':'HOLD','formal_qualification':'NOT_EVALUATED'}
 D.save_receipt(R/'controls-technical.json',out);print(json.dumps(out,sort_keys=True))
if __name__=='__main__':main()

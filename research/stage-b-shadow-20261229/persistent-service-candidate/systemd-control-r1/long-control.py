"""Synthetic beyond bounded pilot; actual journal+Decimal consumer, no external network."""
import os,sys,time,json
from pathlib import Path
R=Path(__file__).resolve().parent
sys.path.insert(0,str(R.parent))
import journal as J
sys.path.insert(0,'/home/northstarlab/df-fr-shared-arrival-decimal-r1-20261229-private')
import consumer_decimal as C
def main():
 os.umask(0o077)
 p=R/'long-synthetic.sqlite';J.init(p,'SYNTHETIC_CONTROL',100000)
 with J.Writer(p,time.monotonic_ns(),time.time_ns(),time.time_ns()) as w:
  for i in range(600):
   t=1700000040000+i*60000;o=100+i%5;c=o+1
   wire=json.dumps({'e':'kline','s':'SOLUSDT','E':t+60000,'k':{'s':'SOLUSDT','i':'1m','x':True,'t':t,'T':t+59999,'o':str(o),'c':str(c),'h':str(c+1),'l':str(o-1),'v':'1','q':'100'}})
   r=w.observe(wire,time.time_ns(),time.monotonic_ns(),C.advance)
   assert r['status']=='COMMITTED_SHARED_OBSERVATION_AND_CONSUMER' and r['witness_persisted']
 q=J.status(p);assert q['closed_unique_records']==q['persisted_commit_witnesses']==600
 with J.opened(p,'ro') as db:
  st=J.dec(db.execute('SELECT consumer_state FROM segments').fetchone()[0]);assert st['received']==600 and st['reference_intervals']==593
  assert all(v['updates']==593 for a in st['book'].values() for v in a.values())
  state_size=db.execute('SELECT length(consumer_state) FROM segments').fetchone()[0]
  max_receipt=db.execute('SELECT max(length(receipt)) FROM observations').fetchone()[0]
 rr={'status':'PASS_SYNTHETIC_600_EVENT_DURABLE_CAPACITY_ONLY','common_closed':600,'candidate_structures':12,'fee_assumptions':2,'reference_intervals':593,'state_bytes':state_size,'max_receipt_bytes':max_receipt,'database_bytes':p.stat().st_size,'capacity_rows':100000,'absolute_cross_clock_qualification':'HOLD','market_connections':0,'raw_market_values_output':0,'economic_values_output':0,'derived_economic_hashes_output':0,'real_orders':0,'virtual_fills':0}
 with (R/'long-technical.json').open('x') as f:json.dump(rr,f,sort_keys=True);f.flush();os.fsync(f.fileno())
 print(json.dumps(rr,sort_keys=True))
if __name__=='__main__':main()

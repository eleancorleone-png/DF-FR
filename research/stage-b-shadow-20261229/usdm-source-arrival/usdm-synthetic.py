"""Synthetic-only USDM source-binding proof, reusing pinned existing journal."""
import hashlib, importlib.util, json, os, time
from pathlib import Path
R=Path(__file__).resolve().parent
JOURNAL=Path('/home/northstarlab/df-fr-shared-arrival-journal-20261229-private/journal.py')
PARSER=Path('/home/northstarlab/df-fr-binance-arrival-reference-20261229-private/capture.py')
JHASH='0480500ca1190c976b0e72642b1afaf8bca41170059ba1e9d91793211d2465bc'
PHASH='4bcc7e9380e7a1b3fa449b90a4d2f8d774000da24961c69e3fe678cb2455d0b3'
SOURCE='wss://fstream.binance.com/market/ws/solusdt@kline_1m'
SCOPE='SYNTHETIC_CONTROL'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def load(name,path,pin):
 assert sha(path)==pin,'SOURCE_PIN'
 s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
J=load('isolated_usdm_journal',JOURNAL,JHASH)
P=load('isolated_usdm_common_kline_parser',PARSER,PHASH)
assert P.URL=='wss://data-stream.binance.vision:443/ws/solusdt@kline_1m'
J.R=R;J.SOURCE=SOURCE;J.SCOPES=(SCOPE,)
# This proves common Kline subset validation; actual USDM payload compatibility
# and transport binding unknown until a separately authorized live source.
def source_validator():
 assert sha(PARSER)==PHASH
 return P.validate
J.validator=source_validator
def observe(writer,source,wire,rx_wall,rx_mono,advance):
 if source!=SOURCE:raise ValueError('USDM_SYNTH_SOURCE_IDENTITY')
 return writer.observe(wire,rx_wall,rx_mono,advance)
def make(n,closed=True,event_shift=0,bad_symbol=False,changed=False):
 t=1700000040000+n*60000;assert t%60000==0
 c='102' if changed else '101'
 return json.dumps({'e':'kline','E':t+60000+event_shift,'s':'WRONG' if bad_symbol else 'SOLUSDT','k':{'s':'SOLUSDT','t':t,'T':t+59999,'i':'1m','x':closed,'o':'100','h':'103','l':'99','c':c,'v':'1','q':'101'}},sort_keys=True)
class Stub:
 def __init__(self):self.calls=0
 def __call__(self,state,event):
  self.calls+=1;i=event['record_index']
  assert (state is None and i==1) or (state['index']==i-1 and state['session']==event['session_id'])
  return {'state':{'index':i,'session':event['session_id']},'receipt':{'i':i,'scope':'SYNTHETIC_ONLY_NO_ECONOMICS'}}
def main():
 os.umask(0o077);p=R/'synthetic-usdm.sqlite'
 assert not p.exists()
 J.init(p,SCOPE,20);c=Stub();count=0
 def check(b):
  nonlocal count
  assert b;count+=1
 def writer():return J.Writer(p,time.monotonic_ns(),time.time_ns(),time.time_ns())
 def recv(w,n,**kw):return observe(w,kw.pop('source',SOURCE),make(n,**kw),time.time_ns(),time.monotonic_ns(),c)
 with writer() as w:
  try:recv(w,0,source=P.URL)
  except ValueError as e:check(str(e)=='USDM_SYNTH_SOURCE_IDENTITY' and c.calls==0)
  else:raise AssertionError('WRONG_ROUTE_ACCEPTED')
  check(recv(w,0,closed=False)['status']=='UNCLOSED_NOT_STORED' and c.calls==0)
  check(recv(w,0)['status']=='COMMITTED_SHARED_OBSERVATION_AND_CONSUMER' and c.calls==1)
  check(recv(w,0,event_shift=1)['status']=='REPLAY_NO_RECOMPUTE' and c.calls==1)
  check(recv(w,2)['segment_started'] and c.calls==2)
  check(recv(w,2,changed=True)['status']=='HOLD_SOURCE_LABEL_CONFLICT' and c.calls==2)
 with writer() as w:
  check(recv(w,2)['status']=='REPLAY_NO_RECOMPUTE' and c.calls==2)
  check(recv(w,3)['segment_started'] and c.calls==3)
  check(recv(w,4,bad_symbol=True)['status']=='HOLD_SOURCE_CONTRACT' and c.calls==3)
 with J.opened(p,'ro') as db:
  check(db.execute('SELECT scope,source FROM meta').fetchone()==(SCOPE,SOURCE))
  check(db.execute('SELECT COUNT(*) FROM observations').fetchone()==(3,))
  check(all(w>r for r,w in db.execute('SELECT received_mono,witness_mono FROM observations')))
  check(db.execute('SELECT COUNT(DISTINCT segment) FROM observations').fetchone()==(3,))
  check(db.execute('PRAGMA quick_check').fetchall()==[('ok',)])
 status=J.status(p)
 check(status['closed_unique_records']==status['committed_consumer_receipts']==status['persisted_commit_witnesses']==3)
 check(status['quality_counts']['duplicate']==2 and status['quality_counts']['gap']==1 and status['quality_counts']['conflict']==1 and status['quality_counts']['invalid']==1)
 out={'status':'PASS_SYNTHETIC_USDM_REUSE_ONLY','checks':count,'journal_sha256':JHASH,'parser_sha256':PHASH,'source':SOURCE,'scope':SCOPE,'technical_status':status,'qualification':'NOT_EVALUATED','source_transport_schema':'UNKNOWN_LIVE','absolute_clock':'HOLD','funding_execution_economics':'NOT_RUN','actual_market_requests':0,'real_orders':0}
 with (R/'technical-receipt.json').open('x') as f:json.dump(out,f,indent=2,sort_keys=True);f.write('\n')
 print(json.dumps(out,sort_keys=True))
if __name__=='__main__':main()


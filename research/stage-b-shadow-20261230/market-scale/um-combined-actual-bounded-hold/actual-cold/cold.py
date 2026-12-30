import pathlib,json,sqlite3,stat,os,fcntl,hashlib,collections
from contextlib import ExitStack
P=pathlib.Path('/home/northstarlab/df-fr-market-scale-um-combined-bounded-20261230-private');D=pathlib.Path(__file__).resolve().parent;n=0
def ck(v):
 global n
 assert v
 n+=1
ck(hashlib.sha256((P/'bounded.py').read_bytes()).hexdigest()=='0794e0bf27de03a28a4105cbb76bfbb7bda2059006424bac1400c757dba28715')
r=json.loads((P/'technical.json').read_text());sup=json.loads((P/'supervisor-technical.json').read_text())
ck(r=={'actual_lane_receipt_count':10,'attempts':1,'closed_unique':30,'data_hashes_output':0,'durable_witnesses':30,'economic_evaluations':0,'handshake_101':1,'local_held_lanes':0,'market_values_output':0,'real_orders':0,'received_frames':954,'selected':10,'status':'HOLD_BOUNDED_SOURCE_OR_DURABILITY'})
ck(sup['status']=='HOLD_UM_BOUNDED_SUPERVISOR' and sup['child_status']==r['status'] and sup['exit_code']==78 and sup['attempt_marker'] is True and sup['process_ended'] is True and sup['technical_exists'] is True)
for k,v in r.items():
 if k!='status':ck(sup[k]==v)
ck(json.loads((P/'run-attempt.json').read_text())=={'requests_reserved':1,'retries':0,'scope':'ONE_UM_COMBINED_BOUNDED_SOURCE_ONLY'})
logs=[json.loads(x) for x in (P/'transport-failures-technical.jsonl').read_text().splitlines()]
ck(logs==[{'category':'TRANSPORT_TIMEOUT','close_kind':'NONE','exception_class':'WebSocketTimeoutException','schema':'df-fr/safe-transport-failure/v1'}])
cfg=json.loads((P.parent/'df-fr-market-scale-um-directory-r2-20261230-private/batch-prelock.private.json').read_text());symbols=cfg['symbols'];ck(len(symbols)==len(set(symbols))==10)
url='wss://fstream.binance.com/market/stream?streams='+'/'.join(q.lower()+'@kline_1m' for q in symbols)
files=sorted(P.glob('lane-*/live.sqlite'));ck(len(files)==10)
states=collections.Counter();segments=collections.Counter();closed=wit=rcount=0
for i,(q,f) in enumerate(zip(symbols,files)):
 ck(f.parent.name==f'lane-{i:03d}' and not f.is_symlink() and stat.S_IMODE(f.stat().st_mode)==0o600)
 db=sqlite3.connect(f.as_uri()+'?mode=ro',uri=True)
 try:
  one=lambda sql,args=():db.execute(sql,args).fetchone()
  ck(one('PRAGMA integrity_check')==('ok',) and not db.execute('PRAGMA foreign_key_check').fetchall())
  ck(one('SELECT COUNT(*) FROM meta WHERE scope=? AND source=?',('ARRIVAL_REFERENCE_LOCAL_SOURCE_ONLY',url+'#lane='+q))==(1,))
  ses=db.execute('SELECT state,COUNT(*) FROM sessions GROUP BY state').fetchall();ck(sum(x[1] for x in ses)==1 and one('SELECT COUNT(*) FROM sessions WHERE generation=1')==(1,))
  for k,v in ses:states[k]+=v
  se=db.execute('SELECT state,COUNT(*) FROM segments GROUP BY state').fetchall();ck(sum(x[1] for x in se)==1 and one('SELECT COUNT(*) FROM segments WHERE generation=1 AND last_index=3')==(1,))
  for k,v in se:segments[k]+=v
  a,b=one('SELECT COUNT(*),COUNT(witness_mono) FROM observations');ck(a==b==3)
  ck(one('SELECT COUNT(*) FROM observations WHERE generation!=1 OR witness_mono IS NULL OR witness_mono<=received_mono')==(0,))
  ck(one('SELECT COUNT(*) FROM observations a JOIN observations b ON a.segment=b.segment AND b.record_index=a.record_index+1 WHERE a.witness_mono>=b.received_mono')==(0,))
  ck(one("SELECT COUNT(*) FROM observations WHERE json_extract(CAST(receipt AS TEXT),'$.scope')='USDM_SOURCE_ONLY_NO_ECONOMICS'")==(a,))
  closed+=a;wit+=b;rcount+=a
 finally:db.close()
ck(closed==wit==rcount==30 and states.get('ACTIVE',0)==segments.get('ACTIVE',0)==0)
root=pathlib.Path.home()/'df-fr-shared-arrival-journal-20261229-private/spot-parameterized-r1/source-fences'
with ExitStack() as stack:
 for q in symbols:
  fd=os.open(root/(q+'.lock'),os.O_RDWR|os.O_NOFOLLOW);stack.callback(os.close,fd)
  st=os.fstat(fd);ck(stat.S_ISREG(st.st_mode) and stat.S_IMODE(st.st_mode)==0o600)
  fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
# Timeout is the recorded proximal cause; transport log omits timing/remote
# attribution. Interrupted sessions distinguish propagated timeout from normal close.
out={'status':'HOLD_UM_ACTUAL_PARTIAL_SOURCE_COLD_VERIFIED','checks':n,'source_lanes':10,'closed_records':closed,'witnesses':wit,'source_only_reference_receipt_count':rcount,'session_states':dict(states),'segment_states':dict(segments),'all_fences_released':True,'transport_failure_category':'TRANSPORT_TIMEOUT','exception_class':'WebSocketTimeoutException','predeadline_timeout_consistent_with_interrupted':states.get('INTERRUPTED',0)==10,'network_underlying_cause':'UNKNOWN_NO_REMOTE_CAUSE_EVIDENCE','network_requests_this_check':0,'raw_values_output':0,'data_hashes_output':0,'economic_values_output':0,'real_orders':0,'continued_operation':False}
print(json.dumps(out,sort_keys=True))
with (D/'actual-cold-technical.json').open('x') as f:json.dump(out,f,sort_keys=True);f.flush();os.fsync(f.fileno())


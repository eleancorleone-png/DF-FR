import pathlib,sqlite3,stat,json,os,fcntl,hashlib
from contextlib import ExitStack
P=pathlib.Path('/home/northstarlab/df-fr-market-scale-combined-spot-r1-20261230-private');D=pathlib.Path(__file__).resolve().parent
n=0
def ck(v):
 global n
 assert v
 n+=1
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
ck(sha(P/'combined.py')=='8d365ed7f594aedce0636c8245f58c71ac141286918dfb9365bd3ce84aa02f89')
r=json.loads((P/'run-technical.json').read_text());sup=json.loads((P/'run-supervisor-technical.json').read_text());att=json.loads((P/'run-attempt.json').read_text())
ck(r=={'actual_lane_receipt_count':30,'attempts':1,'closed_unique':240,'data_hashes_output':0,'durable_witnesses':240,'economic_values_output':0,'handshake_101':1,'local_held_lanes':0,'raw_market_values_output':0,'real_orders':0,'received_frames':934,'selected':30,'status':'PASS_BOUNDED_BATCH_SOURCE_REFERENCE_ONLY'})
ck(sup['status']=='PASS_COMBINED_30_BOUNDED_SUPERVISOR' and sup['exit_code']==0 and sup['process_ended'] is True and sup['attempt_marker'] is True and sup['technical_exists'] is True and sup['child_status']==r['status'])
for k in r:
 if k!='status':ck(sup[k]==r[k])
ck(att=={'requests_reserved':1,'retries':0,'scope':'ONE_COMBINED_SPOT_SOURCE_BOUNDED'})
cfg=json.loads((P/'batch-prelock.private.json').read_text());symbols=cfg['symbols'];ck(len(symbols)==len(set(symbols))==30)
files=sorted(P.glob('lane-*/live.sqlite'));ck(len(files)==30)
url='wss://data-stream.binance.vision:443/stream?streams='+'/'.join(q.lower()+'@kline_1m' for q in symbols)
closed=wit=intervals=updates=decisions=0
for i,(f,q) in enumerate(zip(files,symbols)):
 ck(f.parent.name==f'lane-{i:03d}' and not f.is_symlink() and stat.S_IMODE(f.stat().st_mode)==0o600)
 with sqlite3.connect(f.as_uri()+'?mode=ro',uri=True) as db:
  one=lambda sql,args=():db.execute(sql,args).fetchone()
  ck(one('PRAGMA integrity_check')==('ok',) and not db.execute('PRAGMA foreign_key_check').fetchall())
  ck(one('PRAGMA application_id')==(0x4446524a,) and one('PRAGMA user_version')==(1,))
  ck(one('SELECT COUNT(*) FROM meta WHERE source=? AND scope=?',(url+'#lane='+q,'ARRIVAL_REFERENCE_LOCAL_SOURCE_ONLY'))==(1,))
  ck(one("SELECT COUNT(*) FROM sessions WHERE state='CLOSED'")==(1,) and one("SELECT COUNT(*) FROM sessions")==(1,))
  ck(one("SELECT COUNT(*) FROM segments WHERE state='CLOSED'")==(1,) and one("SELECT COUNT(*) FROM segments")==(1,))
  a,b=one('SELECT COUNT(*),COUNT(witness_mono) FROM observations');ck(a==b==8)
  ck(one('SELECT COUNT(*) FROM observations WHERE witness_mono<=received_mono OR witness_mono IS NULL')==(0,))
  ck(one('SELECT COUNT(*) FROM observations a JOIN observations b ON b.record_index=a.record_index+1 AND b.segment=a.segment WHERE a.witness_mono>=b.received_mono')==(0,))
  # Count only JSON array cardinality and decision non-null status, never extract values or IDs.
  x,y,z=one("SELECT SUM(CASE WHEN json_array_length(CAST(receipt AS TEXT),'$.reference_updates')>0 THEN 1 ELSE 0 END),SUM(json_array_length(CAST(receipt AS TEXT),'$.reference_updates')),SUM(CASE WHEN json_type(CAST(receipt AS TEXT),'$.decision')='object' THEN 1 ELSE 0 END) FROM observations")
  ck(x==1 and y==24 and z==3)
  ck(one("SELECT COUNT(*) FROM observations WHERE json_extract(CAST(receipt AS TEXT),'$.real_orders')!=0 OR json_extract(CAST(receipt AS TEXT),'$.virtual_fills')!=0")==(0,))
  closed+=a;wit+=b;intervals+=x;updates+=y;decisions+=z
 db.close()
ck(closed==wit==240 and intervals==30 and updates==720 and decisions==90)
root=pathlib.Path.home()/'df-fr-shared-arrival-journal-20261229-private/spot-parameterized-r1/source-fences'
ck(root.is_dir() and not root.is_symlink())
with ExitStack() as stack:
 for q in symbols:
  f=root/(q+'.lock');fd=os.open(f,os.O_RDWR|os.O_NOFOLLOW);stack.callback(os.close,fd)
  st=os.fstat(fd);ck(stat.S_ISREG(st.st_mode) and stat.S_IMODE(st.st_mode)==0o600)
  fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
out={'status':'PASS_ACTUAL_BOUNDED_30_COLD_TECHNICAL_ONLY','checks':n,'closed':closed,'witnesses':wit,'integrity_lanes':30,'closed_sessions':30,'active_sessions':0,'all_fences_released':True,'reference_intervals_count':intervals,'reference_updates_count':updates,'decision_receipts_count':decisions,'raw_market_values_output':0,'economic_values_output':0,'data_hashes_output':0,'market_network_requests_this_check':0,'real_orders':0,'virtual_fills':False}
print(json.dumps(out,sort_keys=True))
with (D/'actual-cold-technical.json').open('x') as f:json.dump(out,f,sort_keys=True);f.flush();os.fsync(f.fileno())


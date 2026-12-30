import json, hashlib, sqlite3, pathlib, stat, os, subprocess, sys, shutil, time, importlib.util
P=pathlib.Path('/home/northstarlab/df-fr-market-scale-native-20261230-synthetic')
D=pathlib.Path(__file__).resolve().parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
checks=0
def ck(v):
 global checks
 assert v
 checks+=1
receipt=json.loads((P/'technical-receipt.json').read_text())
ck(sha(P/'native-controls.py')=='96477ee512652bf8bfbb9192f6b3daec7db2c601556e5f2879e7701d197df340')
ck(sha(P/'technical-receipt.json')=='239a98ab8834385c6ff38d11f3552e3396e2f0e5791fe900fdff9ee7761563ef')
ck(receipt['checks']==len(set(receipt['check_ids']))==37)
for n,h in receipt['pins'].items():ck(sha(P/n)==h)
ck(stat.S_IMODE(P.stat().st_mode)==0o700)
ck(subprocess.check_output(['findmnt','-T',str(P),'-n','-o','FSTYPE']).strip()==b'ext4')
files=sorted(P.glob('*.sqlite'))
ck(len(files)==35)
batch=0
for p in files:
 ck(stat.S_IMODE(p.stat().st_mode)==0o600)
 db=sqlite3.connect(p.as_uri()+'?mode=ro',uri=True)
 def q(s):return db.execute(s).fetchall()
 ck(q('PRAGMA integrity_check')==[('ok',)])
 ck(q('PRAGMA foreign_key_check')==[])
 ck(q('PRAGMA application_id')==[(0x4446524a,)])
 ck(q('PRAGMA user_version')==[(1,)])
 ck(q('PRAGMA journal_mode')==[('delete',)])
 scope,source,cap=q('SELECT scope,source,capacity FROM meta')[0]
 ck(scope=='SYNTHETIC_CONTROL' and source.startswith('fixture:') and cap==100)
 sessions=q('SELECT generation,state FROM sessions ORDER BY generation')
 segments=q('SELECT segment,generation,state,last_index,consumer_state FROM segments ORDER BY segment')
 rows=q('SELECT generation,segment,record_index,received_mono,witness_mono,bar,envelope,receipt,open_ms,event_ms FROM observations ORDER BY seq')
 quality=dict(q('SELECT name,n FROM quality'))
 ck(not any(s[1]=='ACTIVE' for s in sessions))
 for seg,g,st,last,state in segments:
  sr=[r for r in rows if r[1]==seg]
  ck(all(r[0]==g for r in sr) and [r[2] for r in sr]==list(range(1,last+1)))
  ck(json.loads(state)=={'count':last})
  ck(all(a[4] is not None and a[4]<b[3] for a,b in zip(sr,sr[1:])))
  ck(all(a[8]+60000==b[8] for a,b in zip(sr,sr[1:])))
 for g,seg,idx,rx,w,bar,envelope,rc,op,ev in rows:
  env=json.loads(envelope); b=json.loads(bar); outer=json.loads(env['combined_wire_text'])
  ck(outer['data']['k']==b and env['payload']==outer['data'] and b['x'] is True)
  ck(source.endswith(':'+outer['data']['s']) and outer['stream']==outer['data']['s'].lower()+'@kline_1m')
  ck(json.loads(rc)=={'index':idx} and op==b['t'] and ev==outer['data']['E'])
  ck(w is None or w>rx)
 if p.name.startswith('scale-'):
  ck(len(rows)==2 and all(r[4] for r in rows) and sessions==[(1,'CLOSED')])
  ck(len(segments)==1 and segments[0][2:4]==('CLOSED',2))
  ck((p.name.startswith('scale-0-') and source.startswith('fixture:SPOT:')) or (p.name.startswith('scale-1-') and source.startswith('fixture:UM:')))
  batch+=len(rows)
 elif p.name.startswith('crash-'):
  k=int(p.stem[-1]);ck(sessions==[(1,'INTERRUPTED'),(2,'CLOSED')])
  ck(len(rows)==(1 if k==0 else 2) and sum(r[4] is not None for r in rows)==1)
  ck(rows[-1][:3][0]==2 and rows[-1][2]==1 and rows[-1][4] is not None)
  ck(k==0 or (rows[0][0]==1 and rows[0][4] is None and quality['duplicate']==1))
 elif p.stem=='lane-a':
  ck(sessions==[(1,'HOLD')] and len(rows)==2 and all(r[4] for r in rows))
  ck([s[2:4] for s in segments]==[('GAP',1),('HOLD',1)])
  ck(quality['duplicate']==1 and quality['unclosed']==1 and quality['gap']==1 and quality['invalid']==1)
 elif p.stem=='lane-b':
  ck(sessions==[(1,'CLOSED')] and len(rows)==2 and all(r[4] for r in rows))
 db.close()
ck(batch==60)
# Independent real flock on a copied synthetic lane, isolated from original.
dest=D/'cold-lock.sqlite'
assert not dest.exists()
shutil.copy2(P/'lane-b.sqlite',dest)
spec=importlib.util.spec_from_file_location('j',P/'journal_candidate.py')
J=importlib.util.module_from_spec(spec);spec.loader.exec_module(J);J.R=D
source='fixture:SPOT:FIXB'
expr="import importlib.util, pathlib, sys, time; spec=importlib.util.spec_from_file_location('j',sys.argv[1]); J=importlib.util.module_from_spec(spec);spec.loader.exec_module(J); J.R=pathlib.Path(sys.argv[2]).parent; w=J.Writer(pathlib.Path(sys.argv[2]),time.monotonic_ns(),time.time_ns(),0,source='fixture:SPOT:FIXB',validator_fn=lambda *a:None); "
expr+="\ntry:\n with w: sys.exit(99)\nexcept J.JournalError as ex: sys.exit(19 if str(ex)=='WRITER_BUSY' else 98)"
with J.Writer(dest,time.monotonic_ns(),time.time_ns(),0,source=source,validator_fn=lambda *a:None):
 r=subprocess.run([sys.executable,'-B','-c',expr,str(P/'journal_candidate.py'),str(dest)],capture_output=True,timeout=10)
 ck(r.returncode==19)
with J.Writer(dest,time.monotonic_ns(),time.time_ns(),0,source=source,validator_fn=lambda *a:None) as w:ck(w.generation==3)
out={'status':'PASS_SCOPED_NATIVE_SYNTHETIC_COLD','checks':checks,'files':len(files),'batch_witnesses':batch,'independent_flock_refusal':True,'crash_receipts':'RETAINED_DB_STATES_COLD_VERIFIED_NOT_RERUN','power_loss':'NOT_TESTED','kernel_fsync_trace':'NOT_TESTED','network_requests':0,'raw_market_values':0,'orders':0}
print(json.dumps(out,sort_keys=True))
with (D/'cold-receipt.json').open('x') as f:json.dump(out,f,sort_keys=True,indent=2);f.flush();os.fsync(f.fileno())


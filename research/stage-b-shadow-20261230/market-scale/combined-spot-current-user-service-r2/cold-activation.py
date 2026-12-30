import pathlib,subprocess,json,time,sqlite3,stat,hashlib,os
P=pathlib.Path('/home/northstarlab/df-fr-market-scale-combined-spot-service-r2-20261230-private');D=pathlib.Path(__file__).resolve().parent
def svc():
 r=subprocess.run(['systemctl','--user','show','df-fr-spot-combined-r1.service','-p','MainPID','-p','NRestarts','-p','InvocationID','-p','FragmentPath','-p','ActiveState','-p','SubState','-p','ExecMainStartTimestampMonotonic','--no-pager'],check=True,capture_output=True,text=True)
 return dict(l.split('=',1) for l in r.stdout.splitlines() if '=' in l)
def boot():return pathlib.Path('/proc/sys/kernel/random/boot_id').read_text().strip()
binding=json.loads((P/'binding.private.json').read_text());symbols=binding['symbols'];assert len(symbols)==len(set(symbols))==30 and binding['boot']==boot()
u=P/'df-fr-spot-combined-r1.service';assert hashlib.sha256(u.read_bytes()).hexdigest()=='e3b414f23bfe3e8903a4299cb2278c9795bd3ba7eca14f3181477eec7eb6ac5b'
assert hashlib.sha256((P/'persistent.py').read_bytes()).hexdigest()=='9543684f8059681914a0a7708b2e521e715f318438e88fce49e16e1edc0789d6'
act=json.loads((P/'activation-technical.json').read_text());assert act=={'active':'active','link':True,'pid_present':True,'real_orders':0,'reload':True,'restarts':0,'running':True,'start':True,'status':'PASS_CURRENT_USER_COMBINED_ACTIVATION_REQUEST_ONLY'}
start=svc()
assert pathlib.Path(start['FragmentPath']).resolve()==u.resolve()
url='wss://data-stream.binance.vision:443/stream?streams='+'/'.join(q.lower()+'@kline_1m' for q in symbols)
deadline=time.monotonic()+72
out={'status':'PENDING_FIRST_CLOSED_OBSERVATION','lanes':0,'active_lanes':0,'witnessed_lanes':0,'closed':0,'witnesses':0,'integrity_lanes':0,'invocation_unchanged':False,'same_boot':True,'new_epoch_reserved':False,'polls':0,'network_requests_this_check':0,'source_values_output':0,'economic_values_output':0,'data_hashes_output':0,'real_orders':0}
while True:
 before=svc();out['polls']+=1
 if before['ActiveState']!='active' or before['SubState']!='running':
  out['status']='HOLD_SERVICE_NOT_ACTIVE';break
 if before!=start or boot()!=binding['boot']:
  out['status']='PENDING_INVOCATION_OR_BOOT_CHANGED';break
 ep=P/'epochs'/'epoch-001';f=ep/'attempt.json'
 if f.is_file():
  assert json.loads(f.read_text())=={'epoch':1,'attempts_reserved':1,'no_retry_in_process':True}
  assert not (ep/'terminal.private.json').exists()
  out['new_epoch_reserved']=True
 lanes=active=wc=cl=wi=integ=0
 for i,q in enumerate(symbols):
  f=P/'lanes'/f'lane-{i:03d}'/'live.sqlite'
  if not f.is_file():continue
  assert not f.is_symlink() and stat.S_IMODE(f.stat().st_mode)==0o600
  lanes+=1
  db=sqlite3.connect(f.as_uri()+'?mode=ro',uri=True,timeout=3,isolation_level=None)
  try:
   db.execute('BEGIN')
   one=lambda sql,args=():db.execute(sql,args).fetchone()
   assert one('PRAGMA quick_check')==('ok',) and not db.execute('PRAGMA foreign_key_check').fetchall()
   assert one('SELECT COUNT(*) FROM meta WHERE source=? AND scope=?',(url+'#lane='+q,'ARRIVAL_REFERENCE_LOCAL_SOURCE_ONLY'))==(1,)
   integ+=1
   a=one("SELECT COUNT(*) FROM sessions WHERE generation=1 AND state='ACTIVE' AND connected_mono>=?",(int(start['ExecMainStartTimestampMonotonic'])*1000,))[0]
   active+=a
   count,wit=one('SELECT COUNT(*),COUNT(witness_mono) FROM observations')
   assert one('SELECT COUNT(*) FROM observations WHERE generation!=1 OR (witness_mono IS NOT NULL AND witness_mono<=received_mono)')==(0,)
   cl+=count;wi+=wit;wc+=int(wit>0)
  finally:db.close()
 after=svc()
 if after!=before or boot()!=binding['boot']:
  out['status']='PENDING_INVOCATION_OR_BOOT_CHANGED';break
 out.update(lanes=lanes,active_lanes=active,witnessed_lanes=wc,closed=cl,witnesses=wi,integrity_lanes=integ,invocation_unchanged=True)
 if lanes==active==integ==30 and cl==wi>0 and out['new_epoch_reserved']:
  out['status']='PASS_CURRENT_USER_FIRST_ACTUAL_WITNESSED' if wc<30 else 'PASS_CURRENT_USER_ALL_30_FIRST_WITNESSED'
  if wc==30:break
 if time.monotonic()>=deadline:break
 time.sleep(3)
print(json.dumps(out,sort_keys=True))
with (D/'activation-cold-technical.json').open('x') as f:json.dump(out,f,sort_keys=True);f.flush();os.fsync(f.fileno())


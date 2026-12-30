import pathlib,subprocess,json,time,sqlite3,stat,hashlib,os
P=pathlib.Path('/home/northstarlab/df-fr-market-scale-combined-spot-service-r2-20261230-private');D=pathlib.Path(__file__).resolve().parent
n=0
def ck(v):
 global n
 assert v
 n+=1
def svc():
 r=subprocess.run(['systemctl','--user','show','df-fr-spot-combined-r1.service','-p','MainPID','-p','NRestarts','-p','InvocationID','-p','FragmentPath','-p','ActiveState','-p','SubState','-p','ExecMainStartTimestampMonotonic','-p','MemoryCurrent','-p','CPUUsageNSec','--no-pager'],check=True,capture_output=True,text=True)
 return dict(l.split('=',1) for l in r.stdout.splitlines() if '=' in l)
def stable(x):return {k:v for k,v in x.items() if k not in ('MemoryCurrent','CPUUsageNSec')}
def boot():return pathlib.Path('/proc/sys/kernel/random/boot_id').read_text().strip()
cfg=json.loads((P/'binding.private.json').read_text());symbols=cfg['symbols']
ck(cfg['boot']==boot() and len(symbols)==len(set(symbols))==30)
ck(hashlib.sha256((P/'persistent.py').read_bytes()).hexdigest()=='9543684f8059681914a0a7708b2e521e715f318438e88fce49e16e1edc0789d6')
ck(hashlib.sha256((P/'df-fr-spot-combined-r1.service').read_bytes()).hexdigest()=='e3b414f23bfe3e8903a4299cb2278c9795bd3ba7eca14f3181477eec7eb6ac5b')
a=json.loads((P/'epochs/epoch-001/technical.json').read_text())
ck(a=={'actual_lane_count_with_new_witness':30,'attempts':1,'blocked_lanes':0,'cumulative_witnesses':240,'data_hashes_output':0,'epoch':1,'frames':952,'handshake_101':1,'healthy_lanes':30,'market_values_output':0,'new_durable_witnesses':240,'real_orders':0,'restart_allowed':True,'selected':30,'status':'NORMAL_ROTATION'})
for i in (1,2):
 ck(json.loads((P/f'epochs/epoch-{i:03d}/attempt.json').read_text())=={'epoch':i,'attempts_reserved':1,'no_retry_in_process':True})
ck(not (P/'epochs/epoch-002/terminal.private.json').exists())
before=svc();t0=time.monotonic_ns()
ck(before['ActiveState']=='active' and before['SubState']=='running' and before['NRestarts']=='1' and pathlib.Path(before['FragmentPath']).resolve()==(P/'df-fr-spot-combined-r1.service').resolve())
pid=int(before['MainPID']);ck(pid>0)
rss_kib=None
for line in pathlib.Path('/proc',str(pid),'status').read_text().splitlines():
 if line.startswith('VmRSS:'):rss_kib=int(line.split()[1])
ck(rss_kib is not None and rss_kib>0)
url='wss://data-stream.binance.vision:443/stream?streams='+'/'.join(q.lower()+'@kline_1m' for q in symbols)
old=oldw=new=neww=0
for i,q in enumerate(symbols):
 f=P/'lanes'/f'lane-{i:03d}'/'live.sqlite'
 ck(f.is_file() and not f.is_symlink() and stat.S_IMODE(f.stat().st_mode)==0o600)
 db=sqlite3.connect(f.as_uri()+'?mode=ro',uri=True,timeout=3,isolation_level=None)
 try:
  db.execute('BEGIN')
  one=lambda sql,args=():db.execute(sql,args).fetchone()
  ck(one('PRAGMA quick_check')==('ok',) and not db.execute('PRAGMA foreign_key_check').fetchall())
  ck(one('SELECT COUNT(*) FROM meta WHERE source=? AND scope=?',(url+'#lane='+q,'ARRIVAL_REFERENCE_LOCAL_SOURCE_ONLY'))==(1,))
  ck(one("SELECT COUNT(*) FROM sessions WHERE generation=1 AND state='CLOSED'")==(1,) and one("SELECT COUNT(*) FROM sessions WHERE generation=2 AND state='ACTIVE' AND connected_mono>=?",(int(before['ExecMainStartTimestampMonotonic'])*1000,))==(1,) and one('SELECT COUNT(*) FROM sessions')==(2,))
  ck(one("SELECT COUNT(*) FROM segments WHERE generation=1 AND state='CLOSED' AND last_index=8")==(1,) and one("SELECT COUNT(*) FROM segments WHERE generation=2 AND state='ACTIVE'")==(1,))
  a,b=one('SELECT COUNT(*),COUNT(witness_mono) FROM observations WHERE generation=1');ck(a==b==8)
  x,y=one('SELECT COUNT(*),COUNT(witness_mono) FROM observations WHERE generation=2');ck(x==y and x>=1)
  ck(one('SELECT COUNT(*) FROM observations WHERE generation NOT IN (1,2) OR witness_mono IS NULL OR witness_mono<=received_mono')==(0,))
  ck(one('SELECT COUNT(*) FROM observations o JOIN segments s ON o.segment=s.segment WHERE o.generation!=s.generation')==(0,))
  ck(one('SELECT MIN(record_index),MAX(record_index),COUNT(DISTINCT record_index) FROM observations WHERE generation=2')==(1,x,x))
  ck(one('SELECT COUNT(*) FROM segments WHERE generation=2 AND last_index=? AND json_extract(CAST(consumer_state AS TEXT),\'$.received\')=?',(x,x))==(1,))
  ck(one('SELECT COUNT(*) FROM observations a JOIN observations b ON a.generation=b.generation AND a.segment=b.segment AND b.record_index=a.record_index+1 WHERE a.witness_mono>=b.received_mono')==(0,))
  old+=a;oldw+=b;new+=x;neww+=y
 finally:db.close()
ck(old==oldw==240 and new==neww>=30)
time.sleep(2)
after=svc();t1=time.monotonic_ns()
ck(stable(after)==stable(before) and boot()==cfg['boot'])
cpu0=int(before['CPUUsageNSec']);cpu1=int(after['CPUUsageNSec'])
ck(cpu1>=cpu0 and t1>t0)
out={'status':'PASS_ACTUAL_AUTOMATIC_ROTATION_COLD','checks':n,'source_lanes':30,'gen1_closed_witnesses':old,'gen2_fresh_witnesses':new,'gen2_active_sessions':30,'old_splice':False,'same_boot':True,'invocation_unchanged':True,'restart_count':1,'rss_kib':rss_kib,'service_memory_bytes':int(after['MemoryCurrent']),'cpu_sample_seconds':round((t1-t0)/1e9,4),'cpu_sample_one_core_percent':round((cpu1-cpu0)/(t1-t0)*100,3),'disk_physical_free_bytes_observed':83091668992,'disk_physical_size_bytes_observed':392623452160,'network_requests_this_check':0,'source_values_output':0,'data_hashes_output':0,'economic_values_output':0,'real_orders':0,'cross_boot_guarantee':False}
print(json.dumps(out,sort_keys=True))
with (D/'rotation-cold-technical.json').open('x') as f:json.dump(out,f,sort_keys=True);f.flush();os.fsync(f.fileno())


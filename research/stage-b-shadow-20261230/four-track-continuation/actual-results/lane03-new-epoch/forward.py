"""Read-only source binding and truly later independent decision commits."""
import json,os,sqlite3,time,stat,hashlib,subprocess,sys,signal,importlib.metadata
from pathlib import Path
import consumer as C
R=Path(__file__).resolve().parent
BASE=Path.home()/'df-fr-shared-arrival-journal-20261229-private'
LANE=BASE/'spot-metadata-refresh-lane-r1/lane-03';SERVICE='df-fr-spot-metadata-lane03.service'
SOURCE_CODE=BASE/'spot-metadata-refresh-lane-r1/service.py'
SOURCE_PIN='a146ba7990b598aaa84e70df67a3a7a6ad1ba7ea4d0c832572bbf29afdf36bc6'
UNIT=Path.home()/'.config/systemd/user/df-fr-spot-metadata-lane03.service'
UNIT_PIN='873224fd90e3081127da72b43c832af5b65bf4ccc6aaf346c340ea247f0cd792'
def need(v,m):
 if not v:raise ValueError(m)
def read(p):
 need(p.is_file() and not p.is_symlink() and stat.S_IMODE(p.stat().st_mode)==0o600,'PRIVATE')
 return json.loads(p.read_bytes())
def store(root,name,x):
 p=root/name
 with p.open('x') as f:json.dump(x,f,sort_keys=True,allow_nan=False);f.flush();os.fsync(f.fileno())
 fd=os.open(root,os.O_DIRECTORY)
 try:os.fsync(fd)
 finally:os.close(fd)
 need(read(p)==x,'READBACK')
def service_witness():
 raw=subprocess.check_output(['systemctl','--user','show',SERVICE,'-p','ActiveState','-p','SubState','-p','MainPID','-p','InvocationID','-p','ExecMainStartTimestampMonotonic','-p','FragmentPath'],text=True,timeout=3)
 q=dict(x.split('=',1) for x in raw.splitlines());boot=Path('/proc/sys/kernel/random/boot_id').read_text().strip()
 pid=int(q['MainPID']);start=int(q['ExecMainStartTimestampMonotonic'])*1000
 need(boot and q['ActiveState']=='active' and q['SubState']=='running' and pid>0 and Path('/proc',q['MainPID']).exists(),'SOURCE_NOT_ACTIVE')
 need(Path(q['FragmentPath']).resolve()==UNIT.resolve() and C.h(Path(q['FragmentPath']))==UNIT_PIN and q['InvocationID'] and q['InvocationID']!='0'*32 and start>0,'SOURCE_SERVICE_IDENTITY')
 return {'boot':boot,'pid':pid,'invocation':q['InvocationID'],'start_mono_ns':start,'fragment':str(Path(q['FragmentPath']).resolve())}
def source_unheld(lane=LANE):
 p=lane/'permanent-hold.json';need(not p.exists() and not p.is_symlink(),'SOURCE_HOLD')
def guard(epoch,deadline,now=time.monotonic_ns,observe=service_witness,unheld=source_unheld):
 need(now()<deadline,'EXPIRED')
 unheld();need(observe()==epoch,'SOURCE_PROCESS_CHANGED')
 need(now()<deadline,'EXPIRED')
def preflight():
 env=Path.home()/'df-fr-mature-daily-prototypes-20261229-private/venv'
 need(Path(sys.executable)==env/'bin/python' and Path(sys.prefix)==env,'INTERPRETER')
 need(importlib.metadata.version('df-fr-runtime')=='0.5.14.post3+ura170.1.ebr05.faber1.ket01.sourcebound2.pair1.readside1.cultivation1.declared1.ura220.ura234.wide1.readside1.dailyproto1' and importlib.metadata.version('deap')=='1.4.3' and importlib.metadata.version('numpy')=='2.3.5','ENV_VERSION')
 need(len(C.candidates())==16 and callable(C.kernel().step) and callable(C.advance),'DEPENDENCIES')
def validate_source_contract(b,p,a,prior_identity,code_hash=SOURCE_PIN):
 need(p['private_config']==b and p['author_code_sha256']==code_hash,'SOURCE_BINDING_PIN')
 need(a=={'status':'OWNER_AUTHORIZED_SINGLE_EXACT_METADATA_SPOT_REFERENCE_SOURCE_ONLY','lane':'lane-03','service_code_sha256':code_hash},'SOURCE_AUTH')
 i=b['identity'];need(i['venue']=='BINANCE' and i['product']=='SPOT' and i['base_asset'] not in ('BTC','ETH','SOL') and i['quote_asset']==i['settle_asset']=='USDT' and i['symbol']==i['base_asset']+'USDT' and b['interval_seconds']==60 and b['source']=='wss://data-stream.binance.vision:443/ws/'+i['symbol'].lower()+'@kline_1m','SOURCE_DOMAIN')
 need(prior_identity['product']=='SPOT' and i['base_asset']!=prior_identity['base_asset'] and i['symbol']!=prior_identity['symbol'],'DISTINCT_MARKET_DOMAIN')
 need(b['status_freshness']=='EXACT_METADATA_LOCAL_MONOTONIC_ONLY' and b['rank']==b['quote_turnover']=='UNKNOWN' and b['fees']==['0','1/400'] and b['formal_qualification']=='NOT_EVALUATED','SOURCE_SCOPE')
 need(b['candidate_ids']==sorted(r['native_candidate_id'] for r in json.loads(C.S.read_bytes())['rows']) and len(b['candidate_ids'])==12,'BASELINE_SOURCE_CONTRACT')
 return b
def source_binding():
 need(C.h(SOURCE_CODE)==SOURCE_PIN and C.h(UNIT)==UNIT_PIN,'SOURCE_CODE')
 need(C.h(BASE/'journal.py')=='0480500ca1190c976b0e72642b1afaf8bca41170059ba1e9d91793211d2465bc','JOURNAL_CODE')
 b=read(LANE/'binding.private.json');p=read(LANE/'prelock.private.json');a=read(LANE/'start-authorized.json')
 need(set(p)=={'private_config','private_input_pins','author_code_sha256','source_code_pins'},'SOURCE_PRELOCK_SCHEMA')
 meta=Path.home()/'df-fr-spot-metadata-refresh-20261230-private'
 expected={str(meta/x) for x in ('receipt.private.json','metadata.private.json','prelock.private.json','attempt-reservation.json')}
 need(set(p['private_input_pins'])==expected and all(C.h(Path(k))==v for k,v in p['private_input_pins'].items()),'SOURCE_PRIVATE_PINS')
 expected_code={str(BASE/'spot-expansion-r2/service.py'):'1bce307c02b544d48c60e63e05b377a17c14692e23443f28cfa76fb9a483dc78',str(meta/'refresh.py'):'83e8a97365dae688804793e52cb80c06025d7fbbe45858742bcdaa8d1efe16fa',str(meta/'actual-technical.json'):'ed243f3b5017c323f6a0191035ced7a2045b26d2f751b6c79967156c29f119cd'}
 need(p['source_code_pins']==expected_code and all(C.h(Path(k))==v for k,v in expected_code.items()),'SOURCE_CODE_PINS')
 prior=read(BASE/'spot-expansion-r2/lane-02/binding.private.json')['identity']
 return validate_source_contract(b,p,a,prior)
def check_row(row,b,g,s,local_index):
 seq,o,e,gn,sg,j,m,br,er,rr,w=row;k=json.loads(br);env=json.loads(er);receipt=json.loads(rr);wire=json.loads(env['wire_text'])
 need(gn==g and sg==s and type(w)is int and w>m>0,'SOURCE_WITNESS')
 need(wire==env['payload'] and wire['k']==k and k['x'] is True and k['i']=='1m' and k['s']==b['identity']['symbol'] and k['t']==o and k['T']==o+59999 and e==wire['E']>=k['T'] and env['received_mono_ns']==m,'SOURCE_ROW')
 need(receipt['record_index']==j and receipt['real_orders']==0 and receipt['virtual_fills'] is False and receipt['decision_eligible'] is False,'OLD_RECEIPT_SCOPE')
 ev={'session_id':f'GEN-{g}-SEG-{s}','record_index':local_index,'received_mono_ns':m,'open_ms':o,'event_ms':e,'open':k['o'],'close':k['c']}
 C.normalize(ev)
 return {'event':ev,'source_index':j,'seq':seq,'witness':w}
def snapshots(dbpath,b,service,start=None,cut=None):
 cut=time.monotonic_ns() if cut is None else cut
 need(dbpath.is_file() and not dbpath.is_symlink() and stat.S_IMODE(dbpath.stat().st_mode)==0o600,'SOURCE_DB')
 with sqlite3.connect(dbpath.resolve().as_uri()+'?mode=ro',uri=True,timeout=3) as db:
  db.execute('PRAGMA query_only=ON');db.execute('BEGIN')
  need(db.execute('PRAGMA application_id').fetchone()==(0x4446524a,) and db.execute('SELECT scope,source FROM meta WHERE singleton=1').fetchone()==(b['scope'],b['source']),'SOURCE_DB_ID')
  need(db.execute('PRAGMA user_version').fetchone()==(1,),'SOURCE_SCHEMA')
  need(not db.execute("SELECT 1 FROM sessions WHERE state='HOLD' LIMIT 1").fetchone() and not db.execute("SELECT 1 FROM segments WHERE state='HOLD' LIMIT 1").fetchone(),'HISTORICAL_HOLD')
  need(db.execute("SELECT count(*) FROM sessions WHERE state='ACTIVE'").fetchone()==(1,) and db.execute("SELECT count(*) FROM segments WHERE state='ACTIVE'").fetchone()==(1,),'SOURCE_SESSION')
  g,s,state,n,cn=db.execute('SELECT s.generation,s.segment,s.state,s.last_index,t.connected_mono FROM segments s JOIN sessions t ON t.generation=s.generation ORDER BY s.segment DESC LIMIT 1').fetchone()
  need(state=='ACTIVE' and db.execute('SELECT state FROM sessions WHERE generation=?',(g,)).fetchone()==('ACTIVE',) and service['start_mono_ns']<=cn<cut,'SOURCE_SESSION')
  need(not db.execute('SELECT 1 FROM observations WHERE generation=? AND (witness_mono IS NULL OR witness_mono<=received_mono OR witness_mono>?) LIMIT 1',(g,cut)).fetchone(),'ACTIVE_GENERATION_WITNESS_HOLD')
  need(db.execute('SELECT count(*),min(record_index),max(record_index) FROM observations WHERE generation=? AND segment=?',(g,s)).fetchone()==(n,1,n),'ACTIVE_SEGMENT_INCOMPLETE')
  if start is None:
   need(n>=6,'IMMATURE_6')
   lo=n-5;hi=n;offset=lo-1
  else:
   need((g,s)==(start['generation'],start['segment']),'SOURCE_SESSION_CHANGED')
   lo=start['next_source_index'];hi=lo;offset=start['offset']
   if n<lo:return None
   need(n==lo,'SOURCE_ADVANCED_BEYOND_NEXT')
  rows=db.execute('SELECT seq,open_ms,event_ms,generation,segment,record_index,received_mono,bar,envelope,receipt,witness_mono FROM observations WHERE generation=? AND segment=? AND record_index BETWEEN ? AND ? ORDER BY record_index',(g,s,lo,hi)).fetchall()
  need(len(rows)==hi-lo+1,'SOURCE_MISSING')
  need(all(type(r[-1])is int and r[-1]<=cut for r in rows),'WITNESS_CUT')
  out=[check_row(r,b,g,s,r[5]-offset) for r in rows];db.rollback()
  need(all(x['source_index']==lo+i for i,x in enumerate(out)),'SOURCE_INDEX')
  for a,z in zip(out,out[1:]):
   need(z['event']['open_ms']==a['event']['open_ms']+60000 and z['event']['received_mono_ns']>a['witness'] and z['seq']>a['seq'],'SOURCE_GAP_OR_REORDER')
  return {'generation':g,'segment':s,'offset':offset,'rows':out,'next_source_index':hi+1}
def active_segment_matches(dbpath,snap):
 # Technical final guard against segment change after the last observation.
 with sqlite3.connect(dbpath.resolve().as_uri()+'?mode=ro',uri=True,timeout=3) as db:
  db.execute('PRAGMA query_only=ON');db.execute('BEGIN')
  rows=db.execute("SELECT generation,segment FROM segments WHERE state='ACTIVE'").fetchall()
  need(rows==[(snap['generation'],snap['segment'])] and db.execute("SELECT state FROM sessions WHERE generation=?",(snap['generation'],)).fetchone()==('ACTIVE',),'FINAL_SEGMENT_CHANGED')
  db.rollback()
def warm(items):
 need(len(items)==6,'IMMATURE_6');st=None
 for i,x in enumerate(items,1):
  need(x['event']['record_index']==i,'WARMUP_INDEX');v=C.advance(st,x['event']);st=v['state']
  need(not v['receipt']['reference_updates'],'WARMUP_NO_SCORE')
  if i<6:need(v['receipt']['decision'] is None,'EARLY_DECISION')
 need(v['receipt']['decision'] is not None,'FIRST_DECISION')
 return v
def consume(st,item,prior_commit,prior_source):
 need(item['event']['received_mono_ns']>prior_commit and item['source_index']==prior_source+1,'LATE_DECISION_OR_REPEAT')
 return C.advance(st,item['event'])
def persisted(root,i,v,source,now=time.monotonic_ns,clock=time.time_ns,check=lambda:None):
 check();d=now();need(d>source['witness'],'DECISION_BEFORE_SOURCE_COMMIT')
 store(root,f'decision-{i}.private.json',{'scope':'FUTURE_ARRIVAL_REFERENCE_ONLY','record':v,'source_index':source['source_index'],'decision_mono_ns':d,'decision_wall_ns':clock()})
 check();w=now();need(w>d,'POST_FSYNC_WITNESS')
 store(root,f'commit-{i}.private.json',{'source_index':source['source_index'],'decision_commit_mono_ns':w})
 check();return w
def alarm(*_):raise TimeoutError('DEADLINE')
def actual():
 lock=read(R/'lock.json');need(read(R/'authorization.json')=={'scope':'ONE_SIXTEEN_CANDIDATE_SHARED_LANE03_FORWARD_COMPETITION','lock_sha256':C.h(R/'lock.json')},'AUTH')
 for f,h in lock['public_files'].items():need(C.h(R/f)==h,'LOCK')
 preflight()
 b=source_binding();service=service_witness();deadline=time.monotonic_ns()+960*10**9
 check=lambda:guard(service,deadline)
 store(R,'attempt-reservation.json',{'scope':'ONE_NEW_SHARED_FORWARD_COMPETITION_WINDOW','new_get':0})
 check();cut=time.monotonic_ns();snap=snapshots(LANE/'live.sqlite',b,service,cut=cut);check()
 need(snap is not None,'SOURCE_WITNESS_PENDING')
 signal.signal(signal.SIGALRM,alarm);signal.setitimer(signal.ITIMER_REAL,max(.001,(deadline-time.monotonic_ns())/1e9))
 completed=0;reason=None
 try:
  v=warm(snap['rows']);prior=snap['rows'][-1];st=v['state'];w=persisted(R,1,v,prior,check=check)
  for i in range(2,14):
   while True:
    check();cut=time.monotonic_ns();nxt=snapshots(LANE/'live.sqlite',b,service,snap,cut);check()
    if nxt is not None:break
    time.sleep(min(1,max(0,(deadline-time.monotonic_ns())/1e9)))
   item=nxt['rows'][0];v=consume(st,item,w,prior['source_index']);st=v['state']
   check();w=persisted(R,i,v,item,check=check);prior=item;snap=nxt;completed+=1
  need(st['reference_intervals']==11 and len(v['receipt']['reference_updates'])==32 and completed==12,'FIXED_COMPETITION_WINDOW')
  need(all(x['updates']==11 for z in st['book'].values() for x in z.values()),'EQUAL_BUDGET')
  check();active_segment_matches(LANE/'live.sqlite',snap);check()
  out={'status':'PASS_NEW_LANE03_SIXTEEN_FORWARD_COMPETITION_REFERENCE_ONLY','candidate_count':16,'baseline_candidates':12,'new_candidates':4,'reference_intervals':11,'reference_updates':352,'decision_commits':13,'warmup_bars':6,'subsequent_committed_bars':completed,'market_values_output':0,'signal_values_output':0,'data_hashes_output':0,'economic_values_output':0,'new_get':0,'new_ws':0,'real_orders':0,'virtual_fills':False,'absolute_clock':'HOLD','cross_boot_db_custody':'UNKNOWN_NO_PERSISTED_BOOT','formal_qualification':'NOT_EVALUATED'}
  store(R,'technical-candidate.private.json',out);check()
  store(R,'technical.json',out);check();store(R,'final-witness.json',{'status':'FINAL_GUARDED_REFERENCE_COMMIT','technical_sha256':C.h(R/'technical.json')});check();active_segment_matches(LANE/'live.sqlite',snap);check();print(json.dumps(out,sort_keys=True))
 except Exception:
  # Never accept the candidate PASS if a subsequent final guard failed.
  out={'status':'HOLD_NEW_LANE03_SIXTEEN_FORWARD_COMPETITION','subsequent_committed_bars':completed,'new_get':0,'new_ws':0,'real_orders':0,'market_values_output':0,'data_hashes_output':0}
  store(R,'terminal-hold.json',out);print(json.dumps(out,sort_keys=True))
 finally:signal.setitimer(signal.ITIMER_REAL,0)
if __name__=='__main__':
 os.umask(0o077)
 try:
  if sys.argv[1:]==['--preflight']:
   preflight();print(json.dumps({'status':'PASS_PUBLIC_IMPORT_PREFLIGHT_ONLY','source_reads':0,'network_requests':0,'reservations_created':0}))
  else:need(sys.argv[1]=='actual','MODE');actual()
 except Exception:print(json.dumps({'status':'HOLD_NO_FORWARD_WINDOW_OR_INTERRUPTED','new_get':0,'real_orders':0}));raise SystemExit(1) from None

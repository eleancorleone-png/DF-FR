"""Read-only source binding and truly later independent decision commits."""
import json,os,sqlite3,time,stat,hashlib,subprocess,sys
from pathlib import Path
import consumer as C
R=Path(__file__).resolve().parent
BASE=Path.home()/'df-fr-shared-arrival-journal-20261229-private'
LANE=BASE/'spot-expansion-r2/lane-02';SERVICE='df-fr-spot-expansion-lane02.service'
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
 def prop(k):return subprocess.check_output(['systemctl','--user','show',SERVICE,'-p',k,'--value'],text=True,timeout=5).strip()
 need(prop('ActiveState')=='active' and prop('SubState')=='running','SOURCE_NOT_ACTIVE')
 pid=int(prop('MainPID'));start=int(prop('ExecMainStartTimestampMonotonic'))*1000
 need(pid>0 and start>0,'SOURCE_PROCESS')
 return {'boot':Path('/proc/sys/kernel/random/boot_id').read_text().strip(),'pid':pid,'start_mono_ns':start}
def source_binding():
 need(C.h(BASE/'spot-expansion-r2/service.py')=='1bce307c02b544d48c60e63e05b377a17c14692e23443f28cfa76fb9a483dc78','SOURCE_CODE')
 need(C.h(BASE/'journal.py')=='0480500ca1190c976b0e72642b1afaf8bca41170059ba1e9d91793211d2465bc','JOURNAL_CODE')
 b=read(LANE/'binding.private.json');p=read(LANE/'prelock.private.json');a=read(LANE/'start-authorized.json')
 need(p['private_config']==b and p['code_sha256']==C.h(BASE/'spot-expansion-r2/service.py') and all(C.h(Path(k))==v for k,v in p['private_input_sha256'].items()),'SOURCE_BINDING_PIN')
 need(a=={'status':'OWNER_AUTHORIZED_ONE_NEW_SPOT_REFERENCE_SOURCE_ONLY','lane':'lane-02','service_code_sha256':p['code_sha256']},'SOURCE_AUTH')
 i=b['identity'];need(i['venue']=='BINANCE' and i['product']=='SPOT' and i['base_asset'] not in ('BTC','ETH','SOL') and i['quote_asset']==i['settle_asset']=='USDT' and i['symbol']==i['base_asset']+'USDT' and b['interval_seconds']==60 and b['source']=='wss://data-stream.binance.vision:443/ws/'+i['symbol'].lower()+'@kline_1m','SOURCE_DOMAIN')
 return b
def check_row(row,b,g,s,local_index):
 seq,o,e,gn,sg,j,m,br,er,rr,w=row;k=json.loads(br);env=json.loads(er);receipt=json.loads(rr);wire=json.loads(env['wire_text'])
 need(gn==g and sg==s and type(w)is int and w>m>0,'SOURCE_WITNESS')
 need(wire==env['payload'] and wire['k']==k and k['x'] is True and k['i']=='1m' and k['s']==b['identity']['symbol'] and k['t']==o and k['T']==o+59999 and e==wire['E']>=k['T'] and env['received_mono_ns']==m,'SOURCE_ROW')
 need(receipt['record_index']==j and receipt['real_orders']==0 and receipt['virtual_fills'] is False and receipt['decision_eligible'] is False,'OLD_RECEIPT_SCOPE')
 ev={'session_id':f'GEN-{g}-SEG-{s}','record_index':local_index,'received_mono_ns':m,'open_ms':o,'event_ms':e,'open':k['o'],'close':k['c']}
 C.normalize(ev)
 return {'event':ev,'source_index':j,'seq':seq,'witness':w}
def snapshots(dbpath,b,service,start=None):
 need(dbpath.is_file() and not dbpath.is_symlink() and stat.S_IMODE(dbpath.stat().st_mode)==0o600,'SOURCE_DB')
 with sqlite3.connect(dbpath.resolve().as_uri()+'?mode=ro',uri=True,timeout=3) as db:
  db.execute('PRAGMA query_only=ON');db.execute('BEGIN')
  need(db.execute('PRAGMA application_id').fetchone()==(0x4446524a,) and db.execute('SELECT scope,source FROM meta WHERE singleton=1').fetchone()==(b['scope'],b['source']),'SOURCE_DB_ID')
  g,s,state,n,cn=db.execute('SELECT s.generation,s.segment,s.state,s.last_index,t.connected_mono FROM segments s JOIN sessions t ON t.generation=s.generation ORDER BY s.segment DESC LIMIT 1').fetchone()
  need(state=='ACTIVE' and db.execute('SELECT state FROM sessions WHERE generation=?',(g,)).fetchone()==('ACTIVE',) and service['start_mono_ns']<=cn,'SOURCE_SESSION')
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
  if rows[-1][-1] is None:return None
  out=[check_row(r,b,g,s,r[5]-offset) for r in rows];db.rollback()
  need(all(x['source_index']==lo+i for i,x in enumerate(out)),'SOURCE_INDEX')
  for a,z in zip(out,out[1:]):
   need(z['event']['open_ms']==a['event']['open_ms']+60000 and z['event']['received_mono_ns']>a['witness'] and z['seq']>a['seq'],'SOURCE_GAP_OR_REORDER')
  return {'generation':g,'segment':s,'offset':offset,'rows':out,'next_source_index':hi+1}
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
def persisted(root,i,v,source,now=time.monotonic_ns,clock=time.time_ns):
 d=now();need(d>source['witness'],'DECISION_BEFORE_SOURCE_COMMIT')
 store(root,f'decision-{i}.private.json',{'scope':'FUTURE_ARRIVAL_REFERENCE_ONLY','record':v,'source_index':source['source_index'],'decision_mono_ns':d,'decision_wall_ns':clock()})
 w=now();need(w>d,'POST_FSYNC_WITNESS')
 store(root,f'commit-{i}.private.json',{'source_index':source['source_index'],'decision_commit_mono_ns':w})
 return w
def actual():
 lock=read(R/'lock.json');need(read(R/'authorization.json')=={'scope':'ONE_FOUR_CANDIDATE_SHARED_LANE02_FORWARD_REFERENCE','lock_sha256':C.h(R/'lock.json')},'AUTH')
 for f,h in lock['public_files'].items():need(C.h(R/f)==h,'LOCK')
 b=source_binding();service=service_witness()
 snap=snapshots(LANE/'live.sqlite',b,service);need(snap is not None,'SOURCE_WITNESS_PENDING')
 need(service==service_witness(),'SOURCE_PROCESS_CHANGED')
 store(R,'attempt-reservation.json',{'scope':'ONE_FORWARD_WINDOW','new_get':0})
 v=warm(snap['rows']);prior=snap['rows'][-1];st=v['state'];w=persisted(R,1,v,prior)
 deadline=time.monotonic_ns()+210*10**9;completed=0;reason=None
 try:
  for i in (2,3):
   while time.monotonic_ns()<deadline:
    need(service==service_witness(),'SOURCE_PROCESS_CHANGED')
    nxt=snapshots(LANE/'live.sqlite',b,service,snap)
    if nxt is not None:break
    time.sleep(2)
   else:raise ValueError('SOURCE_TIMEOUT')
   item=nxt['rows'][0];v=consume(st,item,w,prior['source_index']);st=v['state']
   need(service==service_witness(),'SOURCE_PROCESS_CHANGED')
   w=persisted(R,i,v,item);prior=item;snap=nxt;completed+=1
  need(st['reference_intervals']==1 and len(v['receipt']['reference_updates'])==8,'ONE_REFERENCE_INTERVAL')
 except Exception as e:reason=str(e) if type(e) is ValueError and str(e) in ('SOURCE_PROCESS_CHANGED','SOURCE_SESSION_CHANGED','SOURCE_ADVANCED_BEYOND_NEXT','SOURCE_TIMEOUT','LATE_DECISION_OR_REPEAT') else 'LOCAL_FORWARD_CONTRACT_HOLD'
 out={'status':'PASS_SHARED_FOUR_FORWARD_REFERENCE_ONLY' if completed==2 and reason is None else 'HOLD_SHARED_FOUR_FORWARD_REFERENCE','reason':reason,'candidate_count':4,'warmup_bars':6,'subsequent_committed_bars':completed,'market_values_output':0,'signal_values_output':0,'data_hashes_output':0,'economic_values_output':0,'new_get':0,'new_ws':0,'real_orders':0,'virtual_fills':False,'absolute_clock':'HOLD','formal_qualification':'NOT_EVALUATED'}
 store(R,'technical.json',out);print(json.dumps(out,sort_keys=True))
if __name__=='__main__':
 os.umask(0o077)
 try:need(sys.argv[1]=='actual','MODE');actual()
 except Exception:print(json.dumps({'status':'HOLD_NO_FORWARD_WINDOW_OR_INTERRUPTED','new_get':0,'real_orders':0}));raise SystemExit(1) from None

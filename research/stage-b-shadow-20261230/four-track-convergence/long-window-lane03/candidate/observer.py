"""Bounded read-only observer over current lane03; no new network, no source modification.
Actual activation requires independent local authorization matching all public code pins.
"""
import ast,copy,hashlib,json,os,sqlite3,stat,subprocess,sys,time,types,signal,importlib.metadata
from pathlib import Path
from decimal import Decimal,Context,localcontext,ROUND_HALF_EVEN,InvalidOperation,DivisionByZero,Overflow,Underflow,Subnormal,Clamped,FloatOperation
R=Path(__file__).resolve().parent
BR=Path('/home/northstarlab/df-fr-autonomous-minute-bridge-20261230-synthetic')
OLD=Path('/home/northstarlab/df-fr-sixteen-forward-lane03-20261230-private')
PAIR=Path('/home/northstarlab/df-fr-paired-shadow-measurement-20261230-synthetic/paired.py')
CP=Path('/home/northstarlab/df-fr-online-durable-20261230-private/checkpoint.py')
PY=CP.parent/'venv/bin/python'
MAX_REFERENCE_BARS=240
MAX_FRESH=MAX_REFERENCE_BARS-49
MAX_LATER=MAX_FRESH-1
MAX_POPULATION=16
MAX_OBSERVATION_SECONDS=MAX_FRESH*60+600
PINS={CP:'26d085eaedaa6a9202b52cd12b85eaa805d21e4c0aaf5580a387a5003c34aac5',BR/'consumer.py':'889ea600e8b8f4d4aec3c2feb574965fc4af099b23618109053632dd67ef8b6c',OLD/'forward.py':'5b065e39e8bee22b2c88cfa30c51cd418474cd454cd6dec2a3590fcf1d815c71',OLD/'consumer.py':'206af70c5016ab714f1dff9d85083be53d68c2f3afe9f051ad023ce41f1f9e8d',PAIR:'cd58b205b39c3901196ece2a2bbd51b3df68c2ad50258fef5eeea535243b4438'}
def need(v,m):
 if not v:raise ValueError(m)
def h(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def pin(p):
 need(p.is_file() and not p.is_symlink() and h(p)==PINS[p],'SOURCE_PIN')
 return p.read_text()
def once(s,a,b):
 need(s.count(a)==1,'EXACT_ANCHOR');return s.replace(a,b,1)
def build_consumer(actual=False):
 need(Path(sys.executable)==PY and importlib.metadata.version('numpy')=='2.3.5' and importlib.metadata.version('pandas')=='2.2.3','INTERPRETER_AND_LIBS')
 pin(CP);pin(PAIR);raw=pin(BR/'consumer.py')
 raw=once(raw,'MAX_BARS=88',f'MAX_BARS={MAX_REFERENCE_BARS}')
 raw=once(raw,'MAX_POP=8',f'MAX_POP={MAX_POPULATION}')
 if actual:raw=once(raw,"'evidence':'SYNTHETIC_ONLY'","'evidence':'REFERENCE_ONLY'")
 # Preserve original proven synthetic source; exact minimal safety correction
 # stops individual economic paths permanently on missing signal (no stale
 # weight/wealth continuation); missing status is not economic failure.
 raw=once(raw,"s['book'][cid]={'weights':[0.,1.],'wealth':1.}","s['book'][cid]={'weights':[0.,1.],'wealth':1.,'complete':True}")
 raw=once(raw,"for cid in pop:\n    past=","for cid in pop:\n    if not s['book'][cid].get('complete',True):continue\n    past=")
 raw=once(raw,"if target is None:\n    v=None","if target is None or not s['book'][cid].get('complete',True):\n    v=None")
 raw=once(raw,"if t is None:continue\n   s['book'][cid],q=step(s['book'][cid],t,movement);results[cid]=q","if t is None or not s['book'][cid].get('complete',True):\n    s['book'][cid]['complete']=False;results[cid]={'status':'UNKNOWN_PATH_TRUNCATED'};continue\n   s['book'][cid],q=step(s['book'][cid],t,movement);s['book'][cid]['complete']=True;results[cid]=q")
 m=types.ModuleType('pinned_minute_reference_consumer')
 exec(compile(raw,'pinned-minute-consumer','exec'),m.__dict__)
 need(Path(m.cp.__file__).resolve()==CP.resolve() and h(CP)==PINS[CP] and Path(m.paired.__file__).resolve()==PAIR.resolve() and h(PAIR)==PINS[PAIR],'IMPORTED_SOURCE_PINS')
 return m
def source_module():
 # Only the exact former read-only source/identity verifier; no old strategy,
 # external request, or bound run routine. Expand warmup from 6 to 50 and
 # preserve exact verified bar checks, supplement full OHLCV from same row.
 raw=pin(OLD/'forward.py')
 raw=once(raw,"need(n>=6,'IMMATURE_6')","need(n>=50,'IMMATURE_50')")
 raw=once(raw,"lo=n-5;hi=n;offset=lo-1","lo=n-49;hi=n;offset=lo-1")
 raw=once(raw,"return {'event':ev,'source_index':j,'seq':seq,'witness':w}","return {'event':{**ev,'high':k['h'],'low':k['l'],'base_qty':k['v'],'source':b['source']},'source_index':j,'seq':seq,'witness':w}")
 name={'need','read','store','service_witness','source_unheld','guard','validate_source_contract','source_binding','check_row','snapshots','active_segment_matches','alarm'}
 const={'BASE','LANE','SERVICE','SOURCE_CODE','SOURCE_PIN','UNIT','UNIT_PIN'}
 tree=ast.parse(raw);nodes=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in name or isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id in const for t in n.targets)]
 need({n.name for n in nodes if isinstance(n,ast.FunctionDef)}==name,'SOURCE_VERIFIER_FN')
 o=ast.parse(pin(OLD/'consumer.py'));c_names={'need','h','fixed_context','price','normalize'};cn=[n for n in o.body if isinstance(n,ast.FunctionDef) and n.name in c_names]
 need({n.name for n in cn}==c_names,'ORIGINAL_VALIDATE_FN')
 cx=dict(globals());exec(compile(ast.Module(body=cn,type_ignores=[]),'pinned-original-event-validation','exec'),cx)
 # original consumer.normalize requires exactly the minimal source event, called
 # before enriching fields by patched exact check_row.
 C=types.SimpleNamespace(h=cx['h'],normalize=cx['normalize'],S=Path('/home/northstarlab/df-fr-wide-shadow-seeds-20261229-private/candidate-seeds.json'))
 ctx=dict(globals());ctx['C']=C;exec(compile(ast.Module(body=nodes,type_ignores=[]),'pinned-lane03-read-only-verifier','exec'),ctx)
 return types.SimpleNamespace(**{k:ctx[k] for k in name|const})
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def obj(x):return json.loads(x)
def verify_root(path):
 st=path.lstat();need(stat.S_ISDIR(st.st_mode) and not path.is_symlink() and st.st_uid==os.getuid() and stat.S_IMODE(st.st_mode)==0o700,'PRIVATE_ROOT')
def connect(db,mode):
 need(db.is_file() and not db.is_symlink() and stat.S_IMODE(db.stat().st_mode)==0o600,'PRIVATE_DB')
 q=sqlite3.connect(db.as_uri()+'?mode='+mode,uri=True,isolation_level=None,timeout=3)
 if mode=='rw':q.execute('PRAGMA synchronous=FULL')
 else:q.execute('PRAGMA query_only=ON')
 return q
def sync_dir(path):
 fd=os.open(path,os.O_DIRECTORY|os.O_NOFOLLOW)
 try:os.fsync(fd)
 finally:os.close(fd)
def init_db(db):
 verify_root(db.parent);fd=os.open(db,os.O_CREAT|os.O_EXCL|os.O_RDWR|os.O_NOFOLLOW,0o600);os.close(fd)
 q=connect(db,'rw')
 try:
  q.execute('PRAGMA journal_mode=DELETE');q.execute('BEGIN IMMEDIATE')
  q.execute('CREATE TABLE commits(i INTEGER PRIMARY KEY, source_index INTEGER UNIQUE NOT NULL, source_receive INTEGER NOT NULL, source_witness INTEGER NOT NULL, source_seq INTEGER UNIQUE NOT NULL, state BLOB NOT NULL, receipt BLOB NOT NULL, witness INTEGER, witness_done INTEGER)')
  q.commit()
 finally:q.close()
 sync_dir(db.parent)
def previous(db):
 q=connect(db,'ro')
 try:return q.execute('SELECT i,source_index,source_receive,source_witness,source_seq,state,receipt,witness,witness_done FROM commits ORDER BY i DESC LIMIT 1').fetchone()
 finally:q.close()
def check_source_step(item,old,initial=False):
 x=item['event'];i=x['record_index'];m=x['received_mono_ns'];w=item['witness']
 need(all(type(v)is int and v>0 for v in (i,m,w,item['source_index'],item['seq'])) and m<w,'SOURCE_WITNESS')
 if initial:need(old is None,'INITIAL_ONLY');return
 need(old is not None and old[-1] is not None and old[-2] is not None and old[-2]<old[-1],'PRIOR_DECISION_WITNESS')
 need(i==old[0]+1 and item['source_index']==old[1]+1 and item['seq']>old[4] and old[-1]<m,'SOURCE_NEXT_OR_LATE_DECISION')
def persist(db,item,state,receipt,check=lambda:None):
 # fsync native SQLite FULL commit and readback before postcommit local clock;
 # commit witness itself separately durable before any subsequent source read.
 x=item['event'];i=x['record_index'];check()
 q=connect(db,'rw')
 try:
  q.execute('BEGIN IMMEDIATE');q.execute('INSERT INTO commits VALUES(?,?,?,?,?,?,?,NULL,NULL)',(i,item['source_index'],x['received_mono_ns'],item['witness'],item['seq'],canon(state),canon(receipt)));q.commit()
 finally:q.close()
 old=previous(db);need(old[:5]==(i,item['source_index'],x['received_mono_ns'],item['witness'],item['seq']) and obj(old[5])==obj(canon(state)) and obj(old[6])==obj(canon(receipt)) and old[7] is None and old[8] is None,'READBACK')
 m=time.monotonic_ns();need(m>item['witness'],'AFTER_SOURCE_WITNESS')
 check();q=connect(db,'rw')
 try:
  q.execute('BEGIN IMMEDIATE');need(q.execute('UPDATE commits SET witness=? WHERE i=? AND witness IS NULL',(m,i)).rowcount==1,'WITNESS_RECORD');q.commit()
 finally:q.close()
 need(previous(db)[-2:]==(m,None),'WITNESS_READBACK')
 # This completion sample occurs after both the decision and first witness row
 # are durably committed and read back. Its own write is only evidence storage;
 # no claim that the completion-sample record itself predates a future source event.
 done=time.monotonic_ns();need(done>m,'AFTER_WITNESS_COMMIT');check()
 q=connect(db,'rw')
 try:
  q.execute('BEGIN IMMEDIATE');need(q.execute('UPDATE commits SET witness_done=? WHERE i=? AND witness=? AND witness_done IS NULL',(done,i,m)).rowcount==1,'COMPLETION_RECORD');q.commit()
 finally:q.close()
 need(previous(db)[-2:]==(m,done),'COMPLETION_READBACK');check();return done
def prepare_preheat(snap,cut):
 need(type(cut)is int and len(snap['rows'])==50,'PREHEAT_SOURCE_COUNT')
 rows=copy.deepcopy(snap['rows'][1:]);cursor=copy.deepcopy(snap)
 cursor['offset']+=1;cursor['rows']=[]
 for i,x in enumerate(rows,1):
  need(x['witness']<=cut and x['event']['record_index']==i+1,'PREHEAT_CUT')
  x['event']['record_index']=i
 need(rows[-1]['source_index']+1==cursor['next_source_index'],'PREHEAT_CURSOR')
 return rows,cursor
def durable_preheat(run,rows,cursor,cut,epoch,store,guard):
 # Local-only source identity, sequence and time witnesses. No source prices.
 guard();need(len(rows)==49,'PREHEAT_MARKER_COUNT')
 marker={'scope':'EXPOSED_PREHEAT_ONLY_NO_DECISIONS','startup_cut':cut,'epoch':epoch,'source':rows[-1]['event']['source'],'session':rows[-1]['event']['session_id'],'cursor':{k:cursor[k] for k in ('offset','next_source_index')},'rows':[{'index':x['source_index'],'seq':x['seq'],'received':x['event']['received_mono_ns'],'witness':x['witness']} for x in rows]}
 store(run,'preheat-marker.private.json',marker);guard()
 armed=time.monotonic_ns();need(armed>cut,'PREHEAT_POSTCOMMIT_CLOCK')
 seal={'status':'PREHEAT_MARKER_DURABLE','marker_sha256':h(run/'preheat-marker.private.json'),'armed_mono_ns':armed}
 store(run,'preheat-armed.private.json',seal);guard()
 done=time.monotonic_ns();need(done>armed,'PREHEAT_ARM_DURABLE_CLOCK')
 return {'startup_cut':cut,'armed_mono_ns':armed,'durable_arm_completion_mono_ns':done,'marker_sha256':seal['marker_sha256'],'arm_sha256':h(run/'preheat-armed.private.json')}
def fresh_bootstrap(rows,item,cut):
 need(len(rows)==49 and item['event']['record_index']==50 and item['source_index']==rows[-1]['source_index']+1 and rows[-1]['seq']<item['seq'] and rows[-1]['witness']<=cut<item['event']['received_mono_ns']<item['witness'],'FRESH_FIRST_SOURCE_AFTER_PREHEAT')
 return rows+[item]
def warmup(module,items):
 need(len(items)==50,'WARMUP_50');state=None;last=None;out=None
 for i,item in enumerate(items,1):
  e=dict(item['event']);need(e['record_index']==i and item['witness']>e['received_mono_ns'],'WARMUP_SOURCE')
  if last is not None:need(last['witness']<e['received_mono_ns'] and last['source_index']+1==item['source_index'] and last['seq']<item['seq'],'WARMUP_GAP')
  e['prior_witness']=None if last is None else last['witness']
  out=module.advance(state,e);state=out['state'];last=item
  need(out['receipt']['settlement'] is None and (out['receipt']['decision'] is None)==(i<50),'WARMUP_DOES_NOT_SCORE')
 out['state']['warmup_source_bind']=[{'index':x['source_index'],'seq':x['seq'],'received':x['event']['received_mono_ns'],'witness':x['witness']} for x in items]
 return out
def advance_next(module,db,item):
 old=previous(db);check_source_step(item,old);e=dict(item['event']);e['prior_witness']=old[-1]
 return module.advance(obj(old[5]),e)
def auth():
 f=R/'authorization.json';need(f.is_file() and not f.is_symlink() and stat.S_IMODE(f.stat().st_mode)==0o600,'ACTUAL_DISABLED')
 a=json.loads(f.read_bytes())
 need(a=={'scope':'ONE_LANE03_READ_ONLY_LONG_AUTO_REFERENCE_PILOT','observer_sha256':h(Path(__file__)),'pins':{str(k):v for k,v in PINS.items()}},'ACTUAL_AUTH')
def actual():
 auth();module=build_consumer(True);source=source_module();b=source.source_binding();epoch=source.service_witness()
 deadline=time.monotonic_ns()+MAX_OBSERVATION_SECONDS*10**9;guard=lambda:source.guard(epoch,deadline)
 run=R/'native-run-private';need(not run.exists(),'NO_RETRY');run.mkdir(mode=0o700);sync_dir(R)
 db=run/'native.sqlite';init_db(db)
 signal.signal(signal.SIGALRM,source.alarm);signal.setitimer(signal.ITIMER_REAL,max(.001,(deadline-time.monotonic_ns())/1e9))
 later=0;stage='PREHEAT'
 try:
  guard();cut=time.monotonic_ns();snap=source.snapshots(source.LANE/'live.sqlite',b,epoch,cut=cut);guard()
  preheat,snap=prepare_preheat(snap,cut)
  preheat_authority=durable_preheat(run,preheat,snap,cut,epoch,source.store,guard)
  fresh_cut=preheat_authority['durable_arm_completion_mono_ns'];stage='WAIT_FIRST_FRESH'
  # Exact next live source row must actually arrive after preheat read cut.
  # Never decide on a previously exposed tail, never catch up over a gap.
  while True:
   guard();nxt=source.snapshots(source.LANE/'live.sqlite',b,epoch,snap,cut=time.monotonic_ns());guard()
   if nxt is not None:break
   time.sleep(.5)
  tail=nxt['rows'][0];bootstrap=fresh_bootstrap(preheat,tail,fresh_cut);snap=nxt
  stage='PERSIST_FIRST';started=time.monotonic_ns();need(started>tail['witness'],'WARMUP_AFTER_SOURCE_WITNESS')
  out=warmup(module,bootstrap);finished=time.monotonic_ns();need(finished>started,'COMPUTE_CLOCK')
  out['state']['preheat_authority']=copy.deepcopy(preheat_authority)
  out['receipt']['preheat_authority']=copy.deepcopy(preheat_authority)
  out['receipt']['observer_compute']={'start':started,'end':finished,'local_monotonic_only':True}
  persist(db,tail,out['state'],out['receipt'],guard)
  for _ in range(MAX_LATER):
   stage='WAIT_NEXT_FRESH'
   while True:
    guard();nxt=source.snapshots(source.LANE/'live.sqlite',b,epoch,snap,cut=time.monotonic_ns());guard()
    if nxt is not None:break
    time.sleep(.5)
   stage='PERSIST_NEXT';item=nxt['rows'][0];started=time.monotonic_ns();need(started>item['witness'],'COMPUTE_AFTER_SOURCE_WITNESS')
   out=advance_next(module,db,item);finished=time.monotonic_ns();need(finished>started,'COMPUTE_CLOCK')
   out['receipt']['observer_compute']={'start':started,'end':finished,'local_monotonic_only':True}
   persist(db,item,out['state'],out['receipt'],guard);snap=nxt;later+=1
  stage='FINAL_GUARD';guard();source.active_segment_matches(source.LANE/'live.sqlite',snap);guard()
  st=out['state'];q=module.paired.technical(st['paired']);safe={'status':'PASS_LANE03_LONG_AUTONOMOUS_REFERENCE_PILOT','warmup_rows':49,'fresh_first_rows':1,'decision_locks':later+1,'future_source_rows':later,'settled_reference_intervals':q['closed_decisions'],'paired_all_arm_prefix':q['all_arm_paired_prefix'],'paired_arm_count':q['arm_count'],'candidate_count':len(st['population']),'parent_derived':sum(x['parent'] is not None for x in st['population'].values()),'candidate_feedback':len(st['feedback']),'new_ws':0,'new_get':0,'actual_fills':0,'real_orders':0,'economic_values_output':0,'raw_market_values_output':0,'formal_qualification':'NOT_EVALUATED','absolute_clock':'HOLD','decision_state_and_witness_fsync_before_matched_next_receive':True,'completion_sample_record_timing':'NOT_CLAIMED','pending_unscored_decisions':2,'bounded_max_reference_bars':MAX_REFERENCE_BARS,'bounded_max_population':MAX_POPULATION,'max_observation_seconds':MAX_OBSERVATION_SECONDS}
  need(q['closed_decisions']==MAX_LATER-1 and later==MAX_LATER,'PILOT_OUTCOME_COUNT')
  source.store(run,'technical-candidate.json',safe);guard();source.active_segment_matches(source.LANE/'live.sqlite',snap);guard();source.store(run,'technical.json',safe);guard();source.store(run,'final-witness.json',{'status':'FINAL_GUARDED_REFERENCE_PILOT'});guard();source.active_segment_matches(source.LANE/'live.sqlite',snap);guard()
  print(json.dumps(safe,sort_keys=True))
 except Exception:
  safe={'status':'HOLD_LANE03_LONG_AUTONOMOUS_REFERENCE_PILOT_NO_RETRY','stage':stage,'future_source_rows_completed_before_hold':later,'partial_economic_path':'LOCAL_PREFIX_RETAINED_REQUIRES_COLD_REVIEW_NO_SPLICE','new_ws':0,'new_get':0,'real_orders':0,'economic_values_output':0,'raw_market_values_output':0}
  source.store(run,'terminal-hold.json',safe);print(json.dumps(safe,sort_keys=True));raise SystemExit(1) from None
 finally:signal.setitimer(signal.ITIMER_REAL,0)
if __name__=='__main__':
 os.umask(0o077)
 try:
  if sys.argv[1:]==['--preflight']:
   build_consumer(True);source_module();print(json.dumps({'status':'PASS_STATIC_SOURCE_PIN_AND_IMPORT_PREFLIGHT','source_reads':0,'new_ws':0,'new_get':0,'real_orders':0}))
  else:
   need(sys.argv[1:]==['actual'],'MODE');actual()
 except Exception:
  print('HOLD_LANE03_AUTO_PREFLIGHT_NO_SOURCE_REQUEST');raise SystemExit(1) from None

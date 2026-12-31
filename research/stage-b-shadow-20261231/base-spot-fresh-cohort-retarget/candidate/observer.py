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
MAX_PENDING_WITNESS_NS=10*10**9 # existing source SQLite waits are bounded to 5s; terminal after two such windows from source receive
PINS={CP:'26d085eaedaa6a9202b52cd12b85eaa805d21e4c0aaf5580a387a5003c34aac5',BR/'consumer.py':'889ea600e8b8f4d4aec3c2feb574965fc4af099b23618109053632dd67ef8b6c',OLD/'forward.py':'5b065e39e8bee22b2c88cfa30c51cd418474cd454cd6dec2a3590fcf1d815c71',OLD/'consumer.py':'206af70c5016ab714f1dff9d85083be53d68c2f3afe9f051ad023ce41f1f9e8d',PAIR:'cd58b205b39c3901196ece2a2bbd51b3df68c2ad50258fef5eeea535243b4438'}
BASE_SPOT=Path.home()/'df-fr-shared-arrival-journal-20261229-private'
SPOT_R2=BASE_SPOT/'spot-service-r2'
SPOT_R1=BASE_SPOT/'spot-service-r1/service.py'
SPOT_UNIT=SPOT_R2/'df-fr-spot-research.service'
SPOT_PIN='383327c789985ba56f7a1da5c858e4fadbb0e857c77ae156b460f50cfbd0b9eb'
SPOT_UNIT_PIN='6ff41cb44545f2e727d0730cb9c79df545be1d1bc65be9bbffcf39dbfd2b9d9e'
PINS.update({SPOT_R2/'service.py':SPOT_PIN,SPOT_UNIT:SPOT_UNIT_PIN,SPOT_R1:'489904fdd65f70dd4d56dc97e1741ae217a606d5ca67984d6ad628395d734c49',BASE_SPOT/'journal.py':'0480500ca1190c976b0e72642b1afaf8bca41170059ba1e9d91793211d2465bc',Path.home()/'df-fr-shared-arrival-decimal-r1-20261229-private/consumer_decimal.py':'88b22f172202031356043350cfe54424fc926652b84435523a25773744dab37a',Path.home()/'df-fr-shared-transport-r2-20261229-private/transport_r2.py':'d345c7dab19f90685f274426e3f5be8264357b13c8cfd4e375854c43c2daedc3'})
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
def pending_ticket(bad,g,s,n,lo,start,required_after,cut):
 # No read-side decision or source row conversion here. Permit only the
 # exact active-segment tail with NULL witness or ordered witness sampled after cut.
 # A newer cut and a full transaction are required; never consume this ticket.
 need(len(bad)==1,'MULTIPLE_OR_PRIOR_WITNESS_HOLD')
 seq,o,e,gn,sg,j,rx,w=bad[0]
 need(start is not None and n==lo and (gn,sg,j)==(g,s,lo) and start['rows'],'PENDING_NOT_EXACT_NEXT_TAIL')
 prior=start['rows'][-1];pv=prior['event']
 need(all(type(x)is int for x in (seq,o,e,rx,required_after,cut)) and type(prior['witness']) is int,'PENDING_CLOCK_TYPE')
 need(prior['source_index']+1==j and seq>prior['seq'] and o==pv['open_ms']+60000 and e>pv['event_ms'] and rx>prior['witness'],'PENDING_SOURCE_GAP_OR_ORDER')
 need(rx>required_after,'PENDING_LATE_DECISION')
 now=time.monotonic_ns()
 need(rx<=now and now-rx<=MAX_PENDING_WITNESS_NS,'SOURCE_WITNESS_PENDING_TIMEOUT_HOLD')
 if w is not None:
  need(type(w)is int and w>rx,'SOURCE_WITNESS_ORDER_HOLD')
  need(cut<w<=now,'SOURCE_WITNESS_AFTER_CUT_HOLD')
 ticket={'pending_witness':{'generation':g,'segment':s,'source_index':lo,'seq':seq,'received_mono_ns':rx,'open_ms':o,'event_ms':e}}
 if w is not None:ticket['observed_after_cut_witness']=w
 return ticket
def ticket_for(nxt):
 x=nxt['rows'][0]
 return {'generation':nxt['generation'],'segment':nxt['segment'],'source_index':x['source_index'],'seq':x['seq'],'received_mono_ns':x['event']['received_mono_ns'],'open_ms':x['event']['open_ms'],'event_ms':x['event']['event_ms']}
def wait_next(source,b,epoch,snap,after,guard,metrics):
 pending=None;observed_witness=None
 while True:
  guard();cut=time.monotonic_ns();nxt=source.snapshots(source.LANE/'live.sqlite',b,epoch,snap,cut=cut,required_after=after);guard()
  if nxt is None:
   need(pending is None,'PENDING_ROW_DISAPPEARED')
  elif 'pending_witness' in nxt:
   t=nxt['pending_witness']
   if pending is None:pending=t;metrics['pending_witness_rows_seen']+=1
   else:need(t==pending,'PENDING_ROW_ID_CHANGED')
   w=nxt.get('observed_after_cut_witness')
   if observed_witness is not None:need(w==observed_witness,'PENDING_WITNESS_CHANGED')
   elif w is not None:
    observed_witness=w;metrics['after_cut_rows_seen']=metrics.get('after_cut_rows_seen',0)+1
   need(0<=time.monotonic_ns()-t['received_mono_ns']<=MAX_PENDING_WITNESS_NS,'SOURCE_WITNESS_PENDING_TIMEOUT_HOLD')
   metrics['pending_witness_polls']+=1
  else:
   if pending is not None:
    need(ticket_for(nxt)==pending,'PENDING_RESOLUTION_ID_CHANGED')
    need(0<=nxt['rows'][0]['witness']-pending['received_mono_ns']<=MAX_PENDING_WITNESS_NS and time.monotonic_ns()-pending['received_mono_ns']<=MAX_PENDING_WITNESS_NS,'SOURCE_WITNESS_PENDING_TIMEOUT_HOLD')
    if observed_witness is not None:
     need(nxt['rows'][0]['witness']==observed_witness and observed_witness<=cut,'PENDING_WITNESS_CHANGED')
     metrics['after_cut_rows_resolved']=metrics.get('after_cut_rows_resolved',0)+1
    metrics['pending_witness_rows_resolved']+=1
   return nxt
  time.sleep(.5)
def causal_category(exc):
 # Fixed whitelist only; never print arbitrary strings, symbols, values or
 # traceback. Unknown is honest and remains terminal HOLD.
 if isinstance(exc,TimeoutError):return 'OBSERVATION_DEADLINE_HOLD'
 if isinstance(exc,sqlite3.Error):return 'SQLITE_IO_OR_PROTOCOL_HOLD'
 if isinstance(exc,OSError):return 'OS_IO_HOLD'
 allowed={'SOURCE_DB','SOURCE_DB_ID','SOURCE_SCHEMA','HISTORICAL_HOLD','SOURCE_SESSION','SOURCE_SESSION_CHANGED','SOURCE_ADVANCED_BEYOND_NEXT','SOURCE_CURSOR_REWOUND','ACTIVE_SEGMENT_INCOMPLETE','ACTIVE_GENERATION_WITNESS_HOLD','MULTIPLE_OR_PRIOR_WITNESS_HOLD','SOURCE_WITNESS_ORDER_HOLD','SOURCE_WITNESS_AFTER_CUT_HOLD','PENDING_NOT_EXACT_NEXT_TAIL','PENDING_CLOCK_TYPE','PENDING_SOURCE_GAP_OR_ORDER','PENDING_LATE_DECISION','SOURCE_WITNESS_PENDING_TIMEOUT_HOLD','PENDING_ROW_DISAPPEARED','PENDING_ROW_ID_CHANGED','PENDING_RESOLUTION_ID_CHANGED','PENDING_WITNESS_CHANGED','SOURCE_MISSING','WITNESS_CUT','SOURCE_ROW','SOURCE_WITNESS','SOURCE_INDEX','SOURCE_GAP_OR_REORDER','EXPIRED','SOURCE_HOLD','SOURCE_PROCESS_CHANGED','SOURCE_NOT_ACTIVE','SOURCE_SERVICE_IDENTITY','FINAL_SEGMENT_CHANGED','SOURCE_NEXT_OR_LATE_DECISION','PRIOR_DECISION_WITNESS','SEGMENT_OR_BOUND','PREHEAT_SOURCE_COUNT','PREHEAT_CUT','PREHEAT_CURSOR','FRESH_FIRST_SOURCE_AFTER_PREHEAT','PREHEAT_POSTCOMMIT_CLOCK','PREHEAT_ARM_DURABLE_CLOCK','READBACK','AFTER_SOURCE_WITNESS','WITNESS_RECORD','WITNESS_READBACK','AFTER_WITNESS_COMMIT','COMPLETION_RECORD','COMPLETION_READBACK','COMPUTE_AFTER_SOURCE_WITNESS','WARMUP_AFTER_SOURCE_WITNESS','COMPUTE_CLOCK','PILOT_OUTCOME_COUNT'}
 if isinstance(exc,ValueError) and len(exc.args)==1 and type(exc.args[0]) is str and exc.args[0] in allowed:return exc.args[0]
 return 'UNKNOWN_EXCEPTION_HOLD'
def read_private(p):
 need(p.is_file() and not p.is_symlink() and stat.S_IMODE(p.stat().st_mode)==0o600,'PRIVATE')
 return json.loads(p.read_bytes())
def source_authority(raw,a,prior,code_hash):
 import re
 const={}
 for n in ast.parse(raw).body:
  if isinstance(n,ast.Assign) and len(n.targets)==1 and isinstance(n.targets[0],ast.Name) and n.targets[0].id in ('SOURCE','SCOPE'):
   need(n.targets[0].id not in const,'SOURCE_CODE')
   const[n.targets[0].id]=ast.literal_eval(n.value)
 need(set(const)=={'SOURCE','SCOPE'},'SOURCE_CODE')
 url=const['SOURCE'];m=re.fullmatch(r'wss://data-stream\.binance\.vision:443/ws/([a-z0-9]+)usdt@kline_1m',url)
 need(m is not None and m.group(1).upper() not in ('BTC','ETH') and const['SCOPE']=='ARRIVAL_REFERENCE_LOCAL_SOURCE_ONLY','SOURCE_DOMAIN')
 expected_prior={'prior_status':'HOLD_SOURCE_FAILURE_NO_RETRY','prior_closed':37,'prior_witnesses':37,'prior_cause':'UNKNOWN','prior_process_ended':True}
 q=prior['driver'];j=q['journal']
 need(prior['status']=='HOLD_SOURCE_FAILURE_NO_RETRY' and prior['connected'] is True and prior['connection_attempts']==1 and q['status']=='HOLD_SOURCE_FAILURE_NO_RETRY' and q['failure_category']=='SOURCE_FAILURE' and q['committed_closed']==j['closed_unique_records']==j['persisted_commit_witnesses']==37 and j['active_sessions']==j['hold_segments']==j['gap_segments']==0 and j['sqlite_integrity_pass'] is True,'SOURCE_PRIOR')
 need(a=={'status':'OWNER_AUTHORIZED_'+m.group(1).upper()+'_SPOT_RECOVERY_GENERATION_R2','source':url,'service_code_sha256':code_hash,'prior':expected_prior,'new_generation':True},'SOURCE_AUTH')
 return {'scope':const['SCOPE'],'source':url,'identity':{'symbol':m.group(1).upper()+'USDT'}}
def base_source_binding():
 for p in (SPOT_R2/'service.py',SPOT_UNIT,SPOT_R1,BASE_SPOT/'journal.py',Path.home()/'df-fr-shared-arrival-decimal-r1-20261229-private/consumer_decimal.py',Path.home()/'df-fr-shared-transport-r2-20261229-private/transport_r2.py'):pin(p)
 verify_root(SPOT_R2)
 unit=Path.home()/'.config/systemd/user/df-fr-spot-research.service'
 need(unit.resolve()==SPOT_UNIT.resolve() and h(unit)==SPOT_UNIT_PIN,'SOURCE_CODE')
 return source_authority(pin(SPOT_R1),read_private(SPOT_R2/'start-authorized.json'),read_private(BASE_SPOT/'bounded-spot-r2/run-technical.json'),SPOT_PIN)
def source_module():
 # Only the exact former read-only source/identity verifier; no old strategy,
 # external request, or bound run routine. Expand warmup from 6 to 50 and
 # preserve exact verified bar checks, supplement full OHLCV from same row.
 raw=pin(OLD/'forward.py')
 raw=once(raw,"LANE=BASE/'spot-metadata-refresh-lane-r1/lane-03';SERVICE='df-fr-spot-metadata-lane03.service'","LANE=BASE/'spot-service-r2';SERVICE='df-fr-spot-research.service'")
 raw=once(raw,"SOURCE_CODE=BASE/'spot-metadata-refresh-lane-r1/service.py'","SOURCE_CODE=BASE/'spot-service-r2/service.py'")
 raw=once(raw,"SOURCE_PIN='a146ba7990b598aaa84e70df67a3a7a6ad1ba7ea4d0c832572bbf29afdf36bc6'","SOURCE_PIN=SPOT_PIN")
 raw=once(raw,"UNIT=Path.home()/'.config/systemd/user/df-fr-spot-metadata-lane03.service'","UNIT=SPOT_UNIT")
 raw=once(raw,"UNIT_PIN='873224fd90e3081127da72b43c832af5b65bf4ccc6aaf346c340ea247f0cd792'","UNIT_PIN=SPOT_UNIT_PIN")
 a=raw.index('def validate_source_contract(');z=raw.index('def check_row(',a)
 raw=raw[:a]+"def source_binding():\n return base_source_binding()\n"+raw[z:]
 # Generation receive must follow the exact current connection, not merely be ordered.
 raw=once(raw,"need(len(rows)==hi-lo+1,'SOURCE_MISSING')","need(len(rows)==hi-lo+1,'SOURCE_MISSING')\n  need(all(type(r[6]) is int and cn<r[6] for r in rows),'SOURCE_SESSION')")

 raw=once(raw,"def snapshots(dbpath,b,service,start=None,cut=None):","def snapshots(dbpath,b,service,start=None,cut=None,required_after=None):")
 raw=once(raw,"need(not db.execute('SELECT 1 FROM observations WHERE generation=? AND (witness_mono IS NULL OR witness_mono<=received_mono OR witness_mono>?) LIMIT 1',(g,cut)).fetchone(),'ACTIVE_GENERATION_WITNESS_HOLD')","bad=db.execute('SELECT seq,open_ms,event_ms,generation,segment,record_index,received_mono,witness_mono FROM observations WHERE generation=? AND (witness_mono IS NULL OR witness_mono<=received_mono OR witness_mono>?) ORDER BY seq LIMIT 2',(g,cut)).fetchall()")
 raw=once(raw,"if start is None:\n   need(n>=6,'IMMATURE_6')","if start is None:\n   need(not bad,'ACTIVE_GENERATION_WITNESS_HOLD')\n   need(n>=6,'IMMATURE_6')")
 raw=once(raw,"if n<lo:return None\n   need(n==lo,'SOURCE_ADVANCED_BEYOND_NEXT')","need(n>=lo-1,'SOURCE_CURSOR_REWOUND')\n   if n==lo-1:\n    need(not bad,'ACTIVE_GENERATION_WITNESS_HOLD');return None\n   need(n==lo,'SOURCE_ADVANCED_BEYOND_NEXT')\n   if bad:return pending_ticket(bad,g,s,n,lo,start,required_after,cut)")
 raw=once(raw,"need(n>=6,'IMMATURE_6')","need(n>=50,'IMMATURE_50')")
 raw=once(raw,"lo=n-5;hi=n;offset=lo-1","lo=n-49;hi=n;offset=lo-1")
 raw=once(raw,"return {'event':ev,'source_index':j,'seq':seq,'witness':w}","return {'event':{**ev,'high':k['h'],'low':k['l'],'base_qty':k['v'],'source':b['source']},'source_index':j,'seq':seq,'witness':w}")
 name={'need','read','store','service_witness','source_unheld','guard','source_binding','check_row','snapshots','active_segment_matches','alarm'}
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
 cursor['offset']+=1
 for i,x in enumerate(rows,1):
  need(x['witness']<=cut and x['event']['record_index']==i+1,'PREHEAT_CUT')
  x['event']['record_index']=i
 cursor['rows']=copy.deepcopy(rows[-1:]);need(rows[-1]['source_index']+1==cursor['next_source_index'],'PREHEAT_CURSOR')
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
def validate_authorization(a,epoch,b,g,s,observer_hash,pins):
 need(type(g) is int and g>0 and type(s) is int and s>0,'ACTUAL_AUTH')
 need(a=={'scope':'ONE_NEW_BASE_SPOT_READ_ONLY_LONG_AUTO_REFERENCE_FRESH_CUT_PILOT','observer_sha256':observer_hash,'pins':pins,'source_epoch':epoch,'source_scope':b['scope'],'source':b['source'],'generation':g,'segment':s},'ACTUAL_AUTH')
def auth():
 f=R/'authorization.json';need(f.is_file() and not f.is_symlink() and stat.S_IMODE(f.stat().st_mode)==0o600,'ACTUAL_DISABLED')
 a=json.loads(f.read_bytes())
 need(set(a)=={'scope','observer_sha256','pins','source_epoch','source_scope','source','generation','segment'},'ACTUAL_AUTH')
 return a
def actual():
 a=auth();module=build_consumer(True);source=source_module();b=source.source_binding();epoch=source.service_witness()
 validate_authorization(a,epoch,b,a['generation'],a['segment'],h(Path(__file__)),{str(k):v for k,v in PINS.items()})
 deadline=time.monotonic_ns()+MAX_OBSERVATION_SECONDS*10**9;guard=lambda:source.guard(epoch,deadline)
 run=R/'native-run-private';need(not run.exists(),'NO_RETRY');run.mkdir(mode=0o700);sync_dir(R)
 db=run/'native.sqlite';init_db(db)
 signal.signal(signal.SIGALRM,source.alarm);signal.setitimer(signal.ITIMER_REAL,max(.001,(deadline-time.monotonic_ns())/1e9))
 later=0;stage='PREHEAT';wait_metrics={'pending_witness_rows_seen':0,'pending_witness_rows_resolved':0,'pending_witness_polls':0}
 try:
  guard();cut=time.monotonic_ns();snap=source.snapshots(source.LANE/'live.sqlite',b,epoch,cut=cut);guard();need((snap['generation'],snap['segment'])==(a['generation'],a['segment']),'SOURCE_SESSION_CHANGED')
  preheat,snap=prepare_preheat(snap,cut)
  preheat_authority=durable_preheat(run,preheat,snap,cut,epoch,source.store,guard)
  fresh_cut=preheat_authority['durable_arm_completion_mono_ns'];stage='WAIT_FIRST_FRESH'
  # Exact next live source row must actually arrive after preheat read cut.
  # Never decide on a previously exposed tail, never catch up over a gap.
  nxt=wait_next(source,b,epoch,snap,fresh_cut,guard,wait_metrics)
  tail=nxt['rows'][0];bootstrap=fresh_bootstrap(preheat,tail,fresh_cut);snap=nxt
  stage='PERSIST_FIRST';started=time.monotonic_ns();need(started>tail['witness'],'WARMUP_AFTER_SOURCE_WITNESS')
  out=warmup(module,bootstrap);finished=time.monotonic_ns();need(finished>started,'COMPUTE_CLOCK')
  out['state']['preheat_authority']=copy.deepcopy(preheat_authority)
  out['receipt']['preheat_authority']=copy.deepcopy(preheat_authority)
  out['receipt']['observer_compute']={'start':started,'end':finished,'local_monotonic_only':True}
  persist(db,tail,out['state'],out['receipt'],guard)
  for _ in range(MAX_LATER):
   stage='WAIT_NEXT_FRESH'
   nxt=wait_next(source,b,epoch,snap,previous(db)[-1],guard,wait_metrics)
   stage='PERSIST_NEXT';item=nxt['rows'][0];started=time.monotonic_ns();need(started>item['witness'],'COMPUTE_AFTER_SOURCE_WITNESS')
   out=advance_next(module,db,item);finished=time.monotonic_ns();need(finished>started,'COMPUTE_CLOCK')
   out['receipt']['observer_compute']={'start':started,'end':finished,'local_monotonic_only':True}
   persist(db,item,out['state'],out['receipt'],guard);snap=nxt;later+=1
  stage='FINAL_GUARD';guard();source.active_segment_matches(source.LANE/'live.sqlite',snap);guard()
  st=out['state'];q=module.paired.technical(st['paired']);safe={'status':'PASS_BASE_SPOT_LONG_AUTONOMOUS_REFERENCE_PILOT','warmup_rows':49,'fresh_first_rows':1,'decision_locks':later+1,'future_source_rows':later,'settled_reference_intervals':q['closed_decisions'],'paired_all_arm_prefix':q['all_arm_paired_prefix'],'paired_arm_count':q['arm_count'],'candidate_count':len(st['population']),'parent_derived':sum(x['parent'] is not None for x in st['population'].values()),'candidate_feedback':len(st['feedback']),'new_ws':0,'new_get':0,'actual_fills':0,'real_orders':0,'economic_values_output':0,'raw_market_values_output':0,'formal_qualification':'NOT_EVALUATED','absolute_clock':'HOLD','decision_state_and_witness_fsync_before_matched_next_receive':True,'completion_sample_record_timing':'NOT_CLAIMED','pending_unscored_decisions':2,'bounded_max_reference_bars':MAX_REFERENCE_BARS,'bounded_max_population':MAX_POPULATION,'max_observation_seconds':MAX_OBSERVATION_SECONDS,'bounded_pending_witness_ns':MAX_PENDING_WITNESS_NS,'witness_wait_metrics':wait_metrics}
  need(q['closed_decisions']==MAX_LATER-1 and later==MAX_LATER,'PILOT_OUTCOME_COUNT')
  source.store(run,'technical-candidate.json',safe);guard();source.active_segment_matches(source.LANE/'live.sqlite',snap);guard();source.store(run,'technical.json',safe);guard();source.store(run,'final-witness.json',{'status':'FINAL_GUARDED_REFERENCE_PILOT'});guard();source.active_segment_matches(source.LANE/'live.sqlite',snap);guard()
  print(json.dumps(safe,sort_keys=True))
 except Exception as exc:
  safe={'status':'HOLD_BASE_SPOT_LONG_AUTONOMOUS_REFERENCE_PILOT_NO_RETRY','reason_category':causal_category(exc),'witness_wait_metrics':wait_metrics,'stage':stage,'future_source_rows_completed_before_hold':later,'partial_economic_path':'LOCAL_PREFIX_RETAINED_REQUIRES_COLD_REVIEW_NO_SPLICE','new_ws':0,'new_get':0,'real_orders':0,'economic_values_output':0,'raw_market_values_output':0}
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
  print('HOLD_BASE_SPOT_AUTO_PREFLIGHT_NO_SOURCE_REQUEST');raise SystemExit(1) from None

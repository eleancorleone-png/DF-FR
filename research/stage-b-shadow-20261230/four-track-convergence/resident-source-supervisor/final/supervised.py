"""Bounded current-user 30-lane supervised Spot source candidate.
Reuses pinned source/journal; no network at import, prepare, seal, or tests.
Each process has at most one connect and one lease renewal; independently
sealed fresh generation (no replay/splice; no cross-generation unique sum).
"""
import errno,fcntl,hashlib,importlib.util,json,logging,os,shlex,shutil,stat,subprocess,sys,time,urllib.request
from pathlib import Path
from contextlib import ExitStack,redirect_stdout,redirect_stderr
H=Path.home();R=Path(__file__).resolve().parent
F=H/'df-fr-spot-same-cohort-fresh-reconnect-r2-20261230-private'
FPIN='72e90ce85f2f3753c11fe65ac85185e199a8334f17910d49718bb49788705680'
UNIT=R/'df-fr-spot-combined-supervised.service'
MAX_ATTEMPTS=24;MAX_RENEWALS=3;MAX_CONSECUTIVE_TRANSIENT=2
COOLDOWN_SECONDS=60;MIN_D_FREE=10*1024**3;N=30
def need(x,code='GUARD'):
 if not x:raise ValueError(code)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def safe_dir(p):need(p.is_dir() and not p.is_symlink() and stat.S_IMODE(p.stat().st_mode)==0o700,'SAFE_DIR')
def read(p):
 need(p.is_file() and not p.is_symlink() and stat.S_IMODE(p.stat().st_mode)==0o600,'SAFE_RECEIPT')
 return json.loads(p.read_bytes())
def save(p,x):
 safe_dir(p.parent);raw=x if isinstance(x,bytes) else (json.dumps(x,sort_keys=True,allow_nan=False)+'\n').encode()
 fd=os.open(p,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
 with os.fdopen(fd,'wb') as f:f.write(raw);f.flush();os.fsync(f.fileno())
 fd=os.open(p.parent,os.O_DIRECTORY);os.fsync(fd);os.close(fd)
def mkdir(p):
 p.mkdir(mode=0o700);fd=os.open(p.parent,os.O_DIRECTORY);os.fsync(fd);os.close(fd)
def lock(p,stack,existing=False):
 fd=os.open(p,os.O_RDWR|os.O_NOFOLLOW|(0 if existing else os.O_CREAT),0o600)
 stack.callback(os.close,fd);z=os.fstat(fd)
 need(stat.S_ISREG(z.st_mode) and stat.S_IMODE(z.st_mode)==0o600,'LOCK')
 fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
def load(name,p,pin):
 need(p.is_file() and not p.is_symlink() and sha(p)==pin,'CODE_PIN')
 sp=importlib.util.spec_from_file_location(name,p);x=importlib.util.module_from_spec(sp);sp.loader.exec_module(x);return x
def classify_retry(connect):
 # Only explicit transport timeouts or selected typed socket failures.
 # Never HTTP (including 429/418/5xx), certificate, DNS, proxy, protocol,
 # unknown, permission or generic IO. No exception strings retained.
 if type(connect)is not dict or connect.get('http_status') is not None:return False
 c,e,num=(connect.get(k) for k in ('category','exception_class','errno'))
 return (c=='TIMEOUT' and e in ('WebSocketTimeoutException','TimeoutError') and num is None) or (c=='SOCKET_CONNECT' and e in {'ConnectionResetError','ConnectionAbortedError','ConnectionRefusedError'} and num=={'ConnectionResetError':errno.ECONNRESET,'ConnectionAbortedError':errno.ECONNABORTED,'ConnectionRefusedError':errno.ECONNREFUSED}[e])
TRANSIENT_RECEIVE={'TRANSPORT_TIMEOUT','TRANSPORT_RESET','ESTABLISHED_EOF_NO_CLOSE_FRAME'}
def receive_category(path,t):
 if not path.exists():return None
 need(path.is_file() and not path.is_symlink() and stat.S_IMODE(path.stat().st_mode)==0o600,'TRANSPORT_LOG')
 rows=path.read_text().splitlines();need(len(rows)==1,'TRANSPORT_ROWS')
 x=json.loads(rows[0])
 known={'TRANSPORT_TIMEOUT':{'TimeoutError','WebSocketTimeoutException'},'TRANSPORT_RESET':{'ConnectionResetError','BrokenPipeError'},'ESTABLISHED_EOF_NO_CLOSE_FRAME':{'WebSocketConnectionClosedException'}}
 need(type(x)is dict and set(x)=={'schema','category','exception_class','close_kind'} and x['schema']=='df-fr/safe-transport-failure/v1' and x['category'] in t.TRANSIENT and x['exception_class'] in known.get(x['category'],set()) and x['close_kind']=='NONE','TRANSPORT_NOT_TRANSIENT')
 return x['category']
def summary(tech):
 if type(tech)is not dict:return None
 return {k:tech.get(k) for k in ('status','restart_allowed','attempts','handshake_101','frames')}
def result(tech,connect,proof,receive,rc):
 if type(proof)is not dict or set(proof)!={'verified','lanes','sessions','witnesses','each_witness','blocked'} or proof.get('verified') is not True or proof.get('lanes')!=N or proof.get('blocked')!=0:return 'HOLD'
 if type(proof['sessions'])is not int or type(proof['witnesses'])is not int or proof['witnesses']<0 or type(proof['each_witness'])is not bool:return 'HOLD'
 if type(tech)is not dict or set(tech)!={'status','restart_allowed','attempts','handshake_101','frames'} or type(connect)is not dict or set(connect)!={'category','exception_class','http_status','errno'}:return 'HOLD'
 if type(tech['attempts'])is not int or type(tech['handshake_101'])is not int or type(tech['frames'])is not int or tech['frames']<0 or tech['attempts']!=1:return 'HOLD'
 good={'category':'HANDSHAKE_101','exception_class':None,'http_status':101,'errno':None}
 if tech['status']=='NORMAL_ROTATION' and tech['restart_allowed'] is True and tech['handshake_101']==1 and proof['sessions']==N and proof['witnesses']>=N and proof['each_witness'] is True and connect==good and receive in (None,'TRANSPORT_TIMEOUT') and rc==75:return 'NORMAL'
 if tech['status']=='TRANSIENT_RECEIVE' and tech['restart_allowed'] is True and tech['handshake_101']==1 and proof['sessions']==N and connect==good and receive in TRANSIENT_RECEIVE and rc==75:return 'TRANSIENT'
 if tech['status']=='HOLD_SOURCE_OR_DURABILITY' and tech['restart_allowed'] is False and tech['handshake_101']==tech['frames']==0 and proof['sessions']==proof['witnesses']==0 and proof['each_witness'] is False and classify_retry(connect) and receive is None and rc==78:return 'TRANSIENT'
 return 'HOLD'
def attempts(root,boot,mono,wall):
 names=sorted(root.glob('attempt-*'))
 need([p.name for p in names]==['attempt-%03d'%i for i in range(1,len(names)+1)],'LEDGER_SEQUENCE')
 consecutive=0;prior_end=prior_wall=None
 for i,p in enumerate(names,1):
  safe_dir(p);a=read(p/'reserved.json');z=read(p/'terminal.json')
  need(a=={'attempt':i,'scope':'ONE_FRESH_EPOCH_NO_SPLICE','one_connection':True,'boot':boot},'RESERVATION')
  need(type(z)is dict and set(z)=={'attempt','boot','outcome','ended_mono','ended_wall','gap_before_this_epoch','no_market_values_output','no_economic_values_output','real_orders','proof','connect','technical','receive_category','rc'} and z['attempt']==i and z['boot']==boot and z['outcome'] in ('NORMAL','TRANSIENT') and z['gap_before_this_epoch'] is z['no_market_values_output'] is z['no_economic_values_output'] is True and z['real_orders']==0 and type(z['ended_mono'])is int and type(z['ended_wall'])is int,'TERMINAL')
  need(0<=z['ended_mono']<=mono and 0<=z['ended_wall']<=wall and (prior_end is None or z['ended_mono']>prior_end and z['ended_wall']>=prior_wall),'CLOCK')
  prior_end=z['ended_mono'];prior_wall=z['ended_wall']
  need(result(z['technical'],z['connect'],z['proof'],z['receive_category'],z['rc'])==z['outcome'],'TERMINAL_PROOF')
  consecutive=consecutive+1 if z['outcome']=='TRANSIENT' else 0
  need(consecutive<=MAX_CONSECUTIVE_TRANSIENT,'TRANSIENT_LIMIT')
 if not names:return 1,0,0
 need(len(names)<MAX_ATTEMPTS and consecutive<MAX_CONSECUTIVE_TRANSIENT,'ATTEMPT_BUDGET')
 wait=COOLDOWN_SECONDS*max(1,2**(consecutive-1))
 # Both clocks must witness elapsed cooldown, with same boot identity.
 return len(names)+1,consecutive,max(0,wait-(mono-z['ended_mono'])/1e9,wait-(wall-z['ended_wall'])/1e9)
def reserve(root,idx,boot):
 p=root/('attempt-%03d'%idx);mkdir(p);save(p/'reserved.json',{'attempt':idx,'scope':'ONE_FRESH_EPOCH_NO_SPLICE','one_connection':True,'boot':boot});return p
def terminal(p,idx,boot,outcome,mono,wall,proof,connect,tech,receive,rc):
 z={'attempt':idx,'boot':boot,'outcome':outcome,'ended_mono':mono,'ended_wall':wall,'gap_before_this_epoch':True,'no_market_values_output':True,'no_economic_values_output':True,'real_orders':0,'proof':proof,'connect':connect,'technical':summary(tech),'receive_category':receive,'rc':rc}
 save(p/'terminal.json',z);return z
def predecessor():
 f=load('resident_pinned_reconnect',F/'reconnect.py',FPIN)
 # Load original fixed components, without renewed lease freshness being
 # a prerequisite after initial prepare. Same boot is mandatory here.
 d=load('resident_pinned_diagnostic',f.D/'diagnostic.py',f.DPIN)
 n=load('resident_pinned_renewal',d.PREV/'renewal_r2r1.py',d.PIN)
 need(sha(d.PREV/d.UNIT)==d.UNITPIN,'OLD_UNIT')
 r=n.fixed();c=r.original();mods=c.modules();p,t,s,j,b,m=mods
 old,pre=n.exact_old(r,c);need(n.old_guard(r,c,mods,old)=={'epoch_count':12,'total_witnesses':2640},'PREDECESSOR_GUARD')
 f.verify_first(d,c)
 d.environment_match();need(p.websocket.__version__=='1.9.2' and not urllib.request.getproxies(),'NETWORK_ENV')
 states=d.state();need(states['ActiveState']==states['SubState']=='failed' and states['MainPID']=='0' and states['ExecMainStatus']=='78' and states['NRestarts']=='1' and Path(states['FragmentPath']).resolve()==(d.PREV/d.UNIT).resolve(),'PREVIOUS_SERVICE_CHANGED')
 fresh=read(F/'reconnect-technical.json')
 need(fresh=={'status':'ONE_FRESH_BOUNDED_SAME_COHORT_SOURCE_ONLY','r2_exit':75,'restart':False,'directory_gets':0,'logical_connection_calls':1,'connect':{'category':'HANDSHAKE_101','exception_class':None,'http_status':101,'errno':None},'market_values_output':0,'real_orders':0},'FRESH_PREDECESSOR')
 need(read(F/'start-authorized.json')==f.expected(d,c) and read(F/'attempt.json')=={'scope':'ONE_FRESH_SAME_COHORT_RECONNECT','attempts_reserved':1,'retries':0,'directory_gets':0},'FRESH_PREDECESSOR_AUTH')
 cfg=read(d.PREV/'binding.private.json');need(cfg['boot']==c.boot()==old['boot'] and cfg['symbols']==old['symbols'] and len(cfg['symbols'])==len(set(cfg['symbols']))==N,'COHORT')
 need(cfg['metadata_private_sha256']==c.sha(d.PREV/'metadata.private.json'),'METADATA_PIN')
 transitive={str(q):v for q,v in {**p.PINS,**p.G.PINS,**p.C.PINS}.items()}
 need(old['transitive_sources']==transitive and all(Path(k).is_file() and not Path(k).is_symlink() and sha(Path(k))==v for k,v in transitive.items()),'TRANSITIVE_CODE')
 return f,d,n,r,c,mods,old,pre,cfg
def census(n,r,c,p,old,pre,cfg):
 pins=n.identity_census(r,c,p,{q[:-4] for q in cfg['symbols']})
 need(all(pins.get(k)==v for x in (old,cfg) for k,v in x['source_identity_pins_private'].items()),'CENSUS_CHANGED')
 need(set(pre['excluded'])|{q[:-4] for q in cfg['symbols']}<=c.prior_exclusion(p),'EXCLUSION')
def verify_db(j,cfg,c,p,n,dir,lock_source=False):
 j.R=dir;url=c.WS+'/'.join(q.lower()+'@kline_1m' for q in cfg['symbols']);counts=[];sessions=0;blocked=0
 for i,q in enumerate(cfg['symbols']):
  path=dir/'lanes'/('lane-%03d'%i)/'live.sqlite'
  v=j.status(path,source=url+'#lane='+q)
  need(v['sqlite_integrity_pass'] and v['active_sessions']==v['interrupted_segments']==0 and v['closed_unique_records']==v['persisted_commit_witnesses'],'JOURNAL')
  fence=path.with_suffix('.sqlite.writerlock')
  if lock_source or fence.exists() or fence.is_symlink():
   with ExitStack() as st:lock(fence,st,True)
  counts.append(v['persisted_commit_witnesses']);sessions+=v['sessions'];blocked+=v['hold_segments']
  need(v['sessions'] in (0,1),'SESSION_COUNT')
  with j.opened(path,'ro',source=url+'#lane='+q) as db:
   need(db.execute('SELECT generation,state FROM sessions').fetchall()==([(1,'CLOSED')] if v['sessions']==1 else []),'SESSION_NOT_CLOSED')
 return {'verified':True,'lanes':len(counts),'sessions':sessions,'witnesses':sum(counts),'each_witness':all(x>0 for x in counts),'blocked':blocked}
def verify_closed_predecessors(j,cfg,c,p,n,d):
 expected={'verified':True,'lanes':30,'sessions':30,'witnesses':240,'each_witness':True,'blocked':0}
 for path in (d.PREV,F):need(verify_db(j,cfg,c,p,n,path,True)==expected,'PREDECESSOR_READBACK')
 return expected
def actual_evidence(a,idx,cfg,c,p,n,j,t,authority_pin):
 # Called while all thirty exact source fences are held. The prior epoch's
 # author marker and reservation are immutable, and its native journal is
 # re-read rather than trusting a summary. Both established and empty failed
 # generations must be fully reconciled before any later network request.
 need(read(a/'start-authorized.json')=={'scope':'FRESH_AUTHORIZED_GENERATION','attempt':idx,'authority_private_sha256':authority_pin},'GENERATION_AUTH')
 e=a/'epochs'/'epoch-001';safe_dir(e)
 need(sorted(x.name for x in (a/'epochs').iterdir())==['epoch-001'] and read(e/'attempt.json')=={'epoch':1,'attempts_reserved':1,'no_retry_in_process':True},'EPOCH_RESERVATION')
 tech=read(e/'technical.json');end=read(e/'terminal.private.json')
 need(type(tech)is dict and tech.get('epoch')==1 and tech.get('selected')==N and tech.get('real_orders')==tech.get('market_values_output')==tech.get('data_hashes_output')==0,'EPOCH_TECHNICAL')
 proof=verify_db(j,cfg,c,p,n,a,tech.get('handshake_101')==1)
 if tech.get('handshake_101')==1:
  need(tech.get('cumulative_witnesses')==tech.get('new_durable_witnesses')==proof['witnesses'] and tech.get('healthy_lanes')==N and tech.get('blocked_lanes')==0,'WITNESS_RECEIPT')
  need(end=={'epoch':1,'restart':'ALLOW_CONTROLLED_75' if tech['restart_allowed'] else 'PREVENT_78','all_witnessed':True,'blocked':[],'cumulative_witnesses':proof['witnesses'],'reason':tech['status']},'EPOCH_TERMINAL')
 else:
  need(tech.get('handshake_101')==0 and tech.get('frames')==0 and end=={'epoch':1,'restart':'PREVENT_78','all_witnessed':False,'blocked':[],'cumulative_witnesses':0,'reason':tech['status']},'EMPTY_EPOCH_TERMINAL')
 receive=receive_category(e/'transport-failures-technical.jsonl',t)
 return tech,proof,receive
def verify_prior(root,cfg,c,p,n,j,t,authority_pin):
 for idx,a in enumerate(sorted(root.glob('attempt-*')),1):
  z=read(a/'terminal.json');tech,proof,receive=actual_evidence(a,idx,cfg,c,p,n,j,t,authority_pin)
  need(summary(tech)==z['technical'] and proof==z['proof'] and receive==z['receive_category'] and result(summary(tech),z['connect'],proof,receive,z['rc'])==z['outcome'],'PRIOR_ACTUAL_EVIDENCE')
def unit_guard():
 # Unit identity for the actual process, not just the previous service.
 raw=subprocess.check_output(['systemctl','--user','show',UNIT.name,'-p','FragmentPath','-p','MainPID','-p','ExecMainPID','-p','DropInPaths','-p','Environment','-p','EnvironmentFiles','-p','UnsetEnvironment','-p','Restart'],text=True,timeout=5)
 z=dict(row.split('=',1) for row in raw.splitlines())
 need(Path(z['FragmentPath']).resolve()==UNIT and z['MainPID']==z['ExecMainPID']==str(os.getpid()) and z['Restart']=='no' and not any(z.get(k,'') for k in ('DropInPaths','EnvironmentFiles','UnsetEnvironment')),'ACTUAL_UNIT')
 env=dict(row.split('=',1) for row in shlex.split(z['Environment']))
 need(env=={'PYTHONPATH':'/home/northstarlab/df-fr-binance-ws-qualification-20261229-private/venv/lib/python3.12/site-packages','PYTHONDONTWRITEBYTECODE':'1'},'UNIT_ENV')
def authority():
 return {'scope':'BOUNDED_CURRENT_USER_30_LANE_SUPERVISED_SOURCE_ONLY','source_sha256':sha(Path(__file__)),'unit_sha256':sha(UNIT),'baseline_private_sha256':sha(R/'baseline.private.json'),'max_attempts':MAX_ATTEMPTS,'max_directory_renewals':MAX_RENEWALS,'no_predecessor_data_copy':True,'no_real_orders':True}
def prepare(seal=False):
 safe_dir(R);f,d,n,r,c,mods,old,pre,cfg=predecessor();p,t,s,j,b,m=mods
 with ExitStack() as st:
  for x in (n.OLD,d.PREV,f.FIRST,F):lock(x/'service.writerlock',st,True)
  for q in cfg['symbols']:lock(p.ROOT/'source-fences'/(q+'.lock'),st,True)
  need(n.current_config(r,c,mods,old,pre)[2]==cfg,'PREPARE_RENEWAL_BINDING')
  census(n,r,c,p,old,pre,cfg)
  proof=verify_closed_predecessors(j,cfg,c,p,n,d)
  need(read(F/'epochs/epoch-001/technical.json')['status']=='NORMAL_ROTATION','R2_ROTATION')
  base={'scope':'SAME_COHORT_BOUND','boot':c.boot(),'prior_fresh_terminal_private_sha256':sha(F/'reconnect-technical.json'),'prior_config_private_sha256':sha(d.PREV/'binding.private.json'),'prior_metadata_private_sha256':sha(d.PREV/'metadata.private.json'),'source_code_sha256':sha(Path(__file__)),'unit_sha256':sha(UNIT)}
  if seal:
   need(read(R/'baseline.private.json')==base,'PREPARE_PIN')
   save(R/'authorized.json',authority())
  else:save(R/'baseline.private.json',base)
 return {'status':'PASS_LOCAL_SCOPE_CHECK_AND_SEALED' if seal else 'PASS_LOCAL_PREPARE_ONLY','source_lanes':30,'prior_witnesses':240,'network_requests':0,'actual_activation':False}
def private_raw(path):
 need(path.is_file() and not path.is_symlink() and stat.S_IMODE(path.stat().st_mode)==0o600,'CATALOG_FILE')
 return path.read_bytes()
def metadata_lease(c,n,r,m,s,p,cfg,baseline):
 # Reuse the latest verified lease or renew once, with unchanged lifecycle
 # and precision. Any incomplete/failed renewal is persistent HOLD.
 ls=sorted(R.glob('lease-*'));need([x.name for x in ls]==['lease-%03d'%i for i in range(1,len(ls)+1)],'LEASE_SEQUENCE')
 chosen=cfg;original=n.strict_rows(c,s,p,m.parse(private_raw(baseline)),cfg['symbols'])
 need(chosen['boot']==c.boot() and 0<=chosen['metadata_received_mono']<=time.monotonic_ns() and 0<=chosen['metadata_received_wall']<=time.time_ns(),'LEASE_CLOCK')
 for i,x in enumerate(ls,1):
  a=read(x/'reserved.json');z=read(x/'terminal.json')
  need(a=={'lease':i,'one_directory_get':True,'boot':c.boot()} and type(z)is dict and set(z)=={'lease','boot','result','mono','wall','metadata_private_sha256'} and z['lease']==i and z['boot']==c.boot() and z['result']=='PASS' and z['metadata_private_sha256']==hashlib.sha256(private_raw(x/'catalog.private.json')).hexdigest(),'LEASE_HOLD')
  need(type(z['mono'])is type(z['wall'])is int and chosen['metadata_received_mono']<z['mono']<=time.monotonic_ns() and chosen['metadata_received_wall']<=z['wall']<=time.time_ns(),'LEASE_CHRONOLOGY')
  need(n.strict_rows(c,s,p,m.parse(private_raw(x/'catalog.private.json')),cfg['symbols'])==original,'LEASE_CATALOG')
  chosen={**cfg,'metadata_received_mono':z['mono'],'metadata_received_wall':z['wall']}
 if r.remaining(c,chosen)>=2*(r.LIMIT+r.EPOCH_MARGIN)*10**9:return chosen
 need(len(ls)<MAX_RENEWALS,'RENEWAL_BUDGET')
 # Clock rollback does not trigger a request; stale age may.
 need(chosen['boot']==c.boot() and 0<=chosen['metadata_received_mono']<=time.monotonic_ns() and 0<=chosen['metadata_received_wall']<=time.time_ns(),'LEASE_CLOCK')
 x=R/('lease-%03d'%(len(ls)+1));mkdir(x);save(x/'reserved.json',{'lease':len(ls)+1,'one_directory_get':True,'boot':c.boot()})
 sent_mono,sent_wall=time.monotonic_ns(),time.time_ns();raw=c.fetch_once(m);mono=time.monotonic_ns();wall=time.time_ns()
 need(c.boot()==chosen['boot'] and chosen['metadata_received_wall']<=sent_wall<=wall and chosen['metadata_received_mono']<sent_mono<mono,'LEASE_CLOCK')
 rows=n.strict_rows(c,s,p,m.parse(raw),cfg['symbols'])
 need(rows==original,'COHORT_CHANGED')
 save(x/'catalog.private.json',raw);save(x/'terminal.json',{'lease':len(ls)+1,'boot':c.boot(),'result':'PASS','mono':mono,'wall':wall,'metadata_private_sha256':sha(x/'catalog.private.json')})
 return {**cfg,'metadata_received_mono':mono,'metadata_received_wall':wall}
def execute():
 safe_dir(R);need(read(R/'authorized.json')==authority(),'AUTH');unit_guard()
 f,d,n,r,c,mods,old,pre,cfg=predecessor();p,t,s,j,b,m=mods
 base=read(R/'baseline.private.json');need(base['boot']==c.boot() and base['prior_fresh_terminal_private_sha256']==sha(F/'reconnect-technical.json') and base['prior_config_private_sha256']==sha(d.PREV/'binding.private.json') and base['prior_metadata_private_sha256']==sha(d.PREV/'metadata.private.json') and base['source_code_sha256']==sha(Path(__file__)) and base['unit_sha256']==sha(UNIT),'BINDING')
 need(shutil.disk_usage('/mnt/d').free>=MIN_D_FREE,'D_CAPACITY')
 with ExitStack() as st:
  lock(R/'service.writerlock',st)
  for x in (n.OLD,d.PREV,f.FIRST,F):lock(x/'service.writerlock',st,True)
  idx,consecutive,delay=attempts(R,c.boot(),time.monotonic_ns(),time.time_ns())
  if delay:time.sleep(delay+0.05)
  need(attempts(R,c.boot(),time.monotonic_ns(),time.time_ns())[2]==0,'COOLDOWN')
  with ExitStack() as fs:
   for q in cfg['symbols']:lock(p.ROOT/'source-fences'/(q+'.lock'),fs,True)
   census(n,r,c,p,old,pre,cfg)
   verify_closed_predecessors(j,cfg,c,p,n,d)
   verify_prior(R,cfg,c,p,n,j,t,sha(R/'authorized.json'))
   cfg=metadata_lease(c,n,r,m,s,p,cfg,d.PREV/'metadata.private.json')
  a=reserve(R,idx,c.boot());r.R=a;j.R=a
  auth={'scope':'FRESH_AUTHORIZED_GENERATION','attempt':idx,'authority_private_sha256':sha(R/'authorized.json')}
  save(a/'start-authorized.json',auth)
  def config(require_bound=True):
   need(read(R/'authorized.json')==authority() and r.remaining(c,cfg)>=2*(r.LIMIT+r.EPOCH_MARGIN)*10**9,'LEASE_OR_AUTH')
   j.R=a;return c,mods,cfg
  r.config=config;r.auth=lambda unused:auth
  calls=[];original=t.connect;t.connect=f.wrap_connect(d,t,p.websocket,original,calls)
  logging.disable(logging.CRITICAL)
  try:
   with open(os.devnull,'w') as sink,redirect_stdout(sink),redirect_stderr(sink):rc=r._run_locked()
  except Exception:rc=78
  finally:t.connect=original
  tech=None;receive=None;proof={'verified':False};connect=calls[0] if len(calls)==1 else {'category':'UNKNOWN'}
  try:
   with ExitStack() as fs:
    for q in cfg['symbols']:lock(p.ROOT/'source-fences'/(q+'.lock'),fs,True)
    tech,proof,receive=actual_evidence(a,idx,cfg,c,p,n,j,t,sha(R/'authorized.json'))
  except Exception:proof={'verified':False}
  outcome=result(summary(tech),connect,proof,receive,rc)
  z=terminal(a,idx,c.boot(),outcome,time.monotonic_ns(),time.time_ns(),proof,connect,tech,receive,rc)
  restart=outcome!='HOLD' and idx<MAX_ATTEMPTS and (outcome!='TRANSIENT' or consecutive+1<MAX_CONSECUTIVE_TRANSIENT)
  print(json.dumps({'status':outcome,'attempt':idx,'restart_allowed':restart,'proof':proof,'connect':connect,'fresh_generation_no_splice':True,'real_orders':0},sort_keys=True))
  return 75 if restart else 78
if __name__=='__main__':
 os.umask(0o077);sys.dont_write_bytecode=True
 try:
  if sys.argv[1:]==['prepare']:print(json.dumps(prepare()))
  elif sys.argv[1:]==['seal']:print(json.dumps(prepare(True)))
  elif sys.argv[1:]==['run']:sys.exit(execute())
  else:raise ValueError('MODE')
 except Exception:print('HOLD_SUPERVISED_SOURCE_NO_RETRY');sys.exit(78)


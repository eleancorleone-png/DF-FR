"""One same-cohort Spot directory renewal after proven predecessor metadata stop.
New source responsibility and new DBs; no old rows copied or service changed.
"""
import os,sys,json,time,stat,fcntl,signal,subprocess,importlib.util,inspect,hashlib
from pathlib import Path
from contextlib import ExitStack
from decimal import Decimal
R=Path(__file__).resolve().parent;H=Path.home()
OLD=H/'df-fr-market-scale-combined-spot-service-r2-20261230-private'
OLD_CODE=OLD/'persistent.py';OLD_PIN='9543684f8059681914a0a7708b2e521e715f318438e88fce49e16e1edc0789d6'
OLD_UNIT=OLD/'df-fr-spot-combined-r1.service';OLD_UNIT_PIN='e3b414f23bfe3e8903a4299cb2278c9795bd3ba7eca14f3181477eec7eb6ac5b'
UNIT=R/'df-fr-spot-combined-renewal-r2r1.service'
STOP_MESSAGES={'METADATA_STALE','HOLD_METADATA_FULL_EPOCH_UNAVAILABLE'}
def need(x,c):
 if not x:raise ValueError(c)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def fixed():
 need(sha(OLD_CODE)==OLD_PIN and sha(OLD_UNIT)==OLD_UNIT_PIN,'PREDECESSOR_CODE_UNIT_PIN')
 spec=importlib.util.spec_from_file_location('fixed_predecessor_r2',OLD_CODE);m=importlib.util.module_from_spec(spec);sys.modules[spec.name]=m;spec.loader.exec_module(m)
 return m
def source_status():
 raw=subprocess.check_output(['systemctl','--user','show','df-fr-spot-combined-r1.service','-p','ActiveState','-p','SubState','-p','Result','-p','MainPID','-p','ExecMainPID','-p','ExecMainStatus','-p','ExecMainStartTimestampMonotonic','-p','ExecMainExitTimestampMonotonic','-p','InvocationID','-p','FragmentPath'],text=True,timeout=4)
 return dict(x.split('=',1) for x in raw.splitlines())
def metadata_clock(old_boot,recv_mono,recv_wall,now_boot,now_mono,now_wall,cutoff):
 need(old_boot==now_boot and all(type(v)is int for v in (recv_mono,recv_wall,now_mono,now_wall,cutoff)) and cutoff>0 and 0<=recv_mono<=now_mono and 0<=recv_wall<=now_wall,'PREDECESSOR_CLOCK_INVALID')
 # A genuine monotonic depletion of the full-epoch budget is required; a wall jump alone does not suffice.
 need(now_mono-recv_mono>cutoff and now_wall-recv_wall>cutoff,'PREDECESSOR_NOT_METADATA_TIME_DOMAIN')
 return (recv_mono,recv_wall,now_mono,now_wall,cutoff)
def failed_meta_stop(st,entries,boot,clocks):
 need(st['ActiveState']==st['SubState']=='failed' and st['Result']=='exit-code' and st['MainPID']=='0' and st['ExecMainStatus']=='78','PREDECESSOR_NOT_METADATA_STOP')
 start,end=int(st['ExecMainStartTimestampMonotonic']),int(st['ExecMainExitTimestampMonotonic'])
 inv=st['InvocationID'];pid=st['ExecMainPID']
 need(0<start<=end and len(inv)==32 and inv!='0'*32 and pid.isdigit() and int(pid)>0,'PREDECESSOR_INVOCATION')
 recv_mono,recv_wall,now_mono,now_wall,cutoff=clocks
 need(recv_mono+cutoff<start*1000<=end*1000<=now_mono,'PREDECESSOR_EXIT_MONO_DOMAIN')
 # Every matching invocation record in the execution window must agree: one stdout record,
 # actual service PID, exact message and no conflicting warnings or other messages.
 selected=[e for e in entries if e.get('_SYSTEMD_INVOCATION_ID')==inv and e.get('_BOOT_ID')==boot.replace('-','')]
 need(len(selected)==1,'CONFLICTING_OR_MISSING_METADATA_STOP')
 e=selected[0]
 need(start<=int(e.get('__MONOTONIC_TIMESTAMP',-1))<=end and e.get('_PID')==pid and e.get('_TRANSPORT')=='stdout' and e.get('MESSAGE') in STOP_MESSAGES and e.get('PRIORITY','6') in ('5','6','7'),'NO_UNIQUE_NORMAL_METADATA_STDOUT')
 real=int(e.get('__REALTIME_TIMESTAMP',-1))*1000
 need(recv_wall+cutoff<real<=now_wall,'PREDECESSOR_METADATA_STDOUT_WALL_DOMAIN')
 return True
def stopped(r,c,old):
 st=source_status()
 need(Path(st['FragmentPath']).resolve()==OLD_UNIT.resolve() and sha(Path(st['FragmentPath']))==OLD_UNIT_PIN,'PREDECESSOR_UNIT_ID')
 raw=subprocess.check_output(['journalctl','--user','-u','df-fr-spot-combined-r1.service','-n','80','-o','json','--no-pager'],text=True,timeout=6)
 rows=[json.loads(line) for line in raw.splitlines() if line.strip()]
 boot=c.boot();clocks=metadata_clock(old['boot'],old['metadata_received_mono'],old['metadata_received_wall'],boot,time.monotonic_ns(),time.time_ns(),c.AGE-(r.LIMIT+r.EPOCH_MARGIN)*10**9)
 need(failed_meta_stop(st,rows,boot,clocks),'PREDECESSOR_METADATA_STOP')
 need(st==source_status() and c.boot()==boot,'PREDECESSOR_STATUS_RACE')
 return st
def locked(path,stack,existing=True):
 flags=os.O_RDWR|os.O_NOFOLLOW|(0 if existing else os.O_CREAT)
 fd=os.open(path,flags,0o600);stack.callback(os.close,fd)
 x=os.fstat(fd);need(stat.S_ISREG(x.st_mode) and stat.S_IMODE(x.st_mode)==0o600,'WRITER_LOCK_MODE')
 fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB);return fd
def exact_old(r,c):
 old=c.private(OLD/'binding.private.json')
 need(old['service_code_sha']==OLD_PIN and old['unit_sha']==OLD_UNIT_PIN and old['bounded_code_sha']==r.OLD_PIN and old['schema']=='COMBINED_CURRENT_USER_PERSISTENT_V1' and old['boot']==c.boot(),'PREDECESSOR_BINDING')
 need(c.private(OLD/'start-authorized.json')==r.auth(c),'PREDECESSOR_AUTH')
 need(old['source_code_pins']==c.source_pins() and old['scope']==c.SCOPE,'PREDECESSOR_SOURCE_PINS')
 need(old['source_prelock_private_sha']==c.sha(r.OLD/'batch-prelock.private.json') and old['bounded_technical_sha']==c.sha(r.OLD/'run-technical.json'),'ORIGINAL_BOUNDED_PIN')
 pre=c.private(r.OLD/'batch-prelock.private.json')
 need(pre['private_catalog_sha']==sha(r.OLD/'metadata.private.json') and pre['symbols']==old['symbols'],'ORIGINAL_META_PIN')
 sym=old['symbols'];need(type(sym)is list and len(sym)==len(set(sym))==30 and all(c.VALID.fullmatch(q) and q[:-4] not in c.FROZEN for q in sym),'COHORT_30')
 return old,pre
def old_complete(r,c,mods,old):
 p,t,s,j,b,m=mods;names=sorted((OLD/'epochs').iterdir());n=len(names)
 need(1<=n<r.MAX_EPOCHS and [x.name for x in names]==['epoch-%03d'%i for i in range(1,n+1)],'PREDECESSOR_EPOCH_LAYOUT')
 # Earlier normal/controlled epochs may contain gaps but no uncertain or held lanes.
 lastw=0
 for i,d in enumerate(names,1):
  a=c.private(d/'attempt.json');e=c.private(d/'terminal.private.json')
  need(a=={'epoch':i,'attempts_reserved':1,'no_retry_in_process':True} and e['epoch']==i and e['restart']=='ALLOW_CONTROLLED_75' and e['all_witnessed'] is True and e['blocked']==[] and type(e['cumulative_witnesses'])is int and e['cumulative_witnesses']>=lastw,'PREDECESSOR_TERMINAL')
  lastw=e['cumulative_witnesses']
 end=c.private(names[-1]/'terminal.private.json');tech=c.private(names[-1]/'technical.json')
 need(end['reason']=='NORMAL_ROTATION' and tech['status']=='NORMAL_ROTATION' and tech['restart_allowed'] is True and tech['epoch']==n and tech['attempts']==tech['handshake_101']==1 and tech['selected']==tech['healthy_lanes']==tech['actual_lane_count_with_new_witness']==30 and tech['blocked_lanes']==0 and tech['new_durable_witnesses']>=30 and tech['cumulative_witnesses']==lastw,'PREDECESSOR_NOT_NORMAL_COMPLETE')
 url=c.WS+'/'.join(q.lower()+'@kline_1m' for q in old['symbols']);counts=[]
 for i,q in enumerate(old['symbols']):
  j.R=OLD;db=OLD/'lanes'/('lane-%03d'%i)/'live.sqlite';v=j.status(db,source=url+'#lane='+q)
  need(v['sqlite_integrity_pass'] and v['active_sessions']==v['hold_segments']==v['interrupted_segments']==0 and v['sessions']==n and v['closed_unique_records']==v['persisted_commit_witnesses']>0,'PREDECESSOR_DB_NOT_CLOSED')
  counts.append(v['persisted_commit_witnesses'])
 need(sum(counts)==lastw,'PREDECESSOR_COUNTS')
 return {'epoch_count':n,'total_witnesses':lastw}
def strict_rows(c,s,p,info,symbols):
 need(type(info)is dict and type(info.get('symbols'))is list,'CATALOG_SCHEMA')
 rows=info['symbols'];norm={i.symbol:i for i in s.catalog('SPOT',rows,0)};by={r['symbol']:r for r in rows};out={}
 for q in symbols:
  need(q in norm and q in by,'COHORT_MISSING')
  n=norm[q];r=by[q]
  need(n.eligible and n.product=='SPOT' and n.status=='TRADING' and n.base==q[:-4] and n.quote==n.settlement=='USDT' and r.get('isSpotTradingAllowed') is True and c.VALID.fullmatch(q),'COHORT_METADATA_NOT_ELIGIBLE')
  fs={f['filterType']:f for f in r['filters']};pr,lot,no=fs['PRICE_FILTER'],fs['LOT_SIZE'],fs.get('NOTIONAL',fs.get('MIN_NOTIONAL'))
  need(type(no)is dict and p.decval(pr['tickSize'])>0 and p.decval(lot['stepSize'])>0 and p.decval(lot['maxQty'])>=p.decval(lot['minQty']) and p.decval(no['minNotional'])>=0,'COHORT_PRECISION')
  # Fail closed on changed declared precision or lifecycle instead of silently adapting.
  out[q]={'base':n.base,'quote':n.quote,'settle':n.settlement,'status':n.status,'spot':True,'price_filter':pr,'lot_filter':lot,'notional_filter':no,'base_precision':r.get('baseAssetPrecision'),'quote_precision':r.get('quoteAssetPrecision'),'quote_precision_legacy':r.get('quotePrecision'),'onboard':n.onboard}
 return out
def identity_census(r,c,p,selected):
 # Reuse original source census exactly except one previously verified predecessor binding.
 # Do NOT skip the whole old directory or any new unrelated source's bindings.
 text=inspect.getsource(r.identity_census)
 old=' for f in sorted(paths):\n  identity_base(c,f,selected);pins[str(f)]=c.sha(f)'
 new=' for f in sorted(paths):\n  if f==verified_predecessor_binding:continue\n  identity_base(c,f,selected);pins[str(f)]=c.sha(f)'
 need(text.count(old)==1,'IDENTITY_CENSUS_ANCHOR')
 ctx=dict(r.__dict__);ctx.update(R=R,verified_predecessor_binding=OLD/'binding.private.json')
 exec(compile(text.replace(old,new),'renewal_exact_census_delta','exec'),ctx)
 return ctx['identity_census'](c,p,selected)
def renewal_authority(c):
 return {'scope':'ONE_SAME_COHORT_DIRECTORY_RENEWAL_AND_BOUNDED_NEW_SOURCE_ONLY','renewal_code_sha256':sha(Path(__file__)),'renewal_unit_sha256':sha(UNIT),'old_code_sha256':OLD_PIN,'old_unit_sha256':OLD_UNIT_PIN,'old_binding_private_sha256':c.sha(OLD/'binding.private.json'),'directory_get_budget':1,'cohort_size':30}
def source_auth(c):
 return {'scope':'OWNER_AUTHORIZED_ONE_RENEWED_SAME_COHORT_CURRENT_USER_SOURCE','renewal_authorized_private_sha256':c.sha(R/'renewal-authorized.json'),'new_binding_private_sha256':c.sha(R/'binding.private.json'),'renewal_code_sha256':sha(Path(__file__)),'renewal_unit_sha256':sha(UNIT),'bounded_predecessor_code_sha256':OLD_PIN}
def old_guard(r,c,mods,old):
 metadata_clock(old['boot'],old['metadata_received_mono'],old['metadata_received_wall'],c.boot(),time.monotonic_ns(),time.time_ns(),c.AGE-(r.LIMIT+r.EPOCH_MARGIN)*10**9)
 stopped(r,c,old);return old_complete(r,c,mods,old)
def refresh(r,c,mods,old,pre):
 p,t,s,j,b,m=mods
 need(c.private(R/'renewal-authorized.json')==renewal_authority(c),'RENEWAL_AUTH')
 # No additional network after any attempt; no reset/replacement of cohort.
 need(not any((R/x).exists() or (R/x).is_symlink() for x in ('renewal-attempt.json','renewal-hold.json','binding.private.json','metadata.private.json','start-authorized.json','lanes','epochs')),'RENEWAL_ALREADY_ATTEMPTED')
 proof=old_guard(r,c,mods,old)
 selected={q[:-4] for q in old['symbols']}
 prior=c.prior_exclusion(p);need(selected<=prior and set(pre['excluded'])<=prior,'OLD_FENCES_OR_EXCLUSIONS_CHANGED')
 with ExitStack() as stack:
  for q in old['symbols']:locked(p.ROOT/'source-fences'/(q+'.lock'),stack)
  pins=identity_census(r,c,p,selected)
  need(all(pins.get(k)==v for k,v in old['source_identity_pins_private'].items()),'PRIOR_SOURCE_IDENTITY_CHANGED')
  old_guard(r,c,mods,old)
  prev=strict_rows(c,s,p,m.parse((r.OLD/'metadata.private.json').read_bytes()),old['symbols'])
  c.save(R/'renewal-attempt.json',{'scope':'ONE_COMPACT_DIRECTORY_GET_EXISTING_COHORT_ONLY','requests_reserved':1,'retries':0})
  try:
   send_mono=time.monotonic_ns();send_wall=time.time_ns()
   raw=c.fetch_once(m);recv_mono=time.monotonic_ns();recv_wall=time.time_ns()
   need(c.boot()==old['boot'] and send_mono<recv_mono and send_wall<=recv_wall,'RENEWAL_CLOCK')
   fresh=strict_rows(c,s,p,m.parse(raw),old['symbols'])
   need(fresh==prev,'COHORT_PRECISION_OR_LIFECYCLE_CHANGED')
   old_guard(r,c,mods,old)
   c.save(R/'metadata.private.json',raw)
   new=dict(schema='RENEWED_SAME_COHORT_CURRENT_USER_V1',symbols=old['symbols'],boot=old['boot'],metadata_received_mono=recv_mono,metadata_received_wall=recv_wall,metadata_private_sha256=c.sha(R/'metadata.private.json'),source_identity_pins_private=pins,old_binding_private_sha256=c.sha(OLD/'binding.private.json'),old_last_technical_sha256=c.sha(OLD/'epochs'/('epoch-%03d'%proof['epoch_count'])/'technical.json'),renewal_code_sha256=sha(Path(__file__)),renewal_unit_sha256=sha(UNIT),source_code_pins=c.source_pins(),scope=c.SCOPE)
   need(r.enough_epoch(c,new),'RENEWED_METADATA_FULL_EPOCH_UNAVAILABLE')
   c.save(R/'binding.private.json',new);c.save(R/'start-authorized.json',source_auth(c))
   c.save(R/'renewal-technical.json',{'status':'PASS_ONE_SAME_COHORT_DIRECTORY_RENEWAL_ONLY','selected':30,'same_cohort':True,'requests':1,'old_epoch_count':proof['epoch_count'],'old_sources_reused_as_data':False,'market_values_output':0,'data_hashes_output':0,'real_orders':0})
  except Exception:
   c.save(R/'renewal-hold.json',{'status':'HOLD_RENEWAL_NO_RETRY','market_values_output':0,'real_orders':0});raise
def current_config(r,c,mods,old,pre,require_bound=True):
 p,t,s,j,b,m=mods
 need(c.private(R/'renewal-authorized.json')==renewal_authority(c) and not (R/'renewal-hold.json').exists(),'RENEWAL_AUTH_OR_HOLD')
 cfg=c.private(R/'binding.private.json')
 need(cfg['symbols']==old['symbols'] and cfg['boot']==c.boot()==old['boot'] and cfg['old_binding_private_sha256']==c.sha(OLD/'binding.private.json') and cfg['renewal_code_sha256']==sha(Path(__file__)) and cfg['renewal_unit_sha256']==sha(UNIT) and cfg['source_code_pins']==c.source_pins() and cfg['scope']==c.SCOPE,'NEW_FIXED_BINDING')
 need(cfg['metadata_private_sha256']==c.sha(R/'metadata.private.json') and r.enough_epoch(c,cfg),'RENEWED_METADATA_FULL_EPOCH_UNAVAILABLE')
 need(c.private(R/'renewal-attempt.json')=={'scope':'ONE_COMPACT_DIRECTORY_GET_EXISTING_COHORT_ONLY','requests_reserved':1,'retries':0} and c.private(R/'renewal-technical.json')['status']=='PASS_ONE_SAME_COHORT_DIRECTORY_RENEWAL_ONLY','RENEWAL_EVIDENCE')
 need(strict_rows(c,s,p,m.parse((R/'metadata.private.json').read_bytes()),cfg['symbols'])==strict_rows(c,s,p,m.parse((r.OLD/'metadata.private.json').read_bytes()),cfg['symbols']),'RENEWED_CATALOG_CHANGED')
 proof=old_guard(r,c,mods,old);need(cfg['old_last_technical_sha256']==c.sha(OLD/'epochs'/('epoch-%03d'%proof['epoch_count'])/'technical.json'),'PREDECESSOR_EVIDENCE_CHANGED')
 pins=identity_census(r,c,p,{q[:-4] for q in cfg['symbols']});need(all(pins.get(k)==v for k,v in cfg['source_identity_pins_private'].items()),'SOURCE_CENSUS_CHANGED')
 j.R=R;return c,mods,cfg
def run():
 # Same ordinary runtime, source code and service as predecessor; wrapper owns only new files.
 r=fixed();c=r.original();mods=c.modules();old,pre=exact_old(r,c)
 p,t,s,j,b,m=mods;c.safe_dir(R)
 transitive={str(f):v for f,v in {**p.PINS,**p.G.PINS,**p.C.PINS}.items()}
 need(old['transitive_sources']==transitive and all(pathlib_file.is_file() and not pathlib_file.is_symlink() and sha(pathlib_file)==v for k,v in transitive.items() for pathlib_file in (Path(k),)),'TRANSITIVE_PREDECESSOR_CODE_PIN')
 with ExitStack() as stack:
  locked(R/'service.writerlock',stack,False);locked(OLD/'service.writerlock',stack)
  need(c.private(R/'renewal-authorized.json')==renewal_authority(c),'RENEWAL_AUTH')
  if not (R/'binding.private.json').exists():refresh(r,c,mods,old,pre)
  # Keep old writer fence throughout; existing R2 locks all selected symbol fences.
  # R2 is reused unchanged except explicit new directory/config/authorization; no old lanes or warmup.
  r.R=R;r.config=lambda require_bound=True:current_config(r,c,mods,old,pre,require_bound);r.auth=source_auth
  return r._run_locked()
if __name__=='__main__':
 os.umask(0o077);sys.dont_write_bytecode=True
 try:
  need(sys.argv[1:]==['run'],'MODE');sys.exit(run())
 except Exception as e:
  print(json.dumps({'status':'HOLD_RENEWAL_OR_NEW_SOURCE_NO_RETRY','market_values_output':0,'real_orders':0}));sys.exit(78)

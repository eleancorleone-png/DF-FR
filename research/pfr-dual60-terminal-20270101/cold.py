import os,stat,hashlib,json,sqlite3,sys,fcntl,time,subprocess,re,contextlib
from pathlib import Path
from contextlib import ExitStack
H=Path.home();R=H/'df-fr-pfr-spot-dual-shard-20270101-synthetic-r2';OUT=Path(__file__).resolve().parent
sys.path.insert(0,str(R));import runtime as X
n=0;stage='code'
def ck(v):
 global n
 assert v;n+=1
def read(p):
 s=p.lstat();ck(stat.S_ISREG(s.st_mode) and stat.S_IMODE(s.st_mode)==0o600 and s.st_uid==os.getuid());return json.loads(p.read_bytes())
def dead(q):
 try:return X.process_identity(q['pid'])!=q
 except (OSError,ValueError):return True
try:
 ck(os.getuid()==1000)
 for p,h in [(R/'runtime.py','05f8fba5c552e007fd89a22cb1d697653099b5c378a7a838a152a63ef232254d'),(R/'planner.py','b247d3bca8b98df1db7669e6ec2e3263c458a9a4cf84ce8c8d9e1d747e96e98f'),(H/'df-fr-pfr-spot-preheat-resident-r3-actual-independent-cold-20270101/cold.py','fdc0e1c3a89e674b0a44df656906e3a65b730a4f16b8993127cc1af3999e7f53'),(H/'df-fr-pfr-spot-dual-shard-20270101-r2-directory-actual-cold-src/independent-r2.py','fda9ed5b21148d84cbc1efe7753af399d538efd694765a8e603d7212e1a88b46')]:
  ck(p.resolve()==p and X.sha(p)==h)
 C=X.r3_module();p,t,s,j,b,m=C.modules();pred,_=X.predecessor(C)
 stage='historical_directory'
 cfg=read(R/'shared-prelock.private.json');ex=set(cfg['excluded']);groups=[z['symbols'] for z in cfg['shards']]
 ck(cfg['boot']==C.boot() and cfg['proof']==X.auth(C,X.DIRECTORY_SCOPE))
 ck(len(groups)==2 and len(groups[0])==len(set(groups[0]))==len(groups[1])==len(set(groups[1]))==30 and not set(groups[0])&set(groups[1]))
 allsyms=groups[0]+groups[1];ck(len(set(allsyms))==60 and not set(allsyms)&set(pred) and not {q[:-4] for q in allsyms}&ex and C.FROZEN<=ex and {q[:-4] for q in pred}<=ex)
 dp=H/'df-fr-pfr-spot-dual-shard-20270101-r2-directory-actual-cold/safe-technical.json';ds=dp.lstat();ck(stat.S_ISREG(ds.st_mode) and ds.st_uid==os.getuid() and not ds.st_mode&0o022);d=json.loads(dp.read_bytes())
 ck(d['status']=='PASS_INDEPENDENT_ACTUAL_DUAL30_DIRECTORY_PRELOCK_ONLY' and d['selected']==60 and d['shards']==2 and d['per_shard']==30 and d['directory_requests']==1 and d['connections']==0)
 ck(read(R/'directory-attempt.json')=={'requests_reserved':1,'scope':X.DIRECTORY_SCOPE} and read(R/'directory-authorized.json')==X.auth(C,X.DIRECTORY_SCOPE))
 dtech=read(R/'directory-technical.json');ck(dtech['status']=='PASS_DUAL30_DIRECTORY_PRELOCK_ONLY' and dtech['requests']==1 and dtech['selected']==60 and dtech['eligible_count']==cfg['eligible_count'] and dtech['connections']==0 and dtech['real_orders']==0)
 raw=C.private_bytes(R/'metadata.private.json');ck(X.digest(raw)==cfg['catalog_sha'])
 eligible=X.normalize(m.parse(raw),s,p,ex);ck(len(eligible)==len(set(eligible))==cfg['eligible_count'] and allsyms==sorted(eligible)[:60])
 ck(ex|{q[:-4] for q in allsyms}<=X.exclusion(C,p))
 stage='pair_terminal'
 ck(read(R/'pair-run-authorized.private.json')==X.root_run_auth(C,cfg))
 pair=read(R/'pair-attempt.json')
 ck(pair['schema']=='PFR_DUAL30_PAIR_ATTEMPT_V2' and pair['scope']==X.RUN_SCOPE and pair['boot']==cfg['boot'] and pair['connections_reserved']==2 and pair['retries']==0 and pair['shared_prelock_sha']==X.sha(R/'shared-prelock.private.json') and pair['pair_auth_sha']==X.sha(R/'pair-run-authorized.private.json') and dead(pair['parent']))
 ck(0<=pair['started_mono_ns']-cfg['received_mono']<=C.AGE-(X.DURATION+X.MARGIN)*10**9)
 terminal=read(R/'pair-terminal.safe.json')
 ck(terminal=={'status':'PAIR_CHILDREN_TERMINAL_SEE_INDEPENDENT_SHARD_RECEIPTS','exit_codes':[0,0],'stop_requested':False,'real_orders':0,'raw_market_values_output':0,'economic_values_output':0})
 counts=[];bindings=[];children=[];connections=[];lockfiles=[]
 for i,syms in enumerate(groups):
  stage='shard_custody'
  d=R/f'shard-{i}';url=C.WS+'/'.join(q.lower()+'@kline_1m' for q in syms)
  ck(cfg['shards'][i]=={'shard':i,'symbols':syms,'url':url})
  ck(read(d/'binding.private.json')==X.binding(C,cfg,i) and read(d/'batch-prelock.private.json')=={**cfg,'symbols':syms})
  ticket=read(d/'launch-ticket.private.json');go=read(d/'launch-go.private.json');start=read(d/'worker-start.private.json')
  ck(ticket['schema']=='PFR_DUAL30_CHILD_LAUNCH_V2' and ticket['scope']==X.RUN_SCOPE and ticket['pair_attempt_sha']==X.sha(R/'pair-attempt.json') and ticket['binding_sha']==X.sha(d/'binding.private.json') and ticket['shard']==i and len(ticket['fds'])==len(set(ticket['fds']))==30 and ticket['gate_fd'] not in ticket['fds'] and ticket['parent']==pair['parent'])
  ck(go['schema']=='PFR_DUAL30_CHILD_GO_V2' and go['launch_ticket_sha']==X.sha(d/'launch-ticket.private.json') and dead(go['child']))
  ck(start=={'schema':'PFR_DUAL30_WORKER_START_V2','launch_go_sha':X.sha(d/'launch-go.private.json'),'child':go['child'],'boot':pair['boot']})
  children.append(go['child']);bindings.append(set(ticket['fds']))
  ck(not (d/'launch-hold.safe.json').exists() and read(d/'worker-terminal.safe.json')=={'status':'WORKER_RETURNED_SEE_INDEPENDENT_SOURCE_TERMINAL','real_orders':0})
  ck(read(d/'run-attempt.json')=={'connections_reserved':1,'retries':0,'scope':X.RUN_SCOPE})
  ck(read(d/'run-authorized.json')=={'scope':X.RUN_SCOPE,'code_pins':X.code_pins(),'binding_private_sha':X.sha(d/'binding.private.json'),'selected_count':30,'prelock_private_sha':X.sha(d/'batch-prelock.private.json')})
  tech=read(d/'run-technical.json')
  ck(tech['status']=='PASS_PFR_FRESH_BOUNDED_SPOT_SOURCE_ONLY' and tech['attempts']==tech['handshake_101']==1 and tech['selected']==tech['actual_lane_receipt_count']==30 and tech['closed_unique']==tech['durable_witnesses']==2700 and tech['local_held_lanes']==0 and tech['received_frames']>=2700 and all(tech[k]==0 for k in ('raw_market_values_output','data_hashes_output','economic_values_output','real_orders')))
  trans=d/'transport-failures-technical.jsonl'
  rows=[json.loads(z) for z in C.private_bytes(trans).splitlines()] if trans.exists() else []
  ck(rows in ([],[{'category':'TRANSPORT_TIMEOUT','close_kind':'NONE','exception_class':'WebSocketTimeoutException','schema':'df-fr/safe-transport-failure/v1'}]))
  stage='lane_journal';files=sorted(d.glob('lane-*/live.sqlite'));ck(len(files)==30)
  shared=None;rxs=[];count=0
  for lane,(f,q) in enumerate(zip(files,syms)):
   ck(f.parent.name==f'lane-{lane:03d}' and f.resolve()==f and f.stat().st_uid==os.getuid() and stat.S_IMODE(f.stat().st_mode)==0o600)
   with contextlib.closing(sqlite3.connect(f.as_uri()+'?mode=ro',uri=True,timeout=3)) as db:
    db.execute('PRAGMA query_only=ON');db.execute('BEGIN')
    one=lambda x,args=():db.execute(x,args).fetchone()
    ck(one('PRAGMA integrity_check')==('ok',) and not db.execute('PRAGMA foreign_key_check').fetchall())
    ck(one('PRAGMA application_id')==(0x4446524a,) and one('PRAGMA user_version')==(1,))
    ck(one('select scope,source,capacity from meta')==(C.SCOPE,url+'#lane='+q,512))
    sess=db.execute('select generation,state,connected_mono,connected_wall,lock_wall,last_received_mono from sessions').fetchall();ck(len(sess)==1 and sess[0][0:2]==(1,'CLOSED'))
    _,_,cn,cw,lw,last=sess[0]
    if shared is None:shared=(cn,cw,lw)
    ck(shared==(cn,cw,lw) and cfg['received_mono']<pair['started_mono_ns']<cn and cfg['received_wall']<=cw)
    seg=db.execute('select segment,generation,state,last_index,consumer_state from segments').fetchall();ck(len(seg)==1 and seg[0][:4]==(1,1,'CLOSED',90) and json.loads(seg[0][4])=={'index':90,'session':'GEN-1-SEG-1'})
    obs=db.execute('select seq,open_ms,event_ms,generation,segment,record_index,received_mono,bar,envelope,receipt,witness_mono from observations order by seq').fetchall();ck(len(obs)==90)
    prev=None
    for idx,row in enumerate(obs,1):
     seq,o,e,g,sg,ind,rx,bar,env,rec,w=row
     ck((seq,g,sg,ind)==(idx,1,1,idx) and cn<rx<w and rx<=last and w<=time.monotonic_ns())
     ck(rx-cn<=C.DURATION*10**9 and w-cfg['received_mono']<=C.AGE)
     if prev:ck(o==prev[0]+60000 and e>prev[1] and rx>prev[2])
     prev=(o,e,w)
     k=json.loads(bar);ev=json.loads(env);wire=json.loads(ev['wire_text'])
     ck(wire==ev['payload'] and wire['k']==k and k['s']==q and k['x'] is True and k['i']=='1m' and k['t']==o and k['T']==o+59999 and wire['E']==e>=k['T'])
     ck(ev['received_mono_ns']==rx and ev['record_index']==idx and ev['connected_mono_ns']==cn and ev['connected_wall_ns']==cw and ev['event_ms']==e)
     v,diag=p.validate(q,ev['wire_text'],ev['received_wall_ns'],rx,cw,cn,idx,lw)
     ck(set(ev)==set(v)|{'combined_wire_text'} and all(ev.get(key)==vv for key,vv in v.items()) and type(diag)is bool)
     ck(json.loads(ev['combined_wire_text'])=={'stream':q.lower()+'@kline_1m','data':wire})
     ck(json.loads(rec)=={'record_index':idx,'scope':'PFR_SPOT_SOURCE_ONLY_NO_ECONOMICS'})
     rxs.append(rx);count+=1
    db.rollback()
   lockfiles.extend((p.ROOT/'source-fences'/(q+'.lock'),f.with_name(f.name+'.writerlock')))
  ck(count==2700 and len(set(rxs))==2700);counts.append(count);connections.append(shared)
 ck(len(set(q['pid'] for q in children))==2 and not set(bindings[0])&set(bindings[1]) and connections[0]!=connections[1] and counts==[2700,2700])
 stage='released_locks'
 with ExitStack() as stack:
  for lock in lockfiles:
   fd=os.open(lock,os.O_RDONLY|os.O_NOFOLLOW);stack.callback(os.close,fd)
   st=os.fstat(fd);ck(stat.S_ISREG(st.st_mode) and stat.S_IMODE(st.st_mode)==0o600 and st.st_uid==os.getuid())
   fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB);ck(True)
 stage='terminal_service'
 unit=sys.argv[1] if len(sys.argv)==2 else None
 ck(type(unit)is str and re.fullmatch(r'df-fr-[a-z0-9-]+[.]service',unit))
 lines=subprocess.run(['journalctl','--user','-u',unit,'--since','2027-01-01 01:00:00','--output=json','--no-pager'],capture_output=True,text=True,check=True).stdout.splitlines()
 es=[json.loads(z) for z in lines];expected={'status':terminal['status'],'shards':2,'exit_codes':[0,0]};seen=[]
 for e in es:
  try:z=json.loads(e.get('MESSAGE',''))
  except (ValueError,TypeError):continue
  if z==expected:seen.append(e)
 ck(len(seen)==1 and seen[0].get('_SYSTEMD_USER_UNIT')==unit and len(seen[0].get('_SYSTEMD_INVOCATION_ID',''))==32)
 active=subprocess.run(['systemctl','--user','is-active',unit],capture_output=True,text=True)
 ck(active.returncode!=0 and active.stdout.strip() in ('inactive','unknown'))
 ck(sum('Started ' in str(e.get('MESSAGE','')) for e in es)==1 and not any('Failed with result' in str(e.get('MESSAGE','')) for e in es))
 out={'status':'PASS_INDEPENDENT_DUAL60_TERMINAL_SOURCE_ONLY','selected':60,'shards':2,'actual_lanes':60,'closed_unique':sum(counts),'durable_witnesses':sum(counts),'per_shard_witnesses':counts,'records_per_lane':90,'active_sessions':0,'released_writer_locks':60,'released_source_fences':60,'directory_requests':1,'connections':2,'retries':0,'pair_terminal_verified':True,'service_terminal_verified':True,'independent_checks':n,'new_requests':0,'real_orders':0,'economic_values_output':0,'raw_market_values_output':0,'private_hashes_output':0,'qualification':'NOT_EVALUATED'}
 C.save(OUT/'safe-technical.json',out);print(json.dumps(out,sort_keys=True))
except BaseException as e:
 print('HOLD_DUAL_COLD_STAGE',stage,'TYPE',type(e).__name__,'CHECKS',n,'LINE',__import__('traceback').extract_tb(e.__traceback__)[0].lineno);sys.exit(1)

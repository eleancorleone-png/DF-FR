import os,stat,hashlib,json,sqlite3,sys,fcntl,time,subprocess
from pathlib import Path
from contextlib import ExitStack
D=Path(__file__).resolve().parent;R=Path.home()/'df-fr-pfr-spot-preheat-resident-20270101-private-r3'
sys.path.insert(0,str(R));import combined as C
n=0;stage='pins'
def ck(v):
 global n
 assert v;n+=1
def read(p):
 ck(p.is_file() and not p.is_symlink() and stat.S_IMODE(p.stat().st_mode)==0o600);return json.loads(p.read_bytes())
try:
 ck(os.getuid()==1000)
 ck(C.sha(R/'combined.py')=='14f733f33f3ea3ad72ed3a31833bcc6388a351e7a6fa854a1b3332f712d84ed8')
 ck(all(p.is_file() and not p.is_symlink() and C.sha(p)==h for p,h in C.PIN.items()))
 C.long_predecessor();p,t,s,j,b,m=C.modules()
 cfg=read(R/'batch-prelock.private.json');syms=cfg['symbols'];old=read(C.OLD/'batch-prelock.private.json')['symbols']
 ck(len(syms)==len(set(syms))==30 and all(C.VALID.fullmatch(x) for x in syms))
 ck(cfg['source_code_pins']==C.source_pins() and cfg['author_code_sha256']==C.sha(R/'combined.py'))
 ck(cfg['schema']=='LOCAL_BATCH_PRELOCK_V1' and cfg['boot']==C.boot() and cfg['rank']=='UNKNOWN')
 ck(read(R/'directory-authorized.json')==C.auth(C.DIRECTORY_SCOPE))
 ck(read(R/'directory-attempt.json')=={'requests_reserved':1,'scope':C.DIRECTORY_SCOPE})
 z=read(R/'directory-technical.json')
 ck(z=={'status':'PASS_BATCH_DIRECTORY_PRELOCK_ONLY','requests':1,'eligible_metadata':cfg['eligible_metadata'],'selected':30,'rank':'UNKNOWN','market_values_output':0,'connections':0,'real_orders':0})
 raw=C.private_bytes(R/'metadata.private.json');ck(hashlib.sha256(raw).hexdigest()==cfg['private_catalog_sha'])
 excluded=set(cfg['excluded']);ck(len(excluded)==len(cfg['excluded']))
 ck(C.FROZEN<=excluded and {x[:-4] for x in old}<=excluded and not set(syms)&set(old) and not {x[:-4] for x in syms}&excluded)
 # Prior identities and current fences, excluding only freshly created selected fences.
 current=C.prior_exclusion(p);ck(excluded<=current)
 ck(excluded<=current-{x[:-4] for x in syms} and {x[:-4] for x in syms}<=current)
 long_syms,_=C.long_predecessor();ck(not set(long_syms)&set(syms) and {q[:-4] for q in long_syms}<=excluded)
 prior=read(C.PRIOR_PASS/'batch-prelock.private.json')['symbols'];ck(len(prior)==30 and not set(prior)&set(syms) and {q[:-4] for q in prior}<=excluded)
 selected,eligible=C.choose(m.parse(raw),s,p,excluded);ck(selected==syms and eligible==cfg['eligible_metadata'])
 ck(read(R/'run-authorized.json')=={**C.auth(C.RUN_SCOPE),'selected_count':30,'prelock_private_sha':C.sha(R/'batch-prelock.private.json')})
 ck(read(R/'run-attempt.json')=={'connections_reserved':1,'retries':0,'scope':C.RUN_SCOPE})
 r=read(R/'run-technical.json')
 fields={'status','attempts','handshake_101','selected','received_frames','durable_witnesses','closed_unique','actual_lane_receipt_count','local_held_lanes','raw_market_values_output','data_hashes_output','economic_values_output','real_orders'}
 ck(set(r)==fields and all(type(r[k]) is int and r[k]>=0 for k in fields-{'status'}))
 ck(r['status']=='PASS_PFR_FRESH_BOUNDED_SPOT_SOURCE_ONLY' and r['attempts']==r['handshake_101']==1 and r['selected']==r['actual_lane_receipt_count']==30 and r['closed_unique']==r['durable_witnesses'] and r['local_held_lanes']==0 and all(r[k]==0 for k in ('raw_market_values_output','data_hashes_output','economic_values_output','real_orders')))
 stage='actual_journals'
 files=sorted(R.glob('lane-*/live.sqlite'));ck(len(files)==30)
 url=C.WS+'/'.join(q.lower()+'@kline_1m' for q in syms)
 all_rx=[];cl=wi=receipt_n=0;shared=None;counts=[]
 for i,(f,q) in enumerate(zip(files,syms)):
  ck(f.parent.name==f'lane-{i:03d}' and not f.is_symlink() and stat.S_IMODE(f.stat().st_mode)==0o600)
  with sqlite3.connect(f.as_uri()+'?mode=ro',uri=True) as db:
   db.execute('PRAGMA query_only=ON');db.execute('BEGIN')
   one=lambda x,args=():db.execute(x,args).fetchone()
   ck(one('PRAGMA integrity_check')==('ok',) and not db.execute('PRAGMA foreign_key_check').fetchall())
   ck(one('PRAGMA application_id')==(0x4446524a,) and one('PRAGMA user_version')==(1,))
   ck(one('select scope,source,capacity from meta')==(C.SCOPE,url+'#lane='+q,512))
   sess=db.execute('select generation,state,connected_mono,connected_wall,lock_wall,last_received_mono from sessions').fetchall();ck(len(sess)==1 and sess[0][0:2]==(1,'CLOSED'))
   gen,_,cn,cw,lw,last=sess[0]
   if shared is None:shared=(cn,cw,lw)
   ck(shared==(cn,cw,lw) and cfg['received_mono']<cn and cfg['received_wall']<=cw)
   seg=db.execute('select segment,generation,state,last_index,consumer_state from segments').fetchall();ck(len(seg)==1 and seg[0][:3]==(1,1,'CLOSED') and type(seg[0][3]) is int and 0<seg[0][3]<=91)
   count=seg[0][3];counts.append(count);ck(json.loads(seg[0][4])=={'index':count,'session':'GEN-1-SEG-1'})
   rows=db.execute('select seq,open_ms,event_ms,generation,segment,record_index,received_mono,bar,envelope,receipt,witness_mono from observations order by seq').fetchall();ck(len(rows)==count)
   prev=None
   for idx,row in enumerate(rows,1):
    seq,o,e,g,segm,j,rx,bar,env,rec,w=row
    ck((seq,g,segm,j)==(idx,1,1,idx) and cn<rx<w and rx<=last and w<=time.monotonic_ns())
    ck(rx-cn<=C.DURATION*10**9 and w-cfg['received_mono']<=C.AGE)
    if prev:ck(o==prev[0]+60000 and e>prev[1] and rx>prev[2])
    prev=(o,e,w)
    k=json.loads(bar);ev=json.loads(env);wire=json.loads(ev['wire_text'])
    ck(wire==ev['payload'] and wire['k']==k and k['s']==q and k['x'] is True and k['i']=='1m' and k['t']==o and k['T']==o+59999 and wire['E']==e>=k['T'])
    ck(ev['received_mono_ns']==rx and ev['record_index']==idx and ev['connected_mono_ns']==cn and ev['connected_wall_ns']==cw and ev['event_ms']==e)
    v,diag=p.validate(q,ev['wire_text'],ev['received_wall_ns'],rx,cw,cn,idx,lw)
    ck(set(ev)==set(v)|{'combined_wire_text'} and all(ev.get(k)==vv for k,vv in v.items()) and type(diag)is bool)
    outer=json.loads(ev['combined_wire_text']);ck(outer=={'stream':q.lower()+'@kline_1m','data':wire})
    ck(json.loads(rec)=={'record_index':idx,'scope':'PFR_SPOT_SOURCE_ONLY_NO_ECONOMICS'})
    all_rx.append(rx);cl+=1;wi+=1;receipt_n+=1
   db.rollback()
 ck(cl==wi==receipt_n==r['closed_unique']==sum(counts) and len(all_rx)==len(set(all_rx)))
 stage='fences'
 root=p.ROOT/'source-fences'
 with ExitStack() as stack:
  for f,q in zip(files,syms):
   for lock in (root/(q+'.lock'),f.with_name(f.name+'.writerlock')):
    fd=os.open(lock,os.O_RDONLY|os.O_NOFOLLOW);stack.callback(os.close,fd)
    st=os.fstat(fd);ck(stat.S_ISREG(st.st_mode) and stat.S_IMODE(st.st_mode)==0o600)
    fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB);ck(True)
 stage='base_services'
 active=0
 for unit in ('df-fr-spot-research.service','df-fr-usdm-source.service'):
  v=subprocess.run(['systemctl','--user','is-active',unit],capture_output=True,text=True);active+=int(v.returncode==0 and v.stdout.strip()=='active')
 ck(active==2)
 stage='terminal_service'
 # Exact transient launch journal, collected unit may no longer expose exit metadata.
 unit='df-fr-pfr-spot-preheat-resident-r3-20270101.service'
 lines=subprocess.run(['journalctl','--user','-u',unit,'--since','2027-01-01 01:00:00','--output=json','--no-pager'],capture_output=True,text=True,check=True).stdout.splitlines()
 entries=[json.loads(line) for line in lines]
 stdout=[]
 for entry in entries:
  try:z=json.loads(entry.get('MESSAGE',''))
  except (ValueError,TypeError):continue
  if z==r:stdout.append(entry)
 ck(len(stdout)==1 and stdout[0].get('_SYSTEMD_USER_UNIT')==unit)
 iv=stdout[0].get('_SYSTEMD_INVOCATION_ID');ck(type(iv)is str and len(iv)==32 and iv!='0'*32)
 ck(all(q.get('_SYSTEMD_INVOCATION_ID',iv)==iv for q in stdout))
 ck(sum('Started ' in str(q.get('MESSAGE','')) for q in entries)==1)
 ck(not any('Failed with result' in str(q.get('MESSAGE','')) for q in entries))
 active=subprocess.run(['systemctl','--user','is-active',unit],capture_output=True,text=True)
 ck(active.returncode!=0 and active.stdout.strip() in ('inactive','unknown'))
 transport=[json.loads(line) for line in C.private_bytes(R/'transport-failures-technical.jsonl').splitlines()] if (R/'transport-failures-technical.jsonl').exists() else []
 ck(transport in ([],[{'category':'TRANSPORT_TIMEOUT','close_kind':'NONE','exception_class':'WebSocketTimeoutException','schema':'df-fr/safe-transport-failure/v1'}]))
 out={'schema':'PFR_R3_SOURCE_ONLY_COLD_V1','status':'PASS_INDEPENDENT_R3_TERMINAL_READBACK','selected':30,'actual_lanes':30,'closed_unique':cl,'durable_witnesses':wi,'min_lane_records':min(counts),'max_lane_records':max(counts),'active_sessions':0,'released_writer_locks':30,'released_source_fences':30,'independent_checks':n,'normal_terminal':True,'source_only':True,'attempts':1,'new_requests':0,'real_orders':0,'economic_values_output':0,'raw_market_values_output':0,'private_hashes_output':0}
 C.save(D/'normalized-cold.json',out)
 print(json.dumps(out,sort_keys=True))
except Exception as e:
 print('HOLD_COLD_STAGE',stage,'TYPE',type(e).__name__,'CHECKS',n,'LINE',__import__('traceback').extract_tb(e.__traceback__)[0].lineno);sys.exit(1)

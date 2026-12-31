"""Pinned R3 worker reuse with one shared directory and disjoint inherited fences.
Default invocation is inert; actual modes require independent root proof files.
No invocation of this module is itself authorization. Private fields never printed.
"""
import contextlib, fcntl, hashlib, importlib.util, json, os, re, select, signal, stat, subprocess, sys, time, urllib.request
from pathlib import Path
from planner import WIDTH, DURATION, MARGIN, VALID, make_plan, can_start
H=Path.home()
R=Path(__file__).resolve().parent
PARENT=H/'df-fr-pfr-spot-preheat-resident-20270101-private-r3'
R3_SHA='14f733f33f3ea3ad72ed3a31833bcc6388a351e7a6fa854a1b3332f712d84ed8'
DIRECTORY_SCOPE='PFR_DUAL30_DIRECTORY_ONE_GET'
RUN_SCOPE='PFR_DUAL30_TWO_INDEPENDENT_SPOT_SOURCE_ONLY_5400'
def need(x, m='LOCAL_PREPARATION'):
    if not x:raise ValueError(m)
def strict_equal(a,b):
    if type(a) is not type(b):return False
    if type(a) is dict:return a.keys()==b.keys() and all(strict_equal(a[k],b[k]) for k in a)
    if type(a) is list:return len(a)==len(b) and all(strict_equal(x,y) for x,y in zip(a,b))
    return a==b
def digest(b):return hashlib.sha256(b).hexdigest()
def sha(p):return digest(p.read_bytes())
def r3_module():
    p=PARENT/'combined.py'
    need(p.is_file() and not p.is_symlink() and sha(p)==R3_SHA,'R3_CODE_PIN')
    s=importlib.util.spec_from_file_location('pfr_dual_r3',p)
    m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def code_pins():
    return {str(R/'planner.py'):sha(R/'planner.py'),str(R/'runtime.py'):sha(R/'runtime.py'),str(PARENT/'combined.py'):R3_SHA}
def predecessor(m):
    """Independent and root receipts are future-only; local private digests stay local."""
    m.host_guard()
    prior=m.private(PARENT/'batch-prelock.private.json')
    terminal_raw=m.private_bytes(PARENT/'run-technical.json');terminal=json.loads(terminal_raw)
    auth_raw=m.private_bytes(PARENT/'run-authorized.json');auth=json.loads(auth_raw)
    syms=prior.get('symbols')
    need(type(syms)is list and len(syms)==30 and len(set(syms))==30 and all(type(q)is str and VALID.fullmatch(q) for q in syms),'R3_COHORT')
    need(auth=={**m.auth(m.RUN_SCOPE),'selected_count':30,'prelock_private_sha':sha(PARENT/'batch-prelock.private.json')},'R3_AUTH')
    attempt=m.private(PARENT/'run-attempt.json')
    need(type(attempt.get('connections_reserved'))is int and type(attempt.get('retries'))is int and attempt=={'connections_reserved':1,'retries':0,'scope':m.RUN_SCOPE},'R3_ONCE')
    n=('selected','actual_lane_receipt_count','closed_unique','durable_witnesses','attempts','handshake_101','local_held_lanes','real_orders','raw_market_values_output','economic_values_output','data_hashes_output')
    need(all(type(terminal.get(k))is int for k in n) and terminal['status']=='PASS_PFR_FRESH_BOUNDED_SPOT_SOURCE_ONLY' and terminal['selected']==terminal['actual_lane_receipt_count']==30 and terminal['closed_unique']==terminal['durable_witnesses']>=30 and terminal['attempts']==terminal['handshake_101']==1 and not any(terminal[k] for k in n[6:]),'R3_TERMINAL')
    cold_raw=m.private_bytes(R/'previous-cold-readback.safe.json');cold=json.loads(cold_raw)
    expected={'schema':'PFR_PREDECESSOR_COLD_READBACK_V1','status':'PASS_INDEPENDENT_PREDECESSOR_READBACK','predecessor_code_sha256':R3_SHA,'terminal_sha256':digest(terminal_raw),'selected':30,'actual_lanes':30,'closed_unique':terminal['closed_unique'],'durable_witnesses':terminal['durable_witnesses'],'active_sessions':0,'released_writer_locks':30,'released_source_fences':30,'independent_checks':cold.get('independent_checks'),'real_orders':0,'economic_values_output':0}
    numeric=('selected','actual_lanes','closed_unique','durable_witnesses','active_sessions','released_writer_locks','released_source_fences','independent_checks','real_orders','economic_values_output')
    need(all(type(cold.get(k))is int for k in numeric) and cold['independent_checks']>0 and cold==expected,'R3_COLD')
    approved=m.private(R/'previous-cold-approved.private.json')
    want={'schema':'PFR_PREDECESSOR_ROOT_APPROVAL_V1','scope':RUN_SCOPE,'predecessor_code_sha256':R3_SHA,'predecessor_terminal_sha256':digest(terminal_raw),'predecessor_prelock_private_sha256':sha(PARENT/'batch-prelock.private.json'),'predecessor_auth_private_sha256':digest(auth_raw),'independent_receipt_path':str(R/'previous-cold-readback.safe.json'),'independent_receipt_sha256':digest(cold_raw),'selected':30,'durable_witnesses':terminal['durable_witnesses'],'independent_status':'PASS_INDEPENDENT_PREDECESSOR_READBACK'}
    need(type(approved.get('selected'))is int and type(approved.get('durable_witnesses'))is int and approved==want,'R3_ROOT_APPROVAL')
    return tuple(syms), {str(PARENT/'run-technical.json'):digest(terminal_raw),str(R/'previous-cold-readback.safe.json'):digest(cold_raw),str(R/'previous-cold-approved.private.json'):sha(R/'previous-cold-approved.private.json')}
def auth(m,scope):
    _,prev=predecessor(m)
    return {'scope':scope,'code_pins':code_pins(),'source_code_pins':m.source_pins(),'predecessor_pins':prev}
def normalize(info,S,P,excluded):
    need(type(info)is dict and type(info.get('symbols'))is list and bool(info['symbols']),'METADATA_SCHEMA')
    rows=info['symbols'];eligible=S.catalog('SPOT',rows,0);by={x['symbol']:x for x in rows};out=[]
    for i in eligible:
        if not i.eligible or i.quote!='USDT' or i.base in excluded or not VALID.fullmatch(i.symbol) or i.symbol!=i.base+'USDT':continue
        fs={f['filterType']:f for f in by[i.symbol]['filters']}
        try:
            price,lot,n=fs['PRICE_FILTER'],fs['LOT_SIZE'],fs.get('NOTIONAL',fs.get('MIN_NOTIONAL'))
            need(P.decval(price['tickSize'])>0 and P.decval(lot['stepSize'])>0 and P.decval(lot['maxQty'])>=P.decval(lot['minQty']) and P.decval(n['minNotional'])>=0)
        except Exception:continue
        out.append(i.symbol)
    return tuple(out)
def records(plan):return [{'shard':i,'symbols':list(v.lane_ids),'url':v.url} for i,v in enumerate(plan)]
def exclusion(m,p):
    syms,_=predecessor(m)
    return m.prior_exclusion(p)|set(q[:-4] for q in syms)
def physical_free():
    import shutil
    return shutil.disk_usage('/mnt/d').free
def size_bound(m):
    # Measure only prior closed source sqlite physical sizes, not content.
    # Same 90min duration, two equal sets. Allow two times measured size
    # per shard plus 64 MiB margin for metadata, journal and control files.
    total=0
    for i in range(30):
        p=PARENT/f'lane-{i:03d}'/'live.sqlite'
        need(p.is_file() and not p.is_symlink(),'R3_SOURCE_SIZE')
        total+=p.stat().st_size
    return total*4+64*1024**2
def directory(m):
    m.safe_dir(R);mods=m.modules();p,t,s,j,b,parse=mods
    need(m.private(R/'directory-authorized.json')==auth(m,DIRECTORY_SCOPE),'DIRECTORY_AUTH')
    exc=exclusion(m,p)
    m.save(R/'directory-attempt.json',{'requests_reserved':1,'scope':DIRECTORY_SCOPE})
    try:
        raw=m.fetch_once(parse); tm=time.monotonic_ns();tw=time.time_ns()
        cfg={'schema':'PFR_DUAL30_SHARED_PRELOCK_V1','boot':m.boot(),'received_mono':tm,'received_wall':tw,
             'excluded':sorted(exc),'eligible_count':0,'catalog_sha':digest(raw),'estimated_bytes':size_bound(m),'proof':auth(m,DIRECTORY_SCOPE)}
        eligible=normalize(parse.parse(raw),s,p,exc)
        plan=make_plan(eligible,frozenset(exc),prior_closed=True,available_bytes=physical_free(),projected_bytes=cfg['estimated_bytes'])
        cfg['eligible_count']=len(eligible);cfg['shards']=records(plan)
        m.save(R/'metadata.private.json',raw);m.save(R/'shared-prelock.private.json',cfg)
        result={'status':'PASS_DUAL30_DIRECTORY_PRELOCK_ONLY','requests':1,'connections':0,'selected':60,'shards':2,'eligible_count':len(eligible),'market_values_output':0,'real_orders':0}
    except Exception:
        result={'status':'HOLD_DUAL30_DIRECTORY_ONCE','requests':1,'connections':0,'market_values_output':0,'real_orders':0}
    m.save(R/'directory-technical.json',result);return result
def validate_shared(m, *, before_reservation):
    p,t,s,j,b,parse=m.modules()
    cfg=m.private(R/'shared-prelock.private.json')
    need(cfg.get('schema')=='PFR_DUAL30_SHARED_PRELOCK_V1' and cfg.get('proof')==auth(m,DIRECTORY_SCOPE),'PRELOCK_PROOF')
    need(strict_equal(m.private(R/'directory-authorized.json'),auth(m,DIRECTORY_SCOPE)) and strict_equal(m.private(R/'directory-attempt.json'),{'requests_reserved':1,'scope':DIRECTORY_SCOPE}),'DIRECTORY_ONCE')
    expected={'status':'PASS_DUAL30_DIRECTORY_PRELOCK_ONLY','requests':1,'connections':0,'selected':60,'shards':2,'eligible_count':cfg['eligible_count'],'market_values_output':0,'real_orders':0}
    need(strict_equal(m.private(R/'directory-technical.json'),expected),'DIRECTORY_TERMINAL')
    raw=m.private_bytes(R/'metadata.private.json')
    need(0<len(raw)<=16*1024*1024 and digest(raw)==cfg['catalog_sha'],'CATALOG_PIN')
    need(m.remaining(cfg)>=(DURATION+MARGIN)*10**9,'LEASE')
    exc=set(cfg['excluded']);now=exclusion(m,p)
    # Before reservation exact. Afterwards permit only newly created pair fences.
    pair={q[:-4] for z in cfg['shards'] for q in z['symbols']}
    need(now==exc if before_reservation else now==exc|pair,'EXCLUSION_CHANGED')
    eligible=normalize(parse.parse(raw),s,p,exc)
    need(len(eligible)==cfg['eligible_count'] and cfg['estimated_bytes']==size_bound(m),'ELIGIBLE_OR_SIZE_CHANGED')
    plan=make_plan(eligible,frozenset(exc),prior_closed=True,available_bytes=physical_free(),projected_bytes=cfg['estimated_bytes'])
    need(strict_equal(records(plan),cfg['shards']),'PLAN_RECOMPUTE')
    return cfg
def binding(m,cfg,i):
    return {'schema':'PFR_DUAL30_SHARD_BINDING_V1','scope':RUN_SCOPE,'shared_prelock_sha':sha(R/'shared-prelock.private.json'),'shard':cfg['shards'][i],'proof':auth(m,RUN_SCOPE)}
def root_run_auth(m,cfg):
    return {**auth(m,RUN_SCOPE),'shared_prelock_sha':sha(R/'shared-prelock.private.json'),'shards':2,'connections_reserved':2,'retries':0,'duration_seconds':DURATION}
def process_identity(pid):
    need(type(pid)is int and pid>1,'PID')
    text=Path(f'/proc/{pid}/stat').read_text()
    tail=text.rpartition(')')[2].split()
    need(len(tail)>19 and tail[0] not in ('Z','X','x'),'PROCESS_DEAD')
    return {'pid':pid,'start_ticks':int(tail[19])}
def fence_identity(p,symbol,fd,owner_pid):
    st=os.fstat(fd);f=p.ROOT/'source-fences'/(symbol+'.lock')
    a=f.lstat();need(stat.S_ISREG(st.st_mode) and stat.S_IMODE(st.st_mode)==0o600 and (st.st_dev,st.st_ino)==(a.st_dev,a.st_ino),'FENCE_IDENTITY')
    # Linux fdinfo shows locks attached to THIS open-file description, not
    # merely any competing inode lock. Never call flock on supplied FD:
    # reacquiring an unlocked descriptor would manufacture custody.
    text=Path(f'/proc/self/fdinfo/{fd}').read_text()
    rows=[x.split() for x in text.splitlines() if x.startswith('lock:')]
    def exact(row):
        if len(row)!=9 or row[2:5]!=['FLOCK','ADVISORY','WRITE'] or row[7:]!=['0','EOF']:return False
        try:
            major,minor,ino=row[6].split(':')
            return int(row[5])==owner_pid and (int(major,16),int(minor,16),int(ino))==(os.major(st.st_dev),os.minor(st.st_dev),st.st_ino)
        except ValueError:return False
    need(len(rows)==1 and exact(rows[0]),'INHERITED_LOCK_NOT_HELD')
def pair_identity(m,cfg,parent):
    return {'schema':'PFR_DUAL30_PAIR_ATTEMPT_V2','scope':RUN_SCOPE,'shared_prelock_sha':sha(R/'shared-prelock.private.json'),'pair_auth_sha':sha(R/'pair-run-authorized.private.json'),'boot':m.boot(),'parent':parent,'started_mono_ns':time.monotonic_ns(),'connections_reserved':2,'retries':0}
def active_pair(m,i,fds,gate_fd):
    d=R/f'shard-{i}';pair=m.private(R/'pair-attempt.json')
    need(pair.get('schema')=='PFR_DUAL30_PAIR_ATTEMPT_V2' and pair.get('scope')==RUN_SCOPE and pair.get('boot')==m.boot() and pair.get('parent')==process_identity(os.getppid()),'PAIR_PARENT_IDENTITY')
    need(pair.get('shared_prelock_sha')==sha(R/'shared-prelock.private.json') and pair.get('pair_auth_sha')==sha(R/'pair-run-authorized.private.json'),'PAIR_PIN')
    need(not (R/'pair-terminal.safe.json').exists() and not (d/'launch-hold.safe.json').exists() and not (d/'worker-terminal.safe.json').exists(),'STALE_TERMINAL')
    ticket=m.private(d/'launch-ticket.private.json')
    want={'schema':'PFR_DUAL30_CHILD_LAUNCH_V2','scope':RUN_SCOPE,'pair_attempt_sha':sha(R/'pair-attempt.json'),'binding_sha':sha(d/'binding.private.json'),'shard':i,'fds':list(fds),'gate_fd':gate_fd,'parent':pair['parent']}
    need(strict_equal(ticket,want),'LAUNCH_TICKET')
    go=m.private(d/'launch-go.private.json')
    expected={'schema':'PFR_DUAL30_CHILD_GO_V2','launch_ticket_sha':sha(d/'launch-ticket.private.json'),'child':process_identity(os.getpid())}
    need(strict_equal(go,expected),'CHILD_GO_BIND')
    need(type(pair.get('started_mono_ns'))is int and 0<=time.monotonic_ns()-pair['started_mono_ns']<=(DURATION+120)*10**9,'PAIR_RUNTIME')
    return pair
def start(m, popen=subprocess.Popen):
    cfg=validate_shared(m,before_reservation=True)
    need(strict_equal(m.private(R/'pair-run-authorized.private.json'),root_run_auth(m,cfg)),'PAIR_AUTH')
    p,*_=m.modules();parent=process_identity(os.getpid());pair=pair_identity(m,cfg,parent)
    m.save(R/'pair-attempt.json',pair)
    fds=[];children=[];codes=[None,None];stop=[False]
    def stopping(*_):stop[0]=True
    old_term=signal.signal(signal.SIGTERM,stopping);old_int=signal.signal(signal.SIGINT,stopping)
    try:
        try:
            for i,z in enumerate(cfg['shards']):
                d=R/f'shard-{i}';d.mkdir(mode=0o700)
                m.save(d/'binding.private.json',binding(m,cfg,i))
                group=[]
                for q in z['symbols']:
                    fd=p.shared_fence(q);fds.append(fd);group.append(fd);fence_identity(p,q,fd,parent['pid'])
                children.append((i,group,None))
            validate_shared(m,before_reservation=False)
            for k,(i,group,_) in enumerate(children):
                d=R/f'shard-{i}'
                if stop[0]:
                    m.save(d/'launch-hold.safe.json',{'status':'HOLD_PARENT_STOP_BEFORE_LAUNCH','real_orders':0})
                    continue
                gate_r,gate_w=os.pipe()
                ticket={'schema':'PFR_DUAL30_CHILD_LAUNCH_V2','scope':RUN_SCOPE,'pair_attempt_sha':sha(R/'pair-attempt.json'),'binding_sha':sha(d/'binding.private.json'),'shard':i,'fds':group,'gate_fd':gate_r,'parent':parent}
                proc=None
                try:
                    m.save(d/'launch-ticket.private.json',ticket)
                    proc=popen([sys.executable,str(R/'runtime.py'),'worker',str(i),','.join(map(str,group)),str(gate_r)],
                               pass_fds=(*group,gate_r),stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,close_fds=True)
                    children[k]=(i,group,proc)
                    m.save(d/'launch-go.private.json',{'schema':'PFR_DUAL30_CHILD_GO_V2','launch_ticket_sha':sha(d/'launch-ticket.private.json'),'child':process_identity(proc.pid)})
                    os.write(gate_w,b'G') # after immutable durable GO receipt
                except Exception:
                    m.save(d/'launch-hold.safe.json',{'status':'HOLD_CHILD_LAUNCH','real_orders':0})
                    if proc is not None and proc.poll() is None:proc.terminate()
                finally:os.close(gate_r);os.close(gate_w)
        finally:
            for fd in fds:os.close(fd)
        deadline=pair['started_mono_ns']+(DURATION+90)*10**9
        while any(proc is not None and proc.poll() is None for _,_,proc in children):
            if stop[0] or time.monotonic_ns()>=deadline:break
            time.sleep(.05)
        for i,_,proc in children:
            if proc is None:continue
            if proc.poll() is None:proc.terminate()
        grace=time.monotonic_ns()+10*10**9
        while any(proc is not None and proc.poll() is None for _,_,proc in children) and time.monotonic_ns()<grace:time.sleep(.05)
        for i,_,proc in children:
            if proc is None:continue
            if proc.poll() is None:proc.kill()
            try:codes[i]=proc.wait(timeout=5)
            except subprocess.TimeoutExpired:codes[i]=None
    finally:
        # A preparation or coordinator failure must not leave a surviving child.
        for i,_,proc in children:
            if proc is not None and proc.poll() is None:
                proc.terminate()
                try:codes[i]=proc.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    try:codes[i]=proc.wait(timeout=5)
                    except subprocess.TimeoutExpired:pass
        signal.signal(signal.SIGTERM,old_term);signal.signal(signal.SIGINT,old_int)
        m.save(R/'pair-terminal.safe.json',{'status':'PAIR_CHILDREN_TERMINAL_SEE_INDEPENDENT_SHARD_RECEIPTS','exit_codes':codes,'stop_requested':stop[0],'real_orders':0,'raw_market_values_output':0,'economic_values_output':0})
    return {'status':'PAIR_CHILDREN_TERMINAL_SEE_INDEPENDENT_SHARD_RECEIPTS','shards':2,'exit_codes':codes}
def worker(m,i,fds,gate_fd):
    """Reuses R3 run unchanged; patch module-local callbacks only in isolated child.
    m.R must not be changed until all original predecessor references are bound.
    """
    need(type(i)is int and i in (0,1) and len(fds)==len(set(fds))==WIDTH,'WORKER_ID')
    need(type(gate_fd)is int and gate_fd not in fds and stat.S_ISFIFO(os.fstat(gate_fd).st_mode),'PARENT_GATE_FD')
    try:
        ready,_,_=select.select([gate_fd],[],[],5)
        need(bool(ready) and os.read(gate_fd,1)==b'G','PARENT_GATE_NOT_RELEASED')
    finally:os.close(gate_fd)
    pair=active_pair(m,i,fds,gate_fd)
    cfg=validate_shared(m,before_reservation=False);z=cfg['shards'][i];d=R/f'shard-{i}'
    want=binding(m,cfg,i)
    need(strict_equal(m.private(d/'binding.private.json'),want) and strict_equal(m.private(R/'pair-run-authorized.private.json'),root_run_auth(m,cfg)),'SHARD_AUTH')
    need(type(pair.get('connections_reserved'))is int and pair['connections_reserved']==2 and type(pair.get('retries'))is int and pair['retries']==0,'PAIR_RESERVATION')
    p,t,s,j,b,parse=m.modules();owned=dict(zip(z['symbols'],fds))
    for q,fd in owned.items():fence_identity(p,q,fd,pair['parent']['pid'])
    # All inherited fd paths verified, own shard retains custody until run exits.
    original_safe=m.safe_dir; original_host=m.host_guard; original_modules=m.modules
    original_r=m.R; original_run=m.RUN_SCOPE; original_auth=m.auth; original_remaining=m.remaining
    def pinned_proof(_cfg=None,*args,**kwargs):
        # Restore original globals during full shared proof to avoid changing
        # the pinned R3 predecessor auth or source closure semantics.
        old=m.R,m.RUN_SCOPE,m.host_guard,m.modules,m.auth
        try:
            m.R=original_r;m.RUN_SCOPE=original_run;m.host_guard=original_host;m.modules=original_modules;m.auth=original_auth
            active_pair(m,i,fds,gate_fd)
            current=validate_shared(m,before_reservation=False)
            need(strict_equal(current,cfg),'SHARED_PRELOCK_CHANGED')
            need(strict_equal(m.private(d/'binding.private.json'),want) and strict_equal(m.private(R/'pair-run-authorized.private.json'),root_run_auth(m,cfg)),'SHARD_AUTH_CHANGED')
            for q,fd in owned.items():fence_identity(p,q,fd,pair['parent']['pid'])
        finally:m.R,m.RUN_SCOPE,m.host_guard,m.modules,m.auth=old
    def inherited_fence(symbol):
        need(symbol in owned,'FOREIGN_SHARD_FENCE');fence_identity(p,symbol,owned[symbol],pair['parent']['pid']);return os.dup(owned[symbol])
    p.shared_fence=inherited_fence
    m.save(d/'worker-start.private.json',{'schema':'PFR_DUAL30_WORKER_START_V2','launch_go_sha':sha(d/'launch-go.private.json'),'child':process_identity(os.getpid()),'boot':pair['boot']})
    shard_cfg={**cfg,'symbols':z['symbols']}
    shard_auth={'scope':RUN_SCOPE,'code_pins':code_pins(),'binding_private_sha':sha(d/'binding.private.json')}
    m.save(d/'batch-prelock.private.json',shard_cfg)
    m.save(d/'run-authorized.json',{**shard_auth,'selected_count':WIDTH,'prelock_private_sha':sha(d/'batch-prelock.private.json')})
    m.R=d;m.RUN_SCOPE=RUN_SCOPE;m.host_guard=pinned_proof;m.directory_proof=pinned_proof
    m.config=lambda:((p,t,s,j,b,parse),shard_cfg)
    m.auth=lambda scope:shard_auth
    def guarded_remaining(c):
        active_pair(m,i,fds,gate_fd)
        return original_remaining(c)
    m.remaining=guarded_remaining
    result=None
    try:
        result=m.run();return result
    finally:
        for fd in owned.values():os.close(fd)
        m.save(d/'worker-terminal.safe.json',{'status':'WORKER_RETURNED_SEE_INDEPENDENT_SOURCE_TERMINAL' if result is not None else 'UNKNOWN_WORKER_EXCEPTION','real_orders':0})
def main(argv):
    os.umask(0o077);sys.dont_write_bytecode=True
    need(argv and argv[0] in ('directory','run','worker'),'EXPLICIT_MODE')
    m=r3_module()
    if argv==['directory']:return directory(m)
    if argv==['run']:return start(m)
    if len(argv)==4 and argv[0]=='worker':return worker(m,int(argv[1]),tuple(map(int,argv[2].split(','))),int(argv[3]))
    raise ValueError('MODE')
if __name__=='__main__':
    try:
        result=main(sys.argv[1:])
        print(json.dumps(result,sort_keys=True))
        sys.exit(0 if result.get('status','').startswith('PASS_') or result.get('status')=='PAIR_CHILDREN_TERMINAL_SEE_INDEPENDENT_SHARD_RECEIPTS' else 78)
    except Exception:
        # No assumption about network activity if child died after startup.
        # Pair receipt/exit status is not a replacement for actual R3 terminal.
        print('HOLD_DUAL30_LOCAL_PREPARATION_OR_AUTH');sys.exit(78)

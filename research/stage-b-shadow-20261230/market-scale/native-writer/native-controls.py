import ast, hashlib, json, os, sqlite3, subprocess, sys, time
from contextlib import ExitStack
from decimal import Decimal, InvalidOperation
from pathlib import Path
import journal_candidate as J, shared_bridge as B, scale as S
ROOT=Path(__file__).resolve().parent
J.R=ROOT
PINS={'journal_candidate.py':'7a337880a140beceb53697be572e632d2b259d25d0b903e6f015689665756fc1','shared_bridge.py':'e5e6eca28a377fe9e9292ad9902f99c76ad00514edf9295f4c730fabf691cf74','scale.py':'0c11a43b8b7ab80118bae052a3b12e3a2425eab88c6e4fb88039eadb4f0dba35','capture.py':'4bcc7e9380e7a1b3fa449b90a4d2f8d774000da24961c69e3fe678cb2455d0b3','parser.py':'f7b44eea4418b804c6660ae383a049110151671afae66ebcaac6e87a1da69ab6'}
assert all(hashlib.sha256((ROOT/n).read_bytes()).hexdigest()==h for n,h in PINS.items())
ns={'json':json,'Decimal':Decimal,'InvalidOperation':InvalidOperation}
nodes=[]
for node in ast.parse((ROOT/'capture.py').read_text()).body:
    if isinstance(node,ast.Assign) and any(isinstance(x,ast.Name) and x.id=='ERRORS' for x in node.targets):nodes.append(node)
    if isinstance(node,(ast.ClassDef,ast.FunctionDef)) and node.name in ('ContractError','need','safe_json'):nodes.append(node)
exec(compile(ast.Module(body=nodes,type_ignores=[]),'<pinned>','exec'),ns)
exec(compile((ROOT/'parser.py').read_text(),'<pinned>','exec'),ns)
parse,safe=ns['validate'],ns['safe_json']
T=1700000040000
def route(symbol,shard='SYNTH-SHARD',product='SPOT'):
    return B.BoundRoute(shard,(product,symbol),'fixture:'+product+':'+symbol,symbol,symbol.lower()+'@kline_1m',parse,safe,lambda raw:raw.get('s')==symbol and (product!='UM' or raw.get('st')==1))
def wire(r,t=T,closed=True,bad=False):
    sym='WRONG' if bad else r.symbol
    raw={'e':'kline','E':t+60000,'s':sym,'k':{'s':sym,'t':t,'T':t+59999,'i':'1m','x':closed,'o':'1','h':'2','l':'1','c':'2','v':'3','q':'4'}}
    if r.market_key[0]=='UM':raw['st']=1
    return json.dumps({'stream':r.stream,'data':raw},indent=1)
def advance(state,event):
    return {'state':{'count':(state or {'count':0})['count']+1},'receipt':{'index':event['record_index']}}
def clock():return time.monotonic_ns(),time.time_ns(),0
def path(name):return ROOT/(name+'.sqlite')
def start(r,p):J.init(p,'SYNTHETIC_CONTROL',100,source=r.source)
def query(r,p,q):
    with J.opened(p,'ro',source=r.source) as db:return db.execute(q).fetchall()
def sub(mode,name,symbol):
    return subprocess.run([sys.executable,'-B',__file__,mode,name,symbol],check=False,capture_output=True,timeout=20)
def observe(w,r,t=T,hook=None):return w.observe(wire(r,t),time.time_ns(),time.monotonic_ns(),advance,hook=hook)
if len(sys.argv)>1:
    mode,name,sym=sys.argv[1:]
    r=route(sym);p=path(name)
    try:
        with r.writer(J,p,*clock()) as w:
            if mode=='busy':raise SystemExit(99)
            def hook(stage):
                if stage==mode:os._exit(77)
            observe(w,r,hook=hook)
    except J.JournalError as ex:
        if mode=='busy' and str(ex)=='WRITER_BUSY':raise SystemExit(19)
        raise
    raise SystemExit(98)
checks=[]
def ck(name,ok):
    if not ok:raise AssertionError(name)
    checks.append(name)
def fsync_file(p):
    fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW)
    try:os.fsync(fd)
    finally:os.close(fd)
a,b=route('FIXA'),route('FIXB')
aa,bb=path('lane-a'),path('lane-b')
start(a,aa);start(b,bb)
# actual filesystem directory + file fsync (additional isolated test, not a changed journal contract)
fd=os.open(ROOT,os.O_RDONLY|os.O_DIRECTORY);os.fsync(fd);os.close(fd)
cn,cw,lw=clock()
with a.writer(J,aa,cn,cw,lw) as wa,b.writer(J,bb,cn,cw,lw) as wb:
    ck('real flock second process excluded',sub('busy','lane-a','FIXA').returncode==19)
    ck('independent lane opened while first owned',wa.generation==wb.generation==1)
    with J.opened(aa,source=a.source) as db:
        ck('sqlite full delete',db.execute('PRAGMA synchronous').fetchone()==(2,) and db.execute('PRAGMA journal_mode').fetchone()==('delete',))
    br=B.SharedReceiveBridge([B.Lane(a,wa,advance),B.Lane(b,wb,advance)],safe)
    def recv(r,*args,**kwargs):return br.receive_once(lambda:wire(r,*args,**kwargs))['status']
    ck('first actual commit',recv(a)=='COMMITTED_SHARED_OBSERVATION_AND_CONSUMER')
    def nextrecv():
        ck('cross connection prior durable witness',query(a,aa,'SELECT COUNT(witness_mono) FROM observations')==[(1,)])
        return wire(b)
    ck('peer actual commit',br.receive_once(nextrecv)['status']=='COMMITTED_SHARED_OBSERVATION_AND_CONSUMER')
    ck('same bar replay no new receipt',recv(a)=='REPLAY_NO_RECOMPUTE' and query(a,aa,'SELECT COUNT(*) FROM observations')==[(1,)])
    ck('unclosed not inserted',recv(a,closed=False)=='UNCLOSED_NOT_STORED')
    ck('gap new segment',recv(a,T+120000)=='COMMITTED_SHARED_OBSERVATION_AND_CONSUMER' and query(a,aa,'SELECT state,last_index FROM segments')==[('GAP',1),('ACTIVE',1)])
    ck('local hold',recv(a,T+180000,bad=True)=='HOLD_SOURCE_CONTRACT')
    ck('held lane skipped',recv(a,T+180000)=='SKIP_BLOCKED_SYMBOL')
    ck('peer still progresses',recv(b,T+60000)=='COMMITTED_SHARED_OBSERVATION_AND_CONSUMER')
    ck('outer canonical retained',json.loads(query(b,bb,'SELECT envelope FROM observations LIMIT 1')[0][0])['combined_wire_text']==wire(b))
fsync_file(aa);fsync_file(bb)
ck('clean reopen source and witness',J.status(bb,source=b.source)['persisted_commit_witnesses']==2)
try:
    with J.opened(bb,'ro',source=a.source):pass
except J.JournalError as e:ck('wrong source refused',str(e)=='DB_META')
else:raise AssertionError('binding')
# Three independent subprocess exits, each same file fresh generation and matching source.
crash=[]
for k,mode in enumerate(('before_commit','after_commit','before_witness_commit')):
    r=route('CRASH'+str(k));n='crash-'+str(k);p=path(n)
    start(r,p)
    result=sub(mode,n,r.symbol)
    ck(mode+' actual process exit',result.returncode==77)
    n_old=0 if mode=='before_commit' else 1
    v=J.status(p,source=r.source)
    ck(mode+' SQLite crash recovery',v['sqlite_integrity_pass'] and v['closed_unique_records']==n_old and v['persisted_commit_witnesses']==0)
    with r.writer(J,p,*clock()) as w:
        ck(mode+' generation fence',w.generation==2 and query(r,p,'SELECT state FROM sessions WHERE generation=1')==[('INTERRUPTED',)])
        if n_old:
            ck(mode+' replay does not invent witness',observe(w,r)['status']=='REPLAY_NO_RECOMPUTE' and query(r,p,'SELECT COUNT(witness_mono) FROM observations')==[(0,)])
        ck(mode+' new generation independent commit',observe(w,r,T+60000)['status']=='COMMITTED_SHARED_OBSERVATION_AND_CONSUMER')
        ck(mode+' no state splice',query(r,p,'SELECT last_index FROM segments WHERE generation=2')==[(1,)])
    fsync_file(p)
    v=J.status(p,source=r.source)
    ck(mode+' final integrity retained tail',v['sqlite_integrity_pass'] and v['persisted_commit_witnesses']==1 and v['closed_unique_records']==n_old+1 and not v['active_sessions'])
    crash.append({'mode':mode,'abrupt_exit':77,'rows':v['closed_unique_records'],'witnesses':v['persisted_commit_witnesses']})
# R2 actual catalog/plan + existing R1 bridge and actual per-lane Writer on one process.
def meta(j,product):
    return {'symbol':f'FIX{j:04d}TESTQ','baseAsset':f'FIX{j:04d}','quoteAsset':'TESTQ','status':'TRADING','isSpotTradingAllowed':True,'marginAsset':'TESTQ','contractType':'PERPETUAL','filters':[{'filterType':'PRICE_FILTER','tickSize':'0.1'},{'filterType':'LOT_SIZE','stepSize':'0.01'}]}
items=S.catalog('SPOT',[meta(j,'SPOT') for j in range(15)],T)+S.catalog('UM',[meta(j,'UM') for j in range(15,30)],T)
plans,defer=S.plan(items,64,30)
ck('R2 two shard thirty instruments',len(plans)==2 and not defer and sum(len(xs) for _,xs in plans)==30)
t0=time.perf_counter();witnesses=0
for i,(prod,xs) in enumerate(plans):
    with ExitStack() as stack:
        cn,cw,lw=clock();lanes=[]
        for x in xs:
            r=route(x.symbol,'SYNTH-SHARD-'+str(i),prod[0]);p=path('scale-'+str(i)+'-'+x.symbol);start(r,p)
            w=stack.enter_context(r.writer(J,p,cn,cw,lw));lanes.append(B.Lane(r,w,advance))
        bridge=B.SharedReceiveBridge(lanes,safe)
        for offset in (0,60000):
            for l in lanes:
                assert bridge.receive_once(lambda:wire(l.route,T+offset))['status']=='COMMITTED_SHARED_OBSERVATION_AND_CONSUMER'
        for l in lanes:
            v=J.status(l.writer.path,source=l.route.source)
            assert v['persisted_commit_witnesses']==2 and v['sqlite_integrity_pass']
            witnesses+=2
ck('batch 60 actual durable committed witness receipts',witnesses==60)
result={'status':'PASS_NATIVE_SYNTHETIC_DISK_ONLY','checks':len(checks),'check_ids':checks,'pins':PINS,'sqlite_version':sqlite3.sqlite_version,'native_path_kind':'WSL_EXT4','source_count':30,'shards':2,'batch_witnesses':witnesses,'batch_wall_s':round(time.perf_counter()-t0,4),'crash':crash,'explicit_file_and_directory_fsync_test':True,'kernel_fsync_trace':'NOT_RUN_STRACE_ABSENT','power_loss':'NOT_RUN','actual_network_requests':0,'raw_market_values':0,'orders':0}
out=ROOT/'technical-receipt.json'
with out.open('x') as f:json.dump(result,f,sort_keys=True,indent=2);f.flush();os.fsync(f.fileno())
print(json.dumps(result,sort_keys=True))

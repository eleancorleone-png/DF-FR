"""Read-only actual SQLite :memory: control seam; no native DB paths/locks.
Executes exact candidate SQL via AST extraction of init transaction body,
and Writer.observe/opened/status with real independent SQLite connections.
Monkeypatch path/open only; generation seeded (native __enter__ NOT_RUN).
"""
import ast, hashlib, types, sqlite3, time, json
from decimal import Decimal,InvalidOperation
from pathlib import Path
def test(old,journal,bridge_source,capture,parser_source):
    J=types.ModuleType('candidate_journal');exec(compile(journal,'<candidate-journal>','exec'),J.__dict__)
    B=types.ModuleType('candidate_bridge');exec(compile(bridge_source,'<candidate-bridge>','exec'),B.__dict__)
    ns={'json':json,'Decimal':Decimal,'InvalidOperation':InvalidOperation}
    keep=[]
    for n in ast.parse(capture).body:
        if isinstance(n,ast.Assign) and any(isinstance(x,ast.Name) and x.id=='ERRORS' for x in n.targets):keep.append(n)
        if isinstance(n,(ast.ClassDef,ast.FunctionDef)) and n.name in ('ContractError','need','safe_json'):keep.append(n)
    exec(compile(ast.Module(body=keep,type_ignores=[]),'<pinned-parser-primitives>','exec'),ns)
    exec(compile(parser_source,'<pinned-parser>','exec'),ns)
    parser=ns['validate'];safe=ns['safe_json'];dbs={}
    init_node=next(n for n in ast.parse(journal).body if isinstance(n,ast.FunctionDef) and n.name=='init')
    transaction=next(n.body for n in init_node.body if isinstance(n,ast.Try))
    init_transaction=compile(ast.Module(body=transaction,type_ignores=[]),'<exact-init-transaction-body>','exec')
    class Proxy:
        def __init__(self,db):self.db=db
        def __getattr__(self,k):return getattr(self.db,k)
        def close(self):
            if self.db.in_transaction:self.db.rollback()
    def check_path(p,exists=True):return Path(p)
    def raw_connect(p,mode):return Proxy(dbs[str(p)])
    J.check_path=check_path;J.raw_connect=raw_connect
    def create(path,source,cn,cw,lw):
        db=sqlite3.connect(':memory:',isolation_level=None)
        db.execute('PRAGMA foreign_keys=ON');dbs[str(path)]=db
        exec(init_transaction,{**J.__dict__,'db':db,'scope':'SYNTHETIC_CONTROL','source':source,'capacity':100})
        db.execute("INSERT INTO sessions VALUES(1,'ACTIVE',?,?,?,?)",(cn,cw,lw,cn))
        return db
    # Paths are inert in the seam; no actual open or flock called.
    prefix='/fixture-memory-only/'
    common_clock=(time.monotonic_ns()-100,time.time_ns(),0)
    def lane(symbol,index,shard='SYNTH-SPOT',product='SPOT',clock=common_clock):
        route=B.BoundRoute(shard,(product,symbol),'fixture:'+product+':'+symbol,symbol,symbol.lower()+'@kline_1m',parser,safe,lambda q:q.get('s')==symbol)
        cn,cw,lw=clock
        path=prefix+str(index)+'.sqlite';db=create(path,route.source,cn,cw,lw)
        w=route.writer(J,path,cn,cw,lw);w.fd=-1;w.generation=1 # synthetic session seeded, no native lock
        def advance(state,event):
            state=state or {'count':0}
            return {'state':{'count':state['count']+1},'receipt':{'symbol':symbol,'index':event['record_index']}}
        return B.Lane(route,w,advance),db
    checks=0
    def ck(x):
        nonlocal checks
        if not x:raise AssertionError('CONTROL_%d'%checks)
        checks+=1
    a,da=lane('FIXA',1); b,db=lane('FIXB',2)
    def bridge(lanes):return B.SharedReceiveBridge(lanes,safe)
    t=1_700_000_040_000
    def wire(l,label=t,closed=True,override_symbol=None):
        symbol=override_symbol or l.route.symbol
        q={'e':'kline','E':label+60000,'s':symbol,'k':{'s':symbol,'t':label,'T':label+59999,'i':'1m','x':closed,'o':'1','h':'2','l':'1','c':'2','v':'3','q':'4'}}
        # Keep spacing exact for raw outer evidence.
        return json.dumps({'stream':l.route.stream,'data':q},indent=1)
    def receive(br,frame):return br.receive_once(lambda:frame)
    br=bridge([a,b])
    first_a=wire(a);first_b=wire(b)
    ck(receive(br,first_a)['status']=='COMMITTED_SHARED_OBSERVATION_AND_CONSUMER')
    # New recv callback observes committed prior row/witness via SQL before returning.
    callback_seen=[]
    def recv_second():
        callback_seen.append(da.execute('SELECT COUNT(witness_mono) FROM observations').fetchone()[0])
        return first_b
    ck(br.receive_once(recv_second)['status']=='COMMITTED_SHARED_OBSERVATION_AND_CONSUMER' and callback_seen==[1])
    ck(da.execute('SELECT open_ms FROM observations').fetchall()==[(t,)] and db.execute('SELECT open_ms FROM observations').fetchall()==[(t,)])
    for d,raw in [(da,first_a),(db,first_b)]:
        envelope,receipt,witness,rx=d.execute('SELECT envelope,receipt,witness_mono,received_mono FROM observations').fetchone()
        ck(json.loads(envelope)['combined_wire_text']==raw and json.loads(envelope)['wire_text']!=raw and witness>rx and json.loads(receipt)['index']==1)
    ck(receive(br,wire(a,closed=False))['status']=='UNCLOSED_NOT_STORED')
    ck(receive(br,wire(a,t+60000))['status']=='COMMITTED_SHARED_OBSERVATION_AND_CONSUMER')
    ck(receive(br,first_a)['status']=='REPLAY_NO_RECOMPUTE')
    ck(da.execute('SELECT COUNT(*) FROM observations').fetchone()==(2,))
    ck(receive(br,wire(a,t+180000))['status']=='COMMITTED_SHARED_OBSERVATION_AND_CONSUMER')
    ck(da.execute('SELECT state,last_index FROM segments ORDER BY segment').fetchall()==[('GAP',2),('ACTIVE',1)])
    ck(db.execute('SELECT state,last_index FROM segments').fetchall()==[('ACTIVE',1)])
    # Module globals can differ during explicit instance use without mis-binding.
    J.SOURCE='fixture:legacy-global'
    ck(receive(br,wire(b,t+60000))['status']=='COMMITTED_SHARED_OBSERVATION_AND_CONSUMER')
    ck(J.status(b.writer.path,source=b.route.source)['persisted_commit_witnesses']==2)
    try:
        with J.opened(b.writer.path,source=a.route.source):pass
    except J.JournalError as e:ck(str(e)=='DB_META')
    else:ck(False)
    ck(da.execute('SELECT source FROM meta').fetchone()==(a.route.source,) and db.execute('SELECT source FROM meta').fetchone()==(b.route.source,))
    # Routed invalid payload is a local source HOLD; peer still runs.
    ck(receive(br,wire(a,t+240000,override_symbol=b.route.symbol))['status']=='HOLD_SOURCE_CONTRACT')
    ck(receive(br,wire(a,t+240000))['status']=='SKIP_BLOCKED_SYMBOL')
    ck(receive(br,wire(b,t+120000))['status']=='COMMITTED_SHARED_OBSERVATION_AND_CONSUMER')
    ck(da.execute('SELECT state FROM sessions').fetchone()==('HOLD',) and db.execute('SELECT state FROM sessions').fetchone()==('ACTIVE',))
    # A missing previous witness is uncertainty, so no further recv in shard.
    db.execute('UPDATE observations SET witness_mono=NULL WHERE seq=(SELECT MAX(seq) FROM observations)')
    ck(receive(br,wire(b,t+180000))['status']=='SHARD_HOLD_WRITER_OR_WITNESS_UNKNOWN')
    called=[]
    ck(br.receive_once(lambda:called.append(1))['status']=='SHARD_ALREADY_HELD' and not called)
    # Structural open/init/entry backwards compatibility: default is runtime SOURCE.
    lc,dc=lane('FIXC',3);J.SOURCE=lc.route.source;J.validator=lambda:lc.route.validate
    oldw=J.Writer(lc.writer.path,lc.writer.cn,lc.writer.cw,lc.writer.lw);oldw.fd=-1;oldw.generation=1
    ck(oldw.source==lc.route.source and oldw.valid==lc.route.validate)
    ck(oldw.observe(wire(lc),time.time_ns(),time.monotonic_ns(),lc.advance)['status']=='COMMITTED_SHARED_OBSERVATION_AND_CONSUMER')
    ck(J.status(lc.writer.path)['persisted_commit_witnesses']==1)
    try:J.Writer(lc.writer.path,1,2,0,source=lc.route.source)
    except J.JournalError as e:ck(str(e)=='SOURCE_VALIDATOR_PAIR')
    else:ck(False)
    try:J.Writer(lc.writer.path,1,2,0,validator_fn=lc.route.validate)
    except J.JournalError as e:ck(str(e)=='SOURCE_VALIDATOR_PAIR')
    else:ck(False)
    # Binding rejects reused writer, even if route metadata looks plausible.
    try:bridge([B.Lane(a.route,b.writer,a.advance)])
    except B.BridgeError:ck(True)
    else:ck(False)
    # Unbound wrapper and duplicate JSON are shard failures before calls.
    ld,dd=lane('FIXD',4);bd=bridge([ld])
    ck(receive(bd,'{"stream":"alien","data":{}}')['status']=='SHARD_HOLD_UNBOUND_COMBINED_FRAME')
    le,de=lane('FIXE',5);be=bridge([le])
    ck(receive(be,'{"stream":"'+le.route.stream+'","stream":"'+le.route.stream+'","data":{}}')['status']=='SHARD_HOLD_UNBOUND_COMBINED_FRAME')
    ck(dd.execute('SELECT COUNT(*) FROM observations').fetchone()==(0,) and de.execute('SELECT COUNT(*) FROM observations').fetchone()==(0,))
    lf,df=lane('FIXF',6,clock=(common_clock[0]+1,common_clock[1],common_clock[2]))
    lg,dg=lane('FIXG',7)
    try:bridge([lf,lg])
    except B.BridgeError as e:ck(str(e)=='SHARD_SCOPE_OR_EPOCH')
    else:ck(False)
    bh=bridge([lg]);nested=[]
    def reentrant_recv():
        nested.append(bh.receive_once(lambda:wire(lg))['status'])
        return wire(lg)
    ck(bh.receive_once(reentrant_recv)['status']=='SHARD_HOLD_REENTRANT' and nested==['SHARD_HOLD_REENTRANT'])
    ck(dg.execute('SELECT COUNT(*) FROM observations').fetchone()==(0,))
    # All original schema statements preserve exact SQL shape byte-for-byte.
    def sql_strings(src):
        return [n.value for n in ast.walk(ast.parse(src)) if isinstance(n,ast.Constant) and isinstance(n.value,str) and any(k in n.value for k in ('CREATE TABLE','INSERT INTO sessions','UPDATE sessions','CREATE INDEX'))]
    ck(sql_strings(old)==sql_strings(journal))
    print(json.dumps({'scope':'SQLITE_MEMORY_ONLY','checks':checks,'existing_writer_observe_called':True,'actual_sqlite_constraints_transactions':True,'exact_outer_closed_row_retained_in_memory':True,'native_file_init':'NOT_RUN','native_writer_flock':'NOT_RUN','durable_commit_witnesses':0,'generation_recovery_native':'NOT_RUN','raw_market_data':0,'actual_connections':0,'real_orders':0,'source_journal_sha256':hashlib.sha256(old.encode()).hexdigest(),'candidate_journal_sha256':hashlib.sha256(journal.encode()).hexdigest(),'bridge_sha256':hashlib.sha256(bridge_source.encode()).hexdigest()},sort_keys=True))

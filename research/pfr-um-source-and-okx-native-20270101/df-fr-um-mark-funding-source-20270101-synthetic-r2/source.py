"""Synthetic-only generalized existing mark journal + bounded funding reply
adapter. No socket creation/network/account endpoints/actual deployment.
One caller-provided serial feed; no alternate market pipeline."""
from pathlib import Path
import ast,types,os,sys,stat,json,hashlib,time,sqlite3,shutil,copy,re
from contextlib import contextmanager
from decimal import Decimal
from urllib.parse import urlencode
H=Path.home()
MARK=H/'df-fr-usdm-mark-field-service-r2-20261229-private/service.py'
OLD=H/'df-fr-usdm-arrival-synthetic-20261229-private/usdm-service-r1/service.py'
PARSER=H/'df-fr-usdm-arrival-synthetic-20261229-private/usdm-live-r2.py'
COMBINED=H/'df-fr-pfr-spot-preheat-resident-20270101-private-r3/combined.py'
UM=H/'df-fr-market-scale-um-contract-r1b-20261230-private/um-contract.py'
SCALE=H/'df-fr-market-scale-native-20261230-synthetic/scale.py'
ADMISSION=H/'df-fr-um-causal-reference-admission-20270101-synthetic-r2/admission.py'
PINS={MARK:'54ddd04675f5a583ec161684d0d30d1fbf0fd2abe0f2f7e9125cad8d29d3089c',OLD:'e71aea697d4e575a37273b9abf8add0389e4c28e720659a56dbf0bb5efcd4f47',PARSER:'ce9f99a320f3150971e130255c1d07679f32a492afdfb3a60c7be5b1876e73f1',COMBINED:'14f733f33f3ea3ad72ed3a31833bcc6388a351e7a6fa854a1b3332f712d84ed8',UM:'aa7ce1d8dd8d629f60acf2992b296734a9b6e0d97b547c0990158bc0b2197da5',SCALE:'0c11a43b8b7ab80118bae052a3b12e3a2425eab88c6e4fb88039eadb4f0dba35',ADMISSION:'e36bc008b88d68c2c527e75246ba9faf0601f7c7a7f9c1aa6b78c6a82d16f510'}
SCOPE='SYNTHETIC_CONTROL'
MARK_WS='wss://fstream.binance.com/market/stream?streams='
HISTORY_GET='https://fapi.binance.com/fapi/v1/fundingRate'
MAX_HISTORY_BYTES=64*1024
MAX_LANES=30
def need(v,c='SYNTHETIC_SOURCE_HOLD'):
    if not v:raise ValueError(c)
def src(p):
    need(p.resolve()==p and p.is_file() and not p.is_symlink() and hashlib.sha256(p.read_bytes()).hexdigest()==PINS[p],'CODE_PIN');return p.read_text()
def funcs(raw,names):
    n=[f for f in ast.parse(raw).body if isinstance(f,ast.FunctionDef) and f.name in names];need({f.name for f in n}==names,'FUNCTION_PIN');return n
def exec_funcs(raw,names,ns):
    exec(compile(ast.Module(body=funcs(raw,names),type_ignores=[]),'pinned-source-functions','exec'),ns);return ns
def once(raw,a,b):
    need(raw.count(a)==1,'PATCH_ANCHOR');return raw.replace(a,b,1)
def digest(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()
def raw_digest(x):return hashlib.sha256(x).hexdigest()
def fixture_root(p):
    # Synthetic temporary root only. No original source DB path accepted.
    need(type(p)is PosixPath and p==p.resolve() and p.is_dir() and not p.is_symlink() and p.name.startswith('synthetic-mark-') and stat.S_IMODE(p.stat().st_mode)==0o700 and p.stat().st_uid==os.getuid(),'SYNTHETIC_ROOT')
    need(not any(p.iterdir()),'NEW_ONE_SHOT_ROOT')
from pathlib import PosixPath
def load(p,name):
    import importlib.util
    src(p);spec=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(spec);sys.modules[name]=m;spec.loader.exec_module(m);return m
def existing():
    for p in PINS:src(p)
    strict=exec_funcs(src(PARSER),{'need','safe_json'},{'json':json})['safe_json']
    sync=exec_funcs(src(OLD),{'sync_dir'},{'os':os})['sync_dir']
    save=exec_funcs(src(COMBINED),{'safe_dir','save'},{'os':os,'stat':stat,'json':json,'need':need})['save']
    return load(UM,'pinned_um_mark_route'),load(SCALE,'pinned_um_mark_catalog'),strict,sync,save
def mark_module(root,lane,symbol,source,stream,listing,strict,sync):
    raw=src(MARK)
    # Exact existing mark parser, journal schema and capture/witness
    # implementation. Only bind original symbol+source and unwrap mark
    # combined envelope; retain original outer wire in existing raw column.
    raw=once(raw,"d=G.D.safe_json(wire)","outer=G.D.safe_json(wire)\n need(type(outer)is dict and set(outer)=={'stream','data'} and outer['stream']==STREAM and type(outer['data'])is dict,'COMBINED_MARK_ENVELOPE')\n d=outer['data']")
    raw=once(raw,"d['s']=='SOLUSDT'","d['s']==SYMBOL")
    raw=once(raw,"10**12<=d['E']<10**13","max(10**12,LISTING)<=d['E']<10**13")
    # Missing prior witness is a hard block (not quality-only continuation).
    raw=once(raw,"if db.execute('SELECT 1 FROM observations WHERE witness_mono IS NULL LIMIT 1').fetchone():bump(db,'prior_missing_witness')","need(not db.execute('SELECT 1 FROM observations WHERE witness_mono IS NULL LIMIT 1').fetchone(),'PRIOR_MISSING_WITNESS')")
    names={'need','decimal','parse','canonical','connect','bump','begin','end','capture'}
    def pri(p):
        need(p==lane and p.resolve()==lane and p.parent==root and p.is_dir() and not p.is_symlink() and stat.S_IMODE(p.stat().st_mode)==0o700 and p.stat().st_uid==os.getuid(),'LANE_ROOT')
    env={'os':os,'stat':stat,'json':json,'time':time,'sqlite3':sqlite3,'shutil':shutil,'Decimal':Decimal,'contextmanager':contextmanager,'G':types.SimpleNamespace(D=types.SimpleNamespace(safe_json=strict),sync_dir=sync),'ROOT':root,'SOURCE':source,'SYMBOL':symbol,'STREAM':stream,'LISTING':listing,'APP':0x44464D4B,'VERSION':1,'CAP':250000,'RESERVE':2*1024**3,'FIELD':'MARK_INDEX_INDICATIVE_FUNDING','GAP_MS':9000,'pri':pri}
    return types.SimpleNamespace(**exec_funcs(raw,names,env))
def plan(U,S,pair,symbols,*,mono,wall,boot,clock):
    U.require_same_pair(S,pair)
    need(type(symbols)is tuple and 0<len(symbols)<=MAX_LANES and len(set(symbols))==len(symbols),'SUBSCRIPTION_BOUND')
    rows=U.full_raw(pair.um_raw)['symbols']
    for symbol in symbols:
        need(pair.valid(symbol,mono,wall,boot,clock),'ROLE_STALE_OR_AMBIGUOUS')
        x=[x for x in rows if x['symbol']==symbol]
        need(len(x)==1,'DIRECTORY_UID');x=x[0]
        need(x.get('contractType')=='PERPETUAL' and x.get('status')=='TRADING' and x.get('quoteAsset')==x.get('marginAsset')=='USDT' and type(x.get('baseAsset'))is str and symbol==x['baseAsset']+'USDT' and x['baseAsset'] not in ('BTC','ETH','SOL'),'UM_SCOPE')
        need(type(x.get('onboardDate'))is int and x['onboardDate']>0,'LISTING_UNKNOWN')
    listing={x['symbol']:x['onboardDate'] for x in rows if x['symbol'] in symbols}
    streams=tuple(x.lower()+'@markPrice' for x in symbols) # documented default 3s
    url=MARK_WS+'/'.join(streams);need(all(len(url+'#lane='+x)<=1024 for x in symbols),'SOURCE_LENGTH')
    return {'scope':SCOPE,'symbols':symbols,'streams':streams,'listing':listing,'url':url,'directory_pair':pair,'boot':boot,'clock':clock}
def private_dir(path,parent=None):
    need(path.resolve()==path and path.is_dir() and not path.is_symlink() and stat.S_IMODE(path.stat().st_mode)==0o700 and path.stat().st_uid==os.getuid() and (parent is None or path.parent==parent),'PRIVATE_SCOPE_ROOT')
    st=path.stat();return [st.st_dev,st.st_ino]
class SourceAuthority:
    """Synthetic analogue of one already authorized source scope. Root must
    establish exactly one immutable authority before shards; no per-plan
    arbitrary fresh capture root, no new database/manager."""
    def __init__(self,root,U,S,pair,symbols,boot,clock,cn,cw,*,strict,sync,save):
        fixture_root(root);self.root=root;self.U=U;self.S=S;self.pair=pair;self._bound_pair=pair;self.boot=boot;self.clock=clock;self.cn=cn;self.cw=cw;self.strict=strict;self.sync=sync;self.save=save
        self.cfg=plan(U,S,pair,symbols,mono=cn,wall=cw,boot=boot,clock=clock)
        self.admission=load(ADMISSION,'pinned_um_typed_admission_r2')
        self.contracts={x:self.admission.product_from_pair(U,S,pair,x,cut_mono=cn,cut_wall=cw,boot=boot,clock=clock) for x in symbols}
        self.history_root=root/'history-reservations';self.lane_root=root/'lane-reservations'
        self.history_root.mkdir(mode=0o700);self.lane_root.mkdir(mode=0o700);sync(root)
        d={'scope':SCOPE,'authority_root':str(root),'authority_inode':private_dir(root),'history_inode':private_dir(self.history_root,root),'lane_inode':private_dir(self.lane_root,root),'directory_pair':{'um':pair.um.raw_sha256,'cm':pair.cm.raw_sha256},'symbols':list(symbols),'contracts':{x:c['contract_id'] for x,c in self.contracts.items()},'boot':boot,'clock':clock,'cut_mono':cn,'cut_wall':cw}
        self.manifest={**d,'scope_id':digest(d)};save(root/'authority.private.json',self.manifest)
        self.verify()
    def verify(self,*,full=True):
        m=self.manifest;need(m['scope_id']==digest({k:v for k,v in m.items() if k!='scope_id'}),'AUTHORITY_SCOPE_ID')
        need(m['authority_root']==str(self.root) and m['authority_inode']==private_dir(self.root) and m['history_inode']==private_dir(self.history_root,self.root) and m['lane_inode']==private_dir(self.lane_root,self.root),'AUTHORITY_INODE')
        p=self.root/'authority.private.json';st=p.lstat();need(stat.S_ISREG(st.st_mode) and st.st_uid==os.getuid() and stat.S_IMODE(st.st_mode)==0o600 and json.loads(p.read_bytes())==m,'AUTHORITY_READBACK')
        need(m['boot']==self.boot and m['clock']==self.clock and m['cut_mono']==self.cn and m['cut_wall']==self.cw and m['directory_pair']=={'um':self.pair.um.raw_sha256,'cm':self.pair.cm.raw_sha256},'AUTHORITY_CONTEXT')
        need(self.pair is self._bound_pair,'PAIR_OBJECT_CHANGED')
        if full:self.U.require_same_pair(self.S,self.pair)
        return m['scope_id']
    def contract(self,symbol):
        scope=self.verify();need(symbol in self.manifest['symbols'],'UNAUTHORIZED_SYMBOL')
        c=self.admission.product_from_pair(self.U,self.S,self.pair,symbol,cut_mono=self.cn,cut_wall=self.cw,boot=self.boot,clock=self.clock)
        need(c==self.contracts[symbol] and c['contract_id']==self.manifest['contracts'][symbol],'CONTRACT_AUTHORITY')
        return c
    def claim(self,root,symbol):
        scope=self.verify();c=self.contract(symbol);need(root.parent==self.root,'SHARD_OUTSIDE_AUTHORITY')
        x={'scope_id':scope,'symbol':symbol,'contract_id':c['contract_id'],'shard_root':str(root),'shard_inode':private_dir(root,self.root)}
        x['claim_id']=digest(x);self.save(self.lane_root/(symbol+'.private.json'),x);return x
    def check_claim(self,root,symbol,claim,*,full=True):
        scope=self.verify(full=full)
        if full:c=self.contract(symbol)
        else:
            # Hot frame path: pinned in-memory immutable pair + small contract
            # identity and durable claim only, no repeated full exchangeInfo
            # JSON parsing. Full semantic replay mandatory before history.
            c=self.contracts[symbol];self.admission.contract_ok(c)
            need(c['contract_id']==self.manifest['contracts'][symbol],'CONTRACT_AUTHORITY')
        p=self.lane_root/(symbol+'.private.json');st=p.lstat()
        need(stat.S_ISREG(st.st_mode) and st.st_uid==os.getuid() and stat.S_IMODE(st.st_mode)==0o600,'LANE_CLAIM_CUSTODY')
        x={'scope_id':scope,'symbol':symbol,'contract_id':c['contract_id'],'shard_root':str(root),'shard_inode':private_dir(root,self.root)}
        x['claim_id']=digest(x);need(claim==x==json.loads(p.read_bytes()),'LANE_CLAIM_CHANGED');return c
class MarkShard:
    """Synthetic one-shot same observed feed. Future supervisor/authorization
    must reuse existing transport and source-fences. Never creates a socket."""
    def __init__(self,root,authority,symbols,cn,cw,*,mono,wall):
        fixture_root(root);need(type(authority)is SourceAuthority and root.parent==authority.root,'AUTHORITY_REQUIRED')
        authority.verify();self.root=root;self.authority=authority;self.U=authority.U;self.S=authority.S;strict=authority.strict;sync=authority.sync
        self.cfg=plan(self.U,self.S,authority.pair,symbols,mono=cn,wall=cw,boot=authority.boot,clock=authority.clock)
        need(set(symbols)<=set(authority.manifest['symbols']),'UNAUTHORIZED_SHARD')
        self.claims={x:authority.claim(root,x) for x in symbols}
        self.strict=strict;self.mono=mono;self.wall=wall;self.last_done=cn;self.stopped=False;self.blocked=set();self.busy=False;self.lanes={}
        # One lane journal per existing mark schema, not duplicate raw files.
        for i,(symbol,stream) in enumerate(zip(symbols,self.cfg['streams'])):
            lane=root/f'lane-{i:03d}';lane.mkdir(mode=0o700)
            m=mark_module(root,lane,symbol,self.cfg['url']+'#lane='+symbol,stream,self.cfg['listing'][symbol],strict,sync)
            with m.connect(lane,SCOPE,create=True):pass
            gen=m.begin(lane,SCOPE,cw,cn);self.lanes[stream]=(symbol,m,lane,gen)
        sync(root)
    def hold(self,reason):
        self.stopped=True;return {'status':reason,'writer_called':False}
    def receive_once(self,recv):
        if self.stopped:return {'status':'SHARD_ALREADY_HELD','writer_called':False}
        if self.busy:return self.hold('SHARD_REENTRANT')
        self.busy=True
        try:
            try:outer=recv()
            except Exception:self.stopped=True;raise
            rx=self.mono();rw=self.wall()
            if self.stopped or type(rx)is not int or rx<=self.last_done or type(rw)is not int or rw<0:return self.hold('SHARD_CLOCK')
            try:
                d=self.strict(outer);need(type(d)is dict and set(d)=={'stream','data'} and type(d['stream'])is str and d['stream'] in self.lanes,'UNBOUND')
                stream=d['stream']
            except Exception:return self.hold('SHARD_UNBOUND_FRAME')
            if stream in self.blocked:self.last_done=rx;return {'status':'SKIP_BLOCKED_LANE','writer_called':False}
            symbol,m,lane,g=self.lanes[stream]
            try:self.authority.check_claim(self.root,symbol,self.claims[symbol],full=False)
            except Exception:return self.hold('SHARD_AUTHORITY_CHANGED')
            if not self.cfg['directory_pair'].valid(symbol,rx,rw,self.cfg['boot'],self.cfg['clock']):return self.hold('SHARD_STALE_DIRECTORY')
            try:
                outcome=m.capture(lane,SCOPE,g,outer,rw,rx,self.mono)
                done=self.mono();need(type(done)is int and done>rx,'OUTCOME_CLOCK')
                self.last_done=done
                if outcome=='COMMITTED_WITNESSED':
                    # independently verify persisted witness before next recv
                    with m.connect(lane,SCOPE) as q:
                        row=q.execute('SELECT received_mono,witness_mono FROM observations ORDER BY seq DESC LIMIT 1').fetchone()
                    need(row is not None and row[0]==rx and type(row[1])is int and rx<row[1]<=done,'WITNESS_CUSTODY')
                    return {'status':'COMMITTED_WITNESSED','writer_called':True,'witness_persisted':True}
                if outcome=='REPLAY_NO_EFFECT':return {'status':outcome,'writer_called':True}
                if outcome in ('SOURCE_CONTRACT','JOURNAL_HOLD','CAPACITY_HOLD'):
                    self.blocked.add(stream);return {'status':'LOCAL_LANE_HOLD','writer_called':True}
            except Exception:
                self.stopped=True;return {'status':'SHARD_DURABILITY_UNKNOWN','writer_called':True}
            self.stopped=True;return {'status':'SHARD_UNKNOWN_OUTCOME','writer_called':True}
        finally:self.busy=False
    def finish(self):
        # Unknown outcome preserved; never restart or clear old HOLD.
        for _,m,lane,g in self.lanes.values():m.end(lane,SCOPE,g,'INTERRUPTED' if self.stopped else 'CLOSED')
        return {'status':'SOURCE_ONLY_TERMINAL','blocked_lanes':len(self.blocked),'shard_hold':self.stopped,'real_orders':0,'economic_values_output':0}

def _history_plan(symbol,contract_id,boot,clock,schedule,post_boundary,scope_id,claim_id,source,stream):
    """Predeclared exactly one boundary request, no pagination/retries.
    Schedule and post-boundary evidence must originate from independently
    witnessed mark source. Synthetic normalized facts only."""
    need(type(symbol)is str and re.fullmatch('[A-Z0-9]{1,30}USDT',symbol) and type(contract_id)is str and contract_id,'PRODUCT')
    for x in (schedule,post_boundary):
        need(type(x)is dict and set(x)=={'scope','symbol','contract_id','boot','clock','segment','event_ms','next_boundary_ms','witness_ns','fact_id'} and x['scope']==SCOPE and x['symbol']==symbol and x['contract_id']==contract_id and x['boot']==boot and x['clock']==clock and type(x['segment'])is str and x['segment'] and type(x['fact_id'])is str and x['fact_id'],'MARK_PROOF')
        need(all(type(x[k])is int and x[k]>0 for k in ('event_ms','next_boundary_ms','witness_ns')),'MARK_CLOCK')
    t=schedule['next_boundary_ms']
    need(schedule['event_ms']<t and t+15000<=post_boundary['event_ms']<=t+18000 and post_boundary['next_boundary_ms']>t and schedule['segment']==post_boundary['segment'] and schedule['witness_ns']<post_boundary['witness_ns'],'BOUNDARY_NOT_WITNESSED')
    url=HISTORY_GET+'?'+urlencode({'symbol':symbol,'startTime':t,'endTime':t,'limit':2})
    out={'scope':SCOPE,'symbol':symbol,'contract_id':contract_id,'boot':boot,'clock':clock,'boundary_ms':t,'earliest_local_request_ns':post_boundary['witness_ns'],'schedule_fact_id':schedule['fact_id'],'post_boundary_fact_id':post_boundary['fact_id'],'source_scope_id':scope_id,'lane_claim_id':claim_id,'source':source,'stream':stream,'start_event_ms':schedule['event_ms'],'post_event_ms':post_boundary['event_ms'],'method':'GET','url':url,'requests_reserved':1,'retries':0}
    return {**out,'plan_id':digest(out)}
def history_plan_from_journal(shard,stream,start_event,post_event):
    """Read exact synthetic existing mark journal, bounded source-only.
    Derive schedule/after-boundary witness and consecutive 3s event-label
    continuity; never infer coverage from local arrival alone."""
    need(type(shard)is MarkShard and stream in shard.lanes and not shard.stopped and stream not in shard.blocked,'SHARD_NOT_ELIGIBLE')
    symbol,m,lane,g=shard.lanes[stream];path=lane/'events.sqlite'
    authority=shard.authority;c=authority.check_claim(shard.root,symbol,shard.claims[symbol]);contract_id=c['contract_id'];scope_id=authority.verify()
    need(type(start_event)is int and type(post_event)is int and 0<start_event<post_event and path.resolve()==path and path.is_file() and stat.S_IMODE(path.stat().st_mode)==0o600,'MARK_HISTORY_PATH')
    q=sqlite3.connect(path.as_uri()+'?mode=ro',uri=True,timeout=3)
    try:
        q.execute('PRAGMA query_only=ON');q.execute('BEGIN')
        need(q.execute('PRAGMA application_id').fetchone()==(m.APP,) and q.execute('PRAGMA user_version').fetchone()==(m.VERSION,),'MARK_JOURNAL_ID')
        need(q.execute('SELECT scope,source,field_kind,capacity FROM meta').fetchall()==[(SCOPE,m.SOURCE,m.FIELD,m.CAP)],'MARK_JOURNAL_SCOPE')
        need(q.execute('SELECT state FROM sessions WHERE g=?',(g,)).fetchone() in (('ACTIVE',),('CLOSED',)) and not q.execute('SELECT 1 FROM observations WHERE g=? AND witness_mono IS NULL LIMIT 1',(g,)).fetchone(),'MARK_JOURNAL_HOLD')
        rows=q.execute('SELECT event_ms,seq,segment,received_mono,witness_mono,raw,canonical,next_funding_ms,schedule_pre_event FROM observations WHERE g=? AND event_ms BETWEEN ? AND ? ORDER BY seq LIMIT 10001',(g,start_event,post_event)).fetchall()
        need(1<len(rows)<=10000 and rows[0][0]==start_event and rows[-1][0]==post_event,'MARK_COVERAGE_ENDPOINTS')
        values=[]
        for ev,seq,seg,rx,wit,wire,canonical,boundary,pending in rows:
            d=m.parse(wire);need(m.canonical(d)==canonical and d['E']==ev and d['T']==boundary and int(boundary>ev)==pending and type(wit)is int and 0<rx<wit,'MARK_WIRE_CUSTODY')
            values.append(d)
        need(all(b[1]==a[1]+1 and b[2]==a[2] and 0<b[0]-a[0]<=3000 and a[4]<b[3] for a,b in zip(rows,rows[1:])),'MARK_SCHEDULE_COVERAGE_GAP')
        t=values[0]['T'];need(start_event<t and t+15000<=post_event<=t+18000,'MARK_POST_BOUNDARY_COVERAGE')
        need(all(x['T']==t for x in values if x['E']<t) and values[-1]['T']>t,'MARK_SCHEDULE_CHANGE_OR_NO_TRANSITION')
        def fact(row,d):
            return {'scope':SCOPE,'symbol':symbol,'contract_id':contract_id,'boot':shard.cfg['boot'],'clock':shard.cfg['clock'],'segment':f'{g}:{row[2]}','event_ms':row[0],'next_boundary_ms':d['T'],'witness_ns':row[4],'fact_id':digest({'source':m.SOURCE,'g':g,'seq':row[1],'segment':row[2],'wire':row[5],'witness_ns':row[4]})}
        a,b=fact(rows[0],values[0]),fact(rows[-1],values[-1]);q.rollback()
        return _history_plan(symbol,contract_id,shard.cfg['boot'],shard.cfg['clock'],a,b,scope_id,shard.claims[symbol]['claim_id'],m.SOURCE,stream)
    finally:q.close()
def check_history_plan(plan):
    need(type(plan)is dict and set(plan)=={'scope','symbol','contract_id','boot','clock','boundary_ms','earliest_local_request_ns','schedule_fact_id','post_boundary_fact_id','source_scope_id','lane_claim_id','source','stream','start_event_ms','post_event_ms','method','url','requests_reserved','retries','plan_id'},'PLAN_FIELDS')
    need(plan['scope']==SCOPE and plan['plan_id']==digest({k:v for k,v in plan.items() if k!='plan_id'}),'PLAN_ID')
    need(type(plan['symbol'])is str and re.fullmatch('[A-Z0-9]{1,30}USDT',plan['symbol']) and all(type(plan[k])is str and plan[k] for k in ('contract_id','boot','clock','schedule_fact_id','post_boundary_fact_id','source_scope_id','lane_claim_id','source','stream')),'PLAN_PRODUCT')
    need(all(type(plan[k])is int and plan[k]>0 for k in ('boundary_ms','earliest_local_request_ns','start_event_ms','post_event_ms')) and plan['method']=='GET' and type(plan['requests_reserved'])is int and plan['requests_reserved']==1 and type(plan['retries'])is int and plan['retries']==0,'PLAN_BOUNDS')
    need(plan['start_event_ms']<plan['boundary_ms'] and plan['boundary_ms']+15000<=plan['post_event_ms']<=plan['boundary_ms']+18000 and plan['stream']==plan['symbol'].lower()+'@markPrice','PLAN_SOURCE_WINDOW')
    need(plan['url']==HISTORY_GET+'?'+urlencode({'symbol':plan['symbol'],'startTime':plan['boundary_ms'],'endTime':plan['boundary_ms'],'limit':2}),'PLAN_ENDPOINT')
def parse_history(plan,receipt,raw,strict):
    check_history_plan(plan)
    need(type(receipt)is dict and set(receipt)=={'scope','plan_id','boot','clock','requested_url','final_url','status','complete','request_start_ns','receive_ns','witness_ns','raw_sha256'},'HISTORY_RECEIPT')
    need(receipt['scope']==SCOPE and receipt['plan_id']==plan['plan_id'] and receipt['boot']==plan['boot'] and receipt['clock']==plan['clock'] and receipt['requested_url']==receipt['final_url']==plan['url'] and type(receipt['status'])is int and receipt['status']==200 and receipt['complete'] is True,'HISTORY_AUTHORITY')
    need(all(type(receipt[k])is int for k in ('request_start_ns','receive_ns','witness_ns')) and plan['earliest_local_request_ns']<receipt['request_start_ns']<=receipt['receive_ns']<receipt['witness_ns'],'HISTORY_LOCAL_CLOCK')
    need(type(raw)is bytes and 0<len(raw)<=MAX_HISTORY_BYTES and raw_digest(raw)==receipt['raw_sha256'],'HISTORY_RAW_PIN')
    # Limit2 with inclusive start=end: one row required, a full two-row
    # response is ambiguous/truncated even if it includes Regular. Never
    # use limit1, which could silently hide a Special row.
    d=strict(raw);need(type(d)is list and len(d)==1,'MISSING_OR_AMBIGUOUS_FINAL_HISTORY')
    x=d[0];need(type(x)is dict and set(x)=={'symbol','fundingTime','fundingRate','markPrice','rateType'} and x['symbol']==plan['symbol'] and type(x['fundingTime'])is int and x['fundingTime']==plan['boundary_ms'] and x['rateType']=='Regular','HISTORY_PRODUCT_OR_RULE')
    try:r,m=Decimal(x['fundingRate']),Decimal(x['markPrice'])
    except Exception:raise ValueError('HISTORY_NUMBER')
    need(type(x['fundingRate'])is str and type(x['markPrice'])is str and r.is_finite() and abs(r)<1 and m.is_finite() and 0<m<=10**12,'HISTORY_NUMBER')
    return {'scope':SCOPE,'contract_id':plan['contract_id'],'kind':'FINAL_REGULAR_HISTORY_SOURCE_ONLY','wire':x,'event_ms':x['fundingTime'],'received_ns':receipt['receive_ns'],'witness_ns':receipt['witness_ns'],'raw_sha256':receipt['raw_sha256'],'actual_funding_payment':'UNKNOWN'}
def capture_history(shard,stream,plan,fetch,*,mono):
    """One exact authorized source-scope reservation per product/boundary.
    No arbitrary fresh root; recompute plan from original lane journal
    before reservation; locked per-scope/symbol/boundary independent of
    plan id/alternate start event. Future actual auth must itself be fixed."""
    check_history_plan(plan)
    need(type(shard)is MarkShard and stream==plan['stream'],'SOURCE_SHARD_REQUIRED')
    authority=shard.authority;scope=authority.verify()
    replay=history_plan_from_journal(shard,stream,plan['start_event_ms'],plan['post_event_ms'])
    need(replay==plan and scope==plan['source_scope_id'],'EXACT_JOURNAL_PLAN_REPLAY')
    c=authority.contract(plan['symbol']);need(c['contract_id']==plan['contract_id'],'DIRECTORY_CONTRACT_BIND')
    root=authority.history_root;save=authority.save;strict=authority.strict
    key=digest({'source_scope_id':scope,'venue':c['venue'],'product':c['product'],'symbol':plan['symbol'],'boundary_ms':plan['boundary_ms']})
    prefix=root/key
    attempt=prefix.with_suffix('.attempt.json');response=prefix.with_suffix('.response.private.bin');receipt_path=prefix.with_suffix('.receipt.private.json');terminal=prefix.with_suffix('.terminal.safe.json')
    # Exact O_EXCL scope reservation. Failure here must not create another
    # terminal or invoke fetch. New plan/start/root cannot replay this key.
    save(attempt,{'scope':SCOPE,'source_scope_id':scope,'lane_claim_id':plan['lane_claim_id'],'plan_id':plan['plan_id'],'contract_id':c['contract_id'],'symbol':plan['symbol'],'boundary_ms':plan['boundary_ms'],'requests_reserved':1,'retries':0})
    try:
        start=mono();need(type(start)is int and start>plan['earliest_local_request_ns'],'REQUEST_CLOCK')
        raw,status,final_url,complete=fetch(plan['url'])
        rx=mono();need(type(rx)is int and rx>=start and type(raw)is bytes and 0<len(raw)<=MAX_HISTORY_BYTES,'RESPONSE_BOUNDS')
        save(response,raw);wit=mono();need(type(wit)is int and wit>rx,'WITNESS_CLOCK')
        r={'scope':SCOPE,'plan_id':plan['plan_id'],'boot':plan['boot'],'clock':plan['clock'],'requested_url':plan['url'],'final_url':final_url,'status':status,'complete':complete,'request_start_ns':start,'receive_ns':rx,'witness_ns':wit,'raw_sha256':raw_digest(raw)}
        save(receipt_path,r);result=parse_history(plan,r,raw,strict)
        need(response.read_bytes()==raw and json.loads(receipt_path.read_bytes())==r,'READBACK')
        save(terminal,{'status':'PASS_SYNTHETIC_FINAL_HISTORY_SOURCE_ONLY','requests_reserved':1,'real_orders':0,'economic_values_output':0})
        return result
    except BaseException:
        # Preserve partial raw and receipt. No request retry or overwrite.
        save(terminal,{'status':'HOLD_SYNTHETIC_FINAL_HISTORY_ATTEMPT','requests_reserved':1,'real_orders':0,'economic_values_output':0});raise

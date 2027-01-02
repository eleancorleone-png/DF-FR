"""Shared one-product Mark schedule and funding boundary adapter.
No network connector, no original market read, no account/economic result.
Source-only fixture execution; future host must independently bind R3 identity.
"""
from pathlib import Path
from types import SimpleNamespace
from contextlib import contextmanager
import os,stat,time,json,hashlib,sqlite3,importlib.util,sys,re
import resident as S
H=Path.home();R=Path(__file__).resolve().parent
DEPLOY=H/'df-fr-um-shared-mark-funding-successor-20270102-future-private-r3'
BASE=H/'df-fr-um-mark-funding-source-20270101-synthetic-r2/source.py';BASE_PIN='563e2ff2131461207618c24a10343580cb8916b6b3677d1651591a190487995d'
WINDOW=H/'df-fr-um-funding-windowed-history-20270102-source-only-r1/window.py';WINDOW_PIN='5ed71b545fd44d0505b4a646abdf961df89ca440c8be12ad187acfc831e5acf3'
UM_R3=H/'df-fr-um-shared-resident-20270102-source-only-r3/shared_um.py';UM_PIN='0fad5f7846b5416def7d754a676b62040e63cc88491e61acd55e46e327118df9'
SCOPE='UM_SHARED_MARK_SOURCE_REFERENCE_ONLY';FIXTURE='SYNTHETIC_CONTROL';NS=10**9
APP=0x44464D4B;CAP=250000;FRESH=9*NS;MAX_ROWS=10001
def need(v,r='MARK_HOLD'):
 if not v:raise ValueError(r)
def sha(p):
 need(p.resolve()==p and p.is_file());return hashlib.sha256(p.read_bytes()).hexdigest()
def load(p,d,n):
 need(sha(p)==d,'PIN');x=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(x);sys.modules[n]=m;x.loader.exec_module(m);return m
F=load(BASE,BASE_PIN,'shared_mark_pinned_base')
W=load(WINDOW,WINDOW_PIN,'shared_mark_pinned_window')
need(sha(UM_R3)==UM_PIN,'UM_SHARED_SOURCE_PIN')
def root_private(root):
 need(root.resolve()==root and root.is_dir() and stat.S_IMODE(root.stat().st_mode)==0o700 and root.stat().st_uid==os.getuid(),'PRIVATE_ROOT')
def file_id(p):
 st=p.lstat();need(p.resolve()==p and stat.S_ISREG(st.st_mode) and stat.S_IMODE(st.st_mode)==0o600 and st.st_uid==os.getuid(),'PRIVATE_FILE');return [st.st_dev,st.st_ino]
def fixture(root):
 root_private(root);need(root.parent==R and root.name.startswith('fixture-'),'SOURCE_ONLY_FIXTURE')
def bind_product(kline,contract_id,listing,boot,now):
 # Future caller must supply exact admitted shared R3 descriptor and locally
 # verified original typed directory listing date. No new directory request.
 need(type(kline)is dict and set(kline)=={'scope','namespace','path','db_identity','source','symbol','boot','lease_end_ns','capacity'},'KLINE_DESCRIPTOR')
 sym=kline['symbol'];need(type(sym)is str and re.fullmatch('[A-Z0-9]{1,30}USDT',sym) and sym not in ('BTCUSDT','ETHUSDT','SOLUSDT'),'NONFROZEN_PRODUCT')
 need(kline['source']=='wss://fstream.binance.com/market/ws/'+sym.lower()+'@kline_1m' and kline['boot']==boot and type(kline['lease_end_ns'])is int and now<kline['lease_end_ns'],'KLINE_LEASE')
 need(type(contract_id)is str and bool(contract_id) and type(listing)is int and 10**12<=listing<10**13,'PRODUCT_LISTING')
 stream=sym.lower()+'@markPrice'
 return {'kline_namespace':kline['namespace'],'kline_db_identity':kline['db_identity'],'contract_id':contract_id,'symbol':sym,'listing':listing,'boot':boot,'clock':'WSL_MONOTONIC_LOCAL_BOOT','lease_end_ns':kline['lease_end_ns'],'source':F.MARK_WS+stream,'stream':stream}
def pinned_mark(root,lane,cfg):
 for p in F.PINS:F.src(p)
 strict=F.exec_funcs(F.src(F.PARSER),{'need','safe_json'},{'json':json})['safe_json']
 sync=F.exec_funcs(F.src(F.OLD),{'sync_dir'},{'os':os})['sync_dir']
 return F.mark_module(root,lane,cfg['symbol'],cfg['source'],cfg['stream'],cfg['listing'],strict,sync),strict
@contextmanager
def short_read(path):
 file_id(path);q=sqlite3.connect(path.as_uri()+'?mode=ro',uri=True,isolation_level=None,timeout=.1);deadline=time.monotonic()+1
 try:
  q.execute('PRAGMA query_only=ON');q.set_progress_handler(lambda:int(time.monotonic()>=deadline),1000);q.execute('BEGIN');yield q
 finally:
  try:q.rollback()
  finally:q.close()
 need(time.monotonic()<deadline,'READ_BUDGET')
def db_contract(q,scope,cfg):
 need(q.execute('PRAGMA application_id').fetchone()==(APP,) and q.execute('PRAGMA user_version').fetchone()==(1,),'MARK_DB_SCHEMA')
 need(q.execute('SELECT scope,source,field_kind,capacity FROM meta').fetchall()==[(scope,cfg['source'],'MARK_INDEX_INDICATIVE_FUNDING',CAP)],'MARK_DB_SOURCE')
def scope_path(path,scope,cfg):
 need(path.name=='events.sqlite' and path.parent.name=='lane-000','MARK_PATH')
 if scope==FIXTURE:fixture(path.parent.parent);return
 need(scope==SCOPE and R==DEPLOY and path==DEPLOY/'lane-000/events.sqlite','SOURCE_ONLY_MARK_SCOPE')
 a=DEPLOY/'mark-authorized.private.json';identity=DEPLOY/'mark-identity.private.json';file_id(a);file_id(identity)
 d=json.loads(identity.read_bytes());need(d=={'cfg':cfg,'scope':SCOPE,'mark_namespace':sha(a),'mark_db_identity':file_id(path)},'MARK_SOURCE_DESCRIPTOR')
 need(Path('/proc/sys/kernel/random/boot_id').read_text().strip()==cfg['boot'],'MARK_BOOT')
def guard_closed(path,scope,cfg):
 scope_path(path,scope,cfg)
 with short_read(path) as q:
  db_contract(q,scope,cfg);need(q.execute("SELECT count(*) FROM sessions WHERE state IN ('ACTIVE','HOLD')").fetchone()==(0,),'MARK_CLOSED_HOLD')
  n,w=q.execute('SELECT count(*),count(CASE WHEN witness_mono>received_mono THEN 1 END) FROM observations').fetchone()
  need(0<=n==w<CAP,'MARK_WITNESS_CAPACITY')
 return n
class MarkWriter:
 def __init__(self,m,lane,scope,cn,cw,cfg,clock=time):
  self.m=m;self.lane=lane;self.scope=scope;self.cn=cn;self.cw=cw;self.cfg=cfg;self.clock=clock;self.g=None;self.last_seg=None
 def __enter__(self):
  self.g=self.m.begin(self.lane,self.scope,self.cw,self.cn);return self
 def __exit__(self,et,ev,tb):
  if self.g is not None:self.m.end(self.lane,self.scope,self.g,'INTERRUPTED' if et else 'CLOSED')
 def observe(self,wire,wall,rx,unused):
  result=self.m.capture(self.lane,self.scope,self.g,wire,wall,rx,self.clock.monotonic_ns)
  if result=='REPLAY_NO_EFFECT':return {'status':'REPLAY_NO_RECOMPUTE','consumer_called':False}
  if result=='CAPACITY_HOLD':return {'status':'HOLD_CAPACITY_NO_PRUNE'}
  if result!='COMMITTED_WITNESSED':return {'status':'HOLD_MARK_SOURCE'}
  with short_read(self.lane/'events.sqlite') as q:
   db_contract(q,self.scope,self.cfg)
   row=q.execute('SELECT segment,received_mono,witness_mono FROM observations WHERE g=? ORDER BY seq DESC LIMIT 1',(self.g,)).fetchone()
  need(row is not None and row[1]==rx and type(row[2])is int and rx<row[2]<=self.clock.monotonic_ns(),'MARK_WITNESS')
  changed=self.last_seg!=row[0];self.last_seg=row[0]
  return {'status':'COMMITTED_SHARED_OBSERVATION_AND_CONSUMER','witness_persisted':True,'segment_started':changed}
def driver():
 return SimpleNamespace(ROTATE_SECONDS=23*3600,RECV_TIMEOUT=60,shutdown_message=lambda _:False,C=SimpleNamespace(advance=None))
def run_fixture(root,cfg,T,connector,clock,max_seconds=600):
 fixture(root);lane=root/'lane-000';lane.mkdir(mode=0o700);m,_=pinned_mark(root,lane,cfg)
 with m.connect(lane,FIXTURE,create=True):pass
 return S.run(root=root,G=driver(),T=T,connector=connector,writer_factory=lambda cn,cw:MarkWriter(m,lane,FIXTURE,cn,cw,cfg,clock),guard=lambda:guard_closed(lane/'events.sqlite',FIXTURE,cfg),pre_connect=lambda:None,clock=clock,scope='SOURCE_ONLY_SYNTHETIC',max_seconds=max_seconds)
def schedule_fact(path,scope,cfg,now):
 """Private local consumers only. A schedule is indicative future boundary,
 not settled funding and not absolute clock qualification."""
 scope_path(path,scope,cfg)
 if scope==SCOPE:need(now<json.loads((DEPLOY/'mark-authorized.private.json').read_bytes())['expires_mono_ns'],'MARK_LEASE')
 with short_read(path) as q:
  db_contract(q,scope,cfg)
  g=q.execute("SELECT g FROM sessions WHERE state='ACTIVE'").fetchall();need(len(g)==1,'MARK_NOT_ACTIVE')
  rows=q.execute('SELECT seq,event_ms,g,segment,received_mono,witness_mono,next_funding_ms,schedule_pre_event FROM observations WHERE g=? ORDER BY seq DESC LIMIT 2',(g[0][0],)).fetchall()
 need(len(rows)==2,'MARK_WARMUP');a,b=reversed(rows)
 need(type(a[5])is int and type(b[5])is int and a[4]<a[5]<b[4]<b[5]<=now and now-b[5]<=FRESH,'MARK_STALE')
 need(b[0]==a[0]+1 and b[2:4]==a[2:4] and 0<b[1]-a[1]<=3000 and a[6]==b[6] and a[7]==b[7]==1 and b[1]<b[6],'MARK_SCHEDULE_GAP')
 return {'scope':'UM_MARK_SCHEDULE_LOCAL_INDICATIVE_ONLY','kline_namespace':cfg['kline_namespace'],'symbol':cfg['symbol'],'contract_id':cfg['contract_id'],'boot':cfg['boot'],'clock':cfg['clock'],'generation':b[2],'segment':b[3],'event_ms':b[1],'next_funding_ms':b[6],'received_mono_ns':b[4],'witness_mono_ns':b[5],'absolute_clock':'UNKNOWN','funding_rate_status':'UNKNOWN_NOT_FINAL'}
def base_history_plan(path,scope,cfg,m,start_event,post_event,mark_scope_id,lane_claim_id):
 """Existing exact natural-boundary proof and bounded windowed history plan.
 Snapshot private raw values only inside local program; parse after read lock.
 No actual GET."""
 scope_path(path,scope,cfg)
 need(type(start_event)is int and type(post_event)is int and 0<start_event<post_event,'BOUNDARY_WINDOW')
 with short_read(path) as q:
  db_contract(q,scope,cfg)
  rows=q.execute('SELECT event_ms,seq,g,segment,received_mono,witness_mono,raw,canonical,next_funding_ms,schedule_pre_event FROM observations WHERE event_ms BETWEEN ? AND ? ORDER BY seq LIMIT ?',(start_event,post_event,MAX_ROWS)).fetchall()
  need(1<len(rows)<MAX_ROWS and rows[0][0]==start_event and rows[-1][0]==post_event,'BOUNDARY_COVERAGE')
  need(q.execute('SELECT state FROM sessions WHERE g=?',(rows[0][2],)).fetchone() in (('ACTIVE',),('CLOSED',)),'BOUNDARY_SESSION')
 values=[]
 for ev,seq,g,seg,rx,wit,wire,canonical,boundary,pending in rows:
  d=m.parse(wire);need(m.canonical(d)==canonical and d['E']==ev and d['T']==boundary and int(boundary>ev)==pending and type(wit)is int and 0<rx<wit,'MARK_WIRE_CUSTODY')
  values.append(d)
 need(all(b[1]==a[1]+1 and b[2:4]==a[2:4] and 0<b[0]-a[0]<=3000 and a[5]<b[4] for a,b in zip(rows,rows[1:])),'MARK_COVERAGE_GAP')
 t=values[0]['T'];need(start_event<t and t+15000<=post_event<=t+18000 and all(x['T']==t for x in values if x['E']<t) and values[-1]['T']>t,'BOUNDARY_TRANSITION')
 def fact(row,d):
  return {'scope':F.SCOPE,'symbol':cfg['symbol'],'contract_id':cfg['contract_id'],'boot':cfg['boot'],'clock':cfg['clock'],'segment':f'{row[2]}:{row[3]}','event_ms':row[0],'next_boundary_ms':d['T'],'witness_ns':row[5],'fact_id':F.digest({'source':cfg['source'],'g':row[2],'seq':row[1],'segment':row[3],'wire':row[6],'witness_ns':row[5]})}
 return F._history_plan(cfg['symbol'],cfg['contract_id'],cfg['boot'],cfg['clock'],fact(rows[0],values[0]),fact(rows[-1],values[-1]),mark_scope_id,lane_claim_id,cfg['source'],cfg['stream'])
def window_plan(base,prior_scope,prior_symbol):
 return W.plan(base,prior_scope=prior_scope,prior_symbol=prior_symbol)
def parse_window(base,z,receipt,raw,strict):
 return W.parse(base,z,receipt,raw,strict)
if __name__=='__main__':raise SystemExit(78)
